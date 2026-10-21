"""One aggregate over current saved assessments; never refresh during a GET."""

from decimal import Decimal

from django.db.models import Count, Min, Q, Sum
from django.utils import timezone

from apps.tenant_apps.loans.models import current_tenant_workspace_id
from .risk_portfolio import _active_portfolio
from .assessment_evidence import (
    with_assessment_amounts,
    usable_financial_assessment,
    usable_coverage_assessment,
)


def get_dashboard_health_summary(*, workspace):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Dashboard health requires the matching Workspace context.")
    today = timezone.localdate()
    rows = with_assessment_amounts(_active_portfolio(today))
    current = Q(assessment_status="CURRENT")
    financial = usable_financial_assessment()
    coverage = usable_coverage_assessment()
    totals = rows.aggregate(
        loan_count=Count("pk"),
        current_count=Count("pk", filter=current),
        transaction_count=Count(
            "pk",
            filter=current
            & Q(risk_snapshot__source_provenance__transactions__complete=True),
        ),
        book_reviewed_count=Count(
            "pk",
            filter=current
            & Q(
                risk_snapshot__source_provenance__transactions__book_review__complete=True,
                risk_snapshot__source_provenance__transactions__book_review__status__in=(
                    "CONFIRMED",
                    "ROKKAD_ONLY",
                ),
            ),
        ),
        provisional_count=Count(
            "pk",
            filter=current
            & Q(risk_snapshot__source_provenance__transactions__complete=False),
        ),
        assumed_capture_count=Count(
            "pk",
            filter=current
            & (
                Q(
                    risk_snapshot__source_provenance__transactions__capture_basis="SYSTEM_CAPTURE_ASSUMPTION"
                )
                | Q(
                    risk_snapshot__source_provenance__transactions__book_review__capture_basis="SYSTEM_CAPTURE_ASSUMPTION"
                )
            ),
        ),
        stale_count=Count("pk", filter=Q(assessment_status="STALE")),
        error_count=Count("pk", filter=Q(assessment_status="ERROR")),
        unassessed_count=Count("pk", filter=Q(assessment_status="UNASSESSED")),
        financial_count=Count("pk", filter=financial),
        coverage_count=Count("pk", filter=coverage),
        unknown_coverage_count=Count("pk", filter=current & ~coverage),
        undercovered_count=Count("pk", filter=coverage & Q(shortfall__gt=0)),
        dpd_1_29=Count(
            "pk", filter=financial & Q(risk_snapshot__days_past_due__range=(1, 29))
        ),
        dpd_30_59=Count(
            "pk", filter=financial & Q(risk_snapshot__days_past_due__range=(30, 59))
        ),
        dpd_60_89=Count(
            "pk", filter=financial & Q(risk_snapshot__days_past_due__range=(60, 89))
        ),
        dpd_90_plus=Count(
            "pk", filter=financial & Q(risk_snapshot__days_past_due__gte=90)
        ),
        projected_interest=Sum("projected", filter=financial),
        economic_exposure=Sum("risk_snapshot__exposure", filter=financial),
        collateral_value=Sum("risk_snapshot__collateral_value", filter=coverage),
        full_shortfall=Sum("shortfall", filter=coverage),
        oldest_assessed_at=Min("risk_snapshot__assessed_at", filter=current),
    )
    totals["freshness_complete"] = totals["current_count"] == totals["loan_count"]
    totals["calculation_complete"] = totals["financial_count"] == totals["loan_count"]
    totals["valuation_complete"] = totals["coverage_count"] == totals["loan_count"]
    totals["transaction_unknown_count"] = (
        totals["current_count"]
        - totals["transaction_count"]
        - totals["provisional_count"]
    )
    totals["transactions_complete"] = (
        totals["transaction_count"] == totals["loan_count"]
    )
    totals["financial_complete"] = (
        totals["calculation_complete"] and totals["transactions_complete"]
    )
    totals["coverage_complete"] = (
        totals["valuation_complete"] and totals["transactions_complete"]
    )
    for field in ("projected_interest", "economic_exposure"):
        if totals["loan_count"] == 0:
            totals[field] = Decimal("0")
    for field in ("collateral_value", "full_shortfall"):
        if totals["loan_count"] == 0:
            totals[field] = Decimal("0")
    return {"as_of_date": today, **totals}


RISK_WORK = {
    "measured": ("Measured risk signals", "measured", None, None),
    "shortfall": ("Collateral shortfalls", "shortfall", None, None),
    "assessment": ("Assessments needing refresh or recovery", "assessment", None, None),
    "evidence": ("Valuation evidence needing review", "evidence", None, None),
    "transactions": (
        "Represented positions needing review",
        "transactions",
        None,
        None,
    ),
    "dpd1": ("1–29 days past due", "financial", 1, 29),
    "dpd30": ("30–59 days past due", "financial", 30, 59),
    "dpd60": ("60–89 days past due", "financial", 60, 89),
    "dpd90": ("90+ days past due", "financial", 90, None),
}


def get_dashboard_risk_context(*, workspace, work="measured", page=1):
    """Bounded read-only worklist and existing summaries, not a new risk engine."""
    from .risk_portfolio import get_risk_portfolio, get_risk_portfolio_summary

    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Dashboard risk requires the matching Workspace context.")
    if work not in RISK_WORK:
        raise ValueError("Unknown Loan health worklist.")
    title, attention, min_dpd, max_dpd = RISK_WORK[work]
    health = get_dashboard_health_summary(workspace=workspace)
    return {
        "dashboard_health": health,
        # Preserve the existing financial-health partial's context contract.
        "business_overview": {"health": health},
        "risk_summary": get_risk_portfolio_summary(),
        "risk_work": work,
        "risk_work_title": title,
        "risk_work_choices": tuple(
            (key, values[0]) for key, values in RISK_WORK.items()
        ),
        "risk_page": get_risk_portfolio(
            page=page,
            page_size=25,
            attention=attention,
            min_dpd=min_dpd,
            max_dpd=max_dpd,
        ),
    }
