"""Collect the accepted balance and return collateral in one transaction."""

import hashlib
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.domain.assignment_handover import (
    assignment_handover_evidence,
)
from apps.tenant_apps.loans.domain.ownership_handover import ownership_handover_evidence
from apps.tenant_apps.loans.domain.representative_handover import (
    representative_handover_evidence,
)
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnCollateralCustodyEvent,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanRelease,
    PawnLoanReleaseItem,
)
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.services.current_balance_shadow import (
    shadow_fingerprint,
    shadow_values,
)
from apps.tenant_apps.loans.services.number_allocation import allocate_release_number
from apps.tenant_apps.loans.services.pawn_auctions import (
    cancel_auction_for_redemption,
    open_pawn_loan_auction,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    current_balance_fingerprint,
    record_current_state_payment,
)
from apps.tenant_apps.loans.services.current_state_payoff import (
    project_managed_interest,
)
from apps.tenant_apps.loans.services.physical_verification import (
    assert_physical_verification_clear,
)
from apps.tenant_apps.loans.services.storage_operations import (
    remove_collateral_from_storage,
)


class CurrentStateClosureError(ValueError):
    pass


class ReleaseInterestConfirmationRequired(CurrentStateClosureError):
    pass


@dataclass(frozen=True)
class CurrentStateClosureResult:
    loan: PawnLoan
    release: PawnLoanRelease
    already_closed: bool = False


def release_custody_revision(items):
    facts = tuple(
        (item.pk, item.custody_state, item.current_storage_location_id, item.updated_at)
        for item in sorted(items, key=lambda item: item.pk)
    )
    return hashlib.sha256(repr(facts).encode()).hexdigest()


def check_current_state_release_readiness(loan, balance, items, *, effective_date):
    if loan.state != "ACTIVE":
        raise CurrentStateClosureError("Only an active loan can be closed.")
    if balance.release_hold_reference:
        raise CurrentStateClosureError(
            "Release is on hold. Review the hold reference on the loan."
        )
    today = timezone.localdate()
    if effective_date > today:
        raise CurrentStateClosureError("Choose a settlement date no later than today.")
    if effective_date < loan.loan_date or effective_date < balance.position_date:
        raise CurrentStateClosureError(
            "The settlement date cannot precede the loan or its recorded balance date."
        )
    if not items:
        raise CurrentStateClosureError("Closure requires recorded collateral.")
    if any(item.custody_state != "IN_VAULT" for item in items):
        raise CurrentStateClosureError(
            "All collateral must be in the vault before customer release."
        )
    assert_physical_verification_clear((item.pk for item in items), operation="Release")
    if (
        effective_date < today
        and PawnCollateralCustodyEvent.objects.filter(
            collateral_item__in=items, effective_date__gt=effective_date
        ).exists()
    ):
        raise CurrentStateClosureError(
            "The settlement date precedes a recorded collateral custody change."
        )
    if balance.interest_review_required:
        raise ReleaseInterestConfirmationRequired(
            "Confirm outstanding interest after the payment void before settling."
        )
    if balance.interest_position is not None:
        projected = project_managed_interest(loan, balance, payoff_date=effective_date)
        if projected is not None and projected[0]:
            raise ReleaseInterestConfirmationRequired(
                "Confirm the outstanding interest through the release date before settling."
            )


def _item_snapshot(item):
    return {
        "description": item.description,
        "quantity": item.quantity,
        "metal": item.metal,
        "gross_weight": str(item.gross_weight),
        "net_weight": str(item.net_weight),
        "purity_percentage": str(item.purity_percentage),
        "appraised_value": (
            str(item.latest_appraised_value)
            if item.latest_appraised_value is not None
            else None
        ),
    }


