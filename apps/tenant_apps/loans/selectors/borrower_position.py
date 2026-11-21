"""Current borrower debt for origination, using the existing servicing readers."""

from decimal import Decimal, InvalidOperation

from apps.tenant_apps.loans.models import PawnLoan
from .khata_summary import portfolio_summary
from .servicing_contract import get_servicing_position
from .current_position import get_current_state_position_overrides


def borrower_position_summary(*, workspace, party, as_of_date):
    if party.workspace_id != workspace.pk:
        raise ValueError("Choose a customer in this Workspace.")
    totals = dict.fromkeys(("principal", "interest", "fees", "total"), Decimal(0))
    count = unavailable = recorded_only = 0
    loans = (
        PawnLoan.objects.filter(workspace=workspace, borrower=party, state="ACTIVE")
        .select_related("policy_snapshot")
        .prefetch_related("loan_events", "collateral_items")
    )
    loans = list(loans)
    overrides = get_current_state_position_overrides(
        (loan.pk for loan in loans), as_of_date=as_of_date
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
                recorded_only += 1
                continue
            position = get_servicing_position(loan, as_of_date=as_of_date)
            if position.contract.origin_event_id is None:
                raise ValueError("The loan's financial origin is unavailable.")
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
        totals=totals,
        count=count,
        unavailable=unavailable,
        recorded_only=recorded_only,
        khata=khata,
        as_of=as_of_date,
    )
