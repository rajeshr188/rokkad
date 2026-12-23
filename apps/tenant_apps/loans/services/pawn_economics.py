"""Shared policy, valuation, and LTV resolution for PawnLoan workflows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_UP

from django.utils import timezone
from apps.tenant_apps.loans.domain.collateral_economics import (
    collateral_principal_limit,
)

from apps.tenant_apps.loans.domain import (
    CollateralTrancheInput,
    PawnDisbursalEconomics,
    ValuationMethod,
    calculate_pawn_disbursal_economics,
)
from apps.tenant_apps.loans.models import (
    PawnLoanEconomicPolicy,
    PawnLoanFeePolicy,
    PawnMetalInterestRatePolicy,
)
from apps.tenant_apps.loans.services.economic_policies import (
    PawnEconomicPolicyError,
    disbursal_fee_inputs,
    resolve_pawn_loan_economic_policy,
    resolve_pawn_loan_fee_policies,
    resolve_pawn_metal_interest_rate_policy,
)
from .current_lending_settings import POLICY_FIELDS, resolve_entry_current_defaults
from apps.tenant_apps.loans.selectors.origination_rates import (
    get_origination_quote_rows,
    require_fresh_quotes,
    require_current_origination_date,
)
from .origination_settings import maximum_quote_age_days


@dataclass(frozen=True)
class ResolvedPawnDraftEconomics:
    economics: PawnDisbursalEconomics
    economic_policy: PawnLoanEconomicPolicy | None
    policy_terms: dict
    rate_policies: tuple[PawnMetalInterestRatePolicy | None, ...]
    fee_policies: tuple[PawnLoanFeePolicy, ...]
    valuation_quotes: dict
    evaluated_at: datetime
    maximum_quote_age_days: int | None = None
    effective_ltv_ratio: Decimal | None = None
    confirmed_ltv_exception: bool = False
    current_settings_values: dict | None = None

    @property
    def metal_sensitivity(self):
        values = [row.calculated_metal_value for row in self.economics.tranches]
        if not values or any(value is None or value <= 0 for value in values):
            return None
        metal = sum(values)
        principal = self.economics.gross_principal
        return {
            "value": metal,
            "percentage": principal * 100 / metal,
            "margin": metal - principal,
            "stressed_margin": metal * Decimal("0.85") - principal,
        }


def resolve_pawn_draft_economics(
    *,
    workspace_id: int,
    license_id: int,
    as_of_date: date,
    collateral,
    require_fresh_rates=False,
    series_id: int | None = None,
    historical_context=None,
    ltv_override_ratio=None,
    ltv_override_reason="",
    for_preparation=False,
    confirm_ltv_exception=False,
    current_settings=False,
) -> ResolvedPawnDraftEconomics:
    collateral = tuple(collateral)
    defaults = None
    current_terms = None
    if historical_context is None:
        defaults = resolve_entry_current_defaults(
            workspace_id=workspace_id,
            license_id=license_id,
            series_id=series_id,
            as_of_date=as_of_date,
            current_settings=current_settings,
        )
    if historical_context is not None:
        from .historical_origination import historical_policies

        policy, historical_rates, historical_fees = historical_policies(
            historical_context, collateral, license_id=license_id, series_id=series_id
        )
    elif defaults is not None:
        current_terms = defaults.require_policy()
        policy = None if defaults.has_settings else defaults.legacy_policy
    else:
        policy = resolve_pawn_loan_economic_policy(
            series_id=series_id,
            workspace_id=workspace_id,
            license_id=license_id,
            as_of_date=as_of_date,
        )
    policy_terms = (
        {name: current_terms[name] for name in POLICY_FIELDS}
        if current_terms is not None
        else {name: getattr(policy, name) for name in POLICY_FIELDS}
    )
    if defaults is not None and policy_terms["interest_method"] == "SIMPLE":
        policy_terms["interest_basis"] = defaults.values.get(
            "interest_basis", "OUTSTANDING"
        )
    from .ltv_exceptions import effective_ltv

    if historical_context is not None and ltv_override_ratio is not None:
        basis = historical_context.get("approval")
        evidence = basis.payload.get("collateral_economics", {}) if basis else {}
        from .ltv_exceptions import validate_evidence

        validate_evidence(evidence)
        exception = evidence.get("ltv_exception", {})
        if (
            not exception
            or Decimal(exception["approved_ltv_ratio"]) != ltv_override_ratio
            or exception["reason"] != ltv_override_reason
        ):
            raise ValueError(
                "An earlier payout needs the same genuine prior approved LTV exception; a new proposal cannot authorize historical lending."
            )
    applied_ltv = effective_ltv(
        policy_terms["maximum_ltv_ratio"], ltv_override_ratio, ltv_override_reason
    )
    needs_metal_value = policy_terms["valuation_method"] in {
        ValuationMethod.CALCULATED_METAL_VALUE.value,
        ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL.value,
    }
    evaluated_at = timezone.now()
    quote_age = (
        maximum_quote_age_days(workspace_id)
        if historical_context is None and needs_metal_value
        else None
    )
    if require_fresh_rates and needs_metal_value and historical_context is None:
        # Reject the date before looking up quotes at that date. Today's newly
        # entered quote cannot repair a review that still selects yesterday.
        require_current_origination_date(as_of_date, at=evaluated_at)
    quote_rows = (
        get_origination_quote_rows(
            workspace_id=workspace_id,
            loan_date=as_of_date,
            metals=tuple(
                str(getattr(item.metal, "value", item.metal)).upper()
                for item in collateral
            ),
            at=evaluated_at,
            maximum_age_days=quote_age,
        )
        if needs_metal_value and historical_context is None
        else []
    )
    if require_fresh_rates and historical_context is None:
        require_fresh_quotes(quote_rows)
    valuation_rates = {
        row["metal"]: row["rate"].buying_rate if row["usable"] else None
        for row in quote_rows
    }
    valuation_quotes = {row["metal"]: row["evidence"] for row in quote_rows}
    if historical_context is not None:
        from .historical_origination import historical_quotes

        valuation_quotes = historical_quotes(
            historical_context,
            method=policy_terms["valuation_method"],
            metals=tuple(
                str(getattr(item.metal, "value", item.metal)).upper()
                for item in collateral
            ),
        )
        valuation_rates = {
            metal: Decimal(row["buying_rate"])
            for metal, row in valuation_quotes.items()
        }
    rate_policies = []
    rates_by_metal = {}
    tranches = []
    for index, item in enumerate(collateral, start=1):
        metal_key = str(getattr(item.metal, "value", item.metal)).upper()
        if historical_context is not None:
            rate_policy = historical_rates[index - 1]
            monthly_rate = rate_policy.monthly_interest_rate
        elif defaults is not None:
            monthly_rate = defaults.monthly_rate(metal_key)
            rate_policy = defaults.legacy_rates.get(metal_key)
        else:
            if metal_key not in rates_by_metal:
                rates_by_metal[metal_key] = resolve_pawn_metal_interest_rate_policy(
                    series_id=series_id,
                    workspace_id=workspace_id,
                    license_id=license_id,
                    metal=item.metal,
                    as_of_date=as_of_date,
                )
            rate_policy = rates_by_metal[metal_key]
            monthly_rate = rate_policy.monthly_interest_rate
        rate_policies.append(rate_policy)
        override = getattr(item, "interest_rate_override", None)
        if (
            override is not None
            and not getattr(item, "interest_override_reason", "").strip()
        ):
            raise ValueError("An interest override requires a reason.")
        metal_rate = None
        if needs_metal_value:
            metal_rate = valuation_rates[metal_key]
        tranches.append(
            CollateralTrancheInput(
                reference=str(index),
                metal=item.metal,
                net_weight=item.net_weight,
                purity_percentage=item.purity_percentage,
                allocated_principal=item.allocated_principal,
                monthly_interest_rate=(monthly_rate if override is None else override),
                metal_rate_per_unit=metal_rate,
                latest_appraised_value=item.latest_appraised_value,
            )
        )
    fee_policies = (
        historical_fees
        if historical_context is not None
        else resolve_pawn_loan_fee_policies(
            workspace_id=workspace_id,
            license_id=license_id,
            as_of_date=as_of_date,
        )
    )
    terms = dict(
        valuation_method=policy_terms["valuation_method"],
        advance_interest_periods=policy_terms["advance_interest_periods"],
        fees=disbursal_fee_inputs(fee_policies),
        currency_quantum=policy_terms["currency_quantum"],
        interest_policy_version=2,
        validate_valuation=not for_preparation,
        precise_effective_rate=current_settings,
    )
    if confirm_ltv_exception:
        # Keep the existing 100% ceiling and calculate the smallest stored
        # ratio that supports every item, using the model's six decimal places.
        evaluated = calculate_pawn_disbursal_economics(
            tranches, maximum_ltv_ratio=Decimal("1"), **terms
        )
        if any(
            item.allocated_principal
            > collateral_principal_limit(
                item.selected_value, applied_ltv, policy_terms["currency_quantum"]
            )
            for item in evaluated.tranches
        ):
            applied_ltv = max(
                item.allocated_principal / item.selected_value
                for item in evaluated.tranches
            ).quantize(Decimal("0.000001"), rounding=ROUND_UP)
        else:
            confirm_ltv_exception = False
    economics = calculate_pawn_disbursal_economics(
        tranches, maximum_ltv_ratio=applied_ltv, **terms
    )
    return ResolvedPawnDraftEconomics(
        economics=economics,
        economic_policy=policy,
        policy_terms=policy_terms,
        rate_policies=tuple(rate_policies),
        fee_policies=fee_policies,
        valuation_quotes=valuation_quotes,
        evaluated_at=evaluated_at,
        maximum_quote_age_days=quote_age,
        effective_ltv_ratio=applied_ltv,
        confirmed_ltv_exception=confirm_ltv_exception,
        current_settings_values=(
            defaults.values if defaults is not None and defaults.has_settings else None
        ),
    )


__all__ = ["ResolvedPawnDraftEconomics", "resolve_pawn_draft_economics"]
