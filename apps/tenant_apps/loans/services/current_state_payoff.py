"""Read-only payoff suggestions for unchanged legacy positions after activation."""

from datetime import date

from apps.tenant_apps.loans.selectors.servicing_contract import get_servicing_position


def suggest_current_state_interest(loan, balance, *, payoff_date):
    if loan.state != "ACTIVE" or type(payoff_date) is not date:
        raise ValueError("Choose a payoff date for an active loan.")
    if payoff_date < balance.position_date:
        raise ValueError("Choose a date on or after the recorded balance date.")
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
