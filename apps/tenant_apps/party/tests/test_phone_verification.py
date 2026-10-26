import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, connection, transaction
from django.test import RequestFactory, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.party.models import (
    Party,
    PartyContactMethod,
    PartyContactConsent,
    PartyPhoneChallenge,
)
from apps.tenant_apps.party.services.phone_verification import (
    confirm_customer_sms,
    contact_channel_state,
    record_contact_consent,
    receive_whatsapp_check,
    request_phone_check,
    whatsapp_instructions,
)
from helpers.phone_verification import challenge_code


@override_settings(
    PHONE_SMS_ENABLED=True,
    PHONE_SMS_MSG91_AUTH_KEY="fictional-key",
    PHONE_SMS_MSG91_TEMPLATE_ID="fictional-template",
    PHONE_SMS_REGISTRATION_REFERENCE="fictional-approved",
    PHONE_SMS_WORKER_DAILY_LIMIT=4,
)
class CustomerPhoneVerificationTests(PortabilityFixture):
    def setUp(self):
        super().setUp()
        start_workspace_trial(self.a)
        with self.scoped():
            self.party = Party.objects.create(display_name="Fictional customer")
            self.contact = PartyContactMethod.objects.create(
                party=self.party, contact_type="MOBILE", value="+919876543210"
            )

    def request_check(self, **changes):
        args = {
            "workspace_id": self.a.pk,
            "party_id": self.party.pk,
            "contact_id": self.contact.pk,
            "actor": self.actor,
            "channel": "SMS",
            "relationship": "self",
            "acknowledged": True,
            "expected_revision": self.contact.phone_revision,
        }
        args.update(changes)
        return request_phone_check(**args)

    def choice(self, **changes):
        args = {
            "workspace_id": self.a.pk,
            "party_id": self.party.pk,
            "contact_id": self.contact.pk,
            "actor": self.actor,
            "channel": "SMS",
            "relationship": "self",
            "acknowledged": True,
            "granted": True,
            "expected_revision": self.contact.phone_revision,
        }
        args.update(changes)
        return record_contact_consent(**args)

    def confirm(self, challenge, code=None):
        return confirm_customer_sms(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            contact_id=self.contact.pk,
            actor=self.actor,
            challenge_id=challenge.pk,
            code=code or challenge_code(challenge, purpose="party-phone"),
        )

    def delivered(self, challenge):
        challenge.delivery_state = "claimed"
        challenge.claimed_at = timezone.now()
        challenge.save(update_fields=["delivery_state", "claimed_at"])

    def test_sms_proof_is_one_use_and_does_not_grant_consent_or_kyc(self):
        with self.scoped():
            challenge = self.request_check()
            self.assertNotEqual(
                challenge.code_digest, challenge_code(challenge, purpose="party-phone")
            )
            self.delivered(challenge)
            self.confirm(challenge)
            state = contact_channel_state(self.contact, "SMS")
            self.assertIsNotNone(state["verified_at"])
            self.assertEqual(state["consent"], "Not recorded")
            self.assertIsNone(
                contact_channel_state(self.contact, "WHATSAPP")["verified_at"]
            )
            self.contact.refresh_from_db()
            self.assertFalse(self.contact.is_verified)
            with self.assertRaises(ValidationError):
                self.confirm(challenge)

    def test_five_wrong_guesses_stay_consumed(self):
        with self.scoped():
            challenge = self.request_check()
            self.delivered(challenge)
            for _ in range(5):
                with self.assertRaises(ValidationError):
                    self.confirm(challenge, code="not-a-code")
            challenge.refresh_from_db()
            self.assertEqual(challenge.guesses, 5)
            with self.assertRaises(ValidationError):
                self.confirm(challenge)

    def test_expired_code_and_queued_code_are_rejected(self):
        with self.scoped():
            challenge = self.request_check()
            with self.assertRaises(ValidationError):
                self.confirm(challenge)
            self.delivered(challenge)
            with patch(
                "apps.tenant_apps.party.services.phone_verification.timezone.now",
                return_value=challenge.expires_at + timedelta(seconds=1),
            ):
                with self.assertRaises(ValidationError):
                    self.confirm(challenge)

    def test_change_back_needs_fresh_proof_and_choice(self):
        with self.scoped():
            challenge = self.request_check()
            self.delivered(challenge)
            self.confirm(challenge)
            self.choice()
            PartyContactMethod.objects.filter(pk=self.contact.pk).update(
                value="+919876543211"
            )
            PartyContactMethod.objects.filter(pk=self.contact.pk).update(
                value="+919876543210"
            )
            self.contact.refresh_from_db()
            self.assertEqual(self.contact.phone_revision, 3)
            state = contact_channel_state(self.contact, "SMS")
            self.assertIsNone(state["verified_at"])
            self.assertEqual(state["consent"], "Not recorded")
            self.assertEqual(PartyPhoneChallenge.objects.count(), 1)
            self.assertEqual(PartyContactConsent.objects.count(), 1)

    def test_consent_is_separate_append_only_and_never_proof(self):
        with self.scoped():
            first = self.choice()
            self.assertIsNone(contact_channel_state(self.contact, "SMS")["verified_at"])
            self.choice(granted=False)
            self.assertEqual(
                contact_channel_state(self.contact, "SMS")["consent"], "Withdrawn"
            )
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartyContactConsent.objects.filter(pk=first.pk).update(granted=False)
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartyContactConsent.objects.filter(pk=first.pk).delete()

    def test_shared_number_does_not_verify_other_party(self):
        with self.scoped():
            other = Party.objects.create(display_name="Fictional shared contact")
            contact = PartyContactMethod.objects.create(
                party=other, contact_type="MOBILE", value=self.contact.value
            )
            challenge = self.request_check(relationship="representative")
            self.delivered(challenge)
            self.confirm(challenge)
            self.assertIsNone(contact_channel_state(contact, "SMS")["verified_at"])

    def test_disabled_provider_and_unrequested_check_fail_without_queue(self):
        with self.scoped():
            with self.assertRaises(ValidationError):
                self.request_check(acknowledged=False)
            with (
                override_settings(PHONE_SMS_ENABLED=False),
                self.assertRaises(ValidationError),
            ):
                self.request_check()
            self.assertEqual(PartyPhoneChallenge.objects.count(), 0)

    def test_stale_form_foreign_actor_and_wrong_scope_fail(self):
        with self.scoped():
            with self.assertRaises(ValidationError):
                self.choice(expected_revision=0)
            with self.assertRaises(PermissionDenied):
                self.request_check(actor=self.other_actor)
        with self.scoped(self.b):
            with self.assertRaises(PermissionDenied):
                self.request_check()

    def test_forced_rls_and_same_workspace_parent_guard(self):
        with self.scoped():
            challenge = self.request_check()
            self.choice()
        with self.scoped(self.b):
            self.assertEqual(PartyPhoneChallenge.objects.count(), 0)
            self.assertEqual(PartyContactConsent.objects.count(), 0)
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartyContactConsent.objects.create(
                    workspace=self.b,
                    party=self.party,
                    contact=self.contact,
                    phone=self.contact.value,
                    phone_revision=1,
                    channel="SMS",
                    granted=True,
                    relationship="self",
                    recorded_by=self.actor,
                )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role_sql}")
            try:
                self.assertEqual(PartyPhoneChallenge.objects.count(), 0)
                self.assertEqual(PartyContactConsent.objects.count(), 0)
            finally:
                cursor.execute("RESET ROLE")
        with self.scoped():
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartyPhoneChallenge.objects.filter(pk=challenge.pk).update(
                    phone="+919876543219"
                )

    def test_get_page_is_read_only_and_routes_resolve(self):
        from apps.tenant_apps.party.phone_views import customer_phone

        request = RequestFactory().get("/phone/")
        request.user = self.actor
        request.workspace = self.a
        with self.scoped():
            response = customer_phone(request, self.party.pk, self.contact.pk)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Not confirmed", response.content)
            self.assertEqual(PartyPhoneChallenge.objects.count(), 0)
            self.assertEqual(PartyContactConsent.objects.count(), 0)
        self.assertIn(
            "verification",
            reverse(
                "workspace_party:party_customer_phone",
                args=[self.a.slug, self.party.pk, self.contact.pk],
            ),
        )

    def test_legacy_verified_boolean_never_becomes_channel_evidence(self):
        with self.scoped():
            PartyContactMethod.objects.filter(pk=self.contact.pk).update(
                is_verified=True
            )
            self.contact.refresh_from_db()
            self.assertIsNone(contact_channel_state(self.contact, "SMS")["verified_at"])
            self.assertIsNone(
                contact_channel_state(self.contact, "WHATSAPP")["verified_at"]
            )

    def test_business_creation_collects_numbers_without_connecting_or_sending(self):
        from apps.orgs.forms import CompanyForm
        from apps.orgs.services.control_plane import create_workspace_from_form
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            business_phone_state,
        )

        request = RequestFactory().post("/orgs/create/", HTTP_HOST="testserver")
        form = CompanyForm(
            data={
                "name": "Fictional pending phone business",
                "business_phone": "0416 222 1234",
                "whatsapp_phone": "9123456789",
                "theme": "#123456",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        with patch("requests.post") as post:
            workspace = create_workspace_from_form(
                form=form, user=self.actor, request=request
            )
            self.assertEqual(workspace.business_phone, "+914162221234")
            self.assertEqual(workspace.whatsapp_phone, "+919123456789")
            with self.scoped(workspace):
                self.assertEqual(
                    business_phone_state(workspace)["label"],
                    "WhatsApp connection pending",
                )
            post.assert_not_called()

    def test_populated_evidence_blocks_guard_downgrade_in_restricted_scopes(self):
        from importlib import import_module
        from django.apps import apps

        with self.scoped():
            self.request_check()
        guard = import_module(
            "apps.tenant_apps.party.migrations.0008_phone_evidence_guards"
        )
        with connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role_sql}")
        try:
            with self.assertRaises(RuntimeError):
                guard.prevent_populated_reverse(apps, None)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_customer_sending_is_disabled_before_any_provider_call(self):
        from types import SimpleNamespace
        from apps.tenant_apps.notify_v2.services.delivery_service import (
            _send_via_whatsapp_cloud,
        )

        with (
            self.scoped(),
            patch(
                "apps.tenant_apps.notify_v2.services.delivery_service.requests.post"
            ) as post,
        ):
            with self.assertRaises(ValidationError):
                _send_via_whatsapp_cloud(
                    job=SimpleNamespace(workspace_id=self.a.pk),
                    recipient_phone=self.contact.value,
                    body="fictional",
                )
            post.assert_not_called()

    def test_stop_covers_shared_contacts_and_phone_proof_does_not_restore_consent(self):
        from apps.tenant_apps.party.services.phone_verification import (
            receive_customer_stop,
        )

        with self.scoped():
            other = Party.objects.create(display_name="Fictional shared number")
            second = PartyContactMethod.objects.create(
                party=other, contact_type="MOBILE", value=self.contact.value
            )
            self.choice(channel="WHATSAPP")
            self.choice(channel="WHATSAPP", party_id=other.pk, contact_id=second.pk)
            receive_customer_stop(
                workspace_id=self.a.pk,
                sender_phone=self.contact.value,
                message_id="wamid.fictional-stop",
            )
            self.assertEqual(
                contact_channel_state(self.contact, "WHATSAPP")["consent"], "Withdrawn"
            )
            self.assertEqual(
                contact_channel_state(second, "WHATSAPP")["consent"], "Withdrawn"
            )
            challenge = self.request_check()
            self.delivered(challenge)
            self.confirm(challenge)
            self.assertEqual(
                contact_channel_state(self.contact, "WHATSAPP")["consent"], "Withdrawn"
            )

    def prepare_sender(self):
        from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
            set_whatsapp_cloud_integration,
        )
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            check_workspace_sender,
        )

        self.a.business_phone = "+919123456789"
        self.a.save(update_fields=["business_phone"])
        self.a.refresh_from_db()
        set_whatsapp_cloud_integration(
            workspace_id=self.a.pk,
            actor=self.actor,
            api_version="v23.0",
            phone_number_id="123456",
            access_token="fictional-access",
            app_secret="fictional-app",
            webhook_verify_token="fictional-verify",
            is_enabled=True,
        )
        with patch(
            "apps.tenant_apps.notify_v2.services.whatsapp_onboarding.requests.get"
        ) as get:
            get.return_value.status_code = 200
            get.return_value.json.return_value = {
                "id": "123456",
                "display_phone_number": "+91 91234 56789",
                "code_verification_status": "VERIFIED",
            }
            return check_workspace_sender(workspace_id=self.a.pk, actor=self.actor)

    @override_settings(
        WORKSPACE_SECRET_ENCRYPTION_KEY="lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8=",
        WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED=True,
    )
    def test_authenticated_whatsapp_challenge_and_stop_are_scoped_and_idempotent(self):
        from apps.tenant_apps.notify_v2.views import whatsapp_cloud_webhook

        with self.scoped():
            sender = self.prepare_sender()
            challenge = self.request_check(channel="WHATSAPP")
            line = whatsapp_instructions(challenge, sender)["line"]
            self.assertFalse(
                receive_whatsapp_check(
                    workspace_id=self.a.pk,
                    phone_number_id="123456",
                    sender_phone="+919876543211",
                    body=line,
                )
            )
            body = {
                "object": "whatsapp_business_account",
                "entry": [
                    {
                        "changes": [
                            {
                                "value": {
                                    "metadata": {"phone_number_id": "123456"},
                                    "messages": [
                                        {
                                            "id": "wamid.fictional-1",
                                            "from": "919876543210",
                                            "type": "text",
                                            "text": {"body": line},
                                        }
                                    ],
                                }
                            }
                        ]
                    }
                ],
            }

            def callback(payload, valid=True):
                raw = json.dumps(payload).encode()
                signature = (
                    "sha256="
                    + hmac.new(b"fictional-app", raw, hashlib.sha256).hexdigest()
                )
                request = RequestFactory().post(
                    "/webhook/",
                    data=raw,
                    content_type="application/json",
                    HTTP_X_HUB_SIGNATURE_256=signature if valid else "bad",
                )
                request.workspace = self.a
                return whatsapp_cloud_webhook(request)

            self.assertEqual(callback(body, valid=False).status_code, 403)
            self.assertIsNone(
                contact_channel_state(self.contact, "WHATSAPP")["verified_at"]
            )
            self.assertEqual(callback(body).status_code, 200)
            self.assertIsNotNone(
                contact_channel_state(self.contact, "WHATSAPP")["verified_at"]
            )
            self.assertEqual(
                json.loads(callback(body).content)["phone_checks_confirmed"], 0
            )
            self.choice(channel="WHATSAPP")
            body["entry"][0]["changes"][0]["value"]["messages"][0]["text"][
                "body"
            ] = "STOP"
            self.assertEqual(callback(body).status_code, 200)
            self.assertEqual(
                contact_channel_state(self.contact, "WHATSAPP")["consent"], "Withdrawn"
            )
            self.assertEqual(
                json.loads(callback(body).content)["phone_choices_withdrawn"], 0
            )

    @override_settings(
        WORKSPACE_SECRET_ENCRYPTION_KEY="lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8=",
        WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED=True,
    )
    def test_sender_or_business_number_change_invalidates_channel_binding(self):
        from apps.tenant_apps.notify_v2.models import WhatsAppCloudIntegration
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            verified_workspace_sender,
        )

        with self.scoped():
            sender = self.prepare_sender()
            challenge = self.request_check(channel="WHATSAPP")
            line = whatsapp_instructions(challenge, sender)["line"]
            WhatsAppCloudIntegration.objects.filter(pk=sender.pk).update(
                phone_number_id="99999"
            )
            self.assertIsNone(verified_workspace_sender(self.a.pk))
            self.assertFalse(
                receive_whatsapp_check(
                    workspace_id=self.a.pk,
                    phone_number_id="123456",
                    sender_phone=self.contact.value,
                    body=line,
                )
            )

    @override_settings(
        WORKSPACE_SECRET_ENCRYPTION_KEY="lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8=",
        WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED=True,
    )
    def test_meta_mismatch_and_pending_onboarding_are_not_verified(self):
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            business_phone_state,
            check_workspace_sender,
            verified_workspace_sender,
        )

        with self.scoped():
            self.assertEqual(
                business_phone_state(self.a)["label"], "Business number needed"
            )
            self.prepare_sender()
            self.a.whatsapp_phone = "+919123456788"
            self.a.save(update_fields=["whatsapp_phone"])
            self.a.refresh_from_db()
            self.assertIsNone(verified_workspace_sender(self.a.pk))
            with patch(
                "apps.tenant_apps.notify_v2.services.whatsapp_onboarding.requests.get"
            ) as get:
                get.return_value.status_code = 200
                get.return_value.json.return_value = {
                    "id": "123456",
                    "display_phone_number": "+919123456789",
                    "code_verification_status": "VERIFIED",
                }
                with self.assertRaises(ValidationError):
                    check_workspace_sender(workspace_id=self.a.pk, actor=self.actor)
            self.assertFalse(business_phone_state(self.a)["verified"])
