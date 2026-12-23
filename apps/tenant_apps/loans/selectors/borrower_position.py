"""Current borrower debt for origination, using the existing servicing readers."""

from decimal import Decimal, InvalidOperation

from django.db.models import prefetch_related_objects

from apps.tenant_apps.loans.models import PawnLoan
from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_verifications,
)
from .khata_summary import portfolio_summary
from .servicing_contract import get_active_loan_servicing_position
from .current_position import get_current_state_position_overrides


def borrower_position_summary(*, workspace, party, as_of_date):
    if party.workspace_id != workspace.pk:
        raise ValueError("Choose a customer in this Workspace.")
    totals = dict.fromkeys(("principal", "interest", "fees", "total"), Decimal(0))
    past_due = 0
    count = unavailable = recorded_only = 0
    loans = list(
        PawnLoan.objects.filter(workspace=workspace, borrower=party, state="ACTIVE")
    )
    overrides = get_current_state_position_overrides(
        (loan.pk for loan in loans), as_of_date=as_of_date
    )
    legacy_loans = [
        loan
        for loan in loans
        if loan.pk not in overrides.positions and loan.pk not in overrides.errors
    ]
    prefetch_related_objects(
        legacy_loans, "policy_snapshot", "loan_events", "collateral_items"
    )
    for loan in loans:
        count += 1
        try:
            if loan.pk in overrides.errors:
                raise ValueError(overrides.errors[loan.pk])
            current = overrides.positions.get(loan.pk)
            if current is not None:
                values = dict(
                    principal=current.principal_outstanding,
                    interest=current.recorded_interest_outstanding,
                    fees=current.fees_outstanding,
                    total=current.recorded_total_due,
                )
                for key, value in values.items():
                    totals[key] += value
                if (
                    current.recorded_total_due > 0
                    and current.maturity_date
                    and current.maturity_date < as_of_date
                ):
                    past_due += 1
                recorded_only += 1
                continue
            position = get_active_loan_servicing_position(loan, as_of_date=as_of_date)
            balance = position.balance
            values = dict(
                principal=balance.principal_outstanding,
                interest=balance.interest_outstanding,
                fees=balance.fees_outstanding,
                total=balance.total_due,
            )
            if not all(value.is_finite() for value in values.values()):
                raise ValueError("The loan's balance is unavailable.")
            for key, value in values.items():
                totals[key] += value
            if (
                balance.total_due > 0
                and balance.due_date
                and balance.due_date < as_of_date
            ):
                past_due += 1
            recorded_only += position.balance_basis == "RECORDED_DEBT"
        except ValueError, InvalidOperation:
            unavailable += 1
    khata = portfolio_summary(workspace=workspace, borrower=party, include_rows=False)
    count += khata["active_count"]
    unavailable += khata["unavailable"]
    if not unavailable:
        totals["principal"] += khata["principal"]
        totals["interest"] += khata["interest"]
        totals["total"] += khata["principal"] + khata["interest"]
    return dict(
        past_due=past_due,
        custody_count=(
            unresolved_verifications()
            .filter(
                session__workspace_id=workspace.pk,
                collateral_item__loan_id__in=[loan.pk for loan in loans],
            )
            .values_list("collateral_item__loan_id", flat=True)
            .distinct()
            .count()
        ),
        totals=totals,
        count=count,
        unavailable=unavailable,
        recorded_only=recorded_only,
        khata=khata,
        as_of=as_of_date,
    )
