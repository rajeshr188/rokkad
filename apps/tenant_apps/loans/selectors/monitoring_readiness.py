"""Active-portfolio monitoring readiness, separate from permission to lend."""

from collections import defaultdict
import os

from django.db.models import Count, F, Max, Min, Q
from django.utils import timezone

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.rates.facade import get_latest_commodity_valuation_rate
from apps.tenant_apps.loans.domain.valuation_freshness import evidence_freshness
from .monitoring_inputs import effective_monitoring_basis
from .monitoring_policy import (
    LoanRiskAssessmentError,
    choose_policy,
    effective_policies,
)
from .risk_portfolio import (
    current_snapshot_filter,
    deferred_snapshots,
    get_risk_portfolio_summary,
)


def configured_worker_assignment(workspace_id, environ=None):
    """Configuration visibility is not a worker heartbeat or proof of liveness."""
    environ = os.environ if environ is None else environ
    raw = environ.get(
        "ROKKAD_MONITOR_WORKSPACE_IDS", environ.get("ROKKAD_MONITOR_WORKSPACE_ID")
    )
    if isinstance(raw, str) and raw.strip() == "eligible":
        return "AUTOMATIC"
    if raw is None:
        return "UNVERIFIED"
    try:
        ids = tuple(int(value) for value in raw.split())
        if not ids or any(value < 1 for value in ids):
            return "INVALID"
    except ValueError, TypeError:
        return "INVALID"
    return "CONFIGURED" if workspace_id in ids else "NOT_LISTED"


def _method(policy, group):
    if policy is None:
        return None
    saved = group["saved_method"]
    basis = effective_monitoring_basis(
        policy, saved_method=saved, has_current_balance=group["accepted"]
    )
    return saved if basis == "ORIGINAL_AGREEMENT" else basis


def _monitoring_scopes(workspace, active, today, now):
    scope_rows = []
    licenses = {
        row.pk: row
        for row in m.LoanLicense.objects.filter(
            workspace_id=workspace.pk, pk__in=active.values("license_id")
        )
    }
    policies = defaultdict(list)
    for policy in effective_policies(workspace.pk, today).order_by(
        "license_id", "-version", "-effective_from"
    ):
        policies[policy.license_id].append(policy)

    # Group by the same valuation inputs used for an individual loan. Count
    # loans independently of items so multi-item and empty pledges count once.
    current = m.PawnLoanCurrentBalance.Source.CURRENT_STATE
    groups = defaultdict(list)
    for row in (
        active.values(
            "license_id",
            saved_method=F("policy_snapshot__valuation_method"),
            accepted=Q(
                current_balance__source=current,
                current_balance__workspace_id=workspace.pk,
            ),
        )
        .annotate(count=Count("pk"))
        .order_by("license_id")
    ):
        groups[row["license_id"]].append(row)
    by_license = defaultdict(lambda: defaultdict(list))
    for row in (
        m.PawnCollateralItem.objects.filter(
            workspace_id=workspace.pk,
            loan__workspace_id=workspace.pk,
            loan__state="ACTIVE",
            custody_state__in=("IN_VAULT", "WITH_FUNDING_LENDER"),
        )
        .values(
            "loan__license_id",
            "metal",
            saved_method=F("loan__policy_snapshot__valuation_method"),
            accepted=Q(
                loan__current_balance__source=current,
                loan__current_balance__workspace_id=workspace.pk,
            ),
        )
        .annotate(count=Count("pk"))
        .order_by("loan__license_id", "metal")
    ):
        by_license[row["loan__license_id"]][row["metal"]].append(row)
    quotes = {}
    for license_id, loans in groups.items():
        try:
            policy = choose_policy(license_id, policies.__getitem__)
            error = ""
        except LoanRiskAssessmentError as exc:
            policy, error = None, str(exc)
        methods = {_method(policy, loan) for loan in loans}
        metal_rows = []
        for metal, items in by_license[license_id].items():
            if metal not in quotes:
                quotes[metal] = get_latest_commodity_valuation_rate(
                    commodity_code=metal, as_of=now
                )
            lookup = quotes[metal]
            at = lookup.rate.effective_at if lookup.rate else None
            status, age = evidence_freshness(
                value=lookup.rate.buying_rate if lookup.rate else None,
                effective_date=timezone.localdate(at) if at else None,
                as_of_date=today,
                maximum_age_days=policy.rate_freshness_days if policy else None,
            )
            metal_rows.append(
                dict(
                    metal=metal,
                    items=sum(item["count"] for item in items),
                    price_status=status,
                    price_age=age,
                    price_required=any(
                        _method(policy, item) != "LATEST_APPRAISAL" for item in items
                    ),
                )
            )
        scope_rows.append(
            dict(
                license=licenses.get(license_id),
                loans=sum(loan["count"] for loan in loans),
                policy=policy,
                error=error,
                metals=metal_rows,
                appraisal_required=any(
                    method and method != "CALCULATED_METAL_VALUE" for method in methods
                ),
                method_unavailable=not all(methods),
            )
        )
    return scope_rows


def get_monitoring_readiness(*, workspace, environ=None, include_scopes=True):
    if m.current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Monitoring readiness requires the active Workspace.")
    now = timezone.now()
    today = timezone.localdate(now)
    active = m.PawnLoan.objects.filter(workspace_id=workspace.pk, state="ACTIVE")
    summary = get_risk_portfolio_summary(as_of_date=today)
    current_ids = m.LoanRiskSnapshot.objects.filter(
        current_snapshot_filter(today), workspace_id=workspace.pk
    ).values("loan_id")
    pending = active.exclude(pk__in=current_ids)
    deferred = Q(risk_snapshot__status="ERROR", risk_snapshot__refresh_due_at__gt=now)
    scheduled = deferred_snapshots(workspace.pk, today, now, material=False).values(
        "loan_id"
    )
    material = deferred_snapshots(workspace.pk, today, now, material=True).values(
        "loan_id"
    )
    queue = pending.aggregate(
        deferred_material=Count("pk", filter=Q(pk__in=material)),
        oldest_due_at=Min(
            "risk_snapshot__refresh_due_at",
            filter=Q(risk_snapshot__refresh_due_at__lte=now),
        ),
        deferred_quiet=Count("pk", filter=Q(pk__in=scheduled)),
        pending_count=Count("pk"),
        eligible_now=Count(
            "pk",
            filter=Q(risk_snapshot__refresh_due_at__lte=now)
            | Q(risk_snapshot__refresh_due_at__isnull=True),
        ),
        deferred_errors=Count("pk", filter=deferred),
        next_retry_at=Min("risk_snapshot__refresh_due_at", filter=deferred),
        oldest_pending_assessment=Min("risk_snapshot__assessed_at"),
        oldest_unassessed_loan=Min("created_at", filter=Q(risk_snapshot__isnull=True)),
    )
    attempts = m.LoanRiskSnapshot.objects.filter(
        workspace_id=workspace.pk, loan__in=active
    ).aggregate(
        last_attempt=Max("assessed_at"),
        last_success=Max("assessed_at", filter=~Q(status="ERROR")),
    )
    return dict(
        summary=summary,
        scopes=(
            _monitoring_scopes(workspace, active, today, now) if include_scopes else []
        ),
        assignment=configured_worker_assignment(workspace.pk, environ),
        **queue,
        **attempts,
    )
