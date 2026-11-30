"""Strict newest-first PawnLoan event reversal workflow."""

from dataclasses import dataclass
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.access import LOANS_ADMIN_ACTION
from apps.tenant_apps.loans.domain import (
    PawnLoanEventKind,
    PawnLoanState,
    TransactionKind,
)
from apps.tenant_apps.loans.integrations import reversal_payload
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanEvent,
    PawnCollateralCustodyEvent,
    PawnCollateralItem,
    PawnLoanReleaseReversal,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.event_recording import (
    record_loan_event,
)
from apps.tenant_apps.loans.services.obligations import (
    reverse_event_obligation_allocations,
    reverse_event_schedule_change,
)
from apps.tenant_apps.loans.services.pawn_disbursal import (
    assert_pawn_loan_financial_actions_allowed,
)

REVERSIBLE_EVENT_KINDS = frozenset(
    {
        TransactionKind.DISBURSAL.value,
        TransactionKind.REPAYMENT.value,
        TransactionKind.INTEREST_ACCRUAL.value,
        TransactionKind.INTEREST_CAPITALIZATION.value,
        TransactionKind.RELEASE_RECEIPT.value,
        TransactionKind.AUCTION_RECOVERY.value,
        TransactionKind.RENEWAL_SETTLEMENT.value,
        TransactionKind.RENEWAL_OPENING.value,
    }
)


class PawnReversalError(ValueError):
    pass


@dataclass(frozen=True)
class PawnReversalResult:
    original_event: PawnLoanEvent
    reversal_event: PawnLoanEvent
    already_reversed: bool = False
    release_reversal: PawnLoanReleaseReversal | None = None
    catch_up_reversal_event: PawnLoanEvent | None = None


@dataclass(frozen=True)
class PawnReversalReadiness:
    can_reverse: bool
    latest_event_id: int | None
    blocker: str = ""


