"""Read-only payoff suggestions for supported accepted positions."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from apps.tenant_apps.loans.domain.interest import (
    calculate_period_interest,
    partial_period_fraction,
)
from apps.tenant_apps.loans.domain.monthly_contract import charge_count, period_dates

from apps.tenant_apps.loans.selectors.servicing_contract import get_servicing_position


def _opening_interest(loan, payoff_date):
    terms = loan.agreed_interest_terms
    if not terms or terms["interest_method"] != "SIMPLE":
        raise ValueError("A payoff estimate requires known simple interest rules.")
    advance = loan.advance_interest_deducted
    if advance is None:
        raise ValueError(
            "Confirm the original advance interest before estimating payoff."
        )
    items = list(
        loan.collateral_items.values_list(
            "allocated_principal", "monthly_interest_rate"
        )
    )
    if (
        not items
        or any(principal is None or rate is None for principal, rate in items)
        or sum(principal for principal, _ in items) != loan.principal_amount
    ):
        raise ValueError(
            "Confirm the original item allocations and rates before estimating payoff."
        )

    quantum = Decimal(terms["currency_quantum"]).normalize()

    def item_interest(fraction):
        return sum(
            calculate_period_interest(
                calculation_base=principal,
                monthly_interest_rate=rate,
                period_fraction=fraction,
                currency_quantum=quantum,
            )[1]
            for principal, rate in items
        )

    monthly = item_interest(Decimal("1"))
    if advance and advance != monthly * terms["advance_interest_periods"]:
        raise ValueError(
            "The recorded advance does not match the agreed periods. Confirm interest separately."
        )
    complete = charge_count(loan.loan_date, payoff_date)
    number = complete + 1
    start, finish = period_dates(loan.loan_date, number)
    fraction = partial_period_fraction(
        method=terms["partial_month_method"],
        elapsed_days=(payoff_date - start).days + 1,
        period_days=(finish - start).days + 1,
        minimum_first_month=terms["minimum_first_month"],
        period_number=number,
        cutoff_days=terms.get("partial_month_cutoff_days", 15),
        lower_fraction=terms.get("partial_month_lower_fraction", "0.5"),
    )
    return max(
        Decimal("0"), complete * monthly + item_interest(fraction) - advance
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def suggest_current_state_interest(loan, balance, *, payoff_date):
    if loan.state != "ACTIVE" or type(payoff_date) is not date:
        raise ValueError("Choose a payoff date for an active loan.")
    if payoff_date < balance.position_date:
        raise ValueError("Choose a date on or after the recorded balance date.")
    if (
        balance.revision == 1
        and balance.position_date == loan.loan_date
        and balance.principal_outstanding == loan.principal_amount
        and balance.interest_outstanding == 0
        and loan.change_log.filter(
            event_kind="CURRENT_STATE_ORIGINATED",
            metadata__balance_id=balance.pk,
        ).exists()
    ):
        return _opening_interest(loan, payoff_date)
    if (
        balance.revision != 2
        or not loan.change_log.filter(
            event_kind="CURRENT_STATE_ACTIVATED",
            metadata__balance_id=balance.pk,
        ).exists()
    ):
        raise ValueError(
            "No suggestion available for this balance. Confirm interest separately."
        )
    position = get_servicing_position(loan, as_of_date=payoff_date)
    quoted = position.balance
    if (
        quoted.principal_outstanding != balance.principal_outstanding
        or quoted.fees_outstanding != balance.fees_outstanding
        or quoted.interest_outstanding < balance.interest_outstanding
    ):
        raise ValueError(
            "No suggestion available. The legacy quote and recorded balance differ."
        )
    return quoted.interest_outstanding - balance.interest_outstanding
