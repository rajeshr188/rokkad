from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
import re

from django.contrib.postgres.expressions import ArraySubquery
from django.core.paginator import Paginator
from django.db.models import (
    Case,
    BooleanField,
    CharField,
    Count,
    DateTimeField,
    DecimalField,
    F,
    Func,
    OuterRef,
    Prefetch,
    Q,
    Sum,
    Value,
    When,
    prefetch_related_objects,
)
from django.db.models.fields.json import KeyTextTransform, KeyTransform
from django.db.models.functions import Cast, Coalesce, JSONObject
from django.db.models.lookups import Exact, GreaterThan, IsNull, Regex
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    LoanRiskSnapshot,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanNotice,
    PawnLoanInterestAccrual,
    current_tenant_workspace_id,
)
from .assessment_evidence import (
    assessment_evidence_amount,
    with_assessment_amounts,
    usable_financial_assessment,
    usable_coverage_assessment,
)
from .transaction_completeness import latest_transaction_review

RATE_CHANGED = "Applicable valuation rate changed; reassessment required."
SNAPSHOT_CONTRACT = "LOAN_RISK_SNAPSHOT_V14"
EVIDENCE_DEADLINE_FORMAT = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}[T ]([01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]"
    r"(\.[0-9]{1,6})?(Z|[+-](0[0-9]|1[0-5]):[0-5][0-9])$"
)


def snapshot_is_current(snapshot, as_of_date):
    provenance = getattr(snapshot, "source_provenance", {}) if snapshot else {}
    if not isinstance(provenance, dict):
        return False
    valuation = provenance.get("valuation", {})
    if not isinstance(valuation, dict):
        return False
    deadline = valuation.get("next_evidence_at")
    if deadline is not None:
        if not isinstance(deadline, str) or not re.fullmatch(
            EVIDENCE_DEADLINE_FORMAT, deadline
        ):
            return False
        try:
            deadline = parse_datetime(deadline)
        except TypeError, ValueError:
            return False
        if (
            deadline is None
            or timezone.is_naive(deadline)
            or deadline <= timezone.now()
        ):
            return False
    return bool(
        snapshot
        and snapshot.status == "CURRENT"
        and getattr(snapshot, "as_of_date", None) == as_of_date
        and provenance.get("calculation_contract") == SNAPSHOT_CONTRACT
    )


def without_risk_notices(rows, workspace_id):
    # A retained intent can predate admission to accepted balances.
    return rows.exclude(
        loan_id__in=PawnLoanNotice.objects.filter(
            workspace_id=workspace_id,
            source_risk_alert__isnull=False,
        ).values("loan_id")
    )


def with_open_alerts(rows, workspace_id):
    alerts = (
        LoanRiskAlert.objects.filter(
            workspace_id=workspace_id,
            loan_id=OuterRef("loan_id"),
            status="OPEN",
        )
        .order_by("pk")
        .values(
            condition=JSONObject(
                id=F("pk"),
                kind=F("alert_kind"),
                severity=F("severity"),
                event=F("source_event_id"),
            )
        )
    )
    return rows.annotate(open_conditions=ArraySubquery(alerts))


def rate_only_stale():
    return Q(
        status="STALE",
        error_message=RATE_CHANGED,
        source_provenance__calculation_contract=SNAPSHOT_CONTRACT,
        source_provenance__valuation__next_evidence_at=None,
        source_provenance__material_v1__isnull=False,
    )


