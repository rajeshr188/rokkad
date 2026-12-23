"""Calculation rules carried on the loan, with no settings lookup."""

from decimal import Decimal, InvalidOperation

from .policies import InterestMethod, PartialMonthMethod, RoundingMethod

INTEREST_TERM_FIELDS = (
    "interest_method",
    "minimum_first_month",
    "partial_month_method",
    "partial_month_cutoff_days",
    "partial_month_lower_fraction",
    "capitalization_interval_periods",
    "rounding_method",
    "currency_quantum",
    "advance_interest_periods",
)


def validate_payout_deductions(principal, terms, advance, fees):
    try:
        amounts = tuple(
            Decimal(value) for value in (advance, fees) if value is not None
        )
    except (TypeError, InvalidOperation) as exc:
        raise ValueError("Payout deductions must be nonnegative amounts.") from exc
    if not amounts:
        return
    if any(not value.is_finite() or value < 0 for value in amounts):
        raise ValueError("Payout deductions must be nonnegative amounts.")
    if principal is None or sum(amounts) >= principal:
        raise ValueError("Payout deductions must leave positive loan proceeds.")
    if any(value != value.quantize(Decimal("0.0001")) for value in amounts):
        raise ValueError("Payout deductions allow up to four decimal places.")
    if (
        advance is not None
        and Decimal(advance) > 0
        and terms
        and terms.get("advance_interest_periods") == 0
    ):
        raise ValueError(
            "Advance interest conflicts with the agreed zero advance periods."
        )


def _integer(value, label, *, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{label} must be a whole number from {minimum} to {maximum}.")
    return value


def _decimal(value, label, *, maximum, places):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not 0 < amount <= maximum:
            raise ValueError
        if amount != amount.quantize(Decimal(1).scaleb(-places)):
            raise ValueError
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(
            f"{label} must be positive, at most {maximum}, with up to {places} decimal places."
        ) from exc
    return format(amount.normalize(), "f")


def normalize_agreed_interest_terms(values):
    """Validate and normalize known terms. None means the rules are unavailable."""
    if values is None:
        return None
    if not isinstance(values, dict) or values.keys() - set(INTEREST_TERM_FIELDS) - {
        "interest_basis"
    }:
        raise ValueError("Choose supported interest calculation fields.")
    try:
        method = InterestMethod(values.get("interest_method"))
        partial = PartialMonthMethod(values.get("partial_month_method"))
        rounding = RoundingMethod(values.get("rounding_method"))
    except ValueError as exc:
        raise ValueError(
            "Choose the agreed interest, partial-month and rounding methods."
        ) from exc
    first_month = values.get("minimum_first_month")
    if type(first_month) is not bool:
        raise ValueError("Confirm whether the agreement charged a minimum first month.")

    terms = {
        "interest_method": method.value,
        "minimum_first_month": first_month,
        "partial_month_method": partial.value,
        "rounding_method": rounding.value,
        "currency_quantum": _decimal(
            values.get("currency_quantum"),
            "Currency rounding",
            maximum=Decimal("9999.9999"),
            places=4,
        ),
        "advance_interest_periods": _integer(
            values.get("advance_interest_periods"),
            "Advance-interest periods",
            minimum=0,
            maximum=12,
        ),
    }
    if "interest_basis" in values:
        if method != InterestMethod.SIMPLE or values["interest_basis"] not in (
            "ORIGINAL",
            "OUTSTANDING",
        ):
            raise ValueError("Choose a supported simple interest basis.")
        terms["interest_basis"] = values["interest_basis"]
    if partial == PartialMonthMethod.SLAB:
        terms["partial_month_cutoff_days"] = _integer(
            values.get("partial_month_cutoff_days"),
            "Slab cutoff",
            minimum=1,
            maximum=30,
        )
        terms["partial_month_lower_fraction"] = _decimal(
            values.get("partial_month_lower_fraction"),
            "Lower slab fraction",
            maximum=Decimal("1"),
            places=4,
        )
    if method == InterestMethod.COMPOUND:
        terms["capitalization_interval_periods"] = _integer(
            values.get("capitalization_interval_periods"),
            "Capitalization interval",
            minimum=1,
            maximum=32767,
        )
    return terms
