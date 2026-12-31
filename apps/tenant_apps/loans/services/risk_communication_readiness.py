from dataclasses import dataclass

from django.conf import settings

from apps.tenant_apps.loans.domain import (
    PawnLoanNoticeKind,
)
from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    PawnLoanCommunicationPolicy,
    current_tenant_workspace_id,
)
from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
    get_whatsapp_cloud_credentials,
)


@dataclass(frozen=True)
class RiskCommunicationBlocker:
    code: str
    message: str


@dataclass(frozen=True)
class RiskCommunicationChannelReadiness:
    channel: str
    eligible: bool
    blockers: tuple[RiskCommunicationBlocker, ...]
    recipient: str
    template: object | None


@dataclass(frozen=True)
class RiskAlertCommunicationReadiness:
    alert: LoanRiskAlert
    notice_kind: str | None
    eligible: bool
    blockers: tuple[RiskCommunicationBlocker, ...]
    channels: tuple[RiskCommunicationChannelReadiness, ...]
    policy: object | None


@dataclass(frozen=True)
class EmailProviderReadiness:
    ready: bool
    backend: str
    sender: str
    message: str


_ALERT_NOTICE = {
    LoanRiskAlert.Kind.DPD_WORSENING: (
        PawnLoanNoticeKind.OVERDUE_NOTICE.value,
        "pawn_loan.overdue_notice",
    ),
    LoanRiskAlert.Kind.MATURITY: (
        PawnLoanNoticeKind.REPAYMENT_REMINDER.value,
        "pawn_loan.repayment_reminder",
    ),
}


def assess_risk_alert_communication_readiness(alert_id: int, *, locale="en"):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError(
            "Risk communication readiness requires an active tenant schema."
        )
    alert = LoanRiskAlert.objects.select_related(
        "loan__borrower",
        "source_event",
        "loan__workspace",
        "loan__current_balance",
    ).get(pk=alert_id, workspace_id=workspace_id)
    mapping = _ALERT_NOTICE.get(alert.alert_kind)
    policy = PawnLoanCommunicationPolicy.objects.filter(
        workspace_id=workspace_id
    ).first()
    return RiskAlertCommunicationReadiness(
        alert=alert,
        notice_kind=mapping[0] if mapping else None,
        eligible=False,
        blockers=(_block("NOTICE_RETIRED", "Risk alert notices have been retired."),),
        channels=(),
        policy=policy,
    )


def _provider_ready(channel):
    if channel == "EMAIL":
        backend = (getattr(settings, "EMAIL_BACKEND", "") or "").lower()
        simulated = any(
            name in backend for name in ("console", "dummy", "locmem", "filebased")
        )
        return bool(
            backend and not simulated and getattr(settings, "DEFAULT_FROM_EMAIL", "")
        )
    if channel == "SMS":
        return False
    if channel == "WHATSAPP":
        workspace_id = current_tenant_workspace_id()
        try:
            credentials = (
                get_whatsapp_cloud_credentials(workspace_id) if workspace_id else None
            )
        except Exception:
            return False
        return bool(
            credentials
            and all(
                (
                    credentials.phone_number_id,
                    credentials.access_token,
                    credentials.webhook_verify_token,
                    credentials.app_secret,
                )
            )
        )
    return False


def _has_whatsapp_provider_template(template):
    sample_payload = getattr(template, "sample_payload", {})
    config = (
        sample_payload.get("whatsapp_template")
        if isinstance(sample_payload, dict)
        else {}
    )
    return bool(
        (config or {}).get("name")
        or (getattr(template, "layout_key", "") or "").strip()
    )


def _in_quiet_hours(policy, current_time):
    start, end = policy.quiet_hours_start, policy.quiet_hours_end
    if not start or not end:
        return False
    if start < end:
        return start <= current_time < end
    return current_time >= start or current_time < end


def get_email_provider_readiness():
    backend = (getattr(settings, "EMAIL_BACKEND", "") or "").strip()
    sender = (getattr(settings, "DEFAULT_FROM_EMAIL", "") or "").strip()
    simulated = any(
        name in backend.lower() for name in ("console", "dummy", "locmem", "filebased")
    )
    if not backend:
        message = "No email backend is configured."
    elif simulated:
        message = "A development/test email backend is configured; borrower delivery is blocked."
    elif not sender:
        message = "DEFAULT_FROM_EMAIL is missing."
    else:
        message = "A real email backend and sender address are configured."
    return EmailProviderReadiness(
        bool(backend and sender and not simulated), backend, sender, message
    )


def _block(code, message):
    return RiskCommunicationBlocker(code, message)


__all__ = [
    "EmailProviderReadiness",
    "RiskAlertCommunicationReadiness",
    "RiskCommunicationChannelReadiness",
    "assess_risk_alert_communication_readiness",
    "get_email_provider_readiness",
]
