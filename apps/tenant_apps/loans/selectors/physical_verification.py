"""Operator-facing read model for a frozen collateral verification session."""

from dataclasses import dataclass

from django.core.paginator import Paginator
from django.db.models import Count, Q

from apps.tenant_apps.loans.integrations.notice_delivery import (
    get_pawn_notice_delivery_states,
)
from apps.tenant_apps.loans.models import LoanOperationalNotice, PawnCollateralItem


def count_contributions(session, rows=None):
    observations = session.observations.filter(expectation__isnull=False)
    if rows is not None:
        observations = observations.filter(expectation__in=rows)
    return list(
        observations.values("recorded_by__username")
        .annotate(articles=Count("pk"))
        .order_by("recorded_by__username")
    )


def vault_stock(workspace, *, ticket="", group="", totals_required=True):
    """Always use physical custody. A zero recorded balance does not release a packet."""
    held = PawnCollateralItem.objects.filter(
        workspace=workspace, custody_state="IN_VAULT"
    )
    from django.utils import timezone
    from .risk_portfolio import settled_loan_ids

    paid = Q(loan_id__in=settled_loan_ids(workspace.pk, timezone.localdate()))
    unplaced = Q(current_storage_location__isnull=True)
    from django.db.models.functions import Concat
    from django.db.models import Case, When, Value, CharField

    packet = Concat("loan_id", Value("/"), "packet_number", output_field=CharField())
    totals = (
        held.aggregate(
            held=Count(packet, distinct=True),
            unplaced=Count(packet, distinct=True, filter=unplaced),
            paid=Count(packet, distinct=True, filter=paid),
        )
        if totals_required
        else {}
    )
    if group == "unplaced":
        held = held.filter(unplaced)
    elif group == "paid":
        # Keep this as a membership test, as in the totals. On a freshly
        # populated workspace a semi-join can rescan every balance per item.
        held = held.filter(Case(When(paid, then=True), default=False))
    if ticket:
        held = held.filter(loan__loan_number__iexact=ticket)
    return totals, held.annotate(paid_held=paid).select_related(
        "loan__license", "loan__series", "current_storage_location"
    ).order_by("loan__loan_number", "pk")


@dataclass(frozen=True)
class VerificationNoticeRow:
    notice: object
    status: str
    attempt_count: int
    last_attempt_at: object | None
    external_reference: str
    failure_reason: str


@dataclass(frozen=True)
class VerificationObservationRow:
    observation: object
    notices: tuple[VerificationNoticeRow, ...]
    blocks_operations: bool


@dataclass(frozen=True)
class PhysicalVerificationDetail:
    expectations: object
    observation_page: object
    observation_rows: tuple[VerificationObservationRow, ...]
    expected_count: int
    observed_expected_count: int
    pending_count: int
    discrepancy_count: int
    unresolved_count: int
    can_complete: bool


