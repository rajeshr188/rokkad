"""Compute loan health from scoped balances and current valuation evidence."""

from decimal import Decimal, localcontext

from django.core.paginator import Paginator
from django.utils import timezone

from apps.tenant_apps.loans.domain.delinquency import DPD_BANDS as DELINQUENCY_BANDS
from apps.tenant_apps.loans.models import (
    LoanSeries,
    PawnLoan,
    current_tenant_workspace_id,
)
from .rate_impact import projected_positions

DPD_BANDS = tuple((code.lower(), low, high) for code, low, high in DELINQUENCY_BANDS)


def _add_live(totals, readings):
    for row in readings.values():
        totals["active_records"] += 1
        if row.recorded_due == 0:
            totals["settled_count"] += 1
            continue
        totals["loan_count"] += 1
        totals["open_debt_count"] += int(row.open_debt)
        if row.days_past_due is None or row.recorded_due is None:
            totals["unassessed_count"] += 1
            continue
        totals["live_count"] += 1
        totals["current_count"] += 1
        totals["financial_count"] += 1
        if row.book_review_status == "SYSTEM_RECORDED":
            totals["assumed_capture_count"] += 1
        elif row.book_review_status in ("CONFIRMED", "ROKKAD_ONLY"):
            totals["book_reviewed_count"] += 1
        if row.transaction_complete is not None:
            totals[
                "transaction_count" if row.transaction_complete else "provisional_count"
            ] += 1
        totals["projected_interest"] = (
            totals["projected_interest"] or Decimal(0)
        ) + row.projected_interest
        totals["economic_exposure"] = (totals["economic_exposure"] or Decimal(0)) + (
            row.economic_exposure
            if row.economic_exposure is not None
            else row.recorded_due
        )
        for field, lower, upper in DPD_BANDS:
            if row.days_past_due >= lower and (
                upper is None or row.days_past_due <= upper
            ):
                totals[field] += 1
                break
        if row.ltv is None:
            totals["unknown_coverage_count"] += 1
            continue
        totals["coverage_count"] += 1
        totals["undercovered_count"] += int(row.exposure > row.collateral)
        totals["collateral_value"] = (
            totals["collateral_value"] or Decimal(0)
        ) + row.collateral
        totals["full_shortfall"] = (totals["full_shortfall"] or Decimal(0)) + max(
            Decimal(0), row.exposure - row.collateral
        )


def get_dashboard_health_summary(*, workspace):
    return _dashboard_health(workspace)[0]


def _dashboard_health(workspace):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Dashboard health requires the matching Workspace context.")
    today = timezone.localdate()
    live, compatibility = projected_positions(
        PawnLoan.objects.filter(workspace=workspace, state="ACTIVE"), today=today
    )
    counts = (
        "live",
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
    dpd_fields = tuple(field for field, _, _ in DPD_BANDS)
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
    with localcontext() as context:
        context.prec = max(context.prec, 64)
        _add_live(totals, live)
    totals["freshness_complete"] = totals["current_count"] == totals["loan_count"]
    totals["calculation_complete"] = totals["financial_count"] == totals["loan_count"]
    totals["valuation_complete"] = totals["coverage_count"] == totals["loan_count"]
    # Include loans with no usable observation as well as unknown valuations.
    totals["unvalued_count"] = totals["loan_count"] - totals["coverage_count"]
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
    return {"as_of_date": today, **totals}, live, compatibility


RISK_WORK = {
    "measured": ("Measured risk signals", "measured", None, None),
    "shortfall": ("Collateral shortfalls", "shortfall", None, None),
    "assessment": ("Unavailable calculations", "assessment", None, None),
    "evidence": ("Missing valuations", "evidence", None, None),
    "transactions": (
        "Represented positions needing review",
        "transactions",
        None,
        None,
    ),
    **{
        f"dpd{lower}": (
            (f"{lower}\u2013{upper}" if upper else f"{lower}+") + " days past due",
            "financial",
            lower,
            upper,
        )
        for _, lower, upper in DPD_BANDS
    },
}


def _matches(row, attention, minimum, maximum):
    if row.recorded_due == 0:
        return False
    if row.days_past_due is None:
        return attention == "assessment"
    if attention == "measured":
        return row.measured
    if attention == "financial":
        return row.days_past_due >= minimum and (
            maximum is None or row.days_past_due <= maximum
        )
    if attention == "transactions":
        return not row.transaction_complete
    if attention == "evidence":
        return row.ltv is None
    if attention == "shortfall":
        return row.ltv is not None and row.exposure > row.collateral
    return False


def _work_page(workspace, live, attention, minimum, maximum, page):
    # Keep the established status/identity order across cohorts. The dashboard
    # only needs the displayed borrower and reference for the selected 25.
    matches = [
        (
            "CURRENT" if row.days_past_due is not None else "UNASSESSED",
            pk,
            row.days_past_due,
        )
        for pk, row in live.items()
        if _matches(row, attention, minimum, maximum)
    ]
    result = Paginator(sorted(matches), 25).get_page(page)
    selected = (
        PawnLoan.objects.filter(workspace=workspace, state="ACTIVE")
        .select_related("borrower")
        .only("loan_number", "borrower__display_name")
        .in_bulk([pk for _, pk, _ in result.object_list])
    )
    loans = []
    for status, pk, dpd in result.object_list:
        loan = selected.get(pk)
        if loan is not None:
            loan.assessment_status = status
            loan.dashboard_dpd = dpd
            loan.dashboard_live = pk in live and dpd is not None
            loans.append(loan)
    result.object_list = loans
    return result


def _registers(workspace, live):
    groups = {}
    current = {}
    with localcontext() as context:
        context.prec = max(64, context.prec)
        for row in live.values():
            if row.days_past_due is not None and row.recorded_due:
                group = current.setdefault(
                    row.series_id, dict(count=0, exposure=Decimal(0))
                )
                group["count"] += 1
                group["exposure"] += (
                    row.economic_exposure
                    if row.economic_exposure is not None
                    else row.recorded_due
                )
        for series in LoanSeries.objects.filter(
            workspace=workspace, pk__in=current
        ).values("license__license_number", "code", "pk"):
            pk = series["pk"]
            group = groups.setdefault(
                pk,
                {
                    "series_id": pk,
                    "license__license_number": series["license__license_number"],
                    "series__code": series["code"],
                    "count": 0,
                    "exposure": Decimal(0),
                },
            )
            group["count"] += current[pk]["count"]
            group["exposure"] += current[pk]["exposure"]
    return tuple(
        sorted(
            groups.values(),
            key=lambda row: (
                row["license__license_number"],
                row["series__code"],
                row["series_id"],
            ),
        )
    )


def get_dashboard_risk_context(*, workspace, work="measured", page=1):
    """Use one projected cohort for amounts, register totals and worklist eligibility."""
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Dashboard risk requires the matching Workspace context.")
    if work not in RISK_WORK:
        raise ValueError("Unknown Loan health worklist.")
    title, attention, min_dpd, max_dpd = RISK_WORK[work]
    health, live, _ = _dashboard_health(workspace)
    return {
        "dashboard_health": health,
        "business_overview": {"health": health},
        "risk_summary": {
            "by_register": (
                _registers(workspace, live) if health["financial_count"] else ()
            )
        },
        "risk_work": work,
        "risk_work_title": title,
        "risk_work_choices": tuple(
            (key, values[0]) for key, values in RISK_WORK.items()
        ),
        "risk_page": _work_page(workspace, live, attention, min_dpd, max_dpd, page),
    }
