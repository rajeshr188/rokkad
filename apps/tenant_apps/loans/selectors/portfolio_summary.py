"""Bounded summary reads using the ordinary recorded-balance calculation."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from apps.tenant_apps.loans.models import PawnLoan, current_tenant_workspace_id
from .portfolio_analysis import SUMMARY_BATCH_SIZE, iter_recorded_portfolio_balances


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
        .order_by("pk")
    )
    active = overdue = unavailable = 0
    principal = Decimal("0")
    for loan, balance in iter_recorded_portfolio_balances(
        loans.iterator(chunk_size=SUMMARY_BATCH_SIZE),
        as_of_date=as_of_date,
        include_inactive=True,
    ):
        active += loan.state == "ACTIVE"
        if balance is None:
            unavailable += 1
        else:
            principal += balance.principal
            overdue += balance.overdue
    return PawnPortfolioSummary(as_of_date, active, overdue, principal, unavailable)
