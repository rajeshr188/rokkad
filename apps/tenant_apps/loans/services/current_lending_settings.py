"""Resolve and edit current defaults. The dated policy readers retain their contract."""

from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
from apps.tenant_apps.loans.domain.policies import (
    InterestMethod,
    PartialMonthMethod,
    ResolvedLoanPolicy,
    RoundingMethod,
    ValuationMethod,
)
from apps.tenant_apps.loans.models import (
    PawnLendingSettings,
    PawnLoanEconomicPolicy,
    PawnMetalInterestRatePolicy,
)
from .action_access import require_setup_administration
from .economic_policies import (
    PawnEconomicPolicyError,
    _current_rows,
    _require_scope_ids,
    resolve_pawn_loan_economic_policy,
    resolve_pawn_metal_interest_rate_policy,
)


def _choice_input(enum):
    return models.CharField(
        max_length=max(len(value) for value in enum),
        choices=[(value.value, value.value) for value in enum],
    )


POLICY_INPUTS = {
    "default_tenure_months": models.PositiveSmallIntegerField(),
    "valuation_method": _choice_input(ValuationMethod),
    "maximum_ltv_ratio": models.DecimalField(max_digits=7, decimal_places=6),
    "interest_method": _choice_input(InterestMethod),
    "minimum_first_month": models.BooleanField(),
    "partial_month_method": _choice_input(PartialMonthMethod),
    "partial_month_cutoff_days": models.PositiveSmallIntegerField(),
    "partial_month_lower_fraction": models.DecimalField(max_digits=5, decimal_places=4),
    "capitalization_interval_periods": models.PositiveSmallIntegerField(),
    "rounding_method": _choice_input(RoundingMethod),
    "currency_quantum": models.DecimalField(max_digits=8, decimal_places=4),
    "advance_interest_periods": models.PositiveSmallIntegerField(),
}
POLICY_FIELDS = tuple(POLICY_INPUTS)
RATE_FIELDS = {
    metal: f"{metal.lower()}_monthly_interest_rate"
    for metal in ("GOLD", "SILVER", "BRONZE")
}
SETTING_FIELDS = (*POLICY_FIELDS, *RATE_FIELDS.values())
RATE_INPUT = models.DecimalField(max_digits=9, decimal_places=6)


def _encode(values):
    return {
        key: str(value) if isinstance(value, Decimal) else value
        for key, value in values.items()
    }


def _clean_values(values):
    if not isinstance(values, dict) or values.keys() - set(SETTING_FIELDS) - {
        "interest_basis"
    }:
        raise ValidationError("Choose supported lending settings.")
    result = {}
    for name, value in values.items():
        if name == "interest_basis":
            if value not in ("ORIGINAL", "OUTSTANDING"):
                raise ValidationError("Choose a supported interest basis.")
            result[name] = value
            continue
        if value is None and name == "default_tenure_months":
            result[name] = None
            continue
        if value is None or value == "":
            continue
        field = POLICY_INPUTS.get(name, RATE_INPUT)
        value = field.clean(value, None)
        if name in RATE_FIELDS.values() and not 0 <= value <= 100:
            raise ValidationError({name: "Enter a rate between zero and 100 percent."})
        result[name] = value
    return result


def _validate_effective_policy(values):
    if any(name not in values for name in POLICY_FIELDS):
        raise ValidationError(
            "Complete the current lending defaults for this register."
        )
    tenure = values["default_tenure_months"]
    if tenure is not None and not 1 <= tenure <= 600:
        raise ValidationError({"default_tenure_months": "Enter 1 to 600 months."})
    if not 0 <= values["advance_interest_periods"] <= 12:
        raise ValidationError({"advance_interest_periods": "Enter 0 to 12 periods."})
    try:
        ResolvedLoanPolicy.from_values(values)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


@dataclass(frozen=True)
class CurrentLendingDefaults:
    values: dict
    sources: dict
    local_values: dict
    revision: str
    legacy_policy: PawnLoanEconomicPolicy | None
    legacy_rates: dict
    has_settings: bool
    parent_values: dict

    def require_policy(self):
        if any(name not in self.values for name in POLICY_FIELDS):
            raise PawnEconomicPolicyError(
                "Complete the current lending defaults for this register."
            )
        return self.values

    def monthly_rate(self, metal):
        name = RATE_FIELDS.get(str(metal))
        if name is None or name not in self.values:
            raise PawnEconomicPolicyError(
                f"Configure the {str(metal).title()} monthly interest rate for this register."
            )
        return self.values[name]


