from __future__ import annotations

from decimal import Decimal, InvalidOperation
from itertools import batched

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.orgs.models import Company, Membership
from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.access import LOANS_OWNER_ACTION
from apps.tenant_apps.loans.domain import CollateralCustodyState
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnCollateralStorageMovement,
    PawnPhysicalVerificationExpectation,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationResolution,
    PawnPhysicalVerificationSession,
    PawnStorageLocation,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.storage_operations import (
    remove_collateral_from_storage,
)

_COUNT_BATCH_SIZE = 250


class PawnPhysicalVerificationError(ValueError):
    pass


class PawnPhysicalVerificationBlockerError(PawnPhysicalVerificationError):
    pass


def unresolved_physical_verification_item_ids(item_ids):
    item_ids = tuple(int(value) for value in item_ids)
    if not item_ids:
        return ()
    rows = (
        PawnPhysicalVerificationObservation.objects.filter(
            collateral_item_id__in=item_ids,
            classification__in=(
                PawnPhysicalVerificationObservation.Classification.MISSING,
                PawnPhysicalVerificationObservation.Classification.MISPLACED,
                PawnPhysicalVerificationObservation.Classification.UNEXPECTED,
            ),
        )
        .filter(Q(resolution__isnull=True) | Q(resolution__outcome="DAMAGED"))
        .values_list("collateral_item_id", flat=True)
        .distinct()
    )
    return tuple(sorted(rows))


def assert_physical_verification_clear(item_ids, *, operation):
    blocked = unresolved_physical_verification_item_ids(item_ids)
    if blocked:
        raise PawnPhysicalVerificationBlockerError(
            f"{operation} is blocked by unresolved physical-verification evidence "
            f"for collateral item(s): {', '.join(map(str, blocked))}."
        )


def can_count(session, access):
    return access.can(LOANS_OWNER_ACTION) or (
        session.status == "OPEN"
        and access.membership is not None
        and access.membership.company_id == session.workspace_id
        and access.membership.pk in session.counter_membership_ids
        and access.actor.is_active
        and access.can("data.view")
        and access.can("data.edit")
    )


def eligible_counters(workspace):
    members = (
        Membership.objects.filter(company=workspace, user__is_active=True)
        .exclude(user_id=workspace.owner_id)
        .select_related("user")
        .order_by("user__username")
    )
    for member in members:
        access = resolve_workspace_access(actor=member.user, workspace=workspace)
        if access.membership and access.can("data.view") and access.can("data.edit"):
            yield member


def _require_counter(session, actor, item_id):
    access = resolve_workspace_access(actor=actor, workspace=session.workspace)
    if not can_count(session, access):
        raise PawnPhysicalVerificationError("You cannot count in this session.")
    if (
        not access.can(LOANS_OWNER_ACTION)
        and not session.expectations.filter(collateral_item_id=item_id).exists()
    ):
        raise PawnPhysicalVerificationError("Ask the owner to check unexpected stock.")


@transaction.atomic
def start_physical_verification(
    *, scope_location_id=None, actor, license_id=None, series_id=None, counter_ids=()
):
    from ..models import LoanLicense, LoanSeries
    from ..selectors.physical_verification import vault_stock

    workspace_id = _workspace_id()
    workspace = Company.objects.get(pk=workspace_id)
    _require_owner(workspace, actor)
    counters = set(counter_ids)
    if counters and not counters.issubset({m.pk for m in eligible_counters(workspace)}):
        raise PawnPhysicalVerificationError("Select current workspace editors only.")
    scope = None
    if scope_location_id:
        scope = PawnStorageLocation.objects.get(
            pk=scope_location_id, workspace=workspace, is_active=True
        )
        if scope.level == PawnStorageLocation.Level.BRANCH:
            raise PawnPhysicalVerificationError(
                "Select a vault or a location within it."
            )
    if series_id:
        series = LoanSeries.objects.get(pk=series_id, workspace=workspace)
        if license_id and series.license_id != license_id:
            raise PawnPhysicalVerificationError("Select a register under this licence.")
        license_id = series.license_id
    if license_id:
        LoanLicense.objects.get(pk=license_id, workspace=workspace)
    held = vault_stock(workspace, totals_required=False)[1]
    if scope:
        held = held.filter(current_storage_location_id__in=_descendant_ids(scope))
    if license_id:
        held = held.filter(loan__license_id=license_id)
    if series_id:
        held = held.filter(loan__series_id=series_id)
    items = (
        held.select_for_update(of=("self",))
        .order_by("pk")
        .values(
            "pk",
            "current_storage_location_id",
            "custody_state",
            "loan__loan_number",
            "description",
            "packet_number",
            "paid_held",
        )
        .iterator(chunk_size=_COUNT_BATCH_SIZE)
    )
    session = PawnPhysicalVerificationSession.objects.create(
        workspace_id=workspace_id,
        scope_location=scope,
        scope_license_id=license_id,
        scope_series_id=series_id,
        started_by=actor,
        counter_membership_ids=sorted(counters),
    )
    # Keep the same transaction and row locks across the whole count.
    for batch in batched(items, _COUNT_BATCH_SIZE):
        PawnPhysicalVerificationExpectation.objects.bulk_create(
            [
                PawnPhysicalVerificationExpectation(
                    workspace_id=workspace_id,
                    session=session,
                    collateral_item_id=item["pk"],
                    expected_location_id=item["current_storage_location_id"],
                    custody_state_snapshot=item["custody_state"],
                    # Draft and cancelled pledges can hold articles without an issued ticket.
                    loan_number_snapshot=item["loan__loan_number"] or "",
                    item_description_snapshot=item["description"],
                    packet_number=item["packet_number"],
                    paid_held=item["paid_held"],
                )
                for item in batch
            ]
        )
    if not session.expectations.exists():
        raise PawnPhysicalVerificationError(
            "The selected storage scope contains no in-vault collateral to verify."
        )
    return session


