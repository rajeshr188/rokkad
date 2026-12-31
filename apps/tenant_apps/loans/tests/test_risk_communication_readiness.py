from datetime import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    PawnLoanCommunicationConsent,
)
from apps.tenant_apps.loans.services.risk_communication_readiness import (
    _provider_ready,
    _in_quiet_hours,
    assess_risk_alert_communication_readiness,
    get_email_provider_readiness,
)
from apps.tenant_apps.loans.web.communication_policy_actions import (
    PawnLoanCommunicationPolicyForm,
)


class RiskCommunicationReadinessTests(SimpleTestCase):
    def test_policy_form_rejects_partial_or_zero_length_quiet_hours(self):
        values = {
            "preferred_channel": "EMAIL",
            "cooldown_days": 7,
            "escalation_dpd": 30,
        }
        partial = PawnLoanCommunicationPolicyForm(
            {**values, "quiet_hours_start": "20:00"}
        )
        same = PawnLoanCommunicationPolicyForm(
            {**values, "quiet_hours_start": "20:00", "quiet_hours_end": "20:00"}
        )
        self.assertFalse(partial.is_valid())
        self.assertFalse(same.is_valid())

    def test_quiet_hours_support_daytime_and_overnight_windows(self):
        daytime = SimpleNamespace(quiet_hours_start=time(9), quiet_hours_end=time(17))
        overnight = SimpleNamespace(quiet_hours_start=time(21), quiet_hours_end=time(7))
        self.assertTrue(_in_quiet_hours(daytime, time(12)))
        self.assertFalse(_in_quiet_hours(daytime, time(18)))
        self.assertTrue(_in_quiet_hours(overnight, time(23)))
        self.assertTrue(_in_quiet_hours(overnight, time(6)))
        self.assertFalse(_in_quiet_hours(overnight, time(12)))

    def test_consent_defaults_fail_closed_and_opt_out_wins(self):
        consent = PawnLoanCommunicationConsent(service_notices_allowed=False)
        self.assertFalse(consent.permits_service_notice)
        consent.service_notices_allowed = True
        self.assertTrue(consent.permits_service_notice)
        consent.opted_out_at = object()
        self.assertFalse(consent.permits_service_notice)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        DEFAULT_FROM_EMAIL="notices@example.com",
        DEBUG=False,
    )
    def test_provider_readiness_rejects_stub_but_accepts_real_email_backend(self):
        self.assertTrue(_provider_ready("EMAIL"))
        readiness = get_email_provider_readiness()
        self.assertTrue(readiness.ready)
        self.assertEqual(readiness.sender, "notices@example.com")
        self.assertFalse(_provider_ready("SMS"))
        self.assertFalse(_provider_ready("WHATSAPP"))

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend",
        DEFAULT_FROM_EMAIL="notices@example.com",
    )
    def test_email_provider_readiness_labels_simulated_backends_as_blocked(self):
        readiness = get_email_provider_readiness()
        self.assertFalse(readiness.ready)
        self.assertIn("development/test", readiness.message)

    @override_settings(
        WHATSAPP_CLOUD_PHONE_NUMBER_ID="phone-id",
        WHATSAPP_CLOUD_ACCESS_TOKEN="token",
        WHATSAPP_CLOUD_WEBHOOK_VERIFY_TOKEN="verify",
        WHATSAPP_CLOUD_APP_SECRET="secret",
    )
    @patch(
        "apps.tenant_apps.loans.services.risk_communication_readiness.get_whatsapp_cloud_credentials"
    )
    @patch(
        "apps.tenant_apps.loans.services.risk_communication_readiness.current_tenant_workspace_id",
        return_value=5,
    )
    def test_whatsapp_provider_requires_all_cloud_and_callback_settings(
        self, _workspace, credentials
    ):
        credentials.return_value = SimpleNamespace(
            phone_number_id="phone-id",
            access_token="token",
            webhook_verify_token="verify",
            app_secret="secret",
        )
        self.assertTrue(_provider_ready("WHATSAPP"))
        self.assertFalse(_provider_ready("SMS"))

    @override_settings(
        WHATSAPP_CLOUD_PHONE_NUMBER_ID="phone-id",
        WHATSAPP_CLOUD_ACCESS_TOKEN="token",
        WHATSAPP_CLOUD_WEBHOOK_VERIFY_TOKEN="verify",
        WHATSAPP_CLOUD_APP_SECRET="",
    )
    @patch(
        "apps.tenant_apps.loans.services.risk_communication_readiness.get_whatsapp_cloud_credentials"
    )
    @patch(
        "apps.tenant_apps.loans.services.risk_communication_readiness.current_tenant_workspace_id",
        return_value=5,
    )
    def test_whatsapp_provider_fails_closed_without_app_secret(
        self, _workspace, credentials
    ):
        credentials.return_value = SimpleNamespace(
            phone_number_id="phone-id",
            access_token="token",
            webhook_verify_token="verify",
            app_secret="",
        )
        self.assertFalse(_provider_ready("WHATSAPP"))

    def test_old_alert_cannot_offer_any_delivery_channel(self):
        from apps.tenant_apps.loans.services import (
            risk_communication_readiness as service,
        )

        with (
            patch.object(service, "current_tenant_workspace_id", return_value=7),
            patch.object(service.LoanRiskAlert, "objects") as alerts,
            patch.object(service.PawnLoanCommunicationPolicy, "objects"),
        ):
            alerts.select_related.return_value.get.return_value = SimpleNamespace(
                alert_kind=LoanRiskAlert.Kind.DPD_WORSENING
            )
            result = assess_risk_alert_communication_readiness(5)
        self.assertFalse(result.eligible)
        self.assertEqual(result.channels, ())
        self.assertEqual(result.blockers[0].code, "NOTICE_RETIRED")

    def test_already_queued_alert_is_blocked_before_delivery(self):
        from apps.tenant_apps.loans.services import notice_delivery_readiness as service

        job = MagicMock(pk=5, workspace_id=7, status="PENDING")
        deliver = MagicMock()
        with (
            patch(
                "apps.tenant_apps.loans.models.current_tenant_workspace_id",
                return_value=7,
            ),
            patch.object(service.PawnLoanNotice, "objects") as notices,
            patch.object(service.PawnLoan, "objects"),
        ):
            notices.filter.return_value.first.return_value = SimpleNamespace(
                loan_id=11, source_risk_alert_id=12
            )
            result = service.dispatch_with_transaction_review.__wrapped__(job, deliver)
        self.assertFalse(result)
        job.mark_failed.assert_called_once()
        deliver.assert_not_called()
