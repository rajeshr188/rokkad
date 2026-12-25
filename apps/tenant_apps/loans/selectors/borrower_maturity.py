"""Borrower-level maturity counts from the same dated positions as portfolio reports."""

from dataclasses import dataclass
from datetime import date, timedelta

from django.utils import timezone

from ..models import PawnLoan, current_tenant_workspace_id
from .portfolio_analysis import iter_recorded_portfolio_balances


@dataclass
class Maturity:
    active: int = 0
    overdue: int = 0
    longest: int = 0
    upcoming: int = 0
    other: int = 0
    unknown: int = 0
    nearest: date | None = None

    def include(self, position, today):
        self.active += 1
        due = position.maturity if position else None
        if not due or position.total <= 0 or position.overdue != (due < today):
            self.unknown += 1
        elif position.overdue:
            self.overdue += 1
            self.longest = max(self.longest, (today - due).days)
        else:
            self.nearest = min(self.nearest or due, due)
            if due <= today + timedelta(days=30):
                self.upcoming += 1
            else:
                self.other += 1


def summarize(loans):
    today = timezone.localdate()
    result = {}
    for loan, position in iter_recorded_portfolio_balances(loans, as_of_date=today):
        result.setdefault(loan.borrower_id, Maturity()).include(position, today)
    return result


def borrower_maturities(workspace_id, ids):
    if not workspace_id or workspace_id != current_tenant_workspace_id():
        raise ValueError("Borrower summaries require the active workspace.")
    loans = PawnLoan.objects.filter(
        workspace_id=workspace_id, state="ACTIVE", borrower_id__in=ids
    ).order_by("pk")
    return summarize(loans.iterator(chunk_size=250))