@transaction.atomic
def record_physical_verification_observation(
    session_id,
    *,
    collateral_item_id,
    classification,
    observed_location_id=None,
    notes="",
    sealed_packet=None,
    actor,
):
    workspace_id = _workspace_id()
    session = (
        PawnPhysicalVerificationSession.objects.select_for_update(of=("self",))
        .select_related("workspace", "scope_location")
        .get(pk=session_id, workspace_id=workspace_id)
    )
    _require_counter(session, actor, collateral_item_id)
    if session.status != PawnPhysicalVerificationSession.Status.OPEN:
        raise PawnPhysicalVerificationError(
            "Completed verification sessions cannot change."
        )
    item = PawnCollateralItem.objects.select_for_update().get(
        pk=collateral_item_id, loan__workspace_id=workspace_id
    )
    if session.observations.filter(collateral_item=item).exists():
        raise PawnPhysicalVerificationError(
            "This item was already checked in this verification session."
        )
    expectation = session.expectations.filter(collateral_item=item).first()
    try:
        classification = PawnPhysicalVerificationObservation.Classification(
            classification
        )
    except ValueError as exc:
        raise PawnPhysicalVerificationError(
            "Unknown verification classification."
        ) from exc
    observed = None
    if observed_location_id:
        observed = PawnStorageLocation.objects.get(
            pk=observed_location_id, workspace_id=workspace_id, is_active=True
        )
    if classification == PawnPhysicalVerificationObservation.Classification.UNEXPECTED:
        if expectation is not None or observed is None:
            raise PawnPhysicalVerificationError(
                "Unexpected observations require an item outside the frozen scope and an observed location."
            )
        if session.scope_location_id and observed.pk not in _descendant_ids(
            session.scope_location
        ):
            raise PawnPhysicalVerificationError(
                "Unexpected collateral must be observed inside the frozen location scope."
            )
    else:
        if expectation is None:
            raise PawnPhysicalVerificationError(
                "The item was not expected in this verification scope."
            )
        if classification == PawnPhysicalVerificationObservation.Classification.FOUND:
            if observed is None and (
                item.custody_state != expectation.custody_state_snapshot
                or item.current_storage_location_id != expectation.expected_location_id
            ):
                raise PawnPhysicalVerificationError(
                    "Custody changed since counting began. Select the actual observed location."
                )
            observed = observed or expectation.expected_location
            if observed and observed.pk != expectation.expected_location_id:
                raise PawnPhysicalVerificationError(
                    "Use Misplaced when the observed location differs."
                )
        elif (
            classification == PawnPhysicalVerificationObservation.Classification.MISSING
        ):
            if observed is not None:
                raise PawnPhysicalVerificationError(
                    "A missing item cannot have an observed location."
                )
        elif (
            classification
            == PawnPhysicalVerificationObservation.Classification.MISPLACED
        ):
            if observed is None or observed.pk == expectation.expected_location_id:
                raise PawnPhysicalVerificationError(
                    "Misplaced evidence requires a different observed location."
                )
    return PawnPhysicalVerificationObservation.objects.create(
        session=session,
        expectation=expectation,
        collateral_item=item,
        classification=classification,
        sealed_packet=sealed_packet,
        observed_location=observed,
        notes=str(notes or "").strip(),
        recorded_by=actor,
    )


