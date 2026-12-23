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


def unresolved_verifications():
    return PawnPhysicalVerificationObservation.objects.filter(
        classification__in=("MISSING", "MISPLACED", "UNEXPECTED"),
    ).filter(Q(resolution__isnull=True) | Q(resolution__outcome="DAMAGED"))


def unresolved_physical_verification_item_ids(item_ids):
    rows = (
        unresolved_verifications()
        .filter(collateral_item_id__in=tuple(int(value) for value in item_ids))
        .values_list("collateral_item_id", flat=True)
    )
    return tuple(sorted(set(rows)))


def _refresh_custody_coverage(item):
    from .risk_scheduling import invalidate_loan_monitoring

    invalidate_loan_monitoring(
        item.loan, message="Physical verification changed. Refresh coverage."
    )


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


def assigned_expectations(session, access):
    rows = session.expectations.all()
    if not access.can(LOANS_OWNER_ACTION) and session.count_policy.get("zones"):
        zone = session.count_policy["zones"].get(str(access.membership.pk), {})
        rows = rows.filter(expected_location_id__in=zone.get("locations", []))
    return rows


def _require_counter(session, actor, item_id):
    access = resolve_workspace_access(actor=actor, workspace=session.workspace)
    if not can_count(session, access):
        raise PawnPhysicalVerificationError("You cannot count in this session.")
    if (
        not access.can(LOANS_OWNER_ACTION)
        and not assigned_expectations(session, access)
        .filter(collateral_item_id=item_id)
        .exists()
    ):
        raise PawnPhysicalVerificationError(
            "Outside your area. Ask the owner to check unexpected stock."
        )
    return access


@transaction.atomic
def start_physical_verification(
    *,
    scope_location_id=None,
    actor,
    license_id=None,
    series_id=None,
    counter_ids=(),
    zones=None,
    blind=False,
):
    from ..models import LoanLicense, LoanSeries
    from ..selectors.physical_verification import vault_stock

    workspace_id = _workspace_id()
    workspace = Company.objects.get(pk=workspace_id)
    _require_owner(workspace, actor)
    counters = set(counter_ids)
    roster = (
        {
            m.pk: m.user.get_username()
            for m in eligible_counters(workspace)
            if m.pk in counters
        }
        if counters
        else {}
    )
    if counters != set(roster):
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
    zones = zones or {}
    if blind and not counters:
        raise PawnPhysicalVerificationError("Select teammates for a blind count.")
    if zones and set(zones) != counters:
        raise PawnPhysicalVerificationError(
            "Assign one area to each selected teammate or leave all areas blank."
        )
    frozen_zones = {}
    used = set()
    scope_ids = set(_descendant_ids(scope)) if scope else None
    for member, location_id in zones.items():
        location = PawnStorageLocation.objects.filter(
            workspace=workspace,
            pk=location_id,
            is_active=True,
            level__in=["VAULT", "CABINET", "BOX", "SLOT"],
        ).first()
        if not location or (scope_ids is not None and location.pk not in scope_ids):
            raise PawnPhysicalVerificationError(
                "Choose an active area inside the count scope."
            )
        locations = set(_descendant_ids(location))
        if used & locations:
            raise PawnPhysicalVerificationError("Assigned areas cannot overlap.")
        used.update(locations)
        frozen_zones[str(member)] = {
            "member": roster[member],
            "name": location.path_label,
            "locations": sorted(locations),
        }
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
        count_policy={
            "blind": bool(blind),
            "zones": frozen_zones,
            "roster": list(roster.values()),
        },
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


def record_physical_verification_observation(
    session_id,
    *,
    collateral_item_id,
    classification,
    actor,
    observed_location_id=None,
    notes="",
):
    return _record_observation(
        session_id,
        collateral_item_id=collateral_item_id,
        classification=classification,
        actor=actor,
        observed_location_id=observed_location_id,
        notes=notes,
    )


