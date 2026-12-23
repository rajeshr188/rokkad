"""One aggregate over current saved assessments; never refresh during a GET."""

from decimal import Decimal, localcontext

from django.db.models import BooleanField, Case, Count, Min, Q, Sum, Value, When
from django.utils import timezone

from apps.tenant_apps.loans.models import current_tenant_workspace_id
from .risk_portfolio import (
    _active_portfolio,
    recorded_balances,
    settled_loan_ids,
    register_exposure,
)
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
    financial = usable_financial_assessment()
    coverage = usable_coverage_assessment()
    flags = dict(
        settled=Q(pk__in=settled_loan_ids(workspace.pk, today)),
        open_debt=Q(
            pk__in=recorded_balances(workspace.pk, today)
            .filter(
                Q(principal_outstanding__gt=0)
                | Q(interest_outstanding__gt=0)
                | Q(fees_outstanding__gt=0)
            )
            .values("loan_id")
        ),
        transaction=Q(risk_snapshot__source_provenance__transactions__complete=True),
        book_reviewed=Q(
            risk_snapshot__source_provenance__transactions__book_review__complete=True,
            risk_snapshot__source_provenance__transactions__book_review__status__in=(
                "CONFIRMED",
                "ROKKAD_ONLY",
            ),
        ),
        provisional=Q(risk_snapshot__source_provenance__transactions__complete=False),
        assumed_capture=(
            Q(
                risk_snapshot__source_provenance__transactions__capture_basis="SYSTEM_CAPTURE_ASSUMPTION"
            )
            | Q(
                risk_snapshot__source_provenance__transactions__book_review__capture_basis="SYSTEM_CAPTURE_ASSUMPTION"
            )
        ),
        financial=financial,
        coverage=coverage,
    )
    # GROUP BY evaluates the shared eligibility predicates once per group key,
    # instead of repeating their JSON/amount checks in every aggregate FILTER.
    # One SQL statement retains a consistent source snapshot. Four statuses and
    # eight Boolean keys bound the result to 1024 groups, independent of loan count.
    groups = (
        rows.order_by()
        .annotate(
            **{
                key: Case(
                    When(condition, then=Value(True)),
                    default=Value(False),
                    output_field=BooleanField(),
                )
                for key, condition in flags.items()
            }
        )
        .values("assessment_status", *flags)
        .annotate(
            loan_count=Count("pk"),
            unknown_coverage_count=Count(
                "pk", filter=Q(assessment_status="CURRENT") & ~coverage
            ),
            undercovered_count=Count("pk", filter=Q(shortfall__gt=0)),
            dpd_1_29=Count("pk", filter=Q(risk_snapshot__days_past_due__range=(1, 29))),
            dpd_30_59=Count(
                "pk", filter=Q(risk_snapshot__days_past_due__range=(30, 59))
            ),
            dpd_60_89=Count(
                "pk", filter=Q(risk_snapshot__days_past_due__range=(60, 89))
            ),
            dpd_90_plus=Count("pk", filter=Q(risk_snapshot__days_past_due__gte=90)),
            projected_interest=Sum("projected"),
            economic_exposure=Sum("risk_snapshot__exposure"),
            collateral_value=Sum("risk_snapshot__collateral_value"),
            full_shortfall=Sum("shortfall"),
            oldest_assessed_at=Min("risk_snapshot__assessed_at"),
        )
    )
    counts = (
        "loan",
        "current",
        "transaction",
        "book_reviewed",
        "provisional",
        "assumed_capture",
        "stale",
        "error",
        "unassessed",
        "financial",
        "coverage",
        "undercovered",
        "unknown_coverage",
    )
    totals = {key + "_count": 0 for key in counts}
    dpd_fields = ("dpd_1_29", "dpd_30_59", "dpd_60_89", "dpd_90_plus")
    totals.update(dict.fromkeys(dpd_fields, 0))
    amounts = (
        "projected_interest",
        "economic_exposure",
        "collateral_value",
        "full_shortfall",
    )
    totals.update(dict.fromkeys(amounts))
    totals["oldest_assessed_at"] = None
    totals.update(settled_count=0, open_debt_count=0, active_records=0)
    # PostgreSQL sums are exact. Preserve that precision when combining the
    # bounded groups, including values beyond Decimal's default 28 digits.
    with localcontext() as context:
        context.prec = max(context.prec, 64)
        for group in groups:
            count = group["loan_count"]
            totals["active_records"] += count
            if group["settled"]:
                totals["settled_count"] += count
                continue
            if group["open_debt"]:
                totals["open_debt_count"] += count
            totals["loan_count"] += count
            totals["unknown_coverage_count"] += group["unknown_coverage_count"]
            status = group["assessment_status"].lower()
            totals[status + "_count"] += count
            if status == "current":
                for key in (
                    "transaction",
                    "book_reviewed",
                    "provisional",
                    "assumed_capture",
                ):
                    if group[key]:
                        totals[key + "_count"] += count
                assessed_at = group["oldest_assessed_at"]
                if assessed_at is not None and (
                    totals["oldest_assessed_at"] is None
                    or assessed_at < totals["oldest_assessed_at"]
                ):
                    totals["oldest_assessed_at"] = assessed_at
            for eligible, fields in (
                ("financial", amounts[:2]),
                ("coverage", amounts[2:]),
            ):
                if group[eligible]:
                    totals[eligible + "_count"] += count
                    for field in fields:
                        if group[field] is not None:
                            totals[field] = (totals[field] or Decimal("0")) + group[
                                field
                            ]
            # DPD counts use the same usable-financial population as the worklist;
            # aggregation stays within the existing single-query bounded groups.
            if group["financial"]:
                for field in dpd_fields:
                    totals[field] += group[field]
            if group["coverage"]:
                totals["undercovered_count"] += group["undercovered_count"]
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
    totals["other_positions"] = totals["loan_count"] - totals["open_debt_count"]
    totals["unassessed_financial"] = totals["loan_count"] - totals["financial_count"]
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
    "dpd1": ("1â€“29 days past due", "financial", 1, 29),
    "dpd30": ("30â€“59 days past due", "financial", 30, 59),
    "dpd60": ("60â€“89 days past due", "financial", 60, 89),
    "dpd90": ("90+ days past due", "financial", 90, None),
}


def get_dashboard_risk_context(*, workspace, work="measured", page=1):
    """Bounded read-only worklist and existing summaries, not a new risk engine."""
    from .risk_portfolio import get_risk_portfolio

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
        "risk_summary": {
            "by_register": (
                register_exposure(
                    with_assessment_amounts(_active_portfolio(health["as_of_date"]))
                    .exclude(
                        pk__in=settled_loan_ids(workspace.pk, health["as_of_date"])
                    )
                    .filter(usable_financial_assessment())
                )
                if health["financial_count"]
                else ()
            )
        },
        "risk_work": work,
        "risk_work_title": title,
        "risk_work_choices": tuple(
            (key, values[0]) for key, values in RISK_WORK.items()
        ),
        "risk_page": get_risk_portfolio(
            page=page,
            page_size=25,
            exclude_settled=True,
            attention=attention,
            min_dpd=min_dpd,
            max_dpd=max_dpd,
        ),
    }