def get_physical_verification_detail(
    session, *, page=1, results=1, pending=False, discrepancies=False, rows=None
) -> PhysicalVerificationDetail:
    expected = session.expectations.all() if rows is None else rows
    counts = expected.aggregate(total=Count("pk"), checked=Count("observation"))
    if pending:
        expected = expected.filter(observation__isnull=True)
    expectations = Paginator(
        expected.select_related(
            "expected_location__parent__parent__parent__parent",
            "observation",
            "collateral_item__current_storage_location",
            "collateral_item__loan",
        ).order_by("expected_location__code", "collateral_item_id"),
        40,
    ).get_page(page)
    observations = session.observations.all()
    if rows is not None:
        observations = observations.filter(expectation__in=rows)
    issues = observations.exclude(classification="FOUND")
    issue_counts = issues.aggregate(
        total=Count("pk"),
        blocked=Count(
            "pk", filter=Q(resolution__isnull=True) | Q(resolution__outcome="DAMAGED")
        ),
    )
    if discrepancies:
        observations = issues
    observation_page = Paginator(
        observations.select_related(
            "collateral_item__loan",
            "observed_location__parent__parent__parent__parent",
            "expectation__expected_location__parent__parent__parent__parent",
            "recorded_by",
            "resolution",
        ).order_by("-recorded_at", "-pk"),
        40,
    ).get_page(results)
    notices = tuple(
        LoanOperationalNotice.objects.filter(
            source_verification_observation_id__in=[o.pk for o in observation_page]
        ).order_by("-created_at", "-pk")
    )
    states = get_pawn_notice_delivery_states(
        notice.notification_job_id for notice in notices
    )
    notices_by_observation = {}
    for notice in notices:
        state = states.get(notice.notification_job_id)
        notices_by_observation.setdefault(
            notice.source_verification_observation_id, []
        ).append(
            VerificationNoticeRow(
                notice=notice,
                status=state.status if state else "MISSING",
                attempt_count=state.attempt_count if state else 0,
                last_attempt_at=state.last_attempt_at if state else None,
                external_reference=state.external_reference if state else "",
                failure_reason=(
                    state.failure_reason
                    if state
                    else "The linked Notify delivery job is missing."
                ),
            )
        )

    observation_rows = []
    for observation in observation_page:
        is_discrepancy = observation.classification != "FOUND"
        resolution = getattr(observation, "resolution", None)
        blocks_operations = is_discrepancy and (
            resolution is None or resolution.outcome == "DAMAGED"
        )
        observation_rows.append(
            VerificationObservationRow(
                observation=observation,
                notices=tuple(notices_by_observation.get(observation.pk, ())),
                blocks_operations=blocks_operations,
            )
        )

    expected_count = counts["total"]
    observed_expected_count = counts["checked"]
    pending_count = expected_count - observed_expected_count
    return PhysicalVerificationDetail(
        expectations=expectations,
        observation_page=observation_page,
        observation_rows=tuple(observation_rows),
        expected_count=expected_count,
        observed_expected_count=observed_expected_count,
        pending_count=pending_count,
        discrepancy_count=issue_counts["total"],
        unresolved_count=issue_counts["blocked"],
        can_complete=session.status == "OPEN" and pending_count == 0,
    )


__all__ = [
    "PhysicalVerificationDetail",
    "VerificationNoticeRow",
    "VerificationObservationRow",
    "get_physical_verification_detail",
]


def packet_counts(session, rows=None):
    """Count each frozen packet once per applicable exception category."""
    from collections import Counter
    from django.db.models import Max

    totals = Counter()
    expected = session.expectations.all() if rows is None else rows
    groups = (
        expected.filter(packet_number__isnull=False)
        .order_by()
        .values("collateral_item__loan_id", "packet_number")
        .annotate(
            items=Count("id"),
            observed=Count("observation"),
            missing=Count("id", filter=Q(observation__classification="MISSING")),
            misplaced=Count("id", filter=Q(observation__classification="MISPLACED")),
            paid=Max("pk", filter=Q(paid_held=True)),
        )
    )
    for row in groups.iterator(chunk_size=500):
        totals["expected"] += 1
        if row["paid"]:
            totals["paid"] += 1
        if row["observed"] < row["items"]:
            totals["pending"] += 1
        elif not row["missing"] and not row["misplaced"]:
            totals["verified"] += 1
        for key in ("missing", "misplaced"):
            if row[key]:
                totals[key] += 1
    totals["unexpected"] = (
        0
        if rows is not None
        else (
            session.observations.filter(
                classification="UNEXPECTED", sealed_packet__isnull=False
            )
            .order_by()
            .values("collateral_item__loan_id", "sealed_packet")
            .distinct()
            .count()
        )
    )
    return dict(totals)


def packet_page(expected, mode, number):
    """Group only visible frozen articles. A partial check still needs attention."""
    from django.db.models import F, Min

    groups = (
        expected.filter(packet_number__isnull=False)
        .values("collateral_item__loan_id", "packet_number")
        .annotate(
            anchor=(
                Min("pk", filter=Q(observation__isnull=True))
                if mode == "pending"
                else Min("pk")
            ),
            articles=Count("pk"),
            checked=Count("observation"),
            issues=Count(
                "pk", filter=Q(observation__classification__in=["MISSING", "MISPLACED"])
            ),
        )
        .order_by("collateral_item__loan_id", "packet_number")
    )
    if mode == "found":
        groups = groups.filter(checked=F("articles"), issues=0)
    elif mode == "issues":
        groups = groups.filter(issues__gt=0)
    else:
        groups = groups.filter(checked__lt=F("articles"))
    page = Paginator(groups, 25).get_page(number)
    anchors = expected.select_related(
        "collateral_item__loan__series",
        "collateral_item__loan__license",
        "expected_location",
    ).in_bulk([group["anchor"] for group in page])
    for group in page:
        group["item"] = anchors.get(group["anchor"])
    return page