@transaction.atomic
def set_current_state_release_hold(
    loan_id, *, actor, held, reference, reason, expected_revision
):
    """Record a staff-reviewed restriction or the evidence that clears it."""
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "workspace.settings.manage")
    if loan.state != "ACTIVE":
        raise CurrentStateClosureError("A release hold requires an active loan.")
    try:
        balance = PawnLoanCurrentBalance.objects.select_for_update().get(
            loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        )
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStateClosureError(
            "A release hold requires an accepted current-state balance."
        ) from exc
    if balance.revision != expected_revision:
        raise CurrentStateClosureError(
            "The loan changed. Review the release hold again."
        )
    if type(held) is not bool or held == bool(balance.release_hold_reference):
        raise CurrentStateClosureError("The release hold already has that status.")
    reference = str(reference or "").strip()
    reason = str(reason or "").strip()
    if not reference or len(reference) > 255 or not reason or len(reason) > 500:
        raise CurrentStateClosureError("Enter the hold reference and a reason.")
    before = balance.release_hold_reference
    balance.release_hold_reference = reference if held else ""
    balance.release_hold_reason = reason if held else ""
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save(
        update_fields=(
            "release_hold_reference",
            "release_hold_reason",
            "revision",
            "source_fingerprint",
            "updated_by",
            "updated_at",
        )
    )
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_CORRECTED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "authority_reference": reference,
            "action": "RELEASE_HOLD_PLACED" if held else "RELEASE_HOLD_LIFTED",
            "previous_hold_reference": before,
            "active_hold_reference": balance.release_hold_reference,
        },
    )
    return balance