@transaction.atomic
def _record_observation(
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
    access = _require_counter(session, actor, collateral_item_id)
    if session.blind_active and not access.can(LOANS_OWNER_ACTION):
        if not sealed_packet or classification != "PRESENT":
            raise PawnPhysicalVerificationError("Use the blind packet scanner.")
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
    if (
        classification == "PRESENT"
        and session.blind_active
        and expectation
        and sealed_packet
    ):
        if expectation.expected_location_id and not observed_location_id:
            raise PawnPhysicalVerificationError(
                "Select the physical location or ask the owner to review."
            )
        classification = (
            "FOUND"
            if observed_location_id == expectation.expected_location_id
            else "MISPLACED"
        )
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
    if classification != "FOUND":
        _refresh_custody_coverage(item)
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
    access = _require_counter(session, actor, item_id)
    if (
        session.blind_active
        and not access.can(LOANS_OWNER_ACTION)
        and classification != "PRESENT"
    ):
        raise PawnPhysicalVerificationError("Use the blind packet scanner.")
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
        _record_observation(
            session.pk,
            actor=actor,
            collateral_item_id=item.pk,
            classification=classification,
            observed_location_id=observed_location_id,
            sealed_packet=anchor.packet_number,
            notes="Packet count only. Contents not inspected.",
        )
    return anchor


def recount_candidates(session):
    members = {
        m.user_id: m.user.get_username()
        for m in eligible_counters(session.workspace)
        if m.pk in session.counter_membership_ids
    }
    members[session.workspace.owner_id] = session.workspace.owner.get_username()
    return members


@transaction.atomic
def count_action(
    session_id,
    *,
    actor,
    action,
    observation_id=None,
    reviewer=None,
    result=None,
    notes="",
    location_id=None,
):
    session = (
        PawnPhysicalVerificationSession.objects.select_for_update(of=("self",))
        .select_related("workspace")
        .get(pk=session_id, workspace_id=_workspace_id())
    )
    access = resolve_workspace_access(actor=actor, workspace=session.workspace)
    if session.status != "OPEN" or not can_count(session, access):
        raise PawnPhysicalVerificationError("This count is unavailable.")
    event = {
        "kind": action,
        "actor": actor.pk,
        "name": actor.get_username(),
        "at": timezone.now().isoformat(),
    }
    if action == "reveal":
        _require_owner(session.workspace, actor)
        if not session.blind_active:
            raise PawnPhysicalVerificationError("Blind counting has already ended.")
    elif action in ("assign", "recount", "waive") and not session.blind_active:
        observation = (
            session.observations.exclude(classification="FOUND")
            .filter(pk=observation_id)
            .first()
        )
        if not observation:
            raise PawnPhysicalVerificationError("Choose a discrepancy in this count.")
        previous = session.recounts.get(observation.pk)
        if previous and previous["kind"] == "recount":
            raise PawnPhysicalVerificationError("This recount is already recorded.")
        event["observation"] = observation.pk
        if action == "waive":
            _require_owner(session.workspace, actor)
            if (
                not previous
                or previous["kind"] != "assign"
                or set(recount_candidates(session)) - {observation.recorded_by_id}
                or not notes.strip()
                or len(notes) > 500
            ):
                raise PawnPhysicalVerificationError(
                    "Reassign the recount when an independent auditor is available. Otherwise document the reason."
                )
            event["notes"] = notes.strip()
        elif action == "assign":
            _require_owner(session.workspace, actor)
            candidates = recount_candidates(session)
            if reviewer not in candidates or reviewer == observation.recorded_by_id:
                raise PawnPhysicalVerificationError(
                    "Choose a different active team member."
                )
            event.update(reviewer=reviewer, reviewer_name=candidates[reviewer])
        else:
            if (
                not previous
                or previous["kind"] != "assign"
                or actor.pk != previous["reviewer"]
                or actor.pk == observation.recorded_by_id
            ):
                raise PawnPhysicalVerificationError(
                    "Only the assigned second auditor can recount."
                )
            if (
                result not in ("PRESENT", "ABSENT")
                or not notes.strip()
                or len(notes) > 500
            ):
                raise PawnPhysicalVerificationError(
                    "Record present or absent and a short recount note."
                )
            location = None
            if location_id:
                location = PawnStorageLocation.objects.filter(
                    workspace=session.workspace,
                    pk=location_id,
                    is_active=True,
                    level__in=["BOX", "SLOT"],
                ).first()
                if not location or result == "ABSENT":
                    raise PawnPhysicalVerificationError("Check the observed location.")
            event.update(
                result=result,
                notes=notes.strip(),
                location_id=location_id,
                location=str(location) if location else "",
            )
    else:
        raise PawnPhysicalVerificationError(
            "End blind counting before assigning recounts."
        )
    # The locked row and PostgreSQL trigger allow exactly one append.
    PawnPhysicalVerificationSession.objects.filter(pk=session.pk).update(
        count_events=[*session.count_events, event]
    )
    return event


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
    if session.blind_active:
        raise PawnPhysicalVerificationError("End blind counting before completion.")
    if any(event["kind"] == "assign" for event in session.recounts.values()):
        raise PawnPhysicalVerificationError(
            "Finish pending independent recounts first."
        )
    missing_count = session.expectations.filter(observation__isnull=True).count()
    if missing_count:
        raise PawnPhysicalVerificationError(
            f"Record an observation for all frozen items; {missing_count} remain."
        )
    session.status = PawnPhysicalVerificationSession.Status.COMPLETED
    session.completed_by = actor
    session.completed_at = timezone.now()
    from .verification_report import sign_count

    session.signed_report = sign_count(session)
    session.save(
        update_fields=["status", "completed_by", "completed_at", "signed_report"]
    )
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
    _refresh_custody_coverage(observation.collateral_item)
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