def assess_pawn_loan_event_reversal(
    original: PawnLoanEvent,
    *,
    latest_event_id: int | None = None,
    allow_auction_recovery: bool = False,
    allow_renewal: bool = False,
    effective_date=None,
) -> PawnReversalReadiness:
    """Explain whether this immutable event is the next safe correction target."""
    if original.event_kind not in REVERSIBLE_EVENT_KINDS:
        return PawnReversalReadiness(
            False, latest_event_id, "This event kind cannot be reversed."
        )
    if original.payload.get("agreement_correction"):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Use Agreement details correction to reconcile this retained financial revision.",
        )
    if (
        original.event_kind == TransactionKind.DISBURSAL.value
        and original.loan.change_log.filter(event_kind="COLLATERAL_CORRECTED").exists()
    ):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Reviewed collateral corrections require reconciliation before undoing origination; use the loan's correction actions.",
        )
    from .recorded_collections import recording_for

    recorded_source = getattr(
        original.loan, "policy_snapshot_id", None
    ) and recording_for(original.loan)
    current_renewal_settlement = False
    current_auction_recovery = False
    if (
        recorded_source
        and allow_auction_recovery
        and original.event_kind == TransactionKind.AUCTION_RECOVERY.value
    ):
        from .recorded_collections import PROFILE

        auction = getattr(original, "auction", None)
        current_auction_recovery = bool(
            auction
            and auction.loan_id == original.loan_id
            and original.payload.get("auction", {})
            .get("recorded_collection", {})
            .get("profile")
            == PROFILE
        )
    if (
        recorded_source
        and allow_renewal
        and original.event_kind == TransactionKind.RENEWAL_SETTLEMENT.value
    ):
        renewal = getattr(original.loan, "renewal_as_source", None)
        current_renewal_settlement = bool(
            renewal
            and renewal.settlement_event_id == original.pk
            and not renewal.valuation_snapshot.get("recorded_admission")
            and renewal.successor_loan.policy_snapshot.basis == "ORIGINATION"
        )
    if original.payload.get("history_correction") or (
        recorded_source and not (current_renewal_settlement or current_auction_recovery)
    ):
        if original.event_kind == TransactionKind.RELEASE_RECEIPT.value:
            return PawnReversalReadiness(
                False,
                latest_event_id,
                "This settlement needs a closure correction review. If no money was received and the collateral never left custody, review Mistaken whole closure. An actual settlement retains its supported history-correction checks.",
            )
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Use Review paper history correction to reconcile dependent receipt and interest history.",
        )
    if original.payload.get("recorded_admission") or original.payload.get(
        "recorded_collection", {}
    ).get("request_key", "").startswith("admission:"):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Admitted paper history requires a complete history correction review.",
        )
    if (
        original.event_kind == TransactionKind.DISBURSAL.value
        and original.payload.get("disbursal", {}).get("basis") == "RECORDED"
    ):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Recorded paper origination requires a history correction review; it cannot return to an approved payout state.",
        )
    if (
        original.event_kind == TransactionKind.AUCTION_RECOVERY.value
        and not allow_auction_recovery
    ):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Use the auction reversal workflow so recovery and custody are corrected together.",
        )
    if (
        original.event_kind
        in {
            TransactionKind.RENEWAL_SETTLEMENT.value,
            TransactionKind.RENEWAL_OPENING.value,
        }
        and not allow_renewal
    ):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Use the renewal reversal workflow so both loans and custody are corrected together.",
        )
    if _existing_reversal(original):
        return PawnReversalReadiness(
            False, latest_event_id, "This event is already reversed."
        )
    if latest_event_id is None:
        latest = (
            original.loan.loan_events.exclude(event_kind=TransactionKind.REVERSAL.value)
            .filter(reversed_by_event__isnull=True)
            .order_by("-effective_date", "-pk")
            .first()
        )
        latest_event_id = latest.pk if latest else None
    if latest_event_id != original.pk:
        return PawnReversalReadiness(
            False,
            latest_event_id,
            (
                f"Reverse later event #{latest_event_id} first."
                if latest_event_id
                else "No unreversed source event remains."
            ),
        )
    if original.loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
        allowed = (
            original.event_kind in {"RELEASE_RECEIPT", "REPAYMENT"}
            or (allow_renewal and original.event_kind == "RENEWAL_SETTLEMENT")
            or (allow_auction_recovery and original.event_kind == "AUCTION_RECOVERY")
        )
        if not allowed:
            return PawnReversalReadiness(
                False,
                latest_event_id,
                "Opening interest catch-up can only be reversed with its collection; the opening itself cannot be reversed here.",
            )
        from .opening_servicing import opening_release_context

        try:
            opening_release_context(
                original.loan,
                as_of_date=effective_date or timezone.localdate(),
                reversing=True,
            )
        except ValueError as exc:
            return PawnReversalReadiness(False, latest_event_id, str(exc))
    if original.event_kind == TransactionKind.RELEASE_RECEIPT.value:
        try:
            _validate_release_reversal(original, lock=False)
        except PawnReversalError as exc:
            return PawnReversalReadiness(False, latest_event_id, str(exc))
    if (
        original.event_kind == TransactionKind.DISBURSAL.value
        and original.loan.state != PawnLoanState.ACTIVE.value
    ):
        return PawnReversalReadiness(
            False,
            latest_event_id,
            "Disbursal reversal requires the PawnLoan to remain active.",
        )
    return PawnReversalReadiness(True, latest_event_id)


@transaction.atomic
def reverse_pawn_loan_event(
    original_event_id: int,
    *,
    reason: str,
    actor,
    allow_auction_recovery: bool = False,
    allow_renewal: bool = False,
) -> PawnReversalResult:
    return _reverse_pawn_loan_event_at(
        original_event_id,
        reason=reason,
        actor=actor,
        allow_auction_recovery=allow_auction_recovery,
        allow_renewal=allow_renewal,
        effective_date=timezone.localdate(),
    )


