"""Borrower-level maturity counts from the same dated positions as portfolio reports."""

from dataclasses import dataclass
from datetime import date, timedelta

from django.utils import timezone

from ..domain.monthly_contract import add_calendar_months
from ..models import PawnLoan, PawnLoanCurrentBalance, current_tenant_workspace_id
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
        due = position.maturity if position else None
        if not due or position.total <= 0 or position.overdue != (due < today):
            due = None
        self.include_due(due, today)

    def include_due(self, due, today):
        self.active += 1
        if due is None:
            self.unknown += 1
        elif due < today:
            self.overdue += 1
            self.longest = max(self.longest, (today - due).days)
        else:
            self.nearest = min(self.nearest or due, due)
            if due <= today + timedelta(days=30):
                self.upcoming += 1
            else:
                self.other += 1


def summarize(loans):
    """Use the same maturity evidence for a communication's selected loans."""
    workspace_id = current_tenant_workspace_id()
    if not workspace_id:
        raise ValueError("Borrower summaries require the active workspace.")
    return _summarize(
        PawnLoan.objects.filter(
            workspace_id=workspace_id,
            state="ACTIVE",
            pk__in=[loan.pk for loan in loans],
        ),
        workspace_id,
    )


def borrower_maturities(workspace_id, ids):
    if not workspace_id or workspace_id != current_tenant_workspace_id():
        raise ValueError("Borrower summaries require the active workspace.")
    loans = PawnLoan.objects.filter(
        workspace_id=workspace_id, state="ACTIVE", borrower_id__in=ids
    )
    return _summarize(loans, workspace_id)


def _summarize(loans, workspace_id):
    # The accepted balance has nonnegative components. Only the presence of
    # recorded debt and the contractual maturity matter for this count.
    today = timezone.localdate()
    result = {}
    legacy = []
    facts = loans.order_by().values_list(
        "pk",
        "borrower_id",
        "loan_date",
        "tenure_months",
        "current_balance__source",
        "current_balance__workspace_id",
        "current_balance__position_date",
        "current_balance__interest_review_required",
        "current_balance__principal_outstanding",
        "current_balance__interest_outstanding",
        "current_balance__fees_outstanding",
        named=True,
    )
    for row in facts.iterator(chunk_size=1000):
        if row.current_balance__source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
            legacy.append(row.pk)
            continue
        maturity = None
        amounts = (
            row.current_balance__principal_outstanding,
            row.current_balance__interest_outstanding,
            row.current_balance__fees_outstanding,
        )
        if (
            row.current_balance__workspace_id == workspace_id
            and row.current_balance__position_date <= today
            and not row.current_balance__interest_review_required
            and row.loan_date
            and row.tenure_months
            and all(value.is_finite() for value in amounts)
            and any(amounts)
        ):
            maturity = add_calendar_months(row.loan_date, row.tenure_months)
        result.setdefault(row.borrower_id, Maturity()).include_due(maturity, today)
    if legacy:
        historical = PawnLoan.objects.filter(
            workspace_id=workspace_id, state="ACTIVE", pk__in=legacy
        ).order_by("pk")
        for loan, position in iter_recorded_portfolio_balances(
            historical.iterator(chunk_size=250), as_of_date=today
        ):
            result.setdefault(loan.borrower_id, Maturity()).include(position, today)
    return result