def deferred_snapshots(workspace_id, as_of_date, now, *, material):
    """Only verified future deadlines can excuse a missing daily refresh."""
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Deferred assessments require the active Workspace.")
    support = current_snapshot_filter(F("as_of_date")) & Q(as_of_date__lt=as_of_date)
    if material:
        # Repricing may confirm the same decision without refreshing V14.
        # Only an exact, previously verified deadline can be resumed.
        support |= rate_only_stale()
    rows = LoanRiskSnapshot.objects.filter(
        support,
        workspace_id=workspace_id,
        refresh_due_at__gt=now,
        as_of_date__lte=as_of_date,
        as_of_date__gte=as_of_date - timedelta(days=7),
        failure_count=0,
    )
    if material:
        return with_open_alerts(
            without_risk_notices(rows, workspace_id), workspace_id
        ).filter(
            loan__current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            loan__current_balance__workspace_id=workspace_id,
            source_provenance__material_v1=JSONObject(
                until=F("refresh_due_at"),
                alerts=F("open_conditions"),
                fingerprint=F("assessment_fingerprint"),
            ),
        )
    return rows.filter(
        flags=[],
        severity="LOW",
        action_hint="NONE",
        source_provenance__contains=JSONObject(quiet_until_v1=F("refresh_due_at")),
    ).exclude(
        loan_id__in=LoanRiskAlert.objects.filter(
            workspace_id=workspace_id, status=LoanRiskAlert.Status.OPEN
        ).values("loan_id")
    )


def current_snapshot_filter(as_of_date, prefix=""):
    valuation = KeyTransform("valuation", F(f"{prefix}source_provenance"))
    deadline = KeyTextTransform("next_evidence_at", valuation)
    valid_deadline = Q(Regex(deadline, Value(EVIDENCE_DEADLINE_FORMAT))) & Q(
        Func(
            deadline,
            Value("timestamp with time zone"),
            function="pg_input_is_valid",
            output_field=BooleanField(),
        )
    )
    # Keep casts inside CASE. PostgreSQL can reorder separate WHERE guards.
    parsed_deadline = Case(
        When(valid_deadline, then=Cast(deadline, DateTimeField())),
        output_field=DateTimeField(),
    )
    valid_valuation = Q(IsNull(valuation, True)) | Q(
        Exact(
            Func(valuation, function="jsonb_typeof", output_field=CharField()),
            Value("object"),
        ),
    )
    return (
        Q(
            **{
                f"{prefix}status": "CURRENT",
                f"{prefix}as_of_date": as_of_date,
                f"{prefix}source_provenance__calculation_contract": SNAPSHOT_CONTRACT,
            }
        )
        & valid_valuation
        & (
            Q(IsNull(deadline, True))
            | Q(GreaterThan(parsed_deadline, Value(timezone.now())))
        )
    )


def filter_non_performing_loans(queryset, *, as_of_date):
    """Read accepted metal positions live and preserve the saved compatibility path."""
    from .rate_impact import projected_positions

    readings, compatibility = projected_positions(queryset, today=as_of_date)
    live = [pk for pk, row in readings.items() if row.non_performing]
    active = queryset.filter(workspace_id=current_tenant_workspace_id(), state="ACTIVE")
    matches = Q(pk__in=live)
    if compatibility:
        saved = _saved_non_performing(active.filter(pk__in=compatibility), as_of_date)
        matches |= Q(pk__in=saved.order_by().values("pk"))
    return active.filter(matches)


def _saved_non_performing(queryset, as_of_date):
    amount = DecimalField(max_digits=28, decimal_places=8)
    accepted_fees = Case(
        When(
            current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            current_balance__position_date__lte=as_of_date,
            then=F("current_balance__fees_outstanding"),
        ),
        output_field=amount,
    )
    queryset = with_assessment_amounts(
        queryset.filter(
            current_snapshot_filter(as_of_date, "risk_snapshot__"), state="ACTIVE"
        ).alias(assessment_status=Value("CURRENT"))
    ).alias(
        assessed_fees=Coalesce(
            assessment_evidence_amount("financial__fees_and_penalties"),
            accepted_fees,
            output_field=amount,
        )
    )
    return queryset.filter(
        Q(risk_snapshot__performance_class="SUBSTANDARD")
        | (
            usable_coverage_assessment()
            & Q(
                risk_snapshot__collateral_value__lt=F("risk_snapshot__exposure")
                - F("assessed_fees")
            )
        )
    )


def recorded_balances(workspace_id, today):
    from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

    return PawnLoanCurrentBalance.objects.filter(
        workspace_id=workspace_id, source="CURRENT_STATE", position_date__lte=today
    ).order_by()


