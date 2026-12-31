"""Build retained reminder evidence directly for migration and delivery tests."""

from uuid import uuid4

from django.utils import timezone

from apps.tenant_apps.loans.integrations.notice_delivery import create_pawn_notice_job
from apps.tenant_apps.loans.models import LoanRiskAlert, PawnLoanNotice
from apps.tenant_apps.loans.services.notice_delivery_readiness import (
    notice_balance,
    notice_transaction_evidence,
)
from apps.tenant_apps.notify_v2.models import NotificationTemplate


def retained_notice(alert_id, *, actor):
    alert = LoanRiskAlert.objects.get(pk=alert_id)
    loan = alert.loan
    today = timezone.localdate()
    payload = _payload(alert, notice_balance(loan, today))
    evidence = notice_transaction_evidence(loan, today)
    if evidence:
        payload["transaction_review"] = evidence
    template = NotificationTemplate.objects.get(
        event_type__key="pawn_loan.repayment_reminder", channel="EMAIL"
    )
    notice = PawnLoanNotice.objects.create(
        workspace=loan.workspace,
        loan=loan,
        notice_kind="REPAYMENT_REMINDER",
        channel="EMAIL",
        request_key=uuid4().hex,
        scheduled_for=timezone.now(),
        recipient_name=loan.borrower.display_name,
        recipient_email=loan.borrower.primary_email,
        recipient_phone=loan.borrower.primary_phone or "",
        payload_snapshot=payload,
        created_by=actor,
        source_risk_alert=alert,
        source_risk_event=alert.source_event,
        notification_template_id=template.pk,
        notification_template_version=template.version,
        notification_template_locale=template.locale,
        transaction_review_id=evidence["review_id"] if evidence else None,
    )
    reference = create_pawn_notice_job(notice)
    notice.notification_event_id = reference.event_id
    notice.notification_job_id = reference.job_id
    notice.save(
        update_fields=["notification_event_id", "notification_job_id", "updated_at"]
    )
    return notice


def _payload(alert, balance):
    from apps.tenant_apps.loans.services.borrower_corrections import (
        borrower_notice_identity,
    )

    payload = {
        "borrower_identity": borrower_notice_identity(alert.loan),
        "customer": {
            "name": alert.loan.borrower.display_name,
            "email": alert.loan.borrower.primary_email,
        },
        "loans": [
            {
                "pk": alert.loan_id,
                "loan_id": alert.loan.loan_number,
                "as_of_date": timezone.localdate().isoformat(),
                "due_date": balance.due_date.isoformat(),
                "principal_due": str(balance.principal_outstanding),
                "interest_due": str(balance.interest_outstanding),
                "fees_due": str(balance.fees_outstanding),
                "total_due": str(balance.total_due),
            }
        ],
        "loan_count": 1,
        "total_amount": str(balance.total_due),
        "event_key": (
            "OVERDUE_NOTICE"
            if alert.alert_kind == LoanRiskAlert.Kind.DPD_WORSENING
            else "REPAYMENT_REMINDER"
        ),
        "generated_at": alert.source_event.occurred_at.isoformat(),
    }
    from apps.tenant_apps.loans.services.agreement_corrections import (
        agreement_notice_identity,
    )

    agreement = agreement_notice_identity(alert.loan)
    if agreement:
        payload["agreement_identity"] = agreement
    return payload