@transaction.atomic
def observe_packet(
    session_id, *, actor, item_id, classification, observed_location_id=None
):
    """One counter's sealed-packet observation, linked to each affected article."""
    workspace_id = _workspace_id()
    session = PawnPhysicalVerificationSession.objects.select_for_update(
        of=("self",)
    ).get(workspace_id=workspace_id, pk=session_id)
    _require_counter(session, actor, item_id)
    anchor = PawnCollateralItem.objects.get(pk=item_id, workspace_id=workspace_id)
    members = list(
        PawnCollateralItem.objects.select_for_update()
        .filter(
            workspace_id=workspace_id,
            loan_id=anchor.loan_id,
            packet_number=anchor.packet_number,
            custody_state="IN_VAULT",
        )
        .order_by("pk")
    )
    frozen = list(
        session.expectations.filter(
            collateral_item__loan_id=anchor.loan_id,
            packet_number=anchor.packet_number,
        ).order_by("collateral_item_id")
    )
    if not members or anchor.pk not in {item.pk for item in members}:
        raise PawnPhysicalVerificationError(
            "Review current custody before counting this packet."
        )
    if session.observations.filter(collateral_item__in=members).exists():
        raise PawnPhysicalVerificationError(
            "Already checked in full or in part. Review observations."
        )
    if classification != "UNEXPECTED":
        if (
            [item.pk for item in members] != [row.collateral_item_id for row in frozen]
            or any(
                item.current_storage_location_id != row.expected_location_id
                for item, row in zip(members, frozen)
            )
            or len({item.current_storage_location_id for item in members}) != 1
        ):
            raise PawnPhysicalVerificationError(
                "Packet contents or location differ from the frozen scope. Check articles individually."
            )
    for item in members:
        record_physical_verification_observation(
            session.pk,
            actor=actor,
            collateral_item_id=item.pk,
            classification=classification,
            observed_location_id=observed_location_id,
            sealed_packet=anchor.packet_number,
            notes="Packet count only. Contents not inspected.",
        )
    return anchor


@transaction.atomic
def complete_physical_verification(session_id, *, actor):
    workspace_id = _workspace_id()
    session = (
        PawnPhysicalVerificationSession.objects.select_for_update(of=("self",))
        .select_related("workspace")
        .get(pk=session_id, workspace_id=workspace_id)
    )
    _require_owner(session.workspace, actor)
    if session.status == PawnPhysicalVerificationSession.Status.COMPLETED:
        return session
    missing_count = session.expectations.filter(observation__isnull=True).count()
    if missing_count:
        raise PawnPhysicalVerificationError(
            f"Record an observation for all frozen items; {missing_count} remain."
        )
    session.status = PawnPhysicalVerificationSession.Status.COMPLETED
    session.completed_by = actor
    session.completed_at = timezone.now()
    session.save(update_fields=["status", "completed_by", "completed_at"])
    return session


@transaction.atomic
def resolve_physical_verification_discrepancy(
    observation_id,
    *,
    outcome,
    reason,
    current_market_value=None,
    agreed_compensation=None,
    compensation_reference="",
    actor,
):
    workspace_id = _workspace_id()
    observation = PawnPhysicalVerificationObservation.objects.select_for_update().get(
        pk=observation_id, session__workspace_id=workspace_id
    )
    _require_owner(observation.session.workspace, actor)
    if observation.session.status != PawnPhysicalVerificationSession.Status.COMPLETED:
        raise PawnPhysicalVerificationError(
            "Complete the verification session before resolution."
        )
    if (
        observation.classification
        == PawnPhysicalVerificationObservation.Classification.FOUND
    ):
        raise PawnPhysicalVerificationError(
            "Found observations do not require resolution."
        )
    if hasattr(observation, "resolution"):
        return observation.resolution
    try:
        outcome = PawnPhysicalVerificationResolution.Outcome(outcome)
    except ValueError as exc:
        raise PawnPhysicalVerificationError(
            "Unknown discrepancy resolution outcome."
        ) from exc
    reason = str(reason or "").strip()
    if not reason:
        raise PawnPhysicalVerificationError(
            "A reason is required for discrepancy resolution."
        )
    market = _money_or_none(current_market_value)
    agreed = _money_or_none(agreed_compensation)
    reference = str(compensation_reference or "").strip()
    if outcome == PawnPhysicalVerificationResolution.Outcome.LOST_COMPENSATED:
        if (
            observation.classification
            != PawnPhysicalVerificationObservation.Classification.MISSING
        ):
            raise PawnPhysicalVerificationError(
                "Only a missing item can be classified as lost."
            )
        if (
            market is None
            or market <= 0
            or agreed is None
            or agreed <= 0
            or not reference
        ):
            raise PawnPhysicalVerificationError(
                "Lost collateral requires market value, negotiated compensation, and cash-settlement reference."
            )
    elif any(value is not None for value in (market, agreed)) or reference:
        raise PawnPhysicalVerificationError(
            "Compensation evidence is only valid for lost collateral."
        )
    if outcome == PawnPhysicalVerificationResolution.Outcome.LOCATION_CORRECTED:
        if observation.observed_location_id is None:
            raise PawnPhysicalVerificationError(
                "Location correction requires an observed location."
            )
        _correct_location(observation, actor=actor)
    if outcome == PawnPhysicalVerificationResolution.Outcome.CONFIRMED_FOUND:
        if observation.classification not in {
            PawnPhysicalVerificationObservation.Classification.MISSING,
            PawnPhysicalVerificationObservation.Classification.MISPLACED,
            PawnPhysicalVerificationObservation.Classification.UNEXPECTED,
        }:
            raise PawnPhysicalVerificationError(
                "This discrepancy cannot be confirmed found."
            )
    if outcome == PawnPhysicalVerificationResolution.Outcome.LOST_COMPENSATED:
        remove_collateral_from_storage(
            observation.collateral_item,
            workflow_source="VERIFICATION_LOSS",
            source_reference=str(observation.pk),
            actor=actor,
        )
    return PawnPhysicalVerificationResolution.objects.create(
        observation=observation,
        outcome=outcome,
        reason=reason,
        current_market_value=market,
        agreed_compensation=agreed,
        compensation_reference=reference,
        resolved_by=actor,
    )