def settled_loan_ids(workspace_id, today):
    return (
        recorded_balances(workspace_id, today)
        .filter(
            principal_outstanding=0,
            interest_outstanding=0,
            fees_outstanding=0,
            interest_review_required=False,
        )
        .values("loan_id")
    )


def _active_portfolio(as_of_date):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Risk portfolio requires an explicit Workspace context.")
    return PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE").annotate(
        assessment_status=Case(
            When(risk_snapshot__isnull=True, then=Value("UNASSESSED")),
            When(risk_snapshot__status="ERROR", then=Value("ERROR")),
            When(
                current_snapshot_filter(as_of_date, "risk_snapshot__"),
                then=Value("CURRENT"),
            ),
            default=Value("STALE"),
            output_field=CharField(),
        )
    )


@dataclass(frozen=True)
class RiskPortfolioSummary:
    loan_count: int
    total_exposure: Decimal | None
    total_overdue: Decimal | None
    error_count: int
    stale_count: int
    unassessed_count: int
    current_count: int
    unknown_coverage_count: int
    totals_complete: bool
    by_severity: tuple[dict, ...]
    by_register: tuple[dict, ...]
    provisional_count: int = 0
    unavailable_count: int = 0
    assumed_capture_count: int = 0
    inconsistent_calculation_count: int = 0
    financial_count: int = 0
    coverage_count: int = 0
    transaction_count: int = 0
    transaction_unknown_count: int = 0


def _attention_queryset(queryset, attention):
    if attention == "assessment":
        queryset = queryset.exclude(assessment_status="CURRENT")
    elif attention == "evidence":
        queryset = (
            with_assessment_amounts(queryset)
            .filter(assessment_status="CURRENT")
            .filter(~usable_coverage_assessment())
        )
    elif attention == "transactions":
        queryset = queryset.filter(assessment_status="CURRENT").filter(
            Q(risk_snapshot__source_provenance__transactions__complete=False)
            | Q(risk_snapshot__source_provenance__transactions__complete__isnull=True)
            | Q(risk_snapshot__source_provenance__transactions__complete=None)
        )
    elif attention == "measured":
        flags = Q()
        for flag in (
            "DPD_SUBSTANDARD",
            "PAYMENT_OVERDUE",
            "PAST_MATURITY",
            "MATURITY_APPROACHING",
            "LTV_WARNING",
            "LTV_BREACH",
            "LTV_CRITICAL",
        ):
            flags |= Q(risk_snapshot__flags__contains=[flag])
        queryset = queryset.filter(flags, assessment_status="CURRENT")
    elif attention == "shortfall":
        queryset = with_assessment_amounts(queryset).filter(
            usable_coverage_assessment(), shortfall__gt=0
        )
    elif attention == "financial":
        queryset = with_assessment_amounts(queryset).filter(
            usable_financial_assessment()
        )
    return queryset


