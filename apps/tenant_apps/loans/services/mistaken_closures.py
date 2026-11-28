"""Correct a false whole settlement when no cash or physical return happened."""

from copy import deepcopy
from decimal import Decimal

from django.core import signing
from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.integrations import reversal_payload
from apps.tenant_apps.loans.selectors.continuation import resolve_loan_continuation
from apps.tenant_apps.loans.selectors.recorded_settlements import current_settlement
from apps.tenant_apps.loans.selectors.release_batches import has_independent_settlements
from .action_access import require_loan_action
from .event_recording import record_loan_event
from .obligations import (
    reverse_event_obligation_allocations,
    reverse_event_schedule_change,
)
from .paper_handover import confirmation_record_for
from .pawn_release import _locked_loan
from .pawn_reversal import _reverse_release_catch_up
from .recorded_history import _digest, _text

PROFILE = "mistaken-closure-correction/1"
SALT = "loans.mistaken-closure.v1"


def _facts(data):
    fields = {
        "cash_received",
        "collateral_never_left",
        "item_ids",
        "reason",
        "reference",
        "request_key",
    }
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError(
            "Check actual cash, continuous custody, each item and the correction source."
        )
    if data["cash_received"] is not False or data["collateral_never_left"] is not True:
        raise ValueError(
            "This correction requires no money received and collateral that never left custody. Actual payments or handovers need connected reconciliation."
        )
    ids = data["item_ids"]
    if (
        not isinstance(ids, list)
        or not ids
        or any(type(pk) is not int or pk <= 0 for pk in ids)
        or len(ids) != len(set(ids))
    ):
        raise ValueError("Explicitly check each identified collateral item.")
    return dict(
        cash_received=False,
        collateral_never_left=True,
        item_ids=sorted(ids),
        reason=_text(data["reason"], "correction reason", 500),
        reference=_text(data["reference"], "supporting reference", 160),
        request_key=_text(data["request_key"], "submission reference", 120),
    )


def _access(loan, actor):
    require_loan_action(
        loan,
        actor,
        "workspace.settings.manage",
        "loan.release",
        "loan.repay",
        "loan.accrue",
    )


