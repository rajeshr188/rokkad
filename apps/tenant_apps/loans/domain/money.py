"""Normalize amounts entered in ordinary pawn workflows."""

from decimal import Decimal, InvalidOperation


def nonnegative_money(value, label):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a valid amount.") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{label} must be nonnegative.")
    return amount
