"""Bounded summary reads using the ordinary recorded-balance calculation."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from itertools import batched

from apps.tenant_apps.loans.models import PawnLoan, current_tenant_workspace_id
from .balances import calculate_pawn_loan_balance, _optional_policy_snapshot
from .current_position import get_current_state_position_overrides

SUMMARY_BATCH_SIZE = 100


@dataclass(frozen=True)
class PawnPortfolioSummary:
    as_of_date: date
    active_count: int
    overdue_count: int
    total_principal_outstanding: Decimal
    balance_error_count: int


def get_pawn_portfolio_summary(*, as_of_date):
    """Retain current status and dated balances, without building other reports."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None or type(as_of_date) is not date:
        raise ValueError("Portfolio summary requires an active Workspace and date.")
    loans = (
        PawnLoan.objects.filter(workspace_id=workspace_id)
        .select_related("policy_snapshot", "historical_import__archive_evidence")
        .prefetch_related("loan_events")
        .order_by("pk")
    )
    active = overdue = unavailable = 0
    principal = Decimal("0")
    for batch in batched(
        loans.iterator(chunk_size=SUMMARY_BATCH_SIZE), SUMMARY_BATCH_SIZE
    ):
        overrides = get_current_state_position_overrides(
            (loan.pk for loan in batch), as_of_date=as_of_date
        )
        for loan in batch:
            active += loan.state == "ACTIVE"
            try:
                if loan.pk in overrides.errors:
                    raise ValueError(overrides.errors[loan.pk])
                current = overrides.positions.get(loan.pk)
                if current is not None:
                    if not current.principal_outstanding.is_finite():
                        raise ValueError("Non-finite principal balance.")
                    principal += current.principal_outstanding
                    overdue += current.days_past_due > 0
                    continue
                balance = calculate_pawn_loan_balance(
                    loan,
                    events=loan.loan_events.all(),
                    collateral_items=(),
                    policy_snapshot=_optional_policy_snapshot(loan),
                    as_of_date=as_of_date,
                )
                if not balance.principal_outstanding.is_finite():
                    raise ValueError("Non-finite principal balance.")
                principal += balance.principal_outstanding
                overdue += balance.is_overdue
            except ValueError, InvalidOperation, TypeError, KeyError:
                unavailable += 1
    return PawnPortfolioSummary(as_of_date, active, overdue, principal, unavailable)
