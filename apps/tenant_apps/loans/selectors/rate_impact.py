"""Read-only LTV comparison for active loans with an accepted current balance."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from functools import cache

from django.db.models import Prefetch
from django.utils import timezone

from apps.tenant_apps.loans.domain import ValuationMethod
from apps.tenant_apps.loans.domain.ltv import calculate_ltv_ratio
from apps.tenant_apps.loans.domain.risk import (
    monitoring_custody_eligible,
    monitoring_ltv_flag,
)
from apps.tenant_apps.loans.domain.valuation_freshness import evidence_freshness
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    current_tenant_workspace_id,
)
from apps.tenant_apps.rates.facade import (
    COMMODITY_TO_RATE_METAL,
    get_current_workspace_quotes,
)

from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_verifications,
)

from .collateral_valuation import calculated_monitoring_metal_value
from .monitoring_inputs import effective_monitoring_basis
from .monitoring_policy import LoanRiskAssessmentError, resolve_monitoring_policy

BANDS = (None, "LTV_WARNING", "LTV_BREACH", "LTV_CRITICAL")
BAND_LABELS = ("Below warning", "Warning", "Breach", "Critical")


@dataclass(frozen=True)
class RateImpactRow:
    loan_id: int
    loan_number: str
    exposure: Decimal
    current_value: Decimal
    trial_value: Decimal
    current_ltv: Decimal
    trial_ltv: Decimal
    current_band: int
    trial_band: int
    principal: Decimal
    borrower: str

    @property
    def shortfall(self):
        return max(self.exposure - self.trial_value, Decimal(0))

    @property
    def current_band_label(self):
        return BAND_LABELS[self.current_band]

    @property
    def trial_band_label(self):
        return BAND_LABELS[self.trial_band]

    @property
    def movement(self):
        if self.trial_band > self.current_band:
            return "higher"
        if self.trial_band < self.current_band:
            return "lower"
        return ""


@dataclass(frozen=True)
class RateImpact:
    quotes: dict
    as_of: datetime
    rows: list[RateImpactRow]
    appraisal_count: int
    unavailable_count: int
    excluded_principal: Decimal
    unknown_principal_count: int
    settled_count: int
    stale_count: int
    excluded_due: Decimal
    custody_count: int
    custody_due: Decimal
    trial_rates: dict
    interest_review_count: int

    def comparison(self, *, trial):
        collateral = sum(
            row.trial_value if trial else row.current_value for row in self.rows
        )
        affected = [
            row
            for row in self.rows
            if row.exposure > (row.trial_value if trial else row.current_value)
        ]
        return dict(
            basis="Trial" if trial else "Latest",
            collateral=collateral,
            principal_ltv=calculate_ltv_ratio(
                sum(row.principal for row in self.rows), collateral
            ),
            due_ltv=self.trial_ltv if trial else self.current_ltv,
            affected=len(affected),
            affected_principal=sum(row.principal for row in affected),
            deficit=sum(
                row.exposure - (row.trial_value if trial else row.current_value)
                for row in affected
            ),
        )

    @property
    def known_due(self):
        return self.excluded_due + sum(row.exposure for row in self.rows)

    @property
    def current_ltv(self):
        return calculate_ltv_ratio(
            sum(row.exposure for row in self.rows),
            sum(row.current_value for row in self.rows),
        )

    @property
    def trial_ltv(self):
        return calculate_ltv_ratio(
            sum(row.exposure for row in self.rows),
            sum(row.trial_value for row in self.rows),
        )


def get_live_rate_impact(*, trial_rates, decline=None, metal=None):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Live rate impact requires a Workspace context.")
    now = timezone.now()
    today = timezone.localdate(now)
    quotes = get_current_workspace_quotes(as_of=now)
    if decline:
        trial_rates = {
            code: max(
                Decimal("0.01"),
                (quotes[name].buying_rate * (100 - int(decline)) / 100).quantize(
                    Decimal("0.01")
                ),
            )
            for code, name in COMMODITY_TO_RATE_METAL.items()
            if code in ("GOLD", "SILVER")
            and name in quotes
            and quotes[name]
            and (not metal or metal == code)
        }
    items = PawnCollateralItem.objects.filter(workspace_id=workspace_id).only(
        "loan_id",
        "metal",
        "net_weight",
        "purity_percentage",
        "custody_state",
    )
    loans = (
        PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE")
        .select_related("current_balance", "policy_snapshot", "borrower")
        .only(
            "borrower__display_name",
            "loan_number",
            "license_id",
            "loan_date",
            "current_balance__source",
            "current_balance__interest_review_required",
            "current_balance__position_date",
            "current_balance__principal_outstanding",
            "current_balance__interest_outstanding",
            "current_balance__fees_outstanding",
            "policy_snapshot__valuation_method",
            "policy_snapshot__currency_quantum",
        )
        .prefetch_related(
            Prefetch("collateral_items", queryset=items, to_attr="impact_items")
        )
        .order_by("pk")
    )

    @cache
    def scope(license_id):
        try:
            policy = resolve_monitoring_policy(
                workspace_id=workspace_id, license_id=license_id, as_of_date=today
            )
        except LoanRiskAssessmentError:
            return None, {}, set()
        usable_rates = {}
        stale_metals = set()
        for metal, name in COMMODITY_TO_RATE_METAL.items():
            quote = quotes.get(name)
            if not quote:
                continue
            status, _ = evidence_freshness(
                value=quote.buying_rate,
                effective_date=timezone.localdate(quote.effective_at),
                as_of_date=today,
                maximum_age_days=policy.rate_freshness_days,
            )
            if status == "CURRENT":
                usable_rates[metal] = quote.buying_rate
            elif status == "STALE":
                stale_metals.add(metal)
        return policy, usable_rates, stale_metals

    rows = []
    stale_count = appraisal_count = unavailable_count = settled_count = (
        unknown_principal_count
    ) = 0
    excluded_principal = Decimal("0")
    excluded_due = custody_due = Decimal("0")
    custody_count = interest_review_count = 0
    blocked = set(
        unresolved_verifications()
        .filter(session__workspace_id=workspace_id)
        .values_list("collateral_item_id", flat=True)
    )
    for loan in loans.iterator(chunk_size=500):
        balance = PawnLoanCurrentBalance.accepted_for(loan)
        known = balance is not None and balance.position_date <= today
        disputed = known and balance.interest_review_required
        if disputed:
            interest_review_count += 1
        if known and not disputed and balance.total_due == 0:
            settled_count += 1
            continue
        if known:
            excluded_principal += balance.principal_outstanding
            if not disputed:
                excluded_due += balance.total_due
        else:
            unknown_principal_count += 1
        if any(item.pk in blocked for item in loan.impact_items):
            unavailable_count += 1
            custody_count += 1
            if known and not disputed:
                custody_due += balance.total_due
            continue
        if disputed:
            unavailable_count += 1
            continue
        policy, rates, stale_metals = scope(loan.license_id)
        saved = loan.policy_snapshot
        saved_method = saved.valuation_method if saved else ""
        basis = effective_monitoring_basis(
            policy, saved_method=saved_method, has_current_balance=balance is not None
        )
        method = saved_method if basis == "ORIGINAL_AGREEMENT" else basis
        if policy and method in (
            ValuationMethod.LATEST_APPRAISAL,
            ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
        ):
            appraisal_count += 1
            continue
        if (
            not known
            or not loan.loan_date
            or not policy
            or method != ValuationMethod.CALCULATED_METAL_VALUE
            or not loan.impact_items
            or any(
                not monitoring_custody_eligible(item.custody_state, policy)
                or item.net_weight is None
                or item.purity_percentage is None
                or item.metal not in rates
                for item in loan.impact_items
            )
        ):
            if any(item.metal in stale_metals for item in loan.impact_items):
                stale_count += 1
            unavailable_count += 1
            continue
        quantum = saved.currency_quantum.normalize() if saved else Decimal("0.01")
        current_value = trial_value = Decimal(0)
        for item in loan.impact_items:
            rate = rates[item.metal]
            current = calculated_monitoring_metal_value(item, rate, quantum)
            trial_rate = trial_rates.get(item.metal, rate)
            current_value += current
            trial_value += (
                current
                if trial_rate == rate
                else calculated_monitoring_metal_value(item, trial_rate, quantum)
            )
        exposure = balance.total_due
        current_ltv = calculate_ltv_ratio(exposure, current_value)
        trial_ltv = calculate_ltv_ratio(exposure, trial_value)
        if current_ltv is None or trial_ltv is None:
            unavailable_count += 1
            continue
        excluded_principal -= balance.principal_outstanding
        excluded_due -= exposure
        rows.append(
            RateImpactRow(
                loan.pk,
                loan.loan_number,
                exposure,
                current_value,
                trial_value,
                current_ltv,
                trial_ltv,
                BANDS.index(monitoring_ltv_flag(current_ltv, policy)),
                BANDS.index(monitoring_ltv_flag(trial_ltv, policy)),
                balance.principal_outstanding,
                loan.borrower.display_name,
            )
        )
    rows.sort(key=lambda row: (-row.trial_ltv, row.loan_id))
    return RateImpact(
        quotes,
        now,
        rows,
        appraisal_count,
        unavailable_count,
        excluded_principal,
        unknown_principal_count,
        settled_count,
        stale_count,
        excluded_due,
        custody_count,
        custody_due,
        trial_rates,
        interest_review_count,
    )
