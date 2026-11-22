from decimal import Decimal

from django.utils import timezone

from apps.tenant_apps.loans.domain import PawnLoanState
from apps.tenant_apps.loans.models import PawnLoan, current_tenant_workspace_id

from .balances import PawnLoanBalanceSelectorError, get_pawn_loan_balance
from .current_position import get_current_state_position_overrides


def get_workspace_pawn_loan_dashboard_summary(*, workspace):
    """Return conservative PawnLoan metrics for the workspace dashboard."""
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Dashboard summary requires the matching Workspace context.")
    as_of_date = timezone.localdate()
    loans = list(PawnLoan.objects.filter(workspace=workspace).order_by("pk"))
    active = [loan for loan in loans if loan.state == PawnLoanState.ACTIVE.value]
    closed_count = sum(loan.state == PawnLoanState.CLOSED.value for loan in loans)
    cancelled_count = sum(loan.state == PawnLoanState.CANCELLED.value for loan in loans)
    balances = []
    unavailable_count = 0
    overrides = (
        get_current_state_position_overrides(
            (loan.pk for loan in active), as_of_date=as_of_date
        )
        if active
        else type("EmptyOverrides", (), {"positions": {}, "errors": {}})()
    )
    for loan in active:
        if loan.pk in overrides.errors:
            unavailable_count += 1
            continue
        if loan.pk in overrides.positions:
            balances.append(overrides.positions[loan.pk])
            continue
        try:
            balances.append(get_pawn_loan_balance(loan.pk, as_of_date=as_of_date))
        except PawnLoanBalanceSelectorError, ValueError:
            unavailable_count += 1

    total_due = sum(
        (
            (
                balance.recorded_total_due
                if hasattr(balance, "recorded_total_due")
                else balance.total_due
            )
            for balance in balances
        ),
        Decimal("0"),
    )
    total_interest = sum(
        (
            (
                getattr(balance, "recorded_interest_outstanding", None)
                if hasattr(balance, "recorded_interest_outstanding")
                else balance.interest_outstanding
            )
            for balance in balances
        ),
        Decimal("0"),
    )
    lifecycle_count = len(active) + closed_count
    loan_progress = (
        round(closed_count / lifecycle_count * 100, 2) if lifecycle_count else 0.0
    )
    return {
        "loan_count": len(active),
        "total_loan_amount": total_due if not unavailable_count else None,
        "total_interest": total_interest if not unavailable_count else None,
        "totals_complete": unavailable_count == 0,
        "unavailable_balance_count": unavailable_count,
        "as_of_date": as_of_date,
        "loan_progress": loan_progress,
        "pawn_loan_counts": {
            "draft": sum(loan.state == PawnLoanState.DRAFT.value for loan in loans),
            "approved": sum(
                loan.state == PawnLoanState.APPROVED.value for loan in loans
            ),
            "active": len(active),
            "closed": closed_count,
            "cancelled": cancelled_count,
        },
        # Girvi's "sunken" valuation concept has no canonical Loans equivalent.
        "sunken": {"loan_count": 0},
    }
