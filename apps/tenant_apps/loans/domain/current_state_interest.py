"""Simple pawn interest from an accepted position and original monthly terms."""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .interest import calculate_period_interest, partial_period_fraction
from .monthly_contract import charge_count, period_dates


@dataclass(frozen=True)
class InterestTranche:
    principal: Decimal
    monthly_rate: Decimal
    period_principal: Decimal
    advance_remaining: Decimal


@dataclass(frozen=True)
class SimpleInterestPosition:
    # None means the first period has yet to recognize any interest.
    through: date | None
    tranches: tuple[InterestTranche, ...]
    rounding_carry: Decimal = Decimal("0")


def allocate_principal_by_rate(principal, tranches):
    """Return item indexes and allocated amounts in descending rate order.

    Callers supply items in stable identity order so equal rates use the same
    priority on each payment.
    """
    if principal < 0:
        raise ValueError("Item principal allocation cannot be negative.")
    allocations = []
    for index in sorted(range(len(tranches)), key=lambda index: -tranches[index][1]):
        applied = min(principal, tranches[index][0])
        allocations.append((index, applied))
        principal -= applied
    if principal:
        raise ValueError(
            "Repayment principal exceeds itemized original principal outstanding."
        )
    return tuple(allocations)


def project_simple_interest(*, loan_date, payoff_date, terms, position):
    """Return additional paise interest and the position after recognizing it.

    The agreement determines the next period basis. The open period keeps its
    starting principal and charges only the increase over its prior calculation.
    """
    if position.through is not None and payoff_date < position.through:
        raise ValueError("The estimate cannot precede recognized interest.")
    if terms["interest_method"] != "SIMPLE":
        raise ValueError("A payoff estimate requires known simple interest rules.")

    basis = terms.get("interest_basis", "OUTSTANDING")
    if basis not in ("ORIGINAL", "OUTSTANDING"):
        raise ValueError("Unknown agreed interest basis.")
    fixed = basis == "ORIGINAL"
    if fixed and not any(item.principal for item in position.tranches):
        return Decimal("0.00"), position
    target_period = charge_count(loan_date, payoff_date) + 1
    first_period = (
        1 if position.through is None else charge_count(loan_date, position.through) + 1
    )
    quantum = Decimal(terms["currency_quantum"]).normalize()

    def fraction(on, number):
        start, finish = period_dates(loan_date, number)
        return partial_period_fraction(
            method=terms["partial_month_method"],
            elapsed_days=(on - start).days + 1,
            period_days=(finish - start).days + 1,
            minimum_first_month=terms["minimum_first_month"],
            period_number=number,
            cutoff_days=terms.get("partial_month_cutoff_days", 15),
            lower_fraction=terms.get("partial_month_lower_fraction", "0.5"),
        )

    one = Decimal("1")
    previous_fraction = (
        fraction(position.through, first_period)
        if position.through is not None
        else None
    )
    target_fraction = fraction(payoff_date, target_period)
    total = position.rounding_carry
    projected = []
    for item in position.tranches:

        def charge(principal, month_fraction):
            return calculate_period_interest(
                calculation_base=principal,
                monthly_interest_rate=item.monthly_rate,
                period_fraction=month_fraction,
                currency_quantum=quantum,
            )[1]

        # For original-basis loans the opening allocation remains the base
        # across periods, including fully allocated items until final payoff.
        next_base = item.period_principal if fixed else item.principal
        continued_period = target_period == first_period
        if continued_period:
            gross = charge(item.period_principal, target_fraction)
        else:
            gross = (
                charge(item.period_principal, one)
                + (target_period - first_period - 1) * charge(next_base, one)
                + charge(next_base, target_fraction)
            )
        if previous_fraction is not None:
            gross -= charge(item.period_principal, previous_fraction)
        advance_used = min(gross, item.advance_remaining)
        total += gross - advance_used
        projected.append(
            replace(
                item,
                period_principal=(
                    item.period_principal if continued_period else next_base
                ),
                advance_remaining=item.advance_remaining - advance_used,
            )
        )

    # Keep sub-paise residuals so repeated recognition agrees with a single quote.
    amount = max(Decimal("0"), total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return amount, SimpleInterestPosition(payoff_date, tuple(projected), total - amount)