def _reverse_pawn_loan_event_at(
    original_event_id,
    *,
    reason,
    actor,
    effective_date,
    allow_auction_recovery=False,
    allow_renewal=False,
    occurred_at=None,
):
    """Shared atomic-caller writer; opening restore supplies the recorded date."""
    original = _locked_original_event(original_event_id)
    _require_administrator(actor, original.loan.workspace)
    is_opening = original.loan.loan_events.filter(
        event_kind="MIGRATION_OPENING"
    ).exists()
    if (
        is_opening
        and original.event_kind
        not in {TransactionKind.RELEASE_RECEIPT.value, TransactionKind.REPAYMENT.value}
        and not (
            allow_renewal
            and original.event_kind == TransactionKind.RENEWAL_SETTLEMENT.value
        )
        and not (
            allow_auction_recovery
            and original.event_kind == TransactionKind.AUCTION_RECOVERY.value
        )
    ):
        raise PawnReversalError(
            "Opening interest catch-up can only be reversed with its collection; the opening itself cannot be reversed here."
        )
    reason = str(reason or "").strip()
    if not reason:
        raise PawnReversalError("A reversal reason is required.")
    if original.event_kind not in REVERSIBLE_EVENT_KINDS:
        raise PawnReversalError("This PawnLoan event kind cannot be reversed.")
    if (
        original.event_kind == TransactionKind.AUCTION_RECOVERY.value
        and not allow_auction_recovery
    ):
        raise PawnReversalError(
            "Auction recovery must use its auction reversal workflow so custody is restored."
        )
    if (
        original.event_kind
        in {
            TransactionKind.RENEWAL_SETTLEMENT.value,
            TransactionKind.RENEWAL_OPENING.value,
        }
        and not allow_renewal
    ):
        raise PawnReversalError(
            "Renewal events must use the renewal reversal workflow so both loans and custody are restored."
        )

    existing = _existing_reversal(original)
    if existing:
        recorded_reason = (existing.payload.get("reversal") or {}).get("reason", "")
        if recorded_reason != reason:
            raise PawnReversalError(
                "This event is already reversed with a different reason."
            )
        release_reversal = _optional_release_reversal(existing)
        return PawnReversalResult(
            original,
            existing,
            True,
            release_reversal,
            (release_reversal.catch_up_reversal_event if release_reversal else None),
        )
    try:
        if is_opening:
            from .opening_servicing import opening_release_context

            opening_release_context(
                original.loan, as_of_date=effective_date, reversing=True
            )
        else:
            assert_pawn_loan_financial_actions_allowed(original.loan_id)
    except Exception as exc:
        raise PawnReversalError(str(exc)) from exc
    readiness = assess_pawn_loan_event_reversal(
        original,
        allow_auction_recovery=allow_auction_recovery,
        allow_renewal=allow_renewal,
        effective_date=effective_date,
    )
    if not readiness.can_reverse:
        raise PawnReversalError(readiness.blocker)

    release = None
    custody_transitions = ()
    if original.event_kind == TransactionKind.RELEASE_RECEIPT.value:
        release, custody_transitions = _validate_release_reversal(original)

    payload = reversal_payload(
        original.loan,
        effective_date=effective_date,
        original_event_id=original.pk,
        original_event_kind=original.event_kind,
        values=original.payload.get("values") or {},
        reason=reason,
    ).to_dict()
    payload["reversal"]["original_idempotency_key"] = original.idempotency_key
    payload["reversal"]["original_effective_date"] = original.effective_date.isoformat()
    writer = record_loan_event
    if is_opening:
        from .opening_servicing import _record_opening_servicing_event

        writer = _record_opening_servicing_event
        if occurred_at is not None:
            payload["reversal"]["occurred_at"] = occurred_at
    reversal, _ = writer(
        original.loan_id,
        event_kind=TransactionKind.REVERSAL,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
        reversal_of=original,
    )
    reverse_event_obligation_allocations(
        original_event=original,
        reversal_event=reversal,
        actor=actor,
    )
    reverse_event_schedule_change(
        original_event=original,
        reversal_event=reversal,
        actor=actor,
    )

    release_reversal = None
    catch_up_reversal = None
    if is_opening and original.event_kind == "REPAYMENT":
        catch_up_reversal = _reverse_opening_payment_catch_up(
            original, effective_date=effective_date, reason=reason, actor=actor
        )
    if release is not None:
        catch_up_reversal = _reverse_release_catch_up(
            release,
            effective_date=effective_date,
            reason=reason,
            actor=actor,
        )
        release_reversal = PawnLoanReleaseReversal.objects.create(
            workspace_id=release.workspace_id,
            release=release,
            loan_event=reversal,
            catch_up_reversal_event=catch_up_reversal,
            reason=reason,
            created_by=actor,
        )
        _restore_release_custody(
            release,
            release_reversal=release_reversal,
            transitions=custody_transitions,
            effective_date=effective_date,
            actor=actor,
        )

    from_state = original.loan.state
    to_state = from_state
    if original.event_kind == TransactionKind.DISBURSAL.value:
        if from_state != PawnLoanState.ACTIVE.value:
            raise PawnReversalError(
                "Disbursal reversal requires the PawnLoan to remain active."
            )
        to_state = PawnLoanState.APPROVED.value
        original.loan.state = to_state
        original.loan.updated_by = actor
        original.loan.save(update_fields=["state", "updated_by", "updated_at"])
    elif release is not None and release.is_full_release:
        to_state = PawnLoanState.ACTIVE.value
        original.loan.state = to_state
        original.loan.updated_by = actor
        original.loan.save(update_fields=["state", "updated_by", "updated_at"])

    LoanChangeLog.objects.create(
        loan=original.loan,
        event_kind=PawnLoanEventKind.REVERSAL_RECORDED.value,
        from_state=from_state,
        to_state=to_state,
        reason=reason,
        actor=actor,
        metadata={
            "original_event_id": original.pk,
            "original_event_kind": original.event_kind,
            "reversal_event_id": reversal.pk,
            "effective_date": effective_date.isoformat(),
            "release_id": release.pk if release else None,
            "release_reversal_id": (release_reversal.pk if release_reversal else None),
            "catch_up_reversal_event_id": (
                catch_up_reversal.pk if catch_up_reversal else None
            ),
        },
    )
    return PawnReversalResult(
        original,
        reversal,
        False,
        release_reversal,
        catch_up_reversal,
    )


