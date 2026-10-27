import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import Mock, patch

from django.apps import apps
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import DatabaseError, connection, transaction
from django.test import RequestFactory, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.notify_v2.models import WhatsAppCloudIntegration
from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
    set_whatsapp_cloud_integration,
)
from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
    check_workspace_sender,
)
from apps.tenant_apps.notify_v2.views import whatsapp_cloud_webhook
from apps.tenant_apps.party.models import (
    Party,
    PartyContactMethod,
    PartyContactConsent,
    PartyPhoneChallenge,
)
from apps.tenant_apps.party.services.phone_verification import (
    challenge_code,
    challenge_sender,
    contact_channel_state,
    record_contact_consent,
    receive_customer_stop,
    receive_whatsapp_check,
    request_phone_check,
    whatsapp_instructions,
    process_customer_phone_messages,
)


@override_settings(
    WORKSPACE_SECRET_ENCRYPTION_KEY="lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8="
)
class CustomerWhatsAppVerificationTests(PortabilityFixture):
    def setUp(self):
        super().setUp()
        start_workspace_trial(self.a)
        self.enterContext(
            override_settings(
                WORKSPACE_WHATSAPP_PHONE_CHALLENGE_WORKSPACE_IDS=(self.a.pk,)
            )
        )
        # Delivered connection evidence is tested in Notify's acceptance suite.
        self.acceptance = self.enterContext(
            patch(
                "apps.tenant_apps.notify_v2.services.whatsapp_acceptance.current_acceptance",
                return_value=object(),
            )
        )
        self.post = self.enterContext(patch("requests.post"))
        with self.scoped():
            self.party = Party.objects.create(display_name="Fictional customer")
            self.contact = PartyContactMethod.objects.create(
                party=self.party, contact_type="MOBILE", value="+919876543210"
            )
            self.a.business_phone = "+919123456789"
            self.a.save(update_fields=["business_phone"])
            self.a.refresh_from_db()
            self.integration = set_whatsapp_cloud_integration(
                workspace_id=self.a.pk,
                actor=self.actor,
                api_version="v26.0",
                phone_number_id="123456",
                business_account_id="789012",
                access_token="fictional-access",
                app_secret="fictional-app",
                webhook_verify_token="fictional-verify",
                is_enabled=True,
            )
            with patch(
                "apps.tenant_apps.notify_v2.services.whatsapp_onboarding.requests.get",
                side_effect=[
                    Mock(
                        status_code=200,
                        json=lambda: {
                            "id": "123456",
                            "display_phone_number": "+919123456789",
                            "code_verification_status": "VERIFIED",
                        },
                    ),
                    Mock(status_code=200, json=lambda: {"data": [{"id": "123456"}]}),
                ],
            ):
                self.integration = check_workspace_sender(
                    workspace_id=self.a.pk, actor=self.actor
                )
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                callback_verified_revision=self.integration.configuration_revision,
                callback_verified_at=timezone.now(),
            )
            self.integration.refresh_from_db()

    def tearDown(self):
        self.post.assert_not_called()
        super().tearDown()

    def request_check(self, **changes):
        args = dict(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            contact_id=self.contact.pk,
            actor=self.actor,
            channel="WHATSAPP",
            relationship="self",
            acknowledged=True,
            expected_revision=self.contact.phone_revision,
        )
        args.update(changes)
        return request_phone_check(**args)

    def choice(self, **changes):
        args = dict(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            contact_id=self.contact.pk,
            actor=self.actor,
            channel="WHATSAPP",
            relationship="self",
            acknowledged=True,
            granted=True,
            expected_revision=self.contact.phone_revision,
        )
        args.update(changes)
        return record_contact_consent(**args)

    def confirm(self, challenge, **changes):
        args = dict(
            workspace_id=self.a.pk,
            phone_number_id="123456",
            sender_phone=self.contact.value,
            body=whatsapp_instructions(challenge, self.integration)["line"],
        )
        args.update(changes)
        return receive_whatsapp_check(**args)

    def payload(
        self,
        body,
        message_id="wamid.fictional-1",
        phone="919876543210",
        phone_id="123456",
    ):
        return {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": phone_id},
                                "messages": [
                                    {
                                        "id": message_id,
                                        "from": phone,
                                        "type": "text",
                                        "text": {"body": body},
                                    }
                                ],
                            }
                        }
                    ]
                }
            ],
        }

    def callback(self, payload, valid=True):
        raw = json.dumps(payload).encode()
        signature = (
            "sha256=" + hmac.new(b"fictional-app", raw, hashlib.sha256).hexdigest()
        )
        request = RequestFactory().post(
            "/webhook/",
            data=raw,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256=signature if valid else "bad",
        )
        request.workspace = self.a
        return whatsapp_cloud_webhook(request)

    def test_proof_is_one_use_separate_from_consent_and_kyc(self):
        with self.scoped():
            challenge = self.request_check()
            self.assertNotEqual(challenge.code_digest, challenge_code(challenge))
            self.assertTrue(self.confirm(challenge))
            self.assertFalse(self.confirm(challenge))
            self.assertIsNotNone(contact_channel_state(self.contact)["verified_at"])
            self.assertEqual(
                contact_channel_state(self.contact)["consent"], "Not recorded"
            )
            self.contact.refresh_from_db()
            self.assertFalse(self.contact.is_verified)

    def test_exact_phone_sender_line_and_expiry_required(self):
        with self.scoped():
            challenge = self.request_check()
            line = whatsapp_instructions(challenge, self.integration)["line"]
            for args in (
                dict(sender_phone="+919876543211"),
                dict(phone_number_id="999"),
                dict(body=line + " +919123456789"),
            ):
                self.assertFalse(self.confirm(challenge, **args))
            with patch(
                "apps.tenant_apps.party.services.phone_verification.timezone.now",
                return_value=challenge.expires_at + timedelta(seconds=1),
            ):
                self.assertFalse(self.confirm(challenge))

    def test_five_wrong_guesses_remain_consumed(self):
        with self.scoped():
            challenge = self.request_check()
            line = f"ROKKAD-CONTACT {challenge.pk.hex} " + "0" * 32
            for _ in range(5):
                self.assertFalse(self.confirm(challenge, body=line))
            self.assertFalse(self.confirm(challenge))
            challenge.refresh_from_db()
            self.assertEqual(challenge.guesses, 5)

    def test_new_request_replaces_unconsumed_check_and_limits_are_enforced(self):
        with self.scoped():
            old = self.request_check()
            with self.assertRaises(ValidationError):
                self.request_check()
            with patch(
                "apps.tenant_apps.party.services.phone_verification.timezone.now",
                return_value=old.issued_at + timedelta(seconds=61),
            ):
                new = self.request_check()
                self.assertFalse(self.confirm(old))
                self.assertTrue(self.confirm(new))

    def test_change_back_invalidates_proof_and_consent_but_retains_history(self):
        with self.scoped():
            self.assertTrue(self.confirm(self.request_check()))
            self.choice()
            for value in ("+919876543211", "+919876543210"):
                PartyContactMethod.objects.filter(pk=self.contact.pk).update(
                    value=value
                )
            state = contact_channel_state(self.contact)
            self.assertEqual(self.contact.phone_revision, 3)
            self.assertIsNone(state["verified_at"])
            self.assertEqual(state["consent"], "Not recorded")
            self.assertEqual(PartyPhoneChallenge.objects.count(), 1)
            self.assertEqual(PartyContactConsent.objects.count(), 1)

    def test_subject_change_invalidates_proof_and_choice(self):
        with self.scoped():
            self.assertTrue(self.confirm(self.request_check()))
            self.choice()
            other = Party.objects.create(display_name="Different customer")
            PartyContactMethod.objects.filter(pk=self.contact.pk).update(party=other)
            state = contact_channel_state(self.contact)
            self.assertIsNone(state["verified_at"])
            self.assertEqual(state["consent"], "Not recorded")

    def test_shared_contact_proof_is_not_inherited(self):
        with self.scoped():
            other = Party.objects.create(display_name="Fictional representative")
            second = PartyContactMethod.objects.create(
                party=other, contact_type="MOBILE", value=self.contact.value
            )
            self.assertTrue(
                self.confirm(self.request_check(relationship="representative"))
            )
            self.assertIsNone(contact_channel_state(second)["verified_at"])

    def test_append_only_choice_never_verifies_phone(self):
        with self.scoped():
            first = self.choice()
            self.assertIsNone(contact_channel_state(self.contact)["verified_at"])
            self.choice(granted=False)
            self.assertEqual(
                contact_channel_state(self.contact)["consent"], "Withdrawn"
            )
            for action in (
                lambda: PartyContactConsent.objects.filter(pk=first.pk).update(
                    granted=False
                ),
                lambda: PartyContactConsent.objects.filter(pk=first.pk).delete(),
            ):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    action()

    def test_stop_covers_shared_and_legacy_formatted_contacts_and_is_idempotent(self):
        with self.scoped():
            other = Party.objects.create(display_name="Fictional shared number")
            second = PartyContactMethod.objects.create(
                party=other, contact_type="MOBILE", value="98765 43210"
            )
            self.choice()
            self.choice(party_id=other.pk, contact_id=second.pk)
            self.assertEqual(
                receive_customer_stop(
                    workspace_id=self.a.pk,
                    sender_phone=self.contact.value,
                    message_id="wamid.stop",
                ),
                2,
            )
            self.assertEqual(
                receive_customer_stop(
                    workspace_id=self.a.pk,
                    sender_phone=self.contact.value,
                    message_id="wamid.stop",
                ),
                0,
            )
            for contact in (self.contact, second):
                self.assertEqual(contact_channel_state(contact)["consent"], "Withdrawn")
            self.assertTrue(self.confirm(self.request_check()))
            self.assertEqual(
                contact_channel_state(self.contact)["consent"], "Withdrawn"
            )
            self.choice()
            self.assertEqual(contact_channel_state(self.contact)["consent"], "Granted")
            self.assertEqual(contact_channel_state(second)["consent"], "Withdrawn")

    def test_signed_callback_replay_and_stop_while_checks_disabled(self):
        with self.scoped():
            challenge = self.request_check()
            payload = self.payload(
                whatsapp_instructions(challenge, self.integration)["line"]
            )
            self.assertEqual(self.callback(payload, valid=False).status_code, 403)
            self.assertEqual(
                json.loads(self.callback(payload).content)["phone_checks_confirmed"], 1
            )
            self.assertEqual(
                json.loads(self.callback(payload).content)["phone_checks_confirmed"], 0
            )
            self.choice()
            with override_settings(WORKSPACE_WHATSAPP_PHONE_CHALLENGE_WORKSPACE_IDS=()):
                self.assertEqual(
                    json.loads(
                        self.callback(
                            self.payload("STOP", message_id="wamid.stop")
                        ).content
                    )["phone_choices_withdrawn"],
                    1,
                )
            self.assertEqual(
                contact_channel_state(self.contact)["consent"], "Withdrawn"
            )

    def test_stale_authenticated_config_and_wrong_phone_callback_cannot_mutate(self):
        with self.scoped():
            self.choice()
            result = process_customer_phone_messages(
                self.payload("STOP"),
                workspace_id=self.a.pk,
                phone_number_id="123456",
                configuration_revision=self.integration.configuration_revision - 1,
            )
            self.assertEqual(result["phone_choices_withdrawn"], 0)
            self.assertEqual(
                self.callback(self.payload("STOP", phone_id="999")).status_code, 403
            )
            self.assertEqual(contact_channel_state(self.contact)["consent"], "Granted")

    def test_malformed_signed_callback_is_rejected_without_mutation(self):
        with self.scoped():
            for payload in (
                {"object": "whatsapp_business_account", "entry": [1]},
                {
                    "object": "whatsapp_business_account",
                    "entry": [
                        {"changes": [{"value": {"metadata": {}, "messages": [1]}}]}
                    ],
                },
            ):
                self.assertEqual(self.callback(payload).status_code, 400)
            self.assertEqual(PartyContactConsent.objects.count(), 0)

    def test_disabled_checks_missing_acceptance_or_callback_fail_closed(self):
        with self.scoped():
            with override_settings(WORKSPACE_WHATSAPP_PHONE_CHALLENGE_WORKSPACE_IDS=()):
                with self.assertRaises(ValidationError):
                    self.request_check()
            self.acceptance.return_value = None
            with self.assertRaises(ValidationError):
                self.request_check()
            self.acceptance.return_value = object()
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                callback_verified_revision=0
            )
            self.assertIsNone(challenge_sender(self.a.pk))
            self.assertEqual(PartyPhoneChallenge.objects.count(), 0)

    def test_sender_changed_back_invalidates_proof(self):
        with self.scoped():
            challenge = self.request_check()
            for phone_id in ("999", "123456"):
                WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                    phone_number_id=phone_id
                )
            self.assertFalse(self.confirm(challenge))

    def test_permissions_current_revision_request_and_relationship_required(self):
        with self.scoped():
            for changes in (
                dict(acknowledged=False),
                dict(expected_revision=0),
                dict(channel="SMS"),
                dict(relationship="other"),
            ):
                with self.assertRaises(ValidationError):
                    self.request_check(**changes)
            with self.assertRaises(PermissionDenied):
                self.choice(actor=self.other_actor)
        with self.scoped(self.b):
            with self.assertRaises(PermissionDenied):
                self.request_check()

    def test_rls_source_guards_one_way_proof_and_populated_downgrade(self):
        from importlib import import_module

        with self.scoped():
            challenge = self.request_check()
            self.choice()
            for changes in (
                dict(phone="+919876543219"),
                dict(verified_at=timezone.now()),
                dict(guesses=0),
            ):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    PartyPhoneChallenge.objects.filter(pk=challenge.pk).update(
                        **changes
                    )
            self.assertTrue(self.confirm(challenge))
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartyPhoneChallenge.objects.filter(pk=challenge.pk).update(
                    guesses=2, verified_at=None
                )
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
                    channel="WHATSAPP",
                    granted=True,
                    relationship="self",
                    recorded_by=self.actor,
                )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role_sql}")
            try:
                self.assertEqual(PartyPhoneChallenge.objects.count(), 0)
                self.assertEqual(PartyContactConsent.objects.count(), 0)
                guard = import_module(
                    "apps.tenant_apps.party.migrations.0008_phone_evidence_guards"
                )
                with self.assertRaises(RuntimeError):
                    guard.prevent_populated_reverse(apps, None)
            finally:
                cursor.execute("RESET ROLE")

    def test_get_refresh_is_read_only_and_legacy_boolean_is_not_proof(self):
        from apps.tenant_apps.party.phone_views import customer_phone

        request = RequestFactory().get("/phone/")
        request.user, request.workspace = self.actor, self.a
        with self.scoped():
            PartyContactMethod.objects.filter(pk=self.contact.pk).update(
                is_verified=True
            )
            for _ in range(2):
                response = customer_phone(request, self.party.pk, self.contact.pk)
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"Not confirmed", response.content)
                self.assertNotIn(b"Six-digit SMS", response.content)
            self.assertEqual(PartyPhoneChallenge.objects.count(), 0)
            self.assertEqual(PartyContactConsent.objects.count(), 0)
            challenge = self.request_check()
            response = customer_phone(request, self.party.pk, self.contact.pk)
            self.assertIn(challenge.pk.hex.encode(), response.content)
            self.assertEqual(PartyPhoneChallenge.objects.count(), 1)
        self.assertIn(
            "verification",
            reverse(
                "workspace_party:party_customer_phone",
                args=[self.a.slug, self.party.pk, self.contact.pk],
            ),
        )

    def test_contact_with_retained_history_cannot_be_deleted(self):
        from apps.tenant_apps.party.services.contact_details import delete_contact

        with self.scoped():
            self.choice()
            with self.assertRaises(ValidationError):
                delete_contact(
                    party=self.party, contact_id=self.contact.pk, actor=self.actor
                )
