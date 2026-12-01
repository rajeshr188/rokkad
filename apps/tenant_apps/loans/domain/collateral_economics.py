"""Database-free collateral-tranche and net-disbursal economics."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP
from .policies import ValuationMethod
from .vocabulary import CollateralMetal, StringEnum

ZERO = Decimal("0")


def collateral_principal_limit(value, ratio, quantum):
    """Round the collateral-backed principal ceiling down to the currency quantum."""
    return (value * ratio).quantize(quantum, rounding=ROUND_DOWN)


def calculated_metal_value(
    buying_rate, net_weight, purity_percentage, quantum, *, rounding=ROUND_DOWN
):
    """Value the pure metal content at the supplied buying rate."""
    return (buying_rate * net_weight * purity_percentage / Decimal("100")).quantize(
        quantum, rounding=rounding
    )


def select_collateral_value(method, *, calculated, appraisal):
    """Select a value from supplied evidence; a missing required input stays unknown."""
    if method == ValuationMethod.CALCULATED_METAL_VALUE:
        return calculated
    if method == ValuationMethod.LATEST_APPRAISAL:
        return appraisal
    if calculated is None or appraisal is None:
        return None
    return min(calculated, appraisal)


def weighted_monthly_rate(principal_and_rates, *, principal):
    """Return the agreed percentage independently of currency charge rounding."""
    weighted = sum((amount * rate for amount, rate in principal_and_rates), ZERO)
    return (weighted / principal).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


class FeeCalculationType(StringEnum):
    FIXED = "FIXED"
    PERCENTAGE = "PERCENTAGE"


class CollateralEconomicsError(ValueError):
    """Economic validation failure with optional form-addressable context."""

    def __init__(self, message, *, reference=None, field=None, eligible_value=None):
        super().__init__(message)
        self.reference = str(reference) if reference is not None else None
        self.field = field
        self.eligible_value = eligible_value


@dataclass(frozen=True)
class CollateralTrancheInput:
    reference: str
    metal: CollateralMetal
    net_weight: Decimal
    purity_percentage: Decimal
    allocated_principal: Decimal
    monthly_interest_rate: Decimal
    metal_rate_per_unit: Decimal | None
    latest_appraised_value: Decimal | None


@dataclass(frozen=True)
class CollateralTrancheResult:
    reference: str
    metal: CollateralMetal
    allocated_principal: Decimal
    monthly_interest_rate: Decimal
    calculated_metal_value: Decimal | None
    latest_appraised_value: Decimal | None
    selected_value: Decimal | None
    maximum_principal: Decimal | None
    monthly_interest: Decimal
    advance_interest: Decimal


@dataclass(frozen=True)
class DisbursalFeeInput:
    code: str
    name: str
    calculation_type: FeeCalculationType
    value: Decimal
    deducted_at_disbursal: bool = True


@dataclass(frozen=True)
class DisbursalFeeResult:
    code: str
    name: str
    amount: Decimal
    deducted_at_disbursal: bool


@dataclass(frozen=True)
class PawnDisbursalEconomics:
    tranches: tuple[CollateralTrancheResult, ...]
    fees: tuple[DisbursalFeeResult, ...]
    gross_principal: Decimal
    effective_monthly_rate: Decimal
    monthly_interest: Decimal
    advance_interest_periods: int
    advance_interest: Decimal
    deducted_fees: Decimal
    net_disbursed: Decimal


def calculate_pawn_disbursal_economics(
    tranches,
    *,
    valuation_method,
    maximum_ltv_ratio,
    advance_interest_periods=1,
    fees=(),
    currency_quantum=Decimal("0.01"),
    interest_policy_version=1,
    validate_valuation=True,
    precise_effective_rate=False,
):
    """Validate item LTV and derive exact gross, deduction, and net totals."""

    try:
        method = ValuationMethod(valuation_method)
        ltv = Decimal(str(maximum_ltv_ratio))
        quantum = Decimal(str(currency_quantum)).normalize()
        periods = int(advance_interest_periods)
    except (TypeError, ValueError) as exc:
        raise CollateralEconomicsError(
            "Collateral economic policy is invalid."
        ) from exc
    if not ZERO < ltv <= Decimal("1"):
        raise CollateralEconomicsError(
            "Maximum LTV must be above zero and at most one."
        )
    if not 0 <= periods <= 12:
        raise CollateralEconomicsError(
            "Advance-interest periods must be between zero and twelve."
        )
    if quantum <= ZERO:
        raise CollateralEconomicsError("Currency quantum must be positive.")
    amount_quantum = Decimal("0.01") if interest_policy_version == 2 else quantum

    results = tuple(
        _calculate_tranche(
            item,
            method=method,
            maximum_ltv_ratio=ltv,
            advance_interest_periods=periods,
            quantum=quantum,
            amount_quantum=amount_quantum,
            validate_valuation=validate_valuation,
        )
        for item in tranches
    )
    if not results:
        raise CollateralEconomicsError("At least one collateral tranche is required.")
    gross = sum((item.allocated_principal for item in results), ZERO).quantize(
        amount_quantum
    )
    if gross <= ZERO:
        raise CollateralEconomicsError("Gross principal must be positive.")
    monthly_interest = sum((item.monthly_interest for item in results), ZERO).quantize(
        quantum
    )
    advance_interest = sum((item.advance_interest for item in results), ZERO).quantize(
        quantum
    )
    fee_results = tuple(_calculate_fee(item, gross, amount_quantum) for item in fees)
    deducted_fees = sum(
        (item.amount for item in fee_results if item.deducted_at_disbursal), ZERO
    ).quantize(amount_quantum)
    net = (gross - advance_interest - deducted_fees).quantize(amount_quantum)
    if net <= ZERO:
        raise CollateralEconomicsError(
            "Advance interest and deducted fees must leave a positive net disbursal."
        )
    effective_rate = (
        weighted_monthly_rate(
            ((row.allocated_principal, row.monthly_interest_rate) for row in results),
            principal=gross,
        )
        if precise_effective_rate
        else (monthly_interest / gross * Decimal("100")).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP
        )
    )
    return PawnDisbursalEconomics(
        tranches=results,
        fees=fee_results,
        gross_principal=gross,
        effective_monthly_rate=effective_rate,
        monthly_interest=monthly_interest,
        advance_interest_periods=periods,
        advance_interest=advance_interest,
        deducted_fees=deducted_fees,
        net_disbursed=net,
    )


def _calculate_tranche(
    item,
    *,
    method,
    maximum_ltv_ratio,
    advance_interest_periods,
    quantum,
    amount_quantum,
    validate_valuation=True,
):
    try:
        metal = CollateralMetal(item.metal)
        net_weight = Decimal(str(item.net_weight))
        purity = Decimal(str(item.purity_percentage))
        principal = Decimal(str(item.allocated_principal)).quantize(amount_quantum)
        rate = Decimal(str(item.monthly_interest_rate))
        metal_rate = (
            Decimal(str(item.metal_rate_per_unit))
            if item.metal_rate_per_unit is not None
            else None
        )
        appraisal = (
            Decimal(str(item.latest_appraised_value)).quantize(amount_quantum)
            if item.latest_appraised_value is not None
            else None
        )
    except (TypeError, ValueError) as exc:
        raise CollateralEconomicsError(
            f"Collateral {item.reference} has invalid economic values."
        ) from exc
    if net_weight <= ZERO or not ZERO < purity <= Decimal("100"):
        raise CollateralEconomicsError(
            f"Collateral {item.reference} has invalid weight or purity."
        )
    if principal <= ZERO or rate < ZERO:
        raise CollateralEconomicsError(
            f"Collateral {item.reference} requires positive principal and a non-negative rate."
        )
    calculated = None
    if metal_rate is not None:
        if metal_rate <= ZERO:
            raise CollateralEconomicsError(
                f"Collateral {item.reference} metal value rate must be positive.",
                reference=item.reference,
                field="metal",
            )
        calculated = calculated_metal_value(
            metal_rate, net_weight, purity, amount_quantum
        )
    selected = (
        _selected_value(
            item.reference,
            method=method,
            calculated=calculated,
            appraisal=appraisal,
        )
        if validate_valuation
        else None
    )
    maximum = (
        collateral_principal_limit(selected, maximum_ltv_ratio, amount_quantum)
        if selected is not None
        else None
    )
    if maximum is not None and principal > maximum:
        raise CollateralEconomicsError(
            f"Collateral {item.reference} allocation {principal} exceeds its maximum {maximum} at the configured LTV.",
            reference=item.reference,
            field="allocated_principal",
            eligible_value=selected,
        )
    monthly = (principal * rate / Decimal("100")).quantize(
        quantum, rounding=ROUND_HALF_UP
    )
    advance = (monthly * advance_interest_periods).quantize(
        quantum, rounding=ROUND_HALF_UP
    )
    return CollateralTrancheResult(
        reference=str(item.reference),
        metal=metal,
        allocated_principal=principal,
        monthly_interest_rate=rate,
        calculated_metal_value=calculated,
        latest_appraised_value=appraisal,
        selected_value=selected,
        maximum_principal=maximum,
        monthly_interest=monthly,
        advance_interest=advance,
    )


def _selected_value(reference, *, method, calculated, appraisal):
    required = []
    if method != ValuationMethod.LATEST_APPRAISAL and (
        calculated is None or calculated <= ZERO
    ):
        required.append("a usable metal valuation rate")
    if method != ValuationMethod.CALCULATED_METAL_VALUE and (
        appraisal is None or appraisal <= ZERO
    ):
        required.append("a staff appraisal")
    if required:
        raise CollateralEconomicsError(
            f"Collateral {reference} requires {' and '.join(required)} for the configured valuation method.",
            reference=reference,
            field=(
                "metal"
                if required[0] == "a usable metal valuation rate"
                else "latest_appraised_value"
            ),
        )
    return select_collateral_value(method, calculated=calculated, appraisal=appraisal)


def _calculate_fee(item, gross, quantum):
    try:
        kind = FeeCalculationType(item.calculation_type)
        value = Decimal(str(item.value))
    except (TypeError, ValueError) as exc:
        raise CollateralEconomicsError(f"Fee {item.code} is invalid.") from exc
    if (
        not str(item.code or "").strip()
        or not str(item.name or "").strip()
        or value < ZERO
    ):
        raise CollateralEconomicsError(
            "Fee code, name, and non-negative value are required."
        )
    amount = (
        value if kind == FeeCalculationType.FIXED else gross * value / Decimal("100")
    )
    return DisbursalFeeResult(
        code=str(item.code),
        name=str(item.name),
        amount=amount.quantize(quantum, rounding=ROUND_HALF_UP),
        deducted_at_disbursal=bool(item.deducted_at_disbursal),
    )


__all__ = [
    "CollateralEconomicsError",
    "CollateralTrancheInput",
    "CollateralTrancheResult",
    "DisbursalFeeInput",
    "DisbursalFeeResult",
    "FeeCalculationType",
    "PawnDisbursalEconomics",
    "calculate_pawn_disbursal_economics",
]
