"""Read current balances and compatible saved evidence without refreshing on GET."""

from decimal import Decimal, localcontext

from django.contrib.postgres.aggregates import ArrayAgg
from django.core.paginator import Paginator
from django.db.models import BooleanField, Case, Count, F, Min, Q, Sum, Value, When
from django.utils import timezone

from apps.tenant_apps.loans.domain.delinquency import DPD_BANDS as DELINQUENCY_BANDS
from apps.tenant_apps.loans.models import (
    LoanSeries,
    PawnLoan,
    current_tenant_workspace_id,
)
from .rate_impact import projected_positions
from .risk_portfolio import (
    _active_portfolio,
    _attention_queryset,
    recorded_balances,
    settled_loan_ids,
    register_exposure,
)
from .assessment_evidence import (
    with_assessment_amounts,
    usable_financial_assessment,
    usable_coverage_assessment,
)

DPD_BANDS = tuple((code.lower(), low, high) for code, low, high in DELINQUENCY_BANDS)


def _groups(workspace, today, *, compatibility=None):
    rows = with_assessment_amounts(_active_portfolio(today))
    if compatibility is None:
        # Freeze cohort membership before fetching the live facts. A concurrent
        # migration must never count the same loan as both historical and live.
        accepted = Q(current_balance__source="CURRENT_STATE")
        # Keep the database from decoding saved financial JSON only to
        # discard it for the live cohort. CASE controls evaluation order.
        rows = rows.annotate(
            assessment_status=Case(
                When(accepted, then=Value("LIVE")), default=F("assessment_status")
            )
        )
        skip_live = (When(accepted, then=Value(False)),)
        cohort_ids = {"accepted_ids": ArrayAgg("pk", filter=accepted)}
    else:
        rows = rows.filter(pk__in=compatibility)
        skip_live = ()
        cohort_ids = {}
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
    # Only accepted IDs leave the database. Historical amounts and flags
    # stay in SQL, with no second query on an all-historical portfolio.
    return (
        rows.order_by()
        .annotate(
            **{
                key: Case(
                    *skip_live,
                    When(condition, then=Value(True)),
                    default=Value(False),
                    output_field=BooleanField(),
                )
                for key, condition in flags.items()
            }
        )
        .values("assessment_status", *flags)
        .annotate(
            **cohort_ids,
            loan_count=Count("pk"),
            unknown_coverage_count=Count(
                "pk", filter=Q(assessment_status="CURRENT") & ~coverage
            ),
            undercovered_count=Count(
                "pk", filter=Q(assessment_status="CURRENT", shortfall__gt=0)
            ),
            **{
                field: Count(
                    "pk",
                    filter=(
                        Q(risk_snapshot__days_past_due__range=(lower, upper))
                        if upper
                        else Q(risk_snapshot__days_past_due__gte=lower)
                    ),
                )
                for field, lower, upper in DPD_BANDS
            },
            projected_interest=Sum("projected", filter=Q(assessment_status="CURRENT")),
            economic_exposure=Sum("risk_snapshot__exposure"),
            collateral_value=Sum("risk_snapshot__collateral_value"),
            full_shortfall=Sum("shortfall", filter=Q(assessment_status="CURRENT")),
            oldest_assessed_at=Min("risk_snapshot__assessed_at"),
        )
    )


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
        # Current balances never add a payoff estimate or assert a complete
        # transaction history. V14 likewise has no transaction proof for them.
        if totals["projected_interest"] is None:
            totals["projected_interest"] = Decimal(0)
        totals["economic_exposure"] = (
            totals["economic_exposure"] or Decimal(0)
        ) + row.recorded_due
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
    groups = list(_groups(workspace, today))
    accepted = [
        pk
        for group in groups
        if group["assessment_status"] == "LIVE"
        for pk in group["accepted_ids"]
    ]
    live, compatibility = {}, set()
    if accepted:
        live, compatibility = projected_positions(
            PawnLoan.objects.filter(workspace=workspace, pk__in=accepted), today=today
        )
        groups = [group for group in groups if group["assessment_status"] != "LIVE"]
        if compatibility:
            groups.extend(_groups(workspace, today, compatibility=compatibility))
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
    # Combine live amounts with exact saved aggregates above 28 digits.
    with localcontext() as context:
        context.prec = max(context.prec, 64)
        _add_live(totals, live)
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
            # Saved DPD counts use the same eligible population as the worklist.
            if group["financial"]:
                for field in dpd_fields:
                    totals[field] += group[field]
            if group["coverage"]:
                totals["undercovered_count"] += group["undercovered_count"]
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
    "assessment": ("Assessments needing refresh or recovery", "assessment", None, None),
    "evidence": ("Valuation evidence needing review", "evidence", None, None),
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
        # As with V14, the accepted balance supplies no transaction-coverage claim.
        return True
    if attention == "evidence":
        return row.ltv is None
    if attention == "shortfall":
        return row.ltv is not None and row.exposure > row.collateral
    return False


def _work_page(workspace, saved, live, attention, minimum, maximum, page):
    # Keep the established status/identity order across cohorts. The dashboard
    # only needs the displayed borrower and reference for the selected 25.
    rows = _attention_queryset(saved, attention)
    if minimum is not None:
        rows = rows.filter(risk_snapshot__days_past_due__gte=minimum)
    if maximum is not None:
        rows = rows.filter(risk_snapshot__days_past_due__lte=maximum)
    rows = with_assessment_amounts(rows).annotate(
        dashboard_dpd=Case(
            When(usable_financial_assessment(), then=F("risk_snapshot__days_past_due"))
        )
    )
    refs = rows.order_by("assessment_status", "pk").values_list(
        "assessment_status", "pk", "dashboard_dpd"
    )
    matches = [
        (
            "CURRENT" if row.days_past_due is not None else "UNASSESSED",
            pk,
            row.days_past_due,
        )
        for pk, row in live.items()
        if _matches(row, attention, minimum, maximum)
    ]
    if matches:
        matches.extend(refs.iterator(chunk_size=1000))
        matches.sort()
        refs = matches
    result = Paginator(refs, 25).get_page(page)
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


def _registers(workspace, saved, live):
    assessed = with_assessment_amounts(saved).filter(usable_financial_assessment())
    groups = {row["series_id"]: row for row in register_exposure(assessed)}
    current = {}
    with localcontext() as context:
        context.prec = max(64, context.prec)
        for row in live.values():
            if row.days_past_due is not None and row.recorded_due:
                group = current.setdefault(
                    row.series_id, dict(count=0, exposure=Decimal(0))
                )
                group["count"] += 1
                group["exposure"] += row.recorded_due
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
    health, live, compatibility = _dashboard_health(workspace)
    today = health["as_of_date"]
    saved = (
        _active_portfolio(today)
        .filter(~Q(current_balance__source="CURRENT_STATE") | Q(pk__in=compatibility))
        .exclude(pk__in=settled_loan_ids(workspace.pk, today))
    )
    return {
        "dashboard_health": health,
        "business_overview": {"health": health},
        "risk_summary": {
            "by_register": (
                _registers(workspace, saved, live) if health["financial_count"] else ()
            )
        },
        "risk_work": work,
        "risk_work_title": title,
        "risk_work_choices": tuple(
            (key, values[0]) for key, values in RISK_WORK.items()
        ),
        "risk_page": _work_page(
            workspace, saved, live, attention, min_dpd, max_dpd, page
        ),
    }
