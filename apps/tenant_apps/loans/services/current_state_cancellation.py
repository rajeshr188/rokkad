"""Cancel a mistaken current-state issuance with no actual payout or pledge."""

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanRiskSnapshot,
    PawnLoan,
    PawnLoanCurrentBalance,
)

from .action_access import require_loan_action
from .current_state_closure import release_custody_revision
from .current_state_payments import current_balance_fingerprint
from .physical_verification import assert_physical_verification_clear
from .risk_scheduling import invalidate_risk_snapshots

CANCELLATION_PROFILE = "current-state-issuance-cancellation/1"


def issuance_cancellations():
    return LoanChangeLog.objects.filter(
        event_kind="CANCELLED", metadata__profile=CANCELLATION_PROFILE
    )


def current_issuance_to_cancel(loan, balance):
    if loan.state != "ACTIVE" or balance.revision != 1 or not loan.loan_number:
        return None
    return loan.change_log.filter(
        event_kind="CURRENT_STATE_ORIGINATED",
        metadata__balance_id=balance.pk,
        metadata__payout__isnull=False,
        metadata__recorded_agreement__isnull=True,
    ).first()


@transaction.atomic
def cancel_mistaken_current_issuance(
    loan_id,
    *,
    actor,
    reason,
    no_cash_paid,
    no_pledge_received,
    expected_revision,
    expected_custody_revision,
):
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "workspace.settings.manage")
    reason = str(reason or "").strip()
    if (
        not reason
        or len(reason) > 500
        or no_cash_paid is not True
        or no_pledge_received is not True
    ):
        raise ValueError(
            "Confirm the original cash and custody facts and enter a reason."
        )
    if loan.state == "CANCELLED":
        prior = (
            issuance_cancellations()
            .filter(loan=loan, actor=actor, reason=reason)
            .first()
        )
        if prior is not None:
            return prior
    balance = PawnLoanCurrentBalance.objects.select_for_update().get(
        loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
    )
    origin = current_issuance_to_cancel(loan, balance)
    if (
        origin is None
        or balance.revision != expected_revision
        or loan.loan_events.exists()
        or loan.current_state_payments.exists()
        or loan.releases.exists()
        or loan.auctions.exists()
        or hasattr(loan, "origin_renewal")
        or hasattr(loan, "renewal_as_source")
    ):
        raise ValueError(
            "Only an unchanged new issuance can be cancelled here. Review later activity separately."
        )
    items = list(loan.collateral_items.select_for_update().order_by("pk"))
    if (
        not items
        or release_custody_revision(items) != expected_custody_revision
        or any(
            item.custody_state != "IN_VAULT"
            or item.current_storage_location_id
            or item.custody_history.exists()
            or item.storage_movements.exists()
            for item in items
        )
    ):
        raise ValueError(
            "Collateral has recorded custody activity. Verify and reconcile it separately."
        )
    assert_physical_verification_clear(
        (item.pk for item in items), operation="Issuance cancellation"
    )
    before = {
        "principal": str(balance.principal_outstanding),
        "interest": str(balance.interest_outstanding),
        "fees": str(balance.fees_outstanding),
        "custody": "IN_VAULT",
    }
    # The vault entry was itself mistaken. Record its correction without a physical return.
    for item in items:
        item.custody_state = "WITH_CUSTOMER"
        item.save(update_fields=("custody_state", "updated_at"))
    loan.state = "CANCELLED"
    loan.updated_by = actor
    loan.save(update_fields=("state", "updated_by", "updated_at"))
    balance.principal_outstanding = balance.interest_outstanding = (
        balance.fees_outstanding
    ) = 0
    balance.interest_position = None
    balance.interest_review_required = False
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save()
    invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(loan=loan), message="Loan issuance cancelled."
    )
    return LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CANCELLED",
        from_state="ACTIVE",
        to_state="CANCELLED",
        actor=actor,
        reason=reason,
        metadata={
            "profile": CANCELLATION_PROFILE,
            "origination_id": origin.pk,
            "ticket_number": loan.loan_number,
            "collateral_ids": [item.pk for item in items],
            "no_cash_paid": True,
            "no_pledge_received": True,
            "before": before,
            "after": {
                "principal": "0",
                "interest": "0",
                "fees": "0",
                "custody": "WITH_CUSTOMER",
            },
            "business_date": timezone.localdate().isoformat(),
        },
    )