@transaction.atomic
def close_current_state_loan(
    loan_id: int,
    *,
    actor,
    effective_date: date,
    request_key: str | None,
    expected_revision: int,
    settlement_amount: Decimal | None = None,
    expected_custody_revision: str | None = None,
    confirmed_borrower_id: int | None = None,
    paid_by="",
    agent_name="",
    agent_declaration_reference="",
    lost_ticket_declaration_reference="",
    lost_ticket_security_reference="",
    representative_evidence=None,
    assignment_evidence=None,
    ownership_evidence=None,
    expected_auction_id=None,
    auction_clearance_reference="",
) -> CurrentStateClosureResult:
    if actor is None:
        raise CurrentStateClosureError("Closure requires an authorized actor.")
    if type(effective_date) is not date:
        raise CurrentStateClosureError("Closure requires its business date.")
    individual_handover = request_key is None
    if individual_handover:
        request_key = f"current-state-close:{loan_id}:{expected_revision}"
    else:
        request_key = str(request_key).strip()
    if not request_key or len(request_key) > 120:
        raise CurrentStateClosureError(
            "Closure requires a request key up to 120 characters."
        )

    loan = PawnLoan.objects.select_for_update().select_related("series").get(pk=loan_id)
    require_loan_action(loan, actor, "loan.release")
    agent_name = str(agent_name or "").strip()
    agent_declaration_reference = str(agent_declaration_reference or "").strip()
    agent_handover = bool(agent_name or agent_declaration_reference)
    lost_ticket_declaration_reference = str(
        lost_ticket_declaration_reference or ""
    ).strip()
    lost_ticket_security_reference = str(lost_ticket_security_reference or "").strip()
    lost_ticket = bool(
        lost_ticket_declaration_reference or lost_ticket_security_reference
    )
    ownership = {}
    if ownership_evidence is not None:
        require_loan_action(loan, actor, "workspace.settings.manage")
        if (
            agent_handover
            or lost_ticket
            or representative_evidence is not None
            or assignment_evidence is not None
            or confirmed_borrower_id is None
        ):
            raise CurrentStateClosureError(
                "Confirm the ownership claim for this borrower and pledge."
            )
        try:
            ownership = ownership_handover_evidence(
                loan_date=loan.loan_date,
                effective_date=effective_date,
                **ownership_evidence,
            )
        except ValueError as exc:
            raise CurrentStateClosureError(str(exc)) from exc
    assignment = {}
    if assignment_evidence is not None:
        require_loan_action(loan, actor, "workspace.settings.manage")
        try:
            assignment = assignment_handover_evidence(
                effective_date=effective_date, **assignment_evidence
            )
        except ValueError as exc:
            raise CurrentStateClosureError(str(exc)) from exc
        if (
            not assignment
            or agent_handover
            or lost_ticket
            or representative_evidence is not None
            or confirmed_borrower_id is None
        ):
            raise CurrentStateClosureError(
                "Record the assignee and their evidence for the confirmed borrower."
            )
    representative = {}
    if representative_evidence is not None:
        require_loan_action(loan, actor, "workspace.settings.manage")
        try:
            representative = representative_handover_evidence(**representative_evidence)
        except ValueError as exc:
            raise CurrentStateClosureError(str(exc)) from exc
        if (
            not representative
            or agent_handover
            or lost_ticket
            or confirmed_borrower_id is None
        ):
            raise CurrentStateClosureError(
                "Record the legal representative and their authority for the confirmed borrower."
            )
    if lost_ticket:
        require_loan_action(loan, actor, "workspace.settings.manage")
        if (
            agent_handover
            or not lost_ticket_declaration_reference
            or len(lost_ticket_declaration_reference) > 255
            or len(lost_ticket_security_reference) > 255
            or confirmed_borrower_id is None
        ):
            raise CurrentStateClosureError(
                "A lost-ticket handover requires the borrower and their signed declaration reference."
            )
    if agent_handover:
        require_loan_action(loan, actor, "workspace.settings.manage")
        if (
            not agent_name
            or len(agent_name) > 255
            or not agent_declaration_reference
            or len(agent_declaration_reference) > 255
            or confirmed_borrower_id is None
        ):
            raise CurrentStateClosureError(
                "Enter the agent name and signed declaration reference."
            )
    releases = PawnLoanRelease.objects.filter(loan=loan, loan_event__isnull=True)
    existing = releases.filter(request_key=request_key).first()
    if existing is None and individual_handover and loan.state == "CLOSED":
        legacy = releases.filter(
            request_key=f"current-state-close:{loan.pk}",
            reversal__isnull=True,
            effective_date=effective_date,
        ).first()
        if legacy is not None:
            snapshot = legacy.valuation_snapshot
            # A saved settlement advances the balance before the release is saved.
            reviewed_revision = expected_revision + int(
                bool(snapshot.get("payment_id"))
            )
            if snapshot.get("balance_revision") == reviewed_revision:
                existing = legacy
    if existing is not None:
        if getattr(existing, "reversal", None) is not None:
            raise CurrentStateClosureError(
                "That release was corrected. Review the loan and try again."
            )
        return CurrentStateClosureResult(
            loan=loan, release=existing, already_closed=True
        )
    if loan.state != "ACTIVE":
        raise CurrentStateClosureError("Only an active loan can be closed.")
    if confirmed_borrower_id is not None and confirmed_borrower_id != loan.borrower_id:
        raise CurrentStateClosureError(
            "The borrower changed. Review the handover again."
        )
    today = timezone.localdate()
    try:
        balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStateClosureError(
            "The loan has no current-state balance."
        ) from exc
    if balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
        raise CurrentStateClosureError("A legacy shadow balance cannot be closed here.")
    if balance.revision != expected_revision:
        raise CurrentStateClosureError(
            "The loan balance changed; review closure again."
        )
    if settlement_amount is None and balance.total_due != 0:
        raise CurrentStateClosureError(
            "Pay the accepted balance in full before closure."
        )
    if settlement_amount is not None and settlement_amount != balance.total_due:
        raise CurrentStateClosureError(
            "The settlement amount changed. Review it again."
        )
    items = tuple(
        PawnCollateralItem.objects.select_for_update().filter(loan=loan).order_by("pk")
    )
    check_current_state_release_readiness(
        loan, balance, items, effective_date=effective_date
    )
    if (
        settlement_amount is not None
        and expected_custody_revision != release_custody_revision(items)
    ):
        raise CurrentStateClosureError("Collateral changed. Review the handover again.")
    auction = open_pawn_loan_auction(loan)
    auction_clearance_reference = str(auction_clearance_reference or "").strip()
    if auction and (
        expected_auction_id != auction.pk
        or not auction_clearance_reference
        or len(auction_clearance_reference) > 255
    ):
        raise CurrentStateClosureError(
            "Confirm that the pledge is unsold and record the auction clearance on this loan’s release screen."
        )

    principal = balance.principal_outstanding
    interest = balance.interest_outstanding
    fees = balance.fees_outstanding
    position_before = {
        "date": balance.position_date.isoformat(),
        "interest_position": balance.interest_position,
    }
    payment = None
    if balance.total_due:
        payment = record_current_state_payment(
            loan.pk,
            actor=actor,
            payment_date=effective_date,
            principal_paid=principal,
            interest_paid=interest,
            fees_paid=fees,
            note="Final payment at collateral release",
            paid_by=paid_by,
            expected_revision=expected_revision,
            recognize_interest=False,
        )
        balance.refresh_from_db()
    release_number = allocate_release_number(series=loan.series, actor=actor).value
    handover = {}
    if ownership:
        handover = {"ownership_handover": ownership}
    elif assignment:
        handover = {"assignment_handover": assignment}
    elif representative:
        handover = {"representative_handover": representative}
    elif agent_handover:
        handover = {
            "agent_handover": {
                "name": agent_name,
                "declaration_reference": agent_declaration_reference,
            }
        }
    elif confirmed_borrower_id is not None:
        handover = {
            "borrower_handover": {
                "name": loan.borrower.display_name,
                "party_code": loan.borrower.party_code,
            }
        }
        if lost_ticket:
            handover["borrower_handover"][
                "lost_ticket_declaration_reference"
            ] = lost_ticket_declaration_reference
            if lost_ticket_security_reference:
                handover["borrower_handover"][
                    "lost_ticket_security_reference"
                ] = lost_ticket_security_reference
    release = PawnLoanRelease.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        release_number=release_number,
        request_key=request_key,
        effective_date=effective_date,
        is_full_release=True,
        settlement_amount=principal + interest + fees,
        principal_amount=principal,
        interest_amount=interest,
        fee_amount=fees,
        valuation_snapshot={
            "profile": "current-state-release/1",
            "balance_revision": balance.revision,
            "position_before": position_before,
            **({"date_precision": "DAY"} if effective_date < today else {}),
            "payment_id": payment.pk if payment else None,
            **handover,
        },
        loan_event=None,
        created_by=actor,
    )
    if auction:
        cancel_auction_for_redemption(
            auction,
            release=release,
            clearance_reference=auction_clearance_reference,
            actor=actor,
        )
    returned_at = timezone.now() if effective_date == today else None
    for item in items:
        PawnLoanReleaseItem.objects.create(
            workspace_id=loan.workspace_id,
            release=release,
            collateral_item=item,
            valuation_snapshot=_item_snapshot(item),
            returned_at=returned_at,
        )
        remove_collateral_from_storage(
            item,
            workflow_source="CURRENT_STATE_RELEASE",
            source_reference=str(release.pk),
            actor=actor,
        )
        PawnCollateralCustodyEvent.objects.create(
            workspace_id=loan.workspace_id,
            collateral_item=item,
            release=release,
            from_state=item.custody_state,
            to_state="WITH_CUSTOMER",
            effective_date=effective_date,
            actor=actor,
        )
        item.custody_state = "WITH_CUSTOMER"
        item.current_storage_location = None
        item.save(
            update_fields=("custody_state", "current_storage_location", "updated_at")
        )

    loan.state = "CLOSED"
    loan.updated_by = actor
    loan.save(update_fields=("state", "updated_by", "updated_at"))
    balance.position_date = max(balance.position_date, effective_date)
    balance.interest_position = None
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = shadow_fingerprint(
        shadow_values(loan, balance, balance.position_date)
    )
    balance.save(
        update_fields=(
            "position_date",
            "interest_position",
            "revision",
            "updated_by",
            "source_fingerprint",
            "updated_at",
        )
    )
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="RELEASE_COMPLETED",
        from_state="ACTIVE",
        to_state="CLOSED",
        actor=actor,
        metadata={
            "profile": "current-state-closure/1",
            "release_id": release.pk,
            "release_number": release.release_number,
            "balance_revision": balance.revision,
            "collateral_count": len(items),
        },
    )
    return CurrentStateClosureResult(loan=loan, release=release)
