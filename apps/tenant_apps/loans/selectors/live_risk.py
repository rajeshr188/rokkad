"""Read-only accepted positions for loan detail and comparison with V14. Never writes alerts or loan balances."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from apps.tenant_apps.loans.domain import ValuationMethod
from apps.tenant_apps.loans.domain.risk import PawnLoanRiskAssessment
from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_physical_verification_item_ids,
)
from .collateral_valuation import (
    PawnLoanCollateralValuation,
    valuation_from_observation,
    value_observation,
)
from .current_position import (
    CurrentLoanPosition,
    CurrentLoanPositionError,
    position_from_accepted_balance,
)
from .assessment_evidence import (
    snapshot_coverage_usable,
    snapshot_financial_usable,
)
from .risk_portfolio import snapshot_is_current
from .monitoring_inputs import resolve_monitoring_valuation_inputs, valuation_inputs
from .monitoring_policy import (
    LoanRiskAssessmentError,
    choose_policy,
    effective_policies,
)
from .risk import classify_position


@dataclass(frozen=True)
class LiveRisk:
    revision: int
    position: CurrentLoanPosition
    collateral: PawnLoanCollateralValuation
    assessment: PawnLoanRiskAssessment
    simulated: bool

    @property
    def exposure(self):
        return self.position.total_economic_exposure

    @property
    def days_past_due(self):
        return self.position.days_past_due


def live_risk(loan_ids, *, trial_rates=None):
    """Return live results and explicit exclusions for scoped active current loans.

    Trial buying prices use the Live rate impact metal codes and per-item rounding.
    Absent IDs reveal nothing about other Workspaces. A historical position or
    appraisal-dependent method still requires its established reader.
    """
    workspace = current_tenant_workspace_id()
    if workspace is None:
        raise ValueError("Live risk requires an active Workspace.")
    for metal, price in (trial_rates or {}).items():
        if (
            metal not in {"GOLD", "SILVER"}
            or not isinstance(price, Decimal)
            or not price.is_finite()
            or not Decimal("0.01") <= price <= Decimal("99999999.99")
            or price != price.quantize(Decimal("0.01"))
        ):
            raise ValueError(
                "Expected a positive gold or silver buying price in paise precision."
            )
    instant = timezone.now()
    day = timezone.localdate(instant)
    loans = list(
        PawnLoan.objects.filter(
            pk__in=loan_ids,
            workspace_id=workspace,
            state="ACTIVE",
            current_balance__workspace_id=workspace,
            current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        )
        .select_related("policy_snapshot", "current_balance")
        .only(
            "license_id",
            "workspace_id",
            "state",
            "principal_amount",
            "loan_date",
            "tenure_months",
            "agreed_repayment_terms",
            "policy_snapshot__valuation_method",
            "policy_snapshot__basis",
            "policy_snapshot__currency_quantum",
            "policy_snapshot__maximum_ltv_ratio",
            "current_balance__source",
            "current_balance__workspace_id",
            "current_balance__loan_id",
            "current_balance__revision",
            "current_balance__position_date",
            "current_balance__principal_outstanding",
            "current_balance__interest_outstanding",
            "current_balance__fees_outstanding",
            "current_balance__interest_review_required",
        )
        .order_by("pk")
    )
    if not loans:
        return {}, {}
    items = defaultdict(list)
    for item in PawnCollateralItem.objects.filter(
        workspace_id=workspace, loan_id__in=[loan.pk for loan in loans]
    ).values_list(
        "pk",
        "loan_id",
        "custody_state",
        "net_weight",
        "purity_percentage",
        "metal",
        named=True,
    ):
        items[item.loan_id].append(item)
    blocked = set(
        unresolved_physical_verification_item_ids(
            item.pk for group in items.values() for item in group
        )
    )
    policies = defaultdict(list)
    scopes = {loan.license_id for loan in loans}
    for row in (
        effective_policies(workspace, day)
        .filter(Q(license_id__in=scopes) | Q(license_id=None))
        .order_by("license_id", "-version", "-effective_from")
    ):
        policies[row.license_id].append(row)

    rates, results, errors = {}, {}, {}
    chosen = {}
    for scope in scopes:
        try:
            chosen[scope] = choose_policy(scope, policies.__getitem__)
        except LoanRiskAssessmentError as exc:
            chosen[scope] = str(exc)
    for loan in loans:
        collateral_items = items[loan.pk]
        if loan.current_balance.interest_review_required:
            errors[loan.pk] = "INTEREST_REVIEW_REQUIRED"
            continue
        if not loan.loan_date or not loan.tenure_months:
            errors[loan.pk] = "MATURITY_UNAVAILABLE"
            continue
        if not collateral_items:
            errors[loan.pk] = "MISSING_COLLATERAL"
            continue
        try:
            position = position_from_accepted_balance(
                loan.current_balance,
                as_of_date=day,
                custody_states=tuple(item.custody_state for item in collateral_items),
            )
        except CurrentLoanPositionError as error:
            errors[loan.pk] = str(error)
            continue
        policy = chosen[loan.license_id]
        if isinstance(policy, str):
            errors[loan.pk] = policy
            continue
        inputs = valuation_inputs(loan, day, policy)
        if inputs.method != ValuationMethod.CALCULATED_METAL_VALUE:
            errors[loan.pk] = "APPRAISAL_REQUIRED"
            continue
        observed = value_observation(
            loan_id=loan.pk,
            inputs=inputs,
            items=collateral_items,
            blocked=blocked,
            appraisals={},
            invalidated={},
            changes=[],
            rates=rates,
            evidence_at=instant,
            live=True,
            trial_rates=trial_rates,
        )
        collateral = valuation_from_observation(observed, position.exposure)
        results[loan.pk] = LiveRisk(
            loan.current_balance.revision,
            position,
            collateral,
            classify_position(position, collateral, policy),
            simulated=bool(trial_rates),
        )
    finished = timezone.now()
    if timezone.localdate(finished) != day or any(
        quote.next_effective_at is not None and quote.next_effective_at <= finished
        for quote in rates.values()
    ):
        raise LoanRiskAssessmentError("Evidence changed during the read. Retry.")
    return results, errors


def show_pending_positions(loans, *, day):
    """Add current information to this page without changing saved work status."""
    workspace = current_tenant_workspace_id()
    loans = tuple(loans)
    if workspace is None or any(loan.workspace_id != workspace for loan in loans):
        raise ValueError("Pending positions require the matching Workspace.")
    pending = [loan for loan in loans if loan.assessment_status != "CURRENT"]
    if not pending:
        return
    try:
        rows, errors = live_risk([loan.pk for loan in pending])
    except LoanRiskAssessmentError:
        # A price or date changed during the read. Leave the queue available.
        rows, errors = {}, dict.fromkeys((loan.pk for loan in pending), "RETRY")
    for loan in pending:
        row = rows.get(loan.pk)
        loan.live_position = row
        loan.live_exclusion = errors.get(loan.pk)
        if row and row.assessment.as_of_date != day:
            loan.live_position = None
            loan.live_exclusion = "RETRY"


def current_detail_monitoring(loan, balance, *, today, blocked_ids):
    """Keep saved appraisal evidence separate from a live counter reading."""
    if loan.state != "ACTIVE":
        return {}
    if (
        balance.loan_id != loan.pk
        or balance.workspace_id != loan.workspace_id
        or balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE
    ):
        raise ValueError("Expected the accepted balance of this loan.")
    inputs = resolve_monitoring_valuation_inputs(loan, as_of_date=today)
    saved = LoanRiskSnapshot.objects.filter(loan=loan, workspace_id=loan.workspace_id)
    if inputs.method in (
        ValuationMethod.LATEST_APPRAISAL,
        ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
    ):
        snapshot = saved.first()
        current = False
        if inputs.policy and snapshot_is_current(snapshot, today):
            valuation = snapshot.source_provenance.get("valuation", {})
            current = (
                not blocked_ids
                and not balance.interest_review_required
                and balance.position_date <= today
                and valuation.get("monitoring_policy_id") == inputs.policy.pk
                and valuation.get("method") == inputs.method
            )
        return {
            "monitoring_inputs": inputs,
            "risk": snapshot,
            "risk_is_current": current,
            "risk_financial_usable": current and snapshot_financial_usable(snapshot),
            "risk_coverage_usable": current and snapshot_coverage_usable(snapshot),
            "risk_assessed_at": snapshot.assessed_at if snapshot else None,
            "risk_days_past_due": snapshot.days_past_due if current else None,
            "risk_value": snapshot.collateral_value if current else None,
            "risk_ratio": snapshot.ltv_ratio if current else None,
        }

    # Never present an older saved amount when today's inputs are unavailable.
    row = None
    if inputs.policy and inputs.method == ValuationMethod.CALCULATED_METAL_VALUE:
        try:
            rows, _ = live_risk([loan.pk])
            row = rows.get(loan.pk)
        except LoanRiskAssessmentError:
            pass  # A price or day boundary was crossed during the read.
    if row and (
        row.revision != balance.revision
        or row.exposure != balance.total_due
        or row.assessment.as_of_date != today
        or row.collateral.monitoring_policy_id != inputs.policy.pk
        or (blocked_ids and row.collateral.ltv.ltv_ratio is not None)
    ):
        row = None
    return {
        "monitoring_inputs": inputs,
        "risk_live": True,
        "risk": row.assessment if row else None,
        "risk_is_current": row is not None,
        "risk_financial_usable": row is not None,
        "risk_coverage_usable": row is not None
        and row.collateral.ltv.ltv_ratio is not None,
        "risk_assessed_at": saved.values_list("assessed_at", flat=True).first(),
        "risk_days_past_due": row.days_past_due if row else None,
        "risk_value": row.collateral.eligible_collateral_value if row else None,
        "risk_ratio": row.collateral.ltv.ltv_ratio if row else None,
    }
