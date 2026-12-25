"""Payoff projection and calculation facts for accepted positions."""

from dataclasses import replace
from datetime import date
from decimal import Decimal, InvalidOperation

from apps.tenant_apps.loans.domain.current_state_interest import (
    InterestTranche,
    SimpleInterestPosition,
    allocate_principal_by_rate,
    project_simple_interest,
)
from apps.tenant_apps.loans.domain.interest import calculate_period_interest
from apps.tenant_apps.loans.domain.monthly_contract import charge_count
from apps.tenant_apps.loans.selectors.servicing_contract import get_servicing_position

COMPOUND_PAYOFF_MESSAGE = "Confirm outstanding interest from the compound agreement before using this balance to settle."


def _opening_position(loan, items, *, require_full_advance=True):
    terms = loan.agreed_interest_terms
    if terms and terms["interest_method"] == "COMPOUND":
        raise ValueError(COMPOUND_PAYOFF_MESSAGE)
    if not terms or terms["interest_method"] != "SIMPLE":
        raise ValueError("A payoff estimate requires known simple interest rules.")
    advance = loan.advance_interest_deducted
    if advance is None:
        raise ValueError(
            "Confirm the original advance interest before estimating payoff."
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

    tranches = tuple(
        InterestTranche(
            principal=principal,
            monthly_rate=rate,
            period_principal=principal,
            advance_remaining=(
                terms["advance_interest_periods"]
                * calculate_period_interest(
                    calculation_base=principal,
                    monthly_interest_rate=rate,
                    period_fraction=Decimal("1"),
                    currency_quantum=quantum,
                )[1]
                if advance
                else Decimal("0")
            ),
        )
        for principal, rate in items
    )
    if require_full_advance and advance != sum(
        item.advance_remaining for item in tranches
    ):
        raise ValueError(
            "The recorded advance does not match the agreed periods. Confirm interest separately."
        )
    return SimpleInterestPosition(through=None, tranches=tranches)


def accepted_opening_interest_position(loan, balance, *, through, item_amounts):
    """Start the calculator from confirmed paper or corrected item balances."""
    items = tuple(
        loan.collateral_items.order_by("pk").values_list(
            "pk", "allocated_principal", "monthly_interest_rate"
        )
    )
    ids = tuple(pk for pk, _, _ in items)
    if set(item_amounts) != set(ids):
        raise ValueError("Confirm the calculation inputs for every item on this loan.")
    original = _opening_position(
        loan,
        [(principal, rate) for _, principal, rate in items],
        require_full_advance=False,
    )
    first_period = charge_count(loan.loan_date, through) == 0
    tranches = []
    for pk, tranche in zip(ids, original.tranches, strict=True):
        try:
            principal, basis, advance = (
                Decimal(str(amount)) for amount in item_amounts[pk]
            )
            valid = (
                all(value.is_finite() for value in (principal, basis, advance))
                and 0 <= principal <= basis <= tranche.principal
                and (
                    not first_period
                    and loan.agreed_interest_terms.get("interest_basis") != "ORIGINAL"
                    or basis == tranche.principal
                )
                and 0 <= advance <= tranche.advance_remaining
                and principal == principal.quantize(Decimal("0.01"))
                and basis == basis.quantize(Decimal("0.01"))
                and advance == advance.quantize(Decimal("0.0001"))
            )
        except InvalidOperation, ValueError, TypeError:
            valid = False
        if not valid:
            raise ValueError(
                "Each item's remaining principal must fit its period-start principal, "
                "and the period-start principal and advance must fit the original agreement. "
                "The first interest month starts with original principal."
            )
        tranches.append(
            InterestTranche(principal, tranche.monthly_rate, basis, advance)
        )
    if sum(tranche.principal for tranche in tranches) != balance.principal_outstanding:
        raise ValueError(
            "Item principal must add up to the accepted principal balance."
        )
    if (
        sum(tranche.advance_remaining for tranche in tranches)
        > loan.advance_interest_deducted
    ):
        raise ValueError(
            "Remaining item advances exceed the original advance deduction."
        )
    return store_interest_position(
        SimpleInterestPosition(through, tuple(tranches)), ids
    )


def _has_balance_change(loan, kind, **facts):
    # The read-only directory supplies only these change kinds in one batch.
    changes = getattr(loan, "_directory_balance_changes", None)
    if changes is not None:
        return any(
            change.event_kind == kind
            and all(change.metadata.get(k) == v for k, v in facts.items())
            for change in changes
        )
    return loan.change_log.filter(
        event_kind=kind, **{"metadata__" + k: v for k, v in facts.items()}
    ).exists()


def is_managed_opening(loan, balance):
    if (
        balance.position_date != loan.loan_date
        or balance.principal_outstanding != loan.principal_amount
        or balance.interest_outstanding != 0
    ):
        return False
    if balance.revision == 1:
        return _has_balance_change(
            loan, "CURRENT_STATE_ORIGINATED", balance_id=balance.pk
        )
    return _has_balance_change(
        loan,
        "CURRENT_STATE_CORRECTED",
        balance_revision=balance.revision,
        corrected_opening=True,
    )


def project_managed_interest(loan, balance, *, payoff_date, strict_opening=False):
    """Project terms backed by the opening facts or an accepted calculation position."""
    saved = balance.interest_position
    if saved is None and not is_managed_opening(loan, balance):
        return None
    prepared = getattr(loan, "_directory_interest_items", None)
    items = tuple(
        (
            (row.pk, row.allocated_principal, row.monthly_interest_rate)
            for row in prepared
        )
        if prepared is not None
        else loan.collateral_items.order_by("pk").values_list(
            "pk", "allocated_principal", "monthly_interest_rate"
        )
    )
    if saved is None:
        try:
            position = _opening_position(
                loan, [(principal, rate) for _, principal, rate in items]
            )
        except ValueError:
            if strict_opening:
                raise
            return None
    else:
        rows = saved["items"]
        if set(rows) != {str(pk) for pk, _, _ in items}:
            raise ValueError("Review the item principal before calculating interest.")
        position = SimpleInterestPosition(
            date.fromisoformat(saved["through"]),
            tuple(
                InterestTranche(
                    Decimal(rows[str(pk)]["principal"]),
                    rate,
                    Decimal(rows[str(pk)]["period_principal"]),
                    Decimal(rows[str(pk)]["advance_remaining"]),
                )
                for pk, _, rate in items
            ),
            Decimal(saved["rounding_carry"]),
        )
        if (
            sum(item.principal for item in position.tranches)
            != balance.principal_outstanding
        ):
            raise ValueError("Item principal does not match the accepted balance.")
    if payoff_date < balance.position_date:
        raise ValueError("Choose a date on or after the recorded balance date.")
    amount, next_position = project_simple_interest(
        loan_date=loan.loan_date,
        payoff_date=payoff_date,
        terms=loan.agreed_interest_terms,
        position=position,
    )
    return amount, next_position, tuple(pk for pk, _, _ in items)


def has_unconfirmed_projected_interest(loan, balance, *, payoff_date):
    """Check for additional interest after a saved calculation position."""
    if balance.interest_position is None:
        return False
    projected = project_managed_interest(loan, balance, payoff_date=payoff_date)
    return projected is not None and bool(projected[0])


def store_interest_position(position, item_ids, *, principal_paid=Decimal("0")):
    """Serialize the calculation inputs after applying the actual principal paid."""
    items = list(position.tranches)
    if principal_paid:
        for index, applied in allocate_principal_by_rate(
            principal_paid,
            tuple((item.principal, item.monthly_rate) for item in items),
        ):
            item = items[index]
            items[index] = replace(item, principal=item.principal - applied)
    return {
        "through": position.through.isoformat(),
        "rounding_carry": format(position.rounding_carry, "f"),
        "items": {
            str(pk): {
                "principal": format(item.principal, "f"),
                "period_principal": format(item.period_principal, "f"),
                "advance_remaining": format(item.advance_remaining, "f"),
            }
            for pk, item in zip(item_ids, items, strict=True)
        },
    }


def suggest_current_state_interest(loan, balance, *, payoff_date):
    if loan.state != "ACTIVE" or type(payoff_date) is not date:
        raise ValueError("Choose a payoff date for an active loan.")
    if payoff_date < balance.position_date:
        raise ValueError("Choose a date on or after the recorded balance date.")
    if balance.interest_review_required:
        raise ValueError(
            "Confirm outstanding interest after the payment void before estimating payoff."
        )
    managed = project_managed_interest(
        loan, balance, payoff_date=payoff_date, strict_opening=True
    )
    if managed is not None:
        return managed[0]
    if balance.revision != 2 or not _has_balance_change(
        loan, "CURRENT_STATE_ACTIVATED", balance_id=balance.pk
    ):
        if (loan.agreed_interest_terms or {}).get("interest_method") == "COMPOUND":
            raise ValueError(COMPOUND_PAYOFF_MESSAGE)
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
