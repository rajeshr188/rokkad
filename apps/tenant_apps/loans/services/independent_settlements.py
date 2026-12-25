"""Reviewed tickets with separate payments or one atomic collection. Reuse ordinary payment and handover commands."""

from django.core import signing
from django.db import transaction
from django.utils import timezone

from ..access import LOANS_OWNER_ACTION
from ..models import PawnLoan, PawnLoanCurrentBalance, PawnReleaseBatchLine
from .release_batches import MAX_BATCH_LOANS, QUOTE_SECONDS, claim_release_batch
from .action_access import require_workspace_action
from .current_state_closure import (
    ReleaseInterestConfirmationRequired,
    check_current_state_release_readiness,
    close_current_state_loan,
    release_custody_revision,
)
from .current_state_corrections import confirm_current_state_interest
from .current_state_payments import record_current_state_payment
from .current_state_payoff import suggest_current_state_interest
from .pawn_auctions import open_pawn_loan_auction

MAX_SELECTION = 200
PAGE_SIZE = 50
SALT = "loans.independent-settlement.v1"


def review(loan, actor, day, *, lock=False):
    if loan.state != "ACTIVE":
        raise ValueError("No action. Check the loan for its final status.")
    if lock:
        balance = (
            PawnLoanCurrentBalance.objects.select_for_update()
            .filter(loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE)
            .first()
        )
    else:
        balance = PawnLoanCurrentBalance.accepted_for(loan)
    if not balance:
        raise ValueError("Use the original loan's release screen.")
    if open_pawn_loan_auction(loan):
        raise ValueError("Review auction clearance individually.")
    items = loan.collateral_items.select_related("current_storage_location").order_by(
        "pk"
    )
    if lock:
        items = items.select_for_update(of=("self",))
    items = list(items)
    try:
        check_current_state_release_readiness(loan, balance, items, effective_date=day)
    except ReleaseInterestConfirmationRequired:
        if balance.interest_review_required:
            raise
    interest = balance.interest_outstanding
    if balance.total_due and (balance.interest_position or day > balance.position_date):
        interest += suggest_current_state_interest(loan, balance, payoff_date=day)
    custody = release_custody_revision(items)
    fixed = balance.principal_outstanding + balance.fees_outstanding
    facts = [
        loan.workspace_id,
        actor.pk,
        loan.pk,
        loan.loan_number,
        loan.borrower_id,
        loan.borrower.display_name,
        loan.series_id,
        loan.state,
        balance.revision,
        str(day),
        str(timezone.localdate()),
        str(balance.principal_outstanding),
        str(balance.fees_outstanding),
        str(interest),
        custody,
        [[item.pk, item.packet_number] for item in items],
    ]
    return dict(
        balance=balance,
        items=items,
        interest=interest,
        fixed=fixed,
        custody=custody,
        facts=facts,
        token=signing.dumps(facts, salt=SALT, compress=True),
    )


@transaction.atomic
def settle(
    *, workspace, actor, loan_id, day, token, actual, difference, returned, confirmed
):
    require_workspace_action(workspace, actor, LOANS_OWNER_ACTION, "loan.release")
    return _settle(
        workspace, actor, loan_id, day, token, actual, difference, returned, confirmed
    )


@transaction.atomic
def settle_group(
    *, workspace, actor, rows, request_key, paid_by, payment_reference, total
):
    require_workspace_action(workspace, actor, LOANS_OWNER_ACTION, "loan.release")
    if not 2 <= len(rows) <= MAX_BATCH_LOANS:
        raise ValueError(f"Select 2 to {MAX_BATCH_LOANS} tickets for a single payment.")
    rows = sorted(rows, key=lambda row: row["loan_id"])
    if len({row["loan_id"] for row in rows}) != len(rows):
        raise ValueError("Remove duplicate tickets.")
    day = rows[0]["day"]
    if any(
        row["day"] != day or not row["returned"] or not row["confirmed"] for row in rows
    ):
        raise ValueError("Confirm every return on the same date for a single payment.")
    if total <= 0 or len(paid_by) > 255 or len(payment_reference) > 100:
        raise ValueError("Check the payment amount, payer and reference.")
    facts = [actor.pk, rows, paid_by, payment_reference, total]
    batch, created = claim_release_batch(
        workspace, actor, request_key, facts, day, total, paid_by, payment_reference
    )
    if not created:
        return batch
    # Acquire the full set before touching shared numbering or custody records.
    locked = list(
        PawnLoan.objects.select_for_update()
        .filter(workspace=workspace, pk__in=[row["loan_id"] for row in rows])
        .order_by("pk")
        .values_list("pk", flat=True)
    )
    if len(locked) != len(rows):
        raise PawnLoan.DoesNotExist
    collected = sum(_settle(workspace, actor, batch=batch, **row) for row in rows)
    if collected != total:
        raise ValueError("The payment total changed. Review all tickets again.")
    return batch


