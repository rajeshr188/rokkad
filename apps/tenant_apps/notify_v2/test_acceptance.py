import hashlib
import hmac
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import timedelta
from unittest.mock import Mock, patch

import requests
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import (
    DatabaseError,
    connection,
    transaction,
    close_old_connections,
    connections,
)
from django.test import RequestFactory, TransactionTestCase, override_settings
from django.utils import timezone

from apps.orgs.forms import CompanyForm
from apps.orgs.models import Company, Membership, Role
from apps.platform_whatsapp.configuration import configuration_fingerprint
from apps.platform_whatsapp.models import Contact
from apps.tenancy.context import workspace_context
from apps.tenant_apps.notify_v2.models import (
    NotificationEventType,
    NotificationJob,
    NotificationTemplate,
    WhatsAppAcceptanceRun,
    WhatsAppAcceptanceResult,
    WhatsAppCloudIntegration,
    WhatsAppCloudWebhookReceipt,
)
from apps.tenant_apps.notify_v2.services.whatsapp_acceptance import (
    acceptance_status,
    confirm_acceptance,
    current_acceptance,
    preview_acceptance,
    send_acceptance,
)
from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
    set_whatsapp_cloud_integration,
)
from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
    check_workspace_sender,
    verified_workspace_sender,
)
from apps.tenant_apps.notify_v2.services.whatsapp_readiness import (
    assess_whatsapp_cloud_readiness,
)
from apps.tenant_apps.notify_v2.services.delivery_service import dispatch_job
from apps.tenant_apps.notify_v2.views import whatsapp_cloud_webhook

BODY = "You requested this business WhatsApp connection test."
KEY = "lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8="


