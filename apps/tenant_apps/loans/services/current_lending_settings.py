"""Resolve and edit current defaults. The dated policy readers retain their contract."""

from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
from apps.tenant_apps.loans.models import (
    LoanSeries,
    PawnLendingSettings,
    PawnLoanEconomicPolicy,
    PawnMetalInterestRatePolicy,
)
from .action_access import require_setup_administration
from .economic_policies import (
    PawnEconomicPolicyError,
    _current_rows,
    _require_scope_ids,
)


POLICY_FIELDS = (
    "default_tenure_months",
    "valuation_method",
    "maximum_ltv_ratio",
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
RATE_FIELDS = {
    metal: f"{metal.lower()}_monthly_interest_rate"
    for metal in ("GOLD", "SILVER", "BRONZE")
}
SETTING_FIELDS = (*POLICY_FIELDS, *RATE_FIELDS.values())


def _encode(values):
    return {
        key: str(value) if isinstance(value, Decimal) else value
        for key, value in values.items()
    }


def _clean_values(values):
    if not isinstance(values, dict) or values.keys() - set(SETTING_FIELDS):
        raise ValidationError("Choose supported lending settings.")
    result = {}
    for name, value in values.items():
        if value is None or value == "":
            continue
        field = (
            PawnLoanEconomicPolicy._meta.get_field(name)
            if name in POLICY_FIELDS
            else PawnMetalInterestRatePolicy._meta.get_field("monthly_interest_rate")
        )
        value = field.clean(value, None)
        if name in RATE_FIELDS.values() and not 0 <= value <= 100:
            raise ValidationError({name: "Enter a rate between zero and 100 percent."})
        result[name] = value
    return result


@dataclass(frozen=True)
class CurrentLendingDefaults:
    values: dict
    sources: dict
    local_values: dict
    revision: str
    legacy_policy: PawnLoanEconomicPolicy | None
    legacy_rates: dict
    has_settings: bool

    def policy(self):
        if any(name not in self.values for name in POLICY_FIELDS):
            raise PawnEconomicPolicyError(
                "Complete the current lending defaults for this register."
            )
        if not self.has_settings:
            return self.legacy_policy
        return PawnLoanEconomicPolicy(
            **{name: self.values[name] for name in POLICY_FIELDS}
        )

    def rate(self, metal):
        name = RATE_FIELDS.get(str(metal))
        if name is None or name not in self.values:
            raise PawnEconomicPolicyError(
                f"Configure the {str(metal).title()} monthly interest rate for this register."
            )
        if metal in self.legacy_rates:
            return self.legacy_rates[metal]
        return PawnMetalInterestRatePolicy(
            metal=metal, monthly_interest_rate=self.values[name]
        )


def resolve_current_lending_defaults(*, workspace_id, license_id=None, series_id=None):
    _require_scope_ids(workspace_id, license_id)
    if (
        series_id is not None
        and not LoanSeries.objects.filter(
            pk=series_id,
            workspace_id=workspace_id,
            license_id=license_id,
        ).exists()
    ):
        raise PawnEconomicPolicyError(
            "Choose a register under this licence in the active Workspace."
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
    day = timezone.localdate()
    legacy_policies, rates_by_scope = {}, {}
    for row in (
        _current_rows(PawnLoanEconomicPolicy, workspace_id, day)
        .filter(scope_query)
        .order_by("-effective_from", "-revision", "-pk")
    ):
        legacy_policies.setdefault((row.license_id, row.series_id), row)
    for row in (
        _current_rows(PawnMetalInterestRatePolicy, workspace_id, day)
        .filter(scope_query)
        .order_by("-effective_from", "-revision", "-pk")
    ):
        rates_by_scope.setdefault((row.license_id, row.series_id), {}).setdefault(
            row.metal, row
        )

    values, sources, legacy_rates = {}, {}, {}
    legacy_policy = None
    for scope in scopes:
        source = (
            "Register"
            if scope[1] is not None
            else "Licence"
            if scope[0] is not None
            else "Workspace"
        )
        row = settings.get(scope)
        local_values = {}
        if row is not None:
            local_values = _clean_values(row.overrides)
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
        values.update(local_values)
        sources.update(dict.fromkeys(local_values, source))

    local = settings.get(scopes[-1])
    revision = hashlib.sha256(
        json.dumps(
            [
                workspace_id,
                scopes[-1],
                _encode(local_values),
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
    )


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
    policy = result.policy()
    policy.workspace = workspace
    policy.full_clean(exclude={"revision", "effective_from"}, validate_unique=False)
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=workspace,
        description="Saved current lending defaults.",
        data={**scope, "before": _encode(before.local_values), "after": values},
    )
    return result
