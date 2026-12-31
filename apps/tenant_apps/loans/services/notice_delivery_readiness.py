"""Loans-owned send guards for supported positions and retained review contracts."""

from django.db import transaction
from django.utils import timezone
from apps.tenant_apps.loans.models import PawnLoan, PawnLoanNotice
from apps.tenant_apps.loans.selectors.transaction_completeness import (
    transaction_completeness,
    transaction_fingerprint,
)
from apps.tenant_apps.loans.selectors.transaction_coverage import (
    recorded_position_coverage,
    POSITION_COVERAGE_CONTRACT,
)


def notice_balance(loan, day):
    from apps.tenant_apps.loans.selectors.servicing_contract import (
        get_servicing_position,
    )

    return get_servicing_position(loan, as_of_date=day, operation="NOTICE").balance


def notice_transaction_evidence(loan, day):
    coverage = recorded_position_coverage(loan, day)
    if not coverage.complete:
        raise ValueError(coverage.message)
    if not coverage.required:
        return None
    # Preserve the old wire/DB binding for a genuinely current book review. The
    # compatibility payload key may otherwise hold an explicitly versioned
    # represented-position claim, with no fabricated review row or reviewer.
    book = coverage.book_review
    evidence = dict(
        book.evidence() if book.complete else coverage.evidence(),
        review_id=coverage.review_id,
        source_fingerprint=transaction_fingerprint(loan),
    )
    if book.status == "ROKKAD_ONLY":
        evidence["checked_source_fingerprint"] = loan.transaction_reviews.get(
            pk=coverage.review_id
        ).source_fingerprint
    return evidence


@transaction.atomic
def dispatch_with_transaction_review(job, deliver):
    """Used by Notify's common dispatch boundary, including direct retries/batches.

    Hold the loan aggregate lock through the provider attempt so a concurrent
    receipt/correction cannot change reviewed debt between validation and dispatch.
    """
    from apps.tenant_apps.loans.models import current_tenant_workspace_id

    if current_tenant_workspace_id() != job.workspace_id:
        raise ValueError("Notice delivery requires the job's active Workspace context.")
    notice = PawnLoanNotice.objects.filter(
        workspace_id=job.workspace_id, notification_job_id=job.pk
    ).first()
    if notice is None:
        return deliver()
    loan = PawnLoan.objects.select_for_update().get(
        pk=notice.loan_id, workspace_id=job.workspace_id
    )
    job.refresh_from_db()
    if job.status in ("SENT", "CANCELLED"):
        return job.status == "SENT"
    if notice.source_risk_alert_id:
        job.mark_failed(
            reason="Risk alerts have been retired. Review the current loan before contacting the borrower."
        )
        return False
    from .borrower_corrections import borrower_notice_identity

    frozen_identity = notice.payload_snapshot.get("borrower_identity")
    changed = (
        frozen_identity != borrower_notice_identity(loan)
        if frozen_identity is not None
        else loan.change_log.filter(
            event_kind="BORROWER_CORRECTED", created_at__gte=notice.created_at
        ).exists()
    )
    if changed:
        job.mark_failed(
            reason="Borrower identity was corrected after this notice. Prepare a new reminder."
        )
        return False
    from .agreement_corrections import agreement_notice_identity

    if notice.payload_snapshot.get("agreement_identity") != agreement_notice_identity(
        loan
    ):
        job.mark_failed(
            reason="The agreement was corrected after this notice. Review the current amount and prepare a new reminder."
        )
        return False
    frozen = notice.payload_snapshot.get("transaction_review") or {}
    coverage = (
        recorded_position_coverage(loan, timezone.localdate())
        if frozen.get("contract") == POSITION_COVERAGE_CONTRACT
        else transaction_completeness(loan, timezone.localdate())
    )
    if not coverage.required and not notice.payload_snapshot.get("transaction_review"):
        return deliver()
    # Reviewed paper reminders required an alert-backed intent. They cannot
    # fall through to ordinary delivery after retirement of that workflow.
    job.mark_failed(reason="Reviewed paper reminders have been retired.")
    return False