@override_settings(
    WORKSPACE_SECRET_ENCRYPTION_KEY=KEY,
    PLATFORM_WHATSAPP_PHONE_ID="999",
    PLATFORM_WHATSAPP_WABA_ID="888",
    PLATFORM_WHATSAPP_APP_SECRET="fixture-platform-secret",
    PLATFORM_WHATSAPP_VERIFY_TOKEN="fixture-platform-verify",
    PLATFORM_WHATSAPP_SENDER_NUMBER="+919876543213",
    PLATFORM_WHATSAPP_BASE_URL="https://example.test",
)
class WorkspaceWhatsAppAcceptanceTests(TransactionTestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="wa-test-owner")
        self.member = get_user_model().objects.create_user(username="wa-test-member")
        self.workspace = Company.objects.create(
            name="WA test",
            schema_name="wa-test",
            owner=self.owner,
            creator=self.owner,
            business_phone="+919876543210",
        )
        self.foreign = Company.objects.create(
            name="WA foreign",
            schema_name="wa-foreign",
            owner=self.owner,
            creator=self.owner,
        )
        Membership.objects.create(
            user=self.owner,
            company=self.workspace,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        Membership.objects.create(
            user=self.member,
            company=self.workspace,
            role=Role.objects.get_or_create(name="Member")[0],
        )
        self.contact = Contact.objects.create(
            user=self.owner,
            phone="+919876543212",
            state="verified",
            verified_at=timezone.now(),
            sender_fingerprint=configuration_fingerprint(),
        )
        self.runtime_role = "wa_accept_" + uuid.uuid4().hex
        role = connection.ops.quote_name(self.runtime_role)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
            cursor.execute(f"SET ROLE {role}")
        self.addCleanup(self.drop_role)
        self.enterContext(
            patch("apps.subscriptions.access_policy.require_business_write")
        )
        self.enterContext(
            patch(
                "apps.tenant_apps.notify_v2.services.whatsapp_acceptance.require_business_write"
            )
        )
        self.get = self.enterContext(
            patch(
                "apps.tenant_apps.notify_v2.services.whatsapp_onboarding.requests.get",
                side_effect=self.meta_get,
            )
        )
        self.post = self.enterContext(
            patch(
                "apps.tenant_apps.notify_v2.services.delivery_service.requests.post",
                return_value=Mock(
                    status_code=200,
                    json=lambda: {"messages": [{"id": "wamid.fictional"}]},
                ),
            )
        )
        self.factory = RequestFactory()
        with workspace_context(self.workspace.pk):
            self.integration = set_whatsapp_cloud_integration(
                workspace_id=self.workspace.pk,
                actor=self.owner,
                api_version="v26.0",
                phone_number_id="12345",
                business_account_id="67890",
                access_token="fixture-token",
                webhook_verify_token="fixture-verify",
                app_secret="fixture-secret",
                is_enabled=True,
            )
            event_type = NotificationEventType.objects.create(
                key="general.test", name="Test", domain="GENERAL"
            )
            self.template = NotificationTemplate.objects.create(
                event_type=event_type,
                channel="WHATSAPP",
                name="Connection test",
                layout_key="connection_test",
                body_template=BODY,
                locale="en",
            )
            self.assertEqual(self.verify_callback().status_code, 200)

    def drop_role(self):
        role = connection.ops.quote_name(self.runtime_role)
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            cursor.execute(f"DROP OWNED BY {role}")
            cursor.execute(f"DROP ROLE {role}")

    def meta_get(self, url, **kwargs):
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(kwargs["timeout"], (5, 15))
        if url.endswith("/phone_numbers"):
            data = {"data": [{"id": "12345"}]}
        elif url.endswith("/message_templates"):
            data = {
                "data": [
                    {
                        "id": "444",
                        "name": "connection_test",
                        "language": "en",
                        "status": "APPROVED",
                        "category": "UTILITY",
                        "components": [{"type": "BODY", "text": BODY}],
                    }
                ]
            }
        else:
            data = {
                "id": "12345",
                "display_phone_number": "+91 98765 43210",
                "code_verification_status": "VERIFIED",
            }
        return Mock(status_code=200, json=lambda: data)

    def verify_callback(self):
        request = self.factory.get(
            "/w/wa-test/notify-v2/webhooks/whatsapp/cloud/",
            {
                "hub.mode": "subscribe",
                "hub.verify_token": "fixture-verify",
                "hub.challenge": "fixture-challenge",
            },
        )
        request.workspace = self.workspace
        return whatsapp_cloud_webhook(request)

    def review(self):
        with workspace_context(self.workspace.pk):
            return preview_acceptance(
                workspace_id=self.workspace.pk,
                actor=self.owner,
                template_id=self.template.pk,
            )

    def confirm(self, token=None):
        if token is None:
            _, token = self.review()
        with workspace_context(self.workspace.pk):
            return confirm_acceptance(
                workspace_id=self.workspace.pk,
                actor=self.owner,
                token=token,
                consent=True,
            )

    def policy(self, run):
        return dict(
            workspace_id=self.workspace.pk,
            run_id=str(run.pk),
            actor_id=self.owner.pk,
            phone_number_id="12345",
            recipient_phone=self.contact.phone,
            provider_template_id="444",
            starts_at=(timezone.now() - timedelta(minutes=1)).isoformat(),
            ends_at=(timezone.now() + timedelta(hours=1)).isoformat(),
            reserve_inr="10.00",
            budget_inr="10.00",
        )

    def send(self, run):
        with override_settings(WORKSPACE_WHATSAPP_ACCEPTANCE_POLICY=self.policy(run)):
            return send_acceptance(workspace_id=self.workspace.pk, run_id=run.pk)

    def callback(self, status="delivered", recipient=None, signature=True):
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": "12345"},
                                "statuses": [
                                    {
                                        "id": "wamid.fictional",
                                        "status": status,
                                        "timestamp": "1793060000",
                                        "recipient_id": recipient
                                        or self.contact.phone.removeprefix("+"),
                                    }
                                ],
                            }
                        }
                    ]
                }
            ],
        }
        body = json.dumps(payload).encode()
        request = self.factory.post(
            "/w/wa-test/notify-v2/webhooks/whatsapp/cloud/",
            body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256="sha256="
            + hmac.new(
                b"fixture-secret" if signature else b"wrong", body, hashlib.sha256
            ).hexdigest(),
        )
        request.workspace = self.workspace
        with workspace_context(self.workspace.pk):
            return whatsapp_cloud_webhook(request)

    def test_collect_numbers_optionally_and_normalize_without_proof(self):
        form = CompanyForm(
            data={
                "name": "New shop",
                "business_phone": "9876543210",
                "whatsapp_phone": "",
                "theme": "#FF0000",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["business_phone"], "+919876543210")
        self.assertEqual(form.cleaned_data["whatsapp_phone"], "")
        form = CompanyForm(data={"name": "No phone shop", "theme": "#FF0000"})
        self.assertTrue(form.is_valid(), form.errors)

    def test_configuration_only_is_not_ready_and_preview_sends_nothing(self):
        self.review()
        with workspace_context(self.workspace.pk):
            self.assertTrue(verified_workspace_sender(self.workspace.pk))
            self.assertFalse(assess_whatsapp_cloud_readiness().ready)
            self.assertEqual(NotificationJob.objects.count(), 0)
            self.assertEqual(WhatsAppAcceptanceRun.objects.count(), 0)
        self.post.assert_not_called()

    def test_member_and_cross_workspace_review_fail(self):
        with workspace_context(self.workspace.pk), self.assertRaises(PermissionDenied):
            preview_acceptance(
                workspace_id=self.workspace.pk,
                actor=self.member,
                template_id=self.template.pk,
            )
        with workspace_context(self.foreign.pk), self.assertRaises(PermissionDenied):
            preview_acceptance(
                workspace_id=self.workspace.pk,
                actor=self.owner,
                template_id=self.template.pk,
            )
        self.post.assert_not_called()

    def test_confirm_is_idempotent_requires_separate_consent_and_no_send(self):
        _, token = self.review()
        with workspace_context(self.workspace.pk), self.assertRaises(ValidationError):
            confirm_acceptance(
                workspace_id=self.workspace.pk,
                actor=self.owner,
                token=token,
                consent=False,
            )
        run = self.confirm(token)
        self.assertEqual(self.confirm(token).pk, run.pk)
        with workspace_context(self.workspace.pk):
            self.assertEqual(NotificationJob.objects.count(), 1)
            self.assertEqual(WhatsAppAcceptanceRun.objects.count(), 1)
        self.post.assert_not_called()

    def test_changed_number_and_change_back_invalidate_review(self):
        _, token = self.review()
        Company.objects.filter(pk=self.workspace.pk).update(
            business_phone="+919876543211"
        )
        Company.objects.filter(pk=self.workspace.pk).update(
            business_phone="+919876543210"
        )
        with self.assertRaises(ValidationError):
            self.confirm(token)
        self.post.assert_not_called()

    def test_secret_edit_and_change_back_clear_identity_and_callback(self):
        self.review()
        with workspace_context(self.workspace.pk):
            old = WhatsAppCloudIntegration.objects.get(
                pk=self.integration.pk
            ).access_token_ciphertext
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                access_token_ciphertext="changed"
            )
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                access_token_ciphertext=old
            )
            row = WhatsAppCloudIntegration.objects.get(pk=self.integration.pk)
            self.assertEqual(row.configuration_revision, 3)
            self.assertIsNone(row.identity_checked_at)
            self.assertIsNone(row.callback_verified_at)
            self.assertFalse(verified_workspace_sender(self.workspace.pk))

    def test_meta_error_is_sanitized_and_cannot_leave_identity_verified(self):
        self.review()
        self.get.side_effect = requests.Timeout("fixture-token must never appear")
        with workspace_context(self.workspace.pk):
            with self.assertRaises(ValidationError) as caught:
                check_workspace_sender(workspace_id=self.workspace.pk, actor=self.owner)
            self.assertNotIn("fixture-token", str(caught.exception))
            self.assertFalse(verified_workspace_sender(self.workspace.pk))
        self.post.assert_not_called()

    def test_mismatched_phone_or_unapproved_template_blocks_review(self):
        self.get.side_effect = lambda *a, **kw: Mock(
            status_code=200,
            json=lambda: {
                "id": "999",
                "display_phone_number": "+919876543210",
                "code_verification_status": "VERIFIED",
            },
        )
        with self.assertRaises(ValidationError):
            self.review()
        self.get.side_effect = self.meta_get
        original = self.meta_get

        def pending(url, **kwargs):
            response = original(url, **kwargs)
            if url.endswith("message_templates"):
                data = response.json()
                data["data"][0]["status"] = "PENDING"
                return Mock(status_code=200, json=lambda: data)
            return response

        self.get.side_effect = pending
        with self.assertRaises(ValidationError):
            self.review()
        self.post.assert_not_called()

    def test_default_policy_blocks_send_and_generic_dispatch_cannot_bypass(self):
        run = self.confirm()
        with self.assertRaises(ValidationError):
            self.send_without_policy(run)
        with workspace_context(self.workspace.pk):
            job = NotificationJob.objects.select_related(
                "event__recipient", "event__event_type", "template"
            ).get(pk=run.job_id)
            self.assertFalse(dispatch_job(job))
            run.refresh_from_db()
            self.assertIsNone(run.claimed_at)
        self.post.assert_not_called()

    def send_without_policy(self, run):
        return send_acceptance(workspace_id=self.workspace.pk, run_id=run.pk)

    def test_one_committed_claim_one_call_then_exact_delivered_evidence(self):
        run = self.confirm()

        def submit(*args, **kwargs):
            def read_claim():
                close_old_connections()
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SET ROLE " + connection.ops.quote_name(self.runtime_role)
                        )
                    with workspace_context(self.workspace.pk):
                        return WhatsAppAcceptanceRun.objects.values_list(
                            "claimed_at", "reserved_inr"
                        ).get(pk=run.pk)
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=1) as pool:
                claimed, reserved = pool.submit(read_claim).result(timeout=15)
                self.assertIsNotNone(claimed)
                self.assertEqual(reserved, 10)
            self.assertEqual(kwargs["json"], run.provider_payload)
            self.assertFalse(kwargs["allow_redirects"])
            return Mock(
                status_code=200, json=lambda: {"messages": [{"id": "wamid.fictional"}]}
            )

        self.post.side_effect = submit
        result = self.send(run)
        with workspace_context(self.workspace.pk):
            self.assertEqual(
                result.outcome,
                "accepted",
                NotificationJob.objects.get(pk=run.job_id).failure_reason,
            )
        with self.assertRaises(ValidationError):
            self.send(run)
        self.post.assert_called_once()
        with workspace_context(self.workspace.pk):
            self.assertIsNone(current_acceptance(self.workspace.pk))
        self.assertEqual(self.callback(signature=False).status_code, 403)
        self.assertEqual(self.callback(recipient="919876543299").status_code, 200)
        with workspace_context(self.workspace.pk):
            self.assertIsNone(current_acceptance(self.workspace.pk))
        self.assertEqual(self.callback().status_code, 200)
        self.assertEqual(self.callback().status_code, 200)
        with workspace_context(self.workspace.pk):
            run.refresh_from_db()
            self.assertEqual(acceptance_status(run), "delivered")
            self.assertEqual(current_acceptance(self.workspace.pk).pk, run.pk)
            self.assertEqual(WhatsAppAcceptanceResult.objects.count(), 1)
            self.assertEqual(
                WhatsAppCloudWebhookReceipt.objects.filter(
                    processing_status="PROCESSED"
                ).count(),
                1,
            )

    def test_timeout_remains_claimed_and_cannot_retry_or_leak_secret(self):
        run = self.confirm()
        self.post.side_effect = requests.Timeout("fixture-token must never appear")
        self.assertEqual(self.send(run).outcome, "unknown")
        with self.assertRaises(ValidationError):
            self.send(run)
        with workspace_context(self.workspace.pk):
            run.refresh_from_db()
            self.assertIn("unknown", acceptance_status(run))
            self.assertNotIn(
                "fixture-token",
                NotificationJob.objects.get(pk=run.job_id).failure_reason,
            )
        self.post.assert_called_once()

    def test_ambient_transaction_cannot_send(self):
        run = self.confirm()
        with transaction.atomic(), self.assertRaises(ValidationError):
            self.send(run)
        self.post.assert_not_called()

    def test_run_evidence_is_immutable_and_rls_hides_other_workspace(self):
        run = self.confirm()
        with workspace_context(self.workspace.pk):
            with self.assertRaises(DatabaseError), transaction.atomic():
                WhatsAppAcceptanceRun.objects.filter(pk=run.pk).update(
                    message_body="forged"
                )
            with self.assertRaises(DatabaseError), transaction.atomic():
                WhatsAppAcceptanceRun.objects.filter(pk=run.pk).delete()
        with workspace_context(self.foreign.pk):
            self.assertFalse(WhatsAppAcceptanceRun.objects.filter(pk=run.pk).exists())
            self.assertEqual(
                WhatsAppAcceptanceRun.objects.filter(pk=run.pk).update(
                    claimed_at=timezone.now()
                ),
                0,
            )
        self.assertEqual(WhatsAppAcceptanceRun.objects.count(), 0)

    def test_get_page_is_read_only_and_member_cannot_enter_test_form(self):
        from apps.tenant_apps.notify_v2.acceptance_views import acceptance_setup

        self.get.reset_mock()
        request = self.factory.get(
            "/w/wa-test/notifications/settings/whatsapp-cloud/test/"
        )
        request.workspace, request.user = self.workspace, self.owner
        with workspace_context(self.workspace.pk):
            response = acceptance_setup(request)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test business WhatsApp connection")
        self.get.assert_not_called()
        self.post.assert_not_called()
        request.user = self.member
        with workspace_context(self.workspace.pk), self.assertRaises(PermissionDenied):
            acceptance_setup(request)

    def test_revoked_personal_pairing_or_callback_blocks_test(self):
        Contact.objects.filter(pk=self.contact.pk).update(state="paused")
        with self.assertRaises(ValidationError):
            self.review()
        Contact.objects.filter(pk=self.contact.pk).update(state="verified")
        with workspace_context(self.workspace.pk):
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                callback_verified_revision=0
            )
        with self.assertRaises(ValidationError):
            self.review()
        self.post.assert_not_called()

    def test_result_immutable_and_config_edit_invalidates_delivered_acceptance(self):
        run = self.confirm()
        self.send(run)
        self.callback()
        with workspace_context(self.workspace.pk):
            self.assertIsNotNone(current_acceptance(self.workspace.pk))
            with self.assertRaises(DatabaseError), transaction.atomic():
                WhatsAppAcceptanceResult.objects.filter(run=run).update(
                    outcome="unknown"
                )
            WhatsAppCloudIntegration.objects.filter(pk=self.integration.pk).update(
                business_account_id="98765"
            )
            self.assertIsNone(current_acceptance(self.workspace.pk))
            self.assertFalse(assess_whatsapp_cloud_readiness().ready)
        with workspace_context(self.foreign.pk):
            self.assertFalse(WhatsAppAcceptanceResult.objects.exists())

    def test_early_authenticated_receipt_reconciles_after_api_id_arrives(self):
        run = self.confirm()
        with workspace_context(self.workspace.pk):
            WhatsAppCloudWebhookReceipt.objects.create(
                event_key="e" * 64,
                payload_hash="e" * 64,
                phone_number_id="12345",
                provider_message_id="wamid.fictional",
                external_status="delivered",
                signature_digest="a" * 64,
                configuration_revision=run.configuration_revision,
                payload={
                    "id": "wamid.fictional",
                    "status": "delivered",
                    "recipient_id": self.contact.phone.removeprefix("+"),
                },
                processing_status="UNKNOWN_JOB",
            )
        self.send(run)
        with workspace_context(self.workspace.pk):
            run.refresh_from_db()
            self.assertEqual(acceptance_status(run), "delivered")
            self.assertTrue(assess_whatsapp_cloud_readiness().ready)

    def test_two_workers_consume_one_claim_and_one_provider_call(self):
        run = self.confirm()
        barrier = Barrier(2)

        def invoke(_):
            close_old_connections()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET ROLE " + connection.ops.quote_name(self.runtime_role)
                    )
                barrier.wait(timeout=15)
                try:
                    return send_acceptance(
                        workspace_id=self.workspace.pk, run_id=run.pk
                    ).outcome
                except ValidationError:
                    return "held"
            finally:
                connections.close_all()

        with override_settings(WORKSPACE_WHATSAPP_ACCEPTANCE_POLICY=self.policy(run)):
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertCountEqual(
                    list(pool.map(invoke, range(2))), ["accepted", "held"]
                )
        self.post.assert_called_once()

    def test_result_cannot_reference_another_workspace_run(self):
        run = self.confirm()
        self.send(run)
        with workspace_context(self.foreign.pk):
            with self.assertRaises(DatabaseError), transaction.atomic():
                WhatsAppAcceptanceResult.objects.bulk_create(
                    [
                        WhatsAppAcceptanceResult(
                            workspace_id=self.foreign.pk,
                            run_id=run.pk,
                            outcome="accepted",
                            provider_message_id="wamid.fictional",
                        )
                    ]
                )

    def test_newer_unknown_test_cannot_inherit_old_delivered_acceptance(self):
        first = self.confirm()
        self.send(first)
        self.callback()
        with workspace_context(self.workspace.pk):
            self.assertIsNotNone(current_acceptance(self.workspace.pk))
        second = self.confirm()
        self.post.side_effect = requests.Timeout("fictional timeout")
        self.assertEqual(self.send(second).outcome, "unknown")
        with workspace_context(self.workspace.pk):
            self.assertIsNone(current_acceptance(self.workspace.pk))
            first.refresh_from_db()
            self.assertEqual(acceptance_status(first), "delivered")