def get_risk_portfolio(
    *,
    page=1,
    page_size=50,
    status=None,
    severity=None,
    performance_class=None,
    min_dpd=None,
    max_dpd=None,
    min_ltv=None,
    max_ltv=None,
    borrower_id=None,
    as_of_date=None,
    attention=None,
    exclude_settled=False,
):
    as_of_date = as_of_date or timezone.localdate()
    queryset = (
        _active_portfolio(as_of_date)
        .select_related("borrower", "risk_snapshot", "policy_snapshot")
        .prefetch_related("transaction_reviews", "loan_events")
    )
    if exclude_settled:
        queryset = queryset.exclude(
            pk__in=settled_loan_ids(current_tenant_workspace_id(), as_of_date)
        )
    filters = {}
    if status:
        filters["assessment_status"] = status
    if severity:
        filters["risk_snapshot__severity"] = severity
    if performance_class:
        filters["risk_snapshot__performance_class"] = performance_class
    if min_dpd is not None:
        filters["risk_snapshot__days_past_due__gte"] = min_dpd
    if max_dpd is not None:
        filters["risk_snapshot__days_past_due__lte"] = max_dpd
    if min_ltv is not None:
        filters["risk_snapshot__ltv_ratio__gte"] = min_ltv
    if max_ltv is not None:
        filters["risk_snapshot__ltv_ratio__lte"] = max_ltv
    if borrower_id:
        filters["borrower_id"] = borrower_id
    queryset = _attention_queryset(queryset, attention)
    # Metric filters describe current assessments only; old values aren't current facts.
    if any(
        value is not None and value != ""
        for value in (severity, performance_class, min_dpd, max_dpd, min_ltv, max_ltv)
    ):
        queryset = queryset.filter(assessment_status="CURRENT")
    queryset = queryset.filter(**filters).distinct().order_by("assessment_status", "pk")
    result = Paginator(queryset, min(max(int(page_size), 1), 200)).get_page(page)
    from .evidence_quality import loan_evidence_quality

    continued_capture = [
        loan
        for loan in result.object_list
        if (review := latest_transaction_review(loan))
        and review.future_capture == "ROKKAD_ONLY"
        and review.through_date <= as_of_date
    ]
    prefetch_related_objects(
        continued_capture,
        Prefetch("collateral_items", to_attr="capture_review_collateral"),
        Prefetch(
            "interest_accruals",
            queryset=PawnLoanInterestAccrual.objects.only("loan_id", "loan_event_id"),
            to_attr="capture_review_accruals",
        ),
    )
    for loan in result.object_list:
        loan.evidence_quality = loan_evidence_quality(loan, as_of_date=as_of_date)
    return result


def get_risk_portfolio_summary(*, as_of_date=None):
    today = as_of_date or timezone.localdate()
    queryset = with_assessment_amounts(_active_portfolio(today))
    current = Q(assessment_status="CURRENT")
    usable = usable_financial_assessment()
    coverage = usable_coverage_assessment()
    totals = queryset.aggregate(
        loan_count=Count("pk"),
        current_count=Count("pk", filter=current),
        unassessed_count=Count("pk", filter=Q(assessment_status="UNASSESSED")),
        stale_count=Count("pk", filter=Q(assessment_status="STALE")),
        error_count=Count("pk", filter=Q(assessment_status="ERROR")),
        financial_count=Count("pk", filter=usable),
        coverage_count=Count("pk", filter=coverage),
        unknown_coverage_count=Count("pk", filter=current & ~coverage),
        transaction_count=Count(
            "pk",
            filter=current
            & Q(risk_snapshot__source_provenance__transactions__complete=True),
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
        inconsistent_calculation_count=Count(
            "pk",
            filter=Q(
                assessment_status__in=("CURRENT", "ERROR"),
                risk_snapshot__source_provenance__financial__calculation_status="INCONSISTENT",
            ),
        ),
        unavailable_count=Count(
            "pk",
            filter=~usable
            | Q(risk_snapshot__exposure__isnull=True)
            | Q(risk_snapshot__overdue__isnull=True),
        ),
        total_exposure=Sum("risk_snapshot__exposure", filter=usable),
        total_overdue=Sum("risk_snapshot__overdue", filter=usable),
    )
    totals["transaction_unknown_count"] = (
        totals["current_count"]
        - totals["transaction_count"]
        - totals["provisional_count"]
    )
    complete = (
        totals["unavailable_count"] == 0
        and totals["transaction_count"] == totals["loan_count"]
        and totals["inconsistent_calculation_count"] == 0
    )
    for field in ("total_exposure", "total_overdue"):
        if totals["loan_count"] == 0:
            totals[field] = Decimal("0")
    assessed = queryset.filter(usable)
    return RiskPortfolioSummary(
        **totals,
        totals_complete=complete,
        by_severity=tuple(
            assessed.values(severity=F("risk_snapshot__severity"))
            .annotate(count=Count("pk"), exposure=Sum("risk_snapshot__exposure"))
            .order_by("severity")
        ),
        by_register=register_exposure(assessed),
    )


def register_exposure(assessed):
    return tuple(
        assessed.values("license__license_number", "series_id", "series__code")
        .annotate(count=Count("pk"), exposure=Sum("risk_snapshot__exposure"))
        .order_by("license__license_number", "series__code", "series_id")
    )