def _source(loan, facts):
    events = list(loan.loan_events.order_by("pk")[:1001])
    if len(events) > 1000:
        raise ValueError(
            "This history exceeds the supported 1,000-event correction review."
        )
    active = [
        e
        for e in events
        if e.event_kind != "REVERSAL" and not hasattr(e, "reversed_by_event")
    ]
    terminals = [
        e
        for e in active
        if e.event_kind in {"RELEASE_RECEIPT", "RENEWAL_SETTLEMENT", "AUCTION_RECOVERY"}
    ]
    if (
        loan.state != "CLOSED"
        or len(terminals) != 1
        or terminals[0].event_kind != "RELEASE_RECEIPT"
    ):
        raise ValueError("Review one unchanged full closure recorded by mistake.")
    event = terminals[0]
    release = loan.releases.select_related(
        "loan_event", "catch_up_accrual__loan_event"
    ).get(loan_event=event)
    if (
        not release.is_full_release
        or hasattr(release, "reversal")
        or current_settlement(event).pk != event.pk
    ):
        raise ValueError(
            "A revised or already reversed settlement needs connected reconciliation."
        )
    if any(
        e.payload.get("history_correction") or e.payload.get("agreement_correction")
        for e in events
    ):
        raise ValueError(
            "Earlier financial revisions need connected reconciliation before cancelling this closure."
        )
    if any(
        (e.effective_date, e.pk) > (event.effective_date, event.pk)
        for e in events
        if e.pk != event.pk
    ):
        raise ValueError("Later financial activity needs connected reconciliation.")
    values = event.payload.get("values", {})
    if any(
        Decimal(str(values.get(key, 0)))
        for key in ("fees", "interest_concession", "capitalized_interest_principal")
    ):
        raise ValueError(
            "Fees, concessions or capitalized interest need a wider correction review."
        )
    if (
        loan.auctions.exists()
        or m.PawnLoanRenewal.objects.filter(source_loan=loan).exists()
    ):
        raise ValueError("Auction or renewal history needs connected reconciliation.")
    if (
        m.FundingPledgeItem.objects.filter(collateral_item__loan=loan).exists()
        or m.FundingLoanDraftCollateral.objects.filter(
            collateral_item__loan=loan
        ).exists()
    ):
        raise ValueError("Funding dependencies need connected reconciliation.")
    if hasattr(release, "batch_line") and not has_independent_settlements(
        release.batch_line.batch
    ):
        raise ValueError(
            "A combined or unresolved batch needs complete shared-receipt reconciliation."
        )
    contract = resolve_loan_continuation(loan, as_of_date=event.effective_date).contract
    if contract.origin_kind != "MIGRATION_OPENING" and contract.profile not in {
        "native-monthly-policy/2",
        "recorded-anniversary/1",
        "recorded-anniversary/2",
        "recorded-anniversary/3",
    }:
        raise ValueError(
            "The retained agreement does not support this dated whole-closure correction."
        )
    if contract.profile in {"loan-terminal-position/1", "loan-closed-position/1"}:
        raise ValueError(
            "A terminal position cannot establish the debt before a false closure."
        )
    items = list(loan.collateral_items.select_for_update().order_by("pk"))
    if [item.pk for item in items] != facts["item_ids"] or set(
        release.items.values_list("collateral_item_id", flat=True)
    ) != set(facts["item_ids"]):
        raise ValueError(
            "Check every item in the original full closure; item identity must match."
        )
    handover = confirmation_record_for(release)
    paper_only = (
        event.payload.get("release", {}).get("paper_closure", {}).get("closure_basis")
        == "PAPER_SETTLEMENT"
    )
    expected = "WITH_CUSTOMER" if handover or not paper_only else "PAPER_CLOSED"
    custody = list(release.custody_events.order_by("pk"))
    if len(custody) != len(items) * (2 if handover else 1):
        raise ValueError("Custody history needs connected reconciliation.")
    for item in items:
        chain = [row for row in custody if row.collateral_item_id == item.pk]
        if (
            item.custody_state != expected
            or not chain
            or chain[0].from_state != "IN_VAULT"
            or chain[0].effective_date != event.effective_date
        ):
            raise ValueError(
                "The recorded closure and current item custody do not reconcile."
            )
        if chain[0].to_state != ("PAPER_CLOSED" if paper_only else "WITH_CUSTOMER"):
            raise ValueError(
                "The original custody assertion does not match this closure."
            )
        if handover and (
            chain[1].pk not in handover.metadata["custody_event_ids"]
            or chain[1].from_state != "PAPER_CLOSED"
            or chain[1].to_state != "WITH_CUSTOMER"
            or chain[1].effective_date.isoformat() != handover.metadata["facts"]["date"]
        ):
            raise ValueError(
                "The later handover confirmation does not match its custody assertion."
            )
        if (
            item.custody_history.filter(pk__gt=chain[0].pk)
            .exclude(pk__in=[row.pk for row in chain])
            .exists()
        ):
            raise ValueError("Later custody activity needs connected reconciliation.")
    if release.catch_up_accrual_id and hasattr(
        release.catch_up_accrual.loan_event, "reversed_by_event"
    ):
        raise ValueError("The release catch-up was already corrected independently.")
    source = dict(
        events=[[e.pk, e.payload_fingerprint] for e in events],
        state=loan.state,
        policy=loan.policy_snapshot_id,
        snapshot=loan.disbursal_snapshot_id,
        items=[
            [
                item.pk,
                str(item.updated_at),
                item.custody_state,
                item.current_storage_location_id,
            ]
            for item in items
        ],
        custody=[
            [
                r.pk,
                r.collateral_item_id,
                r.from_state,
                r.to_state,
                r.effective_date.isoformat(),
            ]
            for r in custody
        ],
        logs=list(loan.change_log.order_by("pk").values_list("pk", flat=True)),
        day=timezone.localdate().isoformat(),
    )
    return release, items, custody, source


def correction_for(release):
    if not hasattr(release, "reversal") or not release.reversal.loan_event_id:
        return None
    detail = release.reversal.loan_event.payload.get("mistaken_closure")
    return detail if detail and detail.get("profile") == PROFILE else None


