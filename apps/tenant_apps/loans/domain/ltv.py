from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class LtvAssessment:
    exposure: Decimal
    collateral_value: Decimal | None
    allowed_ltv_ratio: Decimal | None
    ltv_ratio: Decimal | None
    headroom: Decimal | None
    full_shortfall: Decimal | None
    status: str
    blockers: tuple[str, ...]


def calculate_ltv_ratio(exposure, collateral_value):
    """Return the unrounded ratio when collateral has a positive known value."""
    if collateral_value is None or collateral_value <= 0:
        return None
    return exposure / collateral_value


def calculate_ltv(*, exposure, collateral_value, allowed_ltv_ratio, blockers=()):
    exposure = Decimal(str(exposure))
    allowed = Decimal(str(allowed_ltv_ratio)) if allowed_ltv_ratio is not None else None
    value = Decimal(str(collateral_value)) if collateral_value is not None else None
    blockers = tuple(blockers)
    ratio = None if blockers else calculate_ltv_ratio(exposure, value)
    if ratio is None:
        return LtvAssessment(
            exposure,
            value,
            allowed,
            None,
            None,
            None,
            "UNKNOWN",
            blockers or ("COLLATERAL_VALUE_UNAVAILABLE",),
        )
    headroom = value * allowed - exposure if allowed is not None else None
    shortfall = max(exposure - value, Decimal("0"))
    status = (
        "REFERENCE_LIMIT_UNAVAILABLE"
        if allowed is None
        else "BREACH" if ratio > allowed else "WITHIN_LIMIT"
    )
    return LtvAssessment(
        exposure, value, allowed, ratio, headroom, shortfall, status, ()
    )