def _reverse_opening_payment_catch_up(payment, *, effective_date, reason, actor):
    from .opening_servicing import _record_opening_servicing_event

    accrual = payment.loan.loan_events.filter(
        event_kind="INTEREST_ACCRUAL",
        payload__opening_collection__operation="REPAYMENT",
        payload__opening_collection__request_key=payment.payload["repayment"][
            "request_key"
        ],
    ).first()
    if accrual is None:
        return None
    payload = reversal_payload(
        payment.loan,
        effective_date=effective_date,
        original_event_id=accrual.pk,
        original_event_kind=accrual.event_kind,
        values=accrual.payload["values"],
        reason=reason,
    ).to_dict()
    # Retain the exact monetary spelling required by the immutable pairing guard.
    payload["values"] = dict(accrual.payload["values"])
    event, _ = _record_opening_servicing_event(
        payment.loan_id,
        event_kind=TransactionKind.REVERSAL,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
        reversal_of=accrual,
    )
    return event


def _validate_release_reversal(original, *, lock=True):
    try:
        release = original.release
    except ObjectDoesNotExist as exc:
        raise PawnReversalError(
            "Release event is missing its immutable release document."
        ) from exc
    expected_state = (
        PawnLoanState.CLOSED.value
        if release.is_full_release
        else PawnLoanState.ACTIVE.value
    )
    if original.loan.state != expected_state:
        raise PawnReversalError(
            "PawnLoan lifecycle is incompatible with this release reversal."
        )
    from .paper_handover import confirmation_for

    if confirmation_for(release):
        raise PawnReversalError(
            "A later customer handover confirmation is recorded. Review the closure and handover together; this event reversal cannot reconcile both records."
        )
    original_transitions = tuple(
        release.custody_events.filter(release_reversal__isnull=True)
        .select_related("collateral_item")
        .order_by("pk")
    )
    if not original_transitions:
        raise PawnReversalError("Release has no custody handoff to reverse.")
    item_ids = [event.collateral_item_id for event in original_transitions]
    items = PawnCollateralItem.objects.filter(pk__in=item_ids)
    if lock:
        items = items.select_for_update()
    locked_items = {item.pk: item for item in items}
    for event in original_transitions:
        item = locked_items.get(event.collateral_item_id)
        if item is None or item.loan_id != original.loan_id:
            raise PawnReversalError("Release custody history does not match its loan.")
        if item.custody_state != event.to_state:
            raise PawnReversalError(
                "Collateral custody changed after release and cannot be restored safely."
            )
    catch_up = release.catch_up_accrual
    if catch_up and catch_up.loan_event:
        if _existing_reversal(catch_up.loan_event):
            raise PawnReversalError(
                "Release catch-up accrual was already reversed independently."
            )
    return release, tuple(
        (locked_items[event.collateral_item_id], event)
        for event in original_transitions
    )


