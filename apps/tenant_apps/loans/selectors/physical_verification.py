"""Operator-facing read model for a frozen collateral verification session."""

from dataclasses import dataclass

from django.core.paginator import Paginator
from django.db.models import Count, Q

from apps.tenant_apps.loans.integrations.notice_delivery import (
    get_pawn_notice_delivery_states,
)
from apps.tenant_apps.loans.models import LoanOperationalNotice, PawnCollateralItem


def vault_stock(workspace, *, ticket="", group=""):
    """Always use physical custody. A zero recorded balance does not release a packet."""
    held = PawnCollateralItem.objects.filter(
        workspace=workspace, custody_state="IN_VAULT"
    )
    paid = Q(
        loan__current_balance__source="CURRENT_STATE",
        loan__current_balance__principal_outstanding=0,
        loan__current_balance__interest_outstanding=0,
        loan__current_balance__fees_outstanding=0,
        loan__current_balance__interest_review_required=False,
    )
    unplaced = Q(current_storage_location__isnull=True)
    totals = held.aggregate(
        held=Count("pk"),
        unplaced=Count("pk", filter=unplaced),
        paid=Count("pk", filter=paid),
    )
    if group == "unplaced":
        held = held.filter(unplaced)
    elif group == "paid":
        held = held.filter(paid)
    if ticket:
        held = held.filter(loan__loan_number__iexact=ticket)
    return totals, held.annotate(paid_held=paid).select_related(
        "loan", "current_storage_location"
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
    session, *, page=1, results=1, pending=False, discrepancies=False
) -> PhysicalVerificationDetail:
    expected = session.expectations.all()
    counts = expected.aggregate(total=Count("pk"), checked=Count("observation"))
    if pending:
        expected = expected.filter(observation__isnull=True)
    expectations = Paginator(
        expected.select_related(
            "expected_location__parent__parent__parent__parent",
            "observation",
            "collateral_item__current_storage_location",
        ).order_by("expected_location__code", "collateral_item_id"),
        40,
    ).get_page(page)
    observations = session.observations.all()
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