def resolve_current_lending_defaults(*, workspace_id, license_id=None, series_id=None):
    _require_scope_ids(
        workspace_id,
        license_id,
        series_id,
        series_error="Choose a register under this licence in the active Workspace.",
    )
    scopes = [(None, None)]
    scope_query = Q(license_id=None, series_id=None)
    if license_id is not None:
        scopes.append((license_id, None))
        scope_query |= Q(license_id=license_id, series_id=None)
    if series_id is not None:
        scopes.append((license_id, series_id))
        scope_query |= Q(license_id=license_id, series_id=series_id)

    settings = {
        (row.license_id, row.series_id): row
        for row in PawnLendingSettings.objects.filter(
            scope_query, workspace_id=workspace_id
        )
    }
    legacy_policies, rates_by_scope = {}, {}
    unconverted_scopes = Q()
    for scope_license, scope_series in scopes:
        if (scope_license, scope_series) not in settings:
            unconverted_scopes |= Q(license_id=scope_license, series_id=scope_series)
    if unconverted_scopes:
        day = timezone.localdate()
        for row in (
            _current_rows(PawnLoanEconomicPolicy, workspace_id, day)
            .filter(unconverted_scopes)
            .order_by("license_id", "series_id", "-effective_from", "-revision", "-pk")
            .distinct("license_id", "series_id")
        ):
            legacy_policies[row.license_id, row.series_id] = row
        selected_rates = (
            _current_rows(PawnMetalInterestRatePolicy, workspace_id, day)
            .filter(unconverted_scopes)
            .order_by(
                "license_id",
                "series_id",
                "metal",
                "-effective_from",
                "-revision",
                "-pk",
            )
            .distinct("license_id", "series_id", "metal")
        )
        # In-flight renewal reviews sign the resolved values in their original order.
        for row in sorted(
            selected_rates,
            key=lambda rate: (rate.effective_from, rate.revision, rate.pk),
            reverse=True,
        ):
            rates_by_scope.setdefault((row.license_id, row.series_id), {})[
                row.metal
            ] = row

    values, sources, legacy_rates = {}, {}, {}
    reviewed_scopes = []
    legacy_policy = None
    for scope in scopes:
        source = (
            "Register"
            if scope[1] is not None
            else "Licence" if scope[0] is not None else "Workspace"
        )
        row = settings.get(scope)
        local_values = {}
        if row is not None:
            local_values = _clean_values(row.overrides)
            if scope != (None, None) and "interest_basis" in local_values:
                raise ValidationError("Interest basis belongs to the Workspace.")
            for metal, name in RATE_FIELDS.items():
                if name in local_values:
                    legacy_rates.pop(metal, None)
        else:
            policy = legacy_policies.get(scope)
            if policy is not None:
                local_values.update(
                    {name: getattr(policy, name) for name in POLICY_FIELDS}
                )
                legacy_policy = policy
            for metal, rate in rates_by_scope.get(scope, {}).items():
                local_values[RATE_FIELDS[metal]] = rate.monthly_interest_rate
                legacy_rates[metal] = rate
        if scope == scopes[-1]:
            parent_values = values.copy()
        values.update(local_values)
        sources.update(dict.fromkeys(local_values, source))
        reviewed_scopes.append((scope, _encode(local_values)))

    local = settings.get(scopes[-1])
    revision = hashlib.sha256(
        json.dumps(
            [
                workspace_id,
                reviewed_scopes,
                local.updated_at.isoformat() if local else None,
            ],
            sort_keys=True,
        ).encode()
    ).hexdigest()
    return CurrentLendingDefaults(
        values,
        sources,
        local_values,
        revision,
        legacy_policy,
        legacy_rates,
        bool(settings),
        parent_values,
    )


def resolve_entry_current_defaults(*, as_of_date, current_settings, **scope):
    if current_settings:
        return resolve_current_lending_defaults(**scope)
    return None


def resolve_entry_lending_context(*, as_of_date, current_settings, **scope):
    """Return entry policy and a monthly-rate lookup for the same scope and date."""
    defaults = resolve_entry_current_defaults(
        as_of_date=as_of_date, current_settings=current_settings, **scope
    )
    if defaults is not None:
        return defaults.require_policy(), defaults.monthly_rate
    policy = resolve_pawn_loan_economic_policy(as_of_date=as_of_date, **scope)

    def monthly_rate(metal):
        return resolve_pawn_metal_interest_rate_policy(
            **scope, as_of_date=as_of_date, metal=metal
        ).monthly_interest_rate

    return {name: getattr(policy, name) for name in POLICY_FIELDS}, monthly_rate


def resolve_entry_lending_terms(*, as_of_date, current_settings, **scope):
    """Use current entry defaults for ordinary pledges and dated terms for legacy workflows."""
    terms, _ = resolve_entry_lending_context(
        as_of_date=as_of_date, current_settings=current_settings, **scope
    )
    return terms


@transaction.atomic
def save_current_lending_defaults(
    *, workspace, license_id, series_id, overrides, expected_revision, actor
):
    require_setup_administration(workspace.pk, actor)
    Company.objects.select_for_update(no_key=True).get(pk=workspace.pk)
    scope = dict(workspace_id=workspace.pk, license_id=license_id, series_id=series_id)
    before = resolve_current_lending_defaults(**scope)
    if before.revision != expected_revision:
        raise ValidationError(
            "Lending defaults changed. Reload this scope before saving."
        )
    values = _encode(_clean_values(overrides))
    if license_id is not None and "interest_basis" in values:
        raise ValidationError("Interest basis belongs to the Workspace.")
    if license_id is None and "interest_basis" in before.local_values:
        values.setdefault("interest_basis", before.local_values["interest_basis"])
    if license_id is None and (
        any(name not in values for name in POLICY_FIELDS)
        or not any(name in values for name in RATE_FIELDS.values())
    ):
        raise ValidationError(
            "Enter the Workspace calculation defaults and at least one monthly interest rate."
        )
    PawnLendingSettings.objects.update_or_create(
        **scope, defaults={"overrides": values, "updated_by": actor}
    )
    result = resolve_current_lending_defaults(**scope)
    _validate_effective_policy(result.values)
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=workspace,
        description="Saved current lending defaults.",
        data={**scope, "before": _encode(before.local_values), "after": values},
    )
    return result
