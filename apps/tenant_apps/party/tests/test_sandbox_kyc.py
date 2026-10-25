from datetime import timedelta
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, connection, transaction
from django.test import Client, RequestFactory, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.data_portability.tests.fixtures import PortabilityFixture
from apps.tenant_apps.party.models import (
    Party,
    PartyAddress,
    PartySandboxKYCSession,
    PartySandboxKYCUsage,
)
from apps.tenant_apps.party.sandbox_views import party_sandbox_kyc
from apps.tenant_apps.party.services.sandbox_address_review import (
    prepare_review,
    save_review,
)
from apps.tenant_apps.party.services.sandbox_kyc import (
    cancel_session,
    check_session,
    current_session,
    start_session,
)
from apps.tenant_apps.party.services.surepass_sandbox import (
    SandboxAddressPreview,
    SandboxSession,
    SurepassSandboxError,
)

CLIENT = "apps.tenant_apps.party.services.sandbox_kyc.SurepassSandboxClient"


class SandboxKYCTests(PortabilityFixture):
    def setUp(self):
        super().setUp()
        start_workspace_trial(self.a)
        self.options = override_settings(
            DEBUG=False,
            SUREPASS_SANDBOX_ENABLED=True,
            SUREPASS_SANDBOX_SELF_TEST_ENABLED=True,
            SUREPASS_SANDBOX_TOKEN="fictional-bearer",
            SUREPASS_SANDBOX_WORKSPACE_IDS=[str(self.a.pk)],
            SUREPASS_SANDBOX_TESTER_IDS=[str(self.actor.pk)],
        )
        self.options.enable()
        self.addCleanup(self.options.disable)
        with self.scoped():
            self.party = Party.objects.create(display_name="Fictional customer")
            self.home = PartyAddress.objects.create(
                party=self.party,
                address_type="HOME",
                line1="Existing fictional home",
                city="Test City",
                is_default=True,
            )
        self.provider = patch(CLIENT)
        self.api = self.provider.start().return_value
        self.addCleanup(self.provider.stop)
        self.api.initialize.return_value = SandboxSession(
            "digilocker_Fictional123",
            600,
            "https://digilocker-sdk.notbot.in/?gateway=sandbox&type=digilocker&token=fictional",
        )
        self.api.status.return_value = "completed_aadhaar_linked"
        self.api.address_preview.return_value = SandboxAddressPreview(
            "Fictional credential name",
            "99 Fictional Credential Street",
            "000000",
            "India",
            "Test State",
            "Test District",
            "Test Town",
        )

    def start(self, **kwargs):
        return start_session(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            actor=self.actor,
            acknowledged=kwargs.get("acknowledged", True),
        )

    def check(self, attempt, **kwargs):
        return check_session(
            workspace_id=self.a.pk,
            party_id=kwargs.get("party_id", self.party.pk),
            actor=kwargs.get("actor", self.actor),
            session_id=attempt.pk,
        )

    def test_preview_is_bound_and_does_not_change_customer_or_repeat_retrieval(self):
        with self.scoped():
            attempt, url, _ = self.start()
            self.assertIn("token=fictional", url)
            result, preview, _ = self.check(attempt)
            self.assertEqual(preview.full_name, "Fictional credential name")
            self.assertEqual(result.state, "previewed")
            self.party.refresh_from_db()
            self.home.refresh_from_db()
            self.assertEqual(self.party.display_name, "Fictional customer")
            self.assertEqual(self.party.addresses.count(), 1)
            self.assertTrue(self.home.is_default)
            self.assertFalse(self.home.is_verified)
            self.assertEqual(self.home.line1, "Existing fictional home")
            with self.assertRaises(SurepassSandboxError):
                self.check(attempt)
            self.api.address_preview.assert_called_once_with("digilocker_Fictional123")
            stored = str(PartySandboxKYCSession.objects.values().get())
            for private in (
                preview.full_name,
                preview.full_address,
                url,
                "fictional-bearer",
            ):
                self.assertNotIn(private, stored)

    def test_configuration_gates_prevent_any_provider_call(self):
        with self.scoped():
            for options in (
                {"SUREPASS_SANDBOX_ENABLED": False},
                {"SUREPASS_SANDBOX_SELF_TEST_ENABLED": False},
                {"SUREPASS_SANDBOX_WORKSPACE_IDS": [str(self.b.pk)]},
                {"SUREPASS_SANDBOX_TOKEN": ""},
                {"SUREPASS_SANDBOX_TESTER_IDS": []},
                {"DEBUG": True},
            ):
                with self.subTest(options=options), override_settings(**options):
                    with self.assertRaises(PermissionDenied):
                        self.start()
            self.api.initialize.assert_not_called()
            self.assertEqual(PartySandboxKYCSession.objects.count(), 0)

    def test_acknowledgment_and_duplicate_start(self):
        with self.scoped():
            with self.assertRaises(SurepassSandboxError):
                self.start(acknowledged=False)
            self.api.initialize.assert_not_called()
            self.start()
            with self.assertRaises(SurepassSandboxError):
                self.start()
            self.api.initialize.assert_called_once()

    def test_ambiguous_initialize_is_retained_without_retry(self):
        self.api.initialize.side_effect = SurepassSandboxError("Safe timeout")
        with self.scoped():
            attempt, url, _ = self.start()
            self.assertEqual(attempt.state, "uncertain")
            self.assertIsNone(url)
            with self.assertRaises(SurepassSandboxError):
                self.start()
            with self.assertRaises(SurepassSandboxError):
                self.check(attempt)
            self.api.initialize.assert_called_once()

    def test_self_test_consent_is_versioned_and_legacy_sessions_cannot_download(self):
        from apps.tenant_apps.party.services.sandbox_kyc import (
            SELF_TEST_CONSENT_VERSION,
        )

        with self.scoped():
            attempt, _, _ = self.start()
            self.assertEqual(attempt.consent_version, SELF_TEST_CONSENT_VERSION)
            self.assertEqual(attempt.created_by_id, self.actor.pk)
            attempt.consent_version = ""
            attempt.save(update_fields=["consent_version"])
            with self.assertRaisesMessage(
                SurepassSandboxError, "no current self-test consent"
            ):
                self.check(attempt)
            self.api.status.assert_not_called()
            self.api.address_preview.assert_not_called()

    def test_old_fictional_checkbox_does_not_authorize_real_account_test(self):
        with self.scoped():
            path = reverse(
                "workspace_party:party_sandbox_kyc", args=[self.a.slug, self.party.pk]
            )
            request = RequestFactory().post(
                path, {"action": "start", "fictional_data": "yes"}
            )
            request.workspace = self.a
            request.user = self.actor
            response = party_sandbox_kyc(request, self.party.pk)
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"own DigiLocker account", response.content)
            self.api.initialize.assert_not_called()

    def test_view_checks_tester_allowlist_before_reading_session(self):
        with self.scoped(), override_settings(SUREPASS_SANDBOX_TESTER_IDS=[]):
            request = RequestFactory().get("/unused/")
            request.workspace = self.a
            request.user = self.actor
            with self.assertRaises(PermissionDenied):
                party_sandbox_kyc(request, self.party.pk)
            self.api.initialize.assert_not_called()

    def test_pending_failed_and_unlinked_do_not_download(self):
        with self.scoped():
            attempt, _, _ = self.start()
            self.api.status.return_value = "pending"
            result, preview, _ = self.check(attempt)
            self.assertEqual(result.state, "pending")
            self.assertIsNone(preview)
            self.api.status.return_value = "completed_without_aadhaar"
            result, preview, _ = self.check(attempt)
            self.assertEqual(result.state, "no_aadhaar")
            self.assertIsNone(preview)
            self.api.address_preview.assert_not_called()

    def test_download_failure_is_not_retried(self):
        self.api.address_preview.side_effect = SurepassSandboxError("Safe failure")
        with self.scoped():
            attempt, _, _ = self.start()
            result, preview, _ = self.check(attempt)
            self.assertEqual(result.state, "uncertain")
            self.assertIsNone(preview)
            with self.assertRaises(SurepassSandboxError):
                self.check(attempt)
            self.api.address_preview.assert_called_once()
            self.assertFalse(PartySandboxKYCUsage.objects.exists())

    def test_shadow_usage_survives_declining_save_and_is_immutable(self):
        with self.scoped():
            attempt, _, _ = self.start()
            self.check(attempt)
            usage = PartySandboxKYCUsage.objects.get(session=attempt)
            cancel_session(
                workspace_id=self.a.pk,
                party_id=self.party.pk,
                session_id=attempt.pk,
                actor=self.actor,
            )
            self.assertEqual(PartySandboxKYCUsage.objects.count(), 1)
            self.assertEqual(self.party.addresses.count(), 1)
            stored = str(PartySandboxKYCUsage.objects.values().get())
            for private in ("99 Fictional", "Fictional credential", "fictional-bearer"):
                self.assertNotIn(private, stored)
            for action in (
                lambda: PartySandboxKYCUsage.objects.filter(pk=usage.pk).update(
                    policy_version="changed"
                ),
                lambda: PartySandboxKYCUsage.objects.filter(pk=usage.pk).delete(),
                lambda: PartySandboxKYCSession.objects.filter(pk=attempt.pk).update(
                    client_id="changed"
                ),
                lambda: PartySandboxKYCUsage.objects.create(
                    workspace_id=self.a.pk, session=attempt
                ),
            ):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    action()

    def test_shadow_usage_rejects_incomplete_and_foreign_sources(self):
        with self.scoped():
            attempt, _, _ = self.start()
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartySandboxKYCUsage.objects.create(
                    workspace_id=self.a.pk, session=attempt
                )
            self.check(attempt)
        with self.scoped(self.b):
            self.assertEqual(PartySandboxKYCUsage.objects.count(), 0)
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartySandboxKYCUsage.objects.create(
                    workspace_id=self.b.pk, session_id=attempt.pk
                )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role_sql}")
            try:
                self.assertEqual(PartySandboxKYCUsage.objects.count(), 0)
            finally:
                cursor.execute("RESET ROLE")

    def test_shadow_usage_rolls_back_with_failed_local_work_and_is_not_durable_dispatch(
        self,
    ):
        with self.scoped():
            attempt, _, _ = self.start()
            with self.assertRaises(RuntimeError), transaction.atomic():
                self.check(attempt)
                raise RuntimeError("Fictional local rollback after remote success")
            self.assertFalse(PartySandboxKYCUsage.objects.exists())
            self.api.address_preview.assert_called_once()

    def test_expired_and_archived_sessions_cannot_be_used(self):
        with self.scoped():
            attempt, _, _ = self.start()
            attempt.expires_at = timezone.now() - timedelta(seconds=1)
            attempt.save(update_fields=["expires_at"])
            with self.assertRaises(SurepassSandboxError):
                self.check(attempt)
            self.party.status = "ARCHIVED"
            self.party.save(update_fields=["status"])
            with self.assertRaises(SurepassSandboxError):
                self.start()
            self.api.status.assert_not_called()

    def test_foreign_party_actor_and_context_are_rejected(self):
        with self.scoped():
            attempt, _, _ = self.start()
            other_party = Party.objects.create(display_name="Other fictional customer")
            with self.assertRaises(PermissionDenied):
                self.check(attempt, party_id=other_party.pk)
            with self.assertRaises(PermissionDenied):
                self.check(attempt, actor=self.other_actor)
        with self.scoped(self.b):
            with self.assertRaises(PermissionDenied):
                self.check(attempt)
        self.api.status.assert_not_called()

    def test_http_preview_escapes_provider_values_and_prevents_caching(self):
        self.api.address_preview.return_value = SandboxAddressPreview(
            "<script>fictional</script>",
            "<img src=x onerror=alert(1)>",
            "",
            "",
            "",
            "",
            "",
        )
        with self.scoped():
            attempt, _, _ = self.start()
            path = reverse(
                "workspace_party:party_sandbox_kyc", args=[self.a.slug, self.party.pk]
            )
            request = RequestFactory().post(
                path, {"action": "check", "session_id": attempt.pk}
            )
            request.workspace = self.a
            request.user = self.actor
            response = party_sandbox_kyc(request, self.party.pk)
            self.assertEqual(response.status_code, 200)
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(response["Referrer-Policy"], "same-origin")
            body = response.content.decode()
            self.assertIn("&lt;script&gt;fictional&lt;/script&gt;", body)
            self.assertNotIn("<img src=x", body)
            self.assertIn("No customer information", body)
            self.assertNotIn("fictional-bearer", body)

    def test_csrf_required_for_start(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.actor)
        path = reverse(
            "workspace_party:party_sandbox_kyc", args=[self.a.slug, self.party.pk]
        )
        for action in ("start", "save_address", "cancel"):
            response = client.post(path, {"action": action, "self_test_consent": "yes"})
            self.assertEqual(response.status_code, 403)
        self.api.initialize.assert_not_called()

    def test_same_origin_form_passes_csrf_but_null_origin_is_rejected(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.actor)
        path = reverse(
            "workspace_party:party_sandbox_kyc", args=[self.a.slug, self.party.pk]
        )
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Referrer-Policy"], "same-origin")
        from django.conf import settings

        token = client.cookies[settings.CSRF_COOKIE_NAME].value
        # Omit consent so the request exercises CSRF without starting a session.
        payload = {"action": "start", "csrfmiddlewaretoken": token}
        response = client.post(path, payload, HTTP_ORIGIN="http://testserver")
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"own DigiLocker account", response.content)
        response = client.post(path, payload, HTTP_ORIGIN="null")
        self.assertEqual(response.status_code, 403)
        self.api.initialize.assert_not_called()

    def test_rls_and_parent_guard_reject_read_insert_update_escape(self):
        with self.scoped(self.b):
            foreign = Party.objects.create(display_name="Foreign fictional customer")
        with self.scoped():
            attempt, _, _ = self.start()
            for workspace_id in (self.a.pk, self.b.pk):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    PartySandboxKYCSession.objects.bulk_create(
                        [
                            PartySandboxKYCSession(
                                workspace_id=workspace_id,
                                party=foreign,
                                created_by=self.actor,
                                expires_at=timezone.now(),
                            )
                        ]
                    )
            with self.assertRaises(DatabaseError), transaction.atomic():
                PartySandboxKYCSession.objects.filter(pk=attempt.pk).update(
                    party=foreign
                )
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
                self.assertEqual(cursor.fetchone(), (False, False))
        with self.scoped(self.b):
            self.assertEqual(PartySandboxKYCSession.objects.count(), 0)
            self.assertEqual(
                PartySandboxKYCSession.objects.filter(pk=attempt.pk).update(
                    state="failed"
                ),
                0,
            )
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role_sql}")
            try:
                self.assertEqual(PartySandboxKYCSession.objects.count(), 0)
            finally:
                cursor.execute("RESET ROLE")

    def review(self):
        attempt, _, _ = self.start()
        attempt, preview, _ = self.check(attempt)
        token, values = prepare_review(attempt=attempt, preview=preview)
        return attempt, token, values

    def save_review(self, token, values, **overrides):
        options = dict(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            actor=self.actor,
            token=token,
            values=values,
            acknowledged=True,
        )
        options.update(overrides)
        return save_review(**options)

    def test_review_save_is_explicit_once_audited_and_preserves_home(self):
        from apps.orgs.audit import AuditLog

        with self.scoped():
            attempt, token, values = self.review()
            self.assertEqual(self.party.addresses.count(), 1)
            address = self.save_review(
                token,
                values
                | {"address_type": "HOME", "is_default": True, "is_verified": True},
            )
            self.assertEqual(
                PartySandboxKYCUsage.objects.filter(session=attempt).count(), 1
            )
            self.assertEqual(address.address_type, "KYC")
            self.assertFalse(address.is_default)
            self.assertFalse(address.is_verified)
            self.home.refresh_from_db()
            self.party.refresh_from_db()
            self.assertTrue(self.home.is_default)
            self.assertEqual(self.home.line1, "Existing fictional home")
            self.assertEqual(self.party.display_name, "Fictional customer")
            audit = AuditLog.objects.get(data__operation="PARTY_SANDBOX_ADDRESS_SAVE")
            self.assertEqual(audit.user_id, self.actor.pk)
            self.assertEqual(audit.company_id, self.a.pk)
            self.assertEqual(audit.data["session_id"], attempt.pk)
            self.assertFalse(audit.data["edited"])
            self.assertNotIn(values["line1"], str(audit.data))
            self.assertNotIn(token, str(audit.data))
            address.delete()
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values)
            self.api.address_preview.assert_called_once()

    def test_review_rejects_missing_consent_tampering_and_foreign_bindings(self):
        with self.scoped():
            _, token, values = self.review()
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values, acknowledged=False)
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token + "tampered", values)
            other = Party.objects.create(display_name="Another fictional customer")
            with self.assertRaises(PermissionDenied):
                self.save_review(token, values, party_id=other.pk)
            with override_settings(
                SUREPASS_SANDBOX_TESTER_IDS=[str(self.other_actor.pk)]
            ):
                with self.assertRaises(PermissionDenied):
                    self.save_review(token, values, actor=self.other_actor)
            self.assertEqual(self.party.addresses.count(), 1)
        with self.scoped(self.b):
            with self.assertRaises(PermissionDenied):
                self.save_review(token, values, workspace_id=self.b.pk)

    def test_review_rejects_expiry_archival_and_revoked_enablement(self):
        with self.scoped():
            attempt, token, values = self.review()
            with override_settings(SUREPASS_SANDBOX_ENABLED=False):
                with self.assertRaises(PermissionDenied):
                    self.save_review(token, values)
            self.party.status = "ARCHIVED"
            self.party.save(update_fields=["status"])
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values)
            self.party.status = "ACTIVE"
            self.party.save(update_fields=["status"])
            attempt.expires_at = timezone.now() - timedelta(seconds=1)
            attempt.save(update_fields=["expires_at"])
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values)
            self.assertEqual(self.party.addresses.count(), 1)

    def test_review_edits_are_recorded_and_audit_failure_rolls_back(self):
        from apps.orgs.audit import AuditLog

        with self.scoped():
            attempt, token, values = self.review()
            edited = values | {"city": "Reviewed Test City"}
            with patch(
                "apps.tenant_apps.party.services.sandbox_address_review.AuditLog.log",
                side_effect=RuntimeError("test"),
            ):
                with self.assertRaises(RuntimeError):
                    self.save_review(token, edited)
            attempt.refresh_from_db()
            self.assertEqual(attempt.state, "previewed")
            self.assertEqual(self.party.addresses.count(), 1)
            address = self.save_review(token, edited)
            self.assertEqual(address.city, "Reviewed Test City")
            self.assertTrue(
                AuditLog.objects.get(data__operation="PARTY_SANDBOX_ADDRESS_SAVE").data[
                    "edited"
                ]
            )

    def test_review_token_expiry_and_overlength_address_fail_without_truncation(self):
        from django.core import signing

        with self.scoped():
            _, token, values = self.review()
            with patch(
                "django.core.signing.TimestampSigner.unsign",
                side_effect=signing.SignatureExpired(),
            ):
                with self.assertRaises(SurepassSandboxError):
                    self.save_review(token, values)
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values | {"line1": "x" * 256})
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values | {"country": "12"})
            self.assertEqual(self.party.addresses.count(), 1)

    def test_http_review_requires_separate_consent_and_does_not_repeat_provider(self):
        with self.scoped():
            _, token, values = self.review()
            request = RequestFactory().post(
                "/unused/", values | {"action": "save_address", "review_token": token}
            )
            request.workspace, request.user = self.a, self.actor
            response = party_sandbox_kyc(request, self.party.pk)
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"This field is required", response.content)
            self.assertEqual(self.party.addresses.count(), 1)
            request = RequestFactory().post(
                "/unused/",
                values
                | {
                    "action": "save_address",
                    "review_token": token,
                    "retain_address_consent": "on",
                },
            )
            request.workspace, request.user = self.a, self.actor
            response = party_sandbox_kyc(request, self.party.pk)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Reviewed test address saved", response.content)
            self.assertEqual(self.party.addresses.count(), 2)
            self.api.address_preview.assert_called_once()

    def cancel(self, attempt, **overrides):
        values = dict(
            workspace_id=self.a.pk,
            party_id=self.party.pk,
            session_id=attempt.pk,
            actor=self.actor,
        )
        return cancel_session(**(values | overrides))

    def test_uncertain_session_blocks_new_attempt_after_expiry_and_cancellation(self):
        self.api.initialize.side_effect = SurepassSandboxError("Safe timeout")
        with self.scoped():
            attempt, _, _ = self.start()
            attempt.expires_at = timezone.now() - timedelta(days=1)
            attempt.save(update_fields=["expires_at"])
            self.assertEqual(
                current_session(party=self.party, actor=self.actor).pk, attempt.pk
            )
            with self.assertRaisesMessage(SurepassSandboxError, "uncertain"):
                self.start()
            result = self.cancel(attempt)
            self.assertEqual(result.state, "cancelled_uncertain")
            with self.assertRaisesMessage(SurepassSandboxError, "uncertain"):
                self.start()
            self.assertEqual(
                current_session(party=self.party, actor=self.actor).state,
                "cancelled_uncertain",
            )
            self.api.initialize.assert_called_once()

    def test_cancel_is_idempotent_audited_and_prevents_download(self):
        from apps.orgs.audit import AuditLog

        with self.scoped():
            attempt, _, _ = self.start()
            result = self.cancel(attempt)
            self.assertEqual(result.state, "cancelled")
            self.cancel(attempt)
            entries = AuditLog.objects.filter(
                data__operation="PARTY_SANDBOX_KYC_CANCEL"
            )
            self.assertEqual(entries.count(), 1)
            self.assertFalse(entries.get().data["remote_cancellation_confirmed"])
            with self.assertRaises(SurepassSandboxError):
                self.check(attempt)
            self.api.status.assert_not_called()
            self.api.address_preview.assert_not_called()
            self.assertEqual(self.party.addresses.count(), 1)

    def test_cancel_invalidates_browser_held_review_but_does_not_delete_saved_address(
        self,
    ):
        with self.scoped():
            attempt, token, values = self.review()
            self.cancel(attempt)
            with self.assertRaises(SurepassSandboxError):
                self.save_review(token, values)
            self.assertEqual(self.party.addresses.count(), 1)
            # A distinct, expired cancelled test may be followed by new consent.
            attempt.expires_at = timezone.now() - timedelta(seconds=1)
            attempt.save(update_fields=["expires_at"])
            saved_attempt, token, values = self.review()
            address = self.save_review(token, values)
            with self.assertRaises(SurepassSandboxError):
                self.cancel(saved_attempt)
            self.assertTrue(PartyAddress.objects.filter(pk=address.pk).exists())

    def test_cancel_rejects_foreign_actor_party_and_workspace(self):
        with self.scoped():
            attempt, _, _ = self.start()
            other = Party.objects.create(display_name="Other fictional customer")
            with self.assertRaises(PermissionDenied):
                self.cancel(attempt, party_id=other.pk)
            with override_settings(
                SUREPASS_SANDBOX_TESTER_IDS=[str(self.other_actor.pk)]
            ):
                with self.assertRaises(PermissionDenied):
                    self.cancel(attempt, actor=self.other_actor)
        with self.scoped(self.b):
            with self.assertRaises(PermissionDenied):
                self.cancel(attempt, workspace_id=self.b.pk)

    def test_cancel_http_and_audit_rollback(self):
        with self.scoped():
            attempt, _, _ = self.start()
            with patch(
                "apps.orgs.audit.AuditLog.log", side_effect=RuntimeError("test")
            ):
                with self.assertRaises(RuntimeError):
                    self.cancel(attempt)
            attempt.refresh_from_db()
            self.assertEqual(attempt.state, "pending")
            request = RequestFactory().post(
                "/unused/", {"action": "cancel", "session_id": attempt.pk}
            )
            request.workspace, request.user = self.a, self.actor
            response = party_sandbox_kyc(request, self.party.pk)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"This test is stopped in Rokkad", response.content)
            self.assertNotIn(b"Check test result</button>", response.content)
            self.api.status.assert_not_called()