def _settle(
    workspace,
    actor,
    loan_id,
    day,
    token,
    actual,
    difference,
    returned,
    confirmed,
    batch=None,
):
    if not confirmed:
        raise ValueError("Confirm the actual payment and packet status.")
    try:
        approved = signing.loads(
            token, salt=SALT, max_age=QUOTE_SECONDS if batch else 1800
        )
    except signing.BadSignature as exc:
        raise ValueError("Review this ticket again before settling.") from exc
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id, workspace=workspace)
    row = review(loan, actor, day, lock=True)
    if approved != row["facts"]:
        raise ValueError(
            "The ticket, date, balance or packets changed. Refresh and review."
        )
    balance = row["balance"]
    if not balance.total_due and (actual or not returned):
        raise ValueError("Already paid. Only an actual handover can be recorded.")
    if actual != row["interest"]:
        if difference not in ("concession", "correction"):
            raise ValueError(
                "Choose a concession or historical calculation correction."
            )
        if difference == "concession" and actual > row["interest"]:
            raise ValueError("A concession can only reduce the interest.")
    elif difference:
        raise ValueError("There is no interest difference to classify.")
    decision = {
        "concession": "Agreed concession",
        "correction": "Historical calculation correction",
    }.get(difference, "Calculated interest")
    if actual != balance.interest_outstanding or row["interest"] != actual:
        balance = confirm_current_state_interest(
            loan.pk,
            actor=actor,
            expected_revision=balance.revision,
            interest_outstanding=actual,
            position_date=day,
            reason=f"Full settlement {day}. {decision}. Suggested interest {row['interest']:.2f}, accepted {actual:.2f}.",
        )
    if returned:
        if batch and balance.total_due <= 0:
            raise ValueError("Record pickups without payment separately.")
        result = close_current_state_loan(
            loan.pk,
            actor=actor,
            effective_date=day,
            request_key=f"batch:{batch.request_key}:{loan.pk}" if batch else None,
            paid_by=batch.paid_by if batch else "",
            expected_revision=balance.revision,
            settlement_amount=balance.total_due,
            confirmed_borrower_id=loan.borrower_id,
            expected_custody_revision=row["custody"],
        )
        if batch:
            borrower = loan.borrower.display_name
            PawnReleaseBatchLine.objects.create(
                workspace=workspace,
                batch=batch,
                release=result.release,
                borrower_name=borrower,
                collector_name=borrower,
                collector_is_borrower=True,
                relationship="",
                authorization_note="",
            )
            return result.release.settlement_amount
        return "Returned"
    if not balance.total_due:
        raise ValueError("No receipt to record. Review this loan individually.")
    record_current_state_payment(
        loan.pk,
        actor=actor,
        payment_date=day,
        principal_paid=balance.principal_outstanding,
        interest_paid=balance.interest_outstanding,
        fees_paid=balance.fees_outstanding,
        expected_revision=balance.revision,
        # Retain per-item principal allocation for a later handover or void.
        recognize_interest=balance.interest_position is not None,
        note="Full settlement. Packets remain in custody.",
    )
    balance.refresh_from_db()
    if balance.total_due:
        raise ValueError(
            "The payment did not settle the reviewed balance. Recheck interest."
        )
    return "Paid, still held"
