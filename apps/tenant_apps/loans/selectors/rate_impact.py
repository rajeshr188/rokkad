"""Read-only LTV comparison for active loans with an accepted current balance."""

from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from collections import defaultdict
from functools import cache, lru_cache
from itertools import groupby

from django.db.models import Exists, F, OuterRef
from django.utils import timezone

from apps.tenant_apps.loans.domain import ValuationMethod
from apps.tenant_apps.loans.domain.ltv import calculate_ltv_ratio
from apps.tenant_apps.loans.domain.risk import (
    monitoring_custody_eligible,
    monitoring_ltv_flag,
    monitoring_maturity_flag,
    monitoring_performance,
)
from apps.tenant_apps.loans.domain.valuation_freshness import evidence_freshness
from apps.tenant_apps.loans.models import (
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

from .current_position import accepted_maturity_and_dpd
from .collateral_valuation import calculated_monitoring_metal_value
from .monitoring_inputs import effective_monitoring_basis
from .monitoring_policy import (
    LoanRiskAssessmentError,
    choose_policy,
    effective_policies,
)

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


def _facts(loans, workspace_id, *, include_names):
    # A single PostgreSQL statement covers the balance, item set and holds.
    # Filter loan IDs separately so a search on one metal cannot omit another.
    held = unresolved_verifications().filter(
        workspace_id=workspace_id, collateral_item_id=OuterRef("collateral_items__pk")
    )
    fields = ["loan_number", "borrower__display_name"] if include_names else []
    rows = (
        PawnLoan.objects.filter(
            workspace_id=workspace_id,
            state="ACTIVE",
            pk__in=loans.order_by().values("pk"),
        )
        .order_by("pk")
        .annotate(
            total_due=F("current_balance__principal_outstanding")
            + F("current_balance__interest_outstanding")
            + F("current_balance__fees_outstanding"),
            metal=F("collateral_items__metal"),
            net_weight=F("collateral_items__net_weight"),
            purity_percentage=F("collateral_items__purity_percentage"),
            custody_state=F("collateral_items__custody_state"),
            blocked=Exists(held),
        )
        .values_list(
            "pk",
            "borrower_id",
            "license_id",
            "series_id",
            "loan_date",
            "tenure_months",
            "current_balance__workspace_id",
            "current_balance__source",
            "current_balance__position_date",
            "current_balance__interest_review_required",
            "current_balance__principal_outstanding",
            "current_balance__fees_outstanding",
            "policy_snapshot__valuation_method",
            "policy_snapshot__currency_quantum",
            "policy_snapshot__maximum_ltv_ratio",
            "collateral_items__workspace_id",
            *fields,
            "total_due",
            "metal",
            "net_weight",
            "purity_percentage",
            "custody_state",
            "blocked",
            named=True,
        )
    )
    for _, group in groupby(rows.iterator(chunk_size=1000), key=lambda row: row.pk):
        items = tuple(group)
        yield items[0], items


def _policies(workspace_id, today):
    return list(
        effective_policies(workspace_id, today).order_by(
            "license_id", "-version", "-effective_from"
        )
    )


def get_live_rate_impact(*, trial_rates, decline=None, metal=None):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Live rate impact requires a Workspace context.")
    loans = PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE")
    return _read(loans, workspace_id, trial_rates, decline, metal)


@dataclass(frozen=True, slots=True)
class LoanCoverage:
    borrower_id: int
    ltv: Decimal | None = None
    exposure: Decimal | None = None
    collateral: Decimal | None = None
    ltv_flag: str | None = None
    valuation_method: str = "Calculated metal value"
    projected_interest: Decimal = Decimal(0)
    economic_exposure: Decimal | None = None
    transaction_complete: bool | None = None
    book_review_status: str | None = None
    days_past_due: int | None = None
    performance_class: str | None = None
    fees: Decimal | None = None
    series_id: int | None = None
    recorded_due: Decimal | None = None
    maturity_flag: str | None = None
    open_debt: bool = False
    dpd_flag: str | None = None
    reference_ltv: Decimal | None = None

    @property
    def warning(self):
        return self.ltv_flag is not None

    @property
    def measured(self):
        return bool(self.maturity_flag or self.dpd_flag or self.warning)

    @property
    def flags(self):
        if self.days_past_due is None:
            return ()
        coverage = self.ltv_flag if self.ltv is not None else "VALUATION_UNKNOWN"
        return tuple(
            flag for flag in (self.maturity_flag, self.dpd_flag, coverage) if flag
        )

    @property
    def non_performing(self):
        if self.performance_class == "SUBSTANDARD":
            return True
        if self.collateral is None or self.exposure is None or self.fees is None:
            return None
        return self.collateral < self.exposure - self.fees


def get_loan_coverage(loans, *, workspace_id, today):
    """Calculate coverage from current evidence in every cohort."""
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("LTV requires the active Workspace.")
    readings, _ = _read(loans, workspace_id, {}, coverage_day=today)
    return readings


def projected_positions(loans, *, today):
    """Return scoped live positions including historical and appraisal loans."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Performance requires the active Workspace.")
    readings, compatibility = _read(
        loans, workspace_id, {}, coverage_day=today, with_performance=True
    )
    return readings, compatibility


def _include_individual(readings, compatibility, today, workspace_id):
    from .live_risk import individual_position

    for pk in compatibility:
        try:
            position, collateral, assessment = individual_position(pk, today)
        except ValueError:
            continue
        if position.workspace_id != workspace_id or position.state != "ACTIVE":
            continue
        flags = assessment.flags
        coverage = (
            position.financial_inputs.transaction_coverage
            if position.financial_inputs is not None
            else None
        )
        readings[pk] = replace(
            readings[pk],
            series_id=position.loan.series_id,
            valuation_method=collateral.valuation_method_label,
            economic_exposure=position.total_economic_exposure,
            projected_interest=position.projected_interest,
            transaction_complete=coverage.complete if coverage is not None else None,
            book_review_status=(
                coverage.book_review.status
                if coverage is not None and coverage.book_review.complete
                else None
            ),
            recorded_due=position.recorded_total_due,
            open_debt=position.recorded_total_due > 0,
            exposure=position.exposure.ltv_exposure_basis,
            collateral=(
                collateral.eligible_collateral_value
                if collateral.ltv.ltv_ratio is not None
                else None
            ),
            ltv=collateral.ltv.ltv_ratio,
            reference_ltv=collateral.ltv.allowed_ltv_ratio,
            fees=position.fees_outstanding,
            days_past_due=position.days_past_due,
            performance_class=assessment.performance_class,
            maturity_flag=next((f for f in flags if "MATURITY" in f), None),
            dpd_flag=next(
                (f for f in flags if f in ("DPD_SUBSTANDARD", "PAYMENT_OVERDUE")), None
            ),
            ltv_flag=next((f for f in flags if f in BANDS[1:]), None),
        )
    compatibility.clear()


def _read(
    loans,
    workspace_id,
    trial_rates,
    decline=None,
    metal=None,
    *,
    coverage_day=None,
    with_performance=False,
):
    # Quotes and policy versions are immutable. Recheck their identities around
    # the joined read, including scheduled prices becoming effective mid-read.
    for _ in range(2):
        now = timezone.now()
        today = timezone.localdate(now)
        quotes = get_current_workspace_quotes(as_of=now)
        policies = _policies(workspace_id, today)
        result = _calculate(
            loans,
            workspace_id,
            now,
            today,
            quotes,
            policies,
            trial_rates,
            decline,
            metal,
            coverage_day,
            with_performance,
        )
        if coverage_day is not None:
            _include_individual(*result, coverage_day, workspace_id)
        if policies != _policies(workspace_id, today):
            continue
        finished = timezone.now()
        if today == timezone.localdate(
            finished
        ) and quotes == get_current_workspace_quotes(as_of=finished):
            return result
    if coverage_day is not None:
        # Retain the active count. A changing quote must never present a
        # borrower as debt-free or substitute an older snapshot.
        readings, _ = result
        return {
            pk: LoanCoverage(row.borrower_id) for pk, row in readings.items()
        }, set()
    raise LoanRiskAssessmentError(
        "Prices or policy changed during comparison. Please retry."
    )


def _metal_values(loan, items, rates, trial_rates):
    quantum = (
        loan.policy_snapshot__currency_quantum.normalize()
        if loan.policy_snapshot__currency_quantum is not None
        else Decimal("0.01")
    )
    current_value = trial_value = Decimal(0)
    for item in items:
        rate = rates[item.metal]
        current = calculated_monitoring_metal_value(item, rate, quantum)
        current_value += current
        if not trial_rates:
            continue
        trial_rate = trial_rates.get(item.metal, rate)
        trial_value += (
            current
            if trial_rate == rate
            else calculated_monitoring_metal_value(item, trial_rate, quantum)
        )
    return current_value, trial_value if trial_rates else current_value


def _calculate(
    loans,
    workspace_id,
    now,
    today,
    quotes,
    policies,
    trial_rates,
    decline,
    metal,
    coverage_day,
    with_performance,
):
    by_scope = defaultdict(list)
    for policy in policies:
        by_scope[policy.license_id].append(policy)
    readings, compatibility = {}, set()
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

    # A book shares many origination dates and tenures. Retain only a
    # bounded set of pure calculations for this one read.
    maturity_and_dpd = lru_cache(maxsize=512)(accepted_maturity_and_dpd)

    @cache
    def scope(license_id):
        try:
            policy = choose_policy(license_id, by_scope.__getitem__)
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
                effective_date=timezone.localtime(quote.effective_at).date(),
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
    for loan, items in _facts(loans, workspace_id, include_names=coverage_day is None):
        accepted = (
            loan.current_balance__source == PawnLoanCurrentBalance.Source.CURRENT_STATE
        )
        known = (
            accepted
            and loan.current_balance__workspace_id == workspace_id
            and loan.current_balance__position_date <= today
        )
        disputed = known and loan.current_balance__interest_review_required
        if coverage_day is not None:
            # Build one immutable reading once both performance and collateral
            # are known. A blocked item still leaves its accepted debt visible.
            position = {}
            if with_performance:
                position.update(
                    series_id=loan.series_id,
                    recorded_due=loan.total_due if known and not disputed else None,
                    open_debt=known and loan.total_due > 0,
                )
            if coverage_day != today or not accepted:
                readings[loan.pk] = LoanCoverage(loan.borrower_id, **position)
                if coverage_day == today:
                    compatibility.add(loan.pk)
                continue
        else:
            if disputed:
                interest_review_count += 1
            if known and not disputed and loan.total_due == 0:
                settled_count += 1
                continue
            if known:
                excluded_principal += loan.current_balance__principal_outstanding
                if not disputed:
                    excluded_due += loan.total_due
            else:
                unknown_principal_count += 1
        policy, rates, stale_metals = scope(loan.license_id)
        saved_method = loan.policy_snapshot__valuation_method or ""
        basis = effective_monitoring_basis(
            policy, saved_method=saved_method, has_current_balance=accepted
        )
        method = saved_method if basis == "ORIGINAL_AGREEMENT" else basis
        appraisal = policy and method in (
            ValuationMethod.LATEST_APPRAISAL,
            ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
        )
        if coverage_day is not None and known and not disputed and policy:
            if appraisal:
                compatibility.add(loan.pk)
            elif (
                with_performance
                and method == ValuationMethod.CALCULATED_METAL_VALUE
                and loan.loan_date
                and loan.tenure_months
                and items[0].collateral_items__workspace_id == workspace_id
            ):
                # A hold or stale quote cannot erase a known overdue obligation.
                maturity, dpd = maturity_and_dpd(
                    loan.loan_date, loan.tenure_months, loan.total_due, today
                )
                performance, dpd_flag = monitoring_performance(dpd, policy)
                position.update(
                    dpd_flag=dpd_flag,
                    reference_ltv=loan.policy_snapshot__maximum_ltv_ratio,
                    maturity_flag=monitoring_maturity_flag(
                        (maturity - today).days, policy
                    ),
                    days_past_due=dpd,
                    performance_class=performance,
                    fees=loan.current_balance__fees_outstanding,
                )
        if any(item.blocked for item in items):
            unavailable_count += 1
            custody_count += 1
            if known and not disputed:
                custody_due += loan.total_due
        elif disputed:
            unavailable_count += 1
        elif appraisal:
            appraisal_count += 1
        elif (
            not known
            or not loan.loan_date
            or not policy
            or method != ValuationMethod.CALCULATED_METAL_VALUE
            or not loan.tenure_months
            or any(
                item.collateral_items__workspace_id != workspace_id
                or not monitoring_custody_eligible(item.custody_state, policy)
                or item.net_weight is None
                or item.purity_percentage is None
                or item.metal not in rates
                for item in items
            )
        ):
            if any(item.metal in stale_metals for item in items):
                stale_count += 1
            unavailable_count += 1
        else:
            exposure = loan.total_due
            current_value, trial_value = _metal_values(loan, items, rates, trial_rates)
            current_ltv = calculate_ltv_ratio(exposure, current_value)
            trial_ltv = (
                current_ltv
                if trial_value == current_value
                else calculate_ltv_ratio(exposure, trial_value)
            )
            if current_ltv is None or trial_ltv is None:
                unavailable_count += 1
            elif coverage_day is not None:
                position.update(
                    ltv=current_ltv,
                    exposure=exposure,
                    collateral=current_value,
                    ltv_flag=monitoring_ltv_flag(current_ltv, policy),
                )
            else:
                excluded_principal -= loan.current_balance__principal_outstanding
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
                        loan.current_balance__principal_outstanding,
                        loan.borrower__display_name,
                    )
                )
        if coverage_day is not None:
            readings[loan.pk] = LoanCoverage(loan.borrower_id, **position)
    if coverage_day is not None:
        return readings, compatibility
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