def _reverse_release_catch_up(
    release,
    *,
    effective_date,
    reason,
    actor,
):
    accrual = release.catch_up_accrual
    if not accrual or not accrual.loan_event:
        return None
    original = accrual.loan_event
    payload = reversal_payload(
        release.loan,
        effective_date=effective_date,
        original_event_id=original.pk,
        original_event_kind=original.event_kind,
        values=original.payload.get("values") or {},
        reason=reason,
    ).to_dict()
    payload["reversal"]["release_id"] = release.pk
    payload["values"] = dict(original.payload.get("values") or {})
    writer = record_loan_event
    if release.loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
        from .opening_servicing import _record_opening_servicing_event

        writer = _record_opening_servicing_event
    reversal, _ = writer(
        release.loan_id,
        event_kind=TransactionKind.REVERSAL,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
        reversal_of=original,
    )
    return reversal


def _restore_release_custody(
    release,
    *,
    release_reversal,
    transitions,
    effective_date,
    actor,
):
    for item, original in transitions:
        PawnCollateralCustodyEvent.objects.create(
            collateral_item=item,
            release=release,
            release_reversal=release_reversal,
            from_state=original.to_state,
            to_state=original.from_state,
            effective_date=effective_date,
            actor=actor,
        )
        item.custody_state = original.from_state
        item.save(update_fields=["custody_state", "updated_at"])


def _optional_release_reversal(event):
    try:
        return event.release_reversal
    except ObjectDoesNotExist:
        return None


def _locked_original_event(event_id):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnReversalError("PawnLoan reversal requires an active tenant schema.")
    try:
        return (
            PawnLoanEvent.objects.select_for_update()
            .select_related("loan", "loan__workspace")
            .get(pk=event_id, loan__workspace_id=workspace_id)
        )
    except PawnLoanEvent.DoesNotExist as exc:
        raise PawnReversalError(
            "PawnLoan event was not found in the active workspace."
        ) from exc


def _existing_reversal(original):
    try:
        return original.reversed_by_event
    except ObjectDoesNotExist:
        return None


def _require_administrator(actor, workspace):
    access = resolve_workspace_access(actor=actor, workspace=workspace)
    if not access.can(LOANS_ADMIN_ACTION):
        raise PawnReversalError("PawnLoan reversal requires an administrator.")