def _apply(loan, release, items, custody, facts, *, actor):
    original = release.loan_event
    before = dict(
        state=loan.state,
        settlement=str(release.settlement_amount),
        release_number=release.release_number,
        custody=", ".join(sorted({item.get_custody_state_display() for item in items})),
    )
    detail = dict(
        profile=PROFILE,
        source_event_id=original.pk,
        release_id=release.pk,
        cash_received=False,
        collateral_never_left=True,
        reason=facts["reason"],
        reference=facts["reference"],
        request_key=facts["request_key"],
        source={"facts_sha256": _digest(facts), "facts": deepcopy(facts)},
        custody_event_ids=[row.pk for row in custody],
        items=[dict(collateral_item_id=item.pk) for item in items],
    )
    payload = reversal_payload(
        loan,
        effective_date=original.effective_date,
        original_event_id=original.pk,
        original_event_kind=original.event_kind,
        values=deepcopy(original.payload["values"]),
        reason=facts["reason"],
    ).to_dict()
    payload["reversal"].update(
        original_idempotency_key=original.idempotency_key,
        original_effective_date=original.effective_date.isoformat(),
    )
    occurred_at = original.payload.get("opening_collection", {}).get("occurred_at")
    if occurred_at:
        payload["reversal"]["occurred_at"] = occurred_at
    payload["mistaken_closure"] = detail
    writer = record_loan_event
    if loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
        from .opening_servicing import _record_opening_servicing_event

        writer = _record_opening_servicing_event
    event, _ = writer(
        loan.pk,
        event_kind="REVERSAL",
        effective_date=original.effective_date,
        payload=payload,
        actor=actor,
        reversal_of=original,
    )
    reverse_event_obligation_allocations(
        original_event=original, reversal_event=event, actor=actor
    )
    reverse_event_schedule_change(
        original_event=original, reversal_event=event, actor=actor
    )
    catch_up = _reverse_release_catch_up(
        release,
        effective_date=original.effective_date,
        reason=facts["reason"],
        actor=actor,
    )
    reversal = m.PawnLoanReleaseReversal.objects.create(
        workspace_id=release.workspace_id,
        release=release,
        loan_event=event,
        catch_up_reversal_event=catch_up,
        reason=facts["reason"],
        created_by=actor,
    )
    for item in items:
        m.PawnCollateralCustodyEvent.objects.create(
            collateral_item=item,
            release=release,
            release_reversal=reversal,
            from_state=item.custody_state,
            to_state="IN_VAULT",
            effective_date=original.effective_date,
            actor=actor,
        )
        item.custody_state = "IN_VAULT"
        item.save(update_fields=["custody_state", "updated_at"])
    loan.state = "ACTIVE"
    loan.updated_by = actor
    loan.save(update_fields=["state", "updated_by", "updated_at"])
    m.LoanChangeLog.objects.create(
        loan=loan,
        event_kind="REVERSAL_RECORDED",
        from_state="CLOSED",
        to_state="ACTIVE",
        actor=actor,
        reason=facts["reason"],
        metadata=dict(mistaken_closure=detail, reversal_event_id=event.pk),
    )
    position = resolve_loan_continuation(loan, as_of_date=timezone.localdate())
    if not position.recognition.collection_eligible:
        raise ValueError(
            "Current debt cannot be established from the retained agreement."
        )
    balance = position.collection_balance
    if (
        balance.principal_outstanding <= 0
        or min(balance.interest_outstanding, balance.fees_outstanding) < 0
    ):
        raise ValueError("Restored debt does not reconcile to the saved agreement.")
    from .obligations import reconcile_loan_obligations

    reconciliation = reconcile_loan_obligations(loan)
    if reconciliation.integrity_findings or not loan.repayment_schedules.exists():
        raise ValueError("Restored repayment obligations need reconciliation.")
    review = dict(
        before=before,
        number=loan.loan_number,
        effective_date=original.effective_date.isoformat(),
        as_of=timezone.localdate().isoformat(),
        principal=str(balance.principal_outstanding),
        interest=str(balance.interest_outstanding),
        fees=str(balance.fees_outstanding),
        total=str(balance.total_due),
        new_cash="0",
        state="ACTIVE",
        custody="IN_VAULT",
        location_unconfirmed=any(
            item.current_storage_location_id is None for item in items
        ),
    )
    return event, review


@transaction.atomic
def preview_mistaken_closure(loan_id, *, actor, data):
    facts = _facts(data)
    loan = _locked_loan(loan_id)
    _access(loan, actor)
    release, items, custody, source = _source(loan, facts)
    with transaction.atomic():
        _, review = _apply(loan, release, items, custody, facts, actor=actor)
        transaction.set_rollback(True)
    token = signing.dumps(
        dict(
            actor=actor.pk,
            loan=loan.pk,
            workspace=loan.workspace_id,
            facts=_digest(facts),
            source=_digest(source),
            review=review,
        ),
        salt=SALT,
        compress=True,
    )
    return review, token


@transaction.atomic
def correct_mistaken_closure(loan_id, *, actor, data, review_token, confirmed=False):
    facts = _facts(data)
    loan = _locked_loan(loan_id)
    _access(loan, actor)
    existing = loan.loan_events.filter(
        payload__mistaken_closure__profile=PROFILE,
        payload__mistaken_closure__request_key=facts["request_key"],
    ).first()
    if existing:
        if existing.created_by_id != actor.pk or existing.payload["mistaken_closure"][
            "source"
        ]["facts_sha256"] != _digest(facts):
            raise ValueError("This submission already corrected different facts.")
        return existing, False
    if confirmed is not True:
        raise ValueError("Review and confirm the complete correction.")
    try:
        signed = signing.loads(review_token or "", salt=SALT, max_age=3600)
    except signing.BadSignature as exc:
        raise ValueError("Review this mistaken closure again.") from exc
    release, items, custody, source = _source(loan, facts)
    expected = dict(
        actor=actor.pk,
        loan=loan.pk,
        workspace=loan.workspace_id,
        facts=_digest(facts),
        source=_digest(source),
    )
    if any(signed.get(key) != value for key, value in expected.items()):
        raise ValueError(
            "Loan, custody, date or correction facts changed. Review again."
        )
    event, review = _apply(loan, release, items, custody, facts, actor=actor)
    if review != signed.get("review"):
        raise ValueError("The debt calculation changed. Review again.")
    return event, True