def _correct_location(observation, *, actor):
    item = PawnCollateralItem.objects.select_for_update().get(
        pk=observation.collateral_item_id, workspace_id=observation.workspace_id
    )
    if item.custody_state != CollateralCustodyState.IN_VAULT.value:
        raise PawnPhysicalVerificationError("Only held collateral can change location.")
    if observation.expectation_id and (
        item.current_storage_location_id != observation.expectation.expected_location_id
    ):
        raise PawnPhysicalVerificationError(
            "Storage changed since the count. Review custody."
        )
    destination = PawnStorageLocation.objects.select_for_update().get(
        pk=observation.observed_location_id, workspace_id=observation.workspace_id
    )
    if not destination.is_active or destination.level not in (
        PawnStorageLocation.Level.BOX,
        PawnStorageLocation.Level.SLOT,
    ):
        raise PawnPhysicalVerificationError("Choose an active box or slot.")
    if destination.capacity is not None:
        occupied = destination.current_collateral_items.exclude(pk=item.pk).count()
        if occupied >= destination.capacity:
            raise PawnPhysicalVerificationError("The observed location is at capacity.")
    movement = PawnCollateralStorageMovement.objects.create(
        collateral_item=item,
        from_location=item.current_storage_location,
        to_location=destination,
        kind=(
            PawnCollateralStorageMovement.Kind.TRANSFER
            if item.current_storage_location_id
            else PawnCollateralStorageMovement.Kind.PLACEMENT
        ),
        reason="Physical-verification discrepancy correction.",
        workflow_source="VERIFICATION_RESOLUTION",
        source_reference=str(observation.pk),
        moved_by=actor,
    )
    item.current_storage_location = destination
    item.save(update_fields=["current_storage_location", "updated_at"])
    return movement


def _descendant_ids(scope):
    ids = {scope.pk}
    frontier = {scope.pk}
    while frontier:
        children = set(
            PawnStorageLocation.objects.filter(
                workspace_id=scope.workspace_id, parent_id__in=frontier
            ).values_list("pk", flat=True)
        )
        frontier = children - ids
        ids.update(children)
    return tuple(ids)


def _workspace_id():
    value = current_tenant_workspace_id()
    if value is None:
        raise PawnPhysicalVerificationError(
            "Physical verification requires an active tenant schema."
        )
    return value


def _require_owner(workspace, actor):
    access = resolve_workspace_access(actor=actor, workspace=workspace)
    if not access.can(LOANS_OWNER_ACTION):
        raise PawnPhysicalVerificationError(
            "Only the workspace Owner may perform this action."
        )


def _money_or_none(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PawnPhysicalVerificationError(
            "Compensation amounts must be valid currency values."
        ) from exc


__all__ = [
    "PawnPhysicalVerificationBlockerError",
    "PawnPhysicalVerificationError",
    "assert_physical_verification_clear",
    "complete_physical_verification",
    "record_physical_verification_observation",
    "resolve_physical_verification_discrepancy",
    "start_physical_verification",
    "unresolved_physical_verification_item_ids",
]
