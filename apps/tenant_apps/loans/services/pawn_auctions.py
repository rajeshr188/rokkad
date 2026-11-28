"""PawnLoan auction/recovery commands with custody and loan-event evidence."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.db.models import Max
from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.access import LOANS_ADMIN_ACTION
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.domain import (
    CollateralCustodyState,
    PawnLoanAuctionState,
    PawnLoanEventKind,
    PawnLoanNoticeKind,
    PawnLoanState,
    TransactionKind,
)
from apps.tenant_apps.loans.integrations import (
    accrual_payload,
    auction_recovery_payload,
    reversal_payload,
)
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnCollateralCustodyEvent,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanEvent,
    PawnLoanAuction,
    PawnLoanAuctionItem,
    PawnLoanAuctionReversal,
    PawnLoanInterestAccrual,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors import get_pawn_loan_balance
from apps.tenant_apps.loans.services.event_recording import record_loan_event
from apps.tenant_apps.loans.services.pawn_disbursal import (
    assert_pawn_loan_financial_actions_allowed,
)
from apps.tenant_apps.loans.services.pawn_interest import (
    build_pawn_accrual_detail,
    persist_pawn_accrual_lines,
    should_record_pawn_accrual_event,
)
from apps.tenant_apps.loans.services.pawn_notices import create_pawn_loan_notice
from apps.tenant_apps.loans.services.obligations import (
    allocate_event_to_obligations,
    terminate_active_repayment_schedule,
)
from apps.tenant_apps.loans.services.storage_operations import (
    remove_collateral_from_storage,
)


class PawnAuctionError(ValueError):
    pass


def open_pawn_loan_auction(loan):
    return (
        loan.auctions.filter(
            state__in=(
                PawnLoanAuctionState.INITIATED.value,
                PawnLoanAuctionState.IN_PROGRESS.value,
            )
        )
        .order_by("-attempt_number")
        .first()
    )


def _current_balance(loan):
    balance = getattr(loan, "current_balance", None)
    if balance and balance.source == PawnLoanCurrentBalance.Source.CURRENT_STATE:
        return balance
    return None


def pawn_auction_on_hold(loan):
    balance = _current_balance(loan)
    return bool(balance and balance.release_hold_reference)


def completed_auction_shortfall(loan):
    return loan.auctions.filter(
        state="COMPLETED", current_state_sale__shortfall__isnull=False
    ).first()


def current_pawn_auction_eligible_on(loan):
    return (
        loan.loan_date
        + relativedelta(months=max(12, loan.tenure_months))
        + timedelta(days=8)
    )


@dataclass(frozen=True)
class PawnAuctionCompletionResult:
    loan: PawnLoan
    auction: PawnLoanAuction
    loan_event: PawnLoanEvent | None
    already_completed: bool = False


@dataclass(frozen=True)
class PawnAuctionReversalResult:
    auction: PawnLoanAuction
    reversal: PawnLoanAuctionReversal
    recovery_reversal_event: PawnLoanEvent
    catch_up_reversal_event: PawnLoanEvent | None
    already_reversed: bool = False


@transaction.atomic
def initiate_pawn_loan_auction(
    loan_id: int,
    *,
    scheduled_date: date,
    channel=None,
    request_key: str,
    actor,
) -> PawnLoanAuction:
    loan = _locked_loan(loan_id)
    _require_administrator(actor, loan.workspace)
    request_key = _request_key(request_key)
    existing = loan.auctions.filter(request_key=request_key).first()
    if existing:
        if existing.scheduled_date != scheduled_date:
            raise PawnAuctionError(
                "Auction request key was reused with a different date."
            )
        return existing
    if loan.state != PawnLoanState.ACTIVE.value:
        raise PawnAuctionError("Only an active PawnLoan can enter auction recovery.")
    if pawn_auction_on_hold(loan):
        raise PawnAuctionError(
            "Auction is on hold. Resolve the release hold on the loan first."
        )
    notice_date = timezone.localdate()
    if scheduled_date <= notice_date:
        raise PawnAuctionError("Auction date must be after the notice date.")
    current_balance = _current_balance(loan)
    if current_balance:
        if (
            not current_balance.total_due
            or notice_date < current_pawn_auction_eligible_on(loan)
        ):
            raise PawnAuctionError(
                "The pledge is not eligible for auction after its redemption and grace period."
            )
    else:
        _servicing_coverage(loan, notice_date)
        try:
            if loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
                from .opening_servicing import opening_release_context

                opening_release_context(loan, as_of_date=notice_date)
            else:
                assert_pawn_loan_financial_actions_allowed(loan.pk)
            balance = get_pawn_loan_balance(loan.pk, as_of_date=notice_date)
        except ObjectDoesNotExist as exc:
            raise PawnAuctionError(str(exc)) from exc
        if not balance.is_overdue:
            raise PawnAuctionError(
                "Only an overdue PawnLoan can enter auction recovery."
            )
    if open_pawn_loan_auction(loan):
        raise PawnAuctionError("This PawnLoan already has an active auction process.")
    collateral = tuple(PawnCollateralItem.objects.select_for_update().filter(loan=loan))
    if not collateral or any(
        item.custody_state != CollateralCustodyState.IN_VAULT.value
        for item in collateral
    ):
        raise PawnAuctionError(
            "Every collateral item must be in the vault before auction."
        )
    attempt = (loan.auctions.aggregate(value=Max("attempt_number"))["value"] or 0) + 1
    auction_number = (
        f"PAWN-AUCTION-{loan.pk}-{attempt:02d}"
        if loan.sequence_number is not None
        else f"AUC-{loan.loan_number}-{attempt:02d}"
    )
    auction = PawnLoanAuction.objects.create(
        workspace=loan.workspace,
        loan=loan,
        auction_number=auction_number,
        attempt_number=attempt,
        request_key=request_key,
        notice_date=notice_date,
        scheduled_date=scheduled_date,
        created_by=actor,
    )
    # Optional courtesy reminder; never evidence of statutory postal service.
    if channel and not current_state_lending_enabled(loan.workspace):
        create_pawn_loan_notice(
            loan.pk,
            notice_kind=PawnLoanNoticeKind.AUCTION_NOTICE,
            channel=channel,
            request_key=f"auction-notice:{auction.pk}",
            actor=actor,
            source_auction_id=auction.pk,
        )
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.AUCTION_INITIATED.value,
        from_state=loan.state,
        to_state=loan.state,
        actor=actor,
        metadata={
            "auction_id": auction.pk,
            "auction_number": auction.auction_number,
            "scheduled_date": scheduled_date.isoformat(),
        },
    )
    return auction


@transaction.atomic
def start_pawn_loan_auction(auction_id: int, *, actor) -> PawnLoanAuction:
    auction = _locked_auction(auction_id)
    _require_administrator(actor, auction.workspace)
    balance = _current_balance(auction.loan)
    if balance:
        if (
            not balance.total_due
            or timezone.localdate() < current_pawn_auction_eligible_on(auction.loan)
        ):
            raise PawnAuctionError(
                "The pledge is not eligible for auction after its redemption and grace period."
            )
    else:
        _servicing_coverage(auction.loan, timezone.localdate())
    from .statutory_notices import require_statutory_readiness

    if auction.state == PawnLoanAuctionState.IN_PROGRESS.value:
        require_statutory_readiness(auction)
        return auction
    if auction.state != PawnLoanAuctionState.INITIATED.value:
        raise PawnAuctionError("Only an initiated auction can be started.")
    if timezone.localdate() < auction.scheduled_date:
        raise PawnAuctionError("Auction cannot start before its scheduled date.")
    require_statutory_readiness(auction)
    auction.state = PawnLoanAuctionState.IN_PROGRESS.value
    auction.started_at = timezone.now()
    auction.save(update_fields=["state", "started_at", "updated_at"])
    _audit(auction, PawnLoanEventKind.AUCTION_STARTED, actor)
    return auction


@transaction.atomic
def cancel_pawn_loan_auction(auction_id: int, *, reason: str, actor) -> PawnLoanAuction:
    auction = _locked_auction(auction_id)
    _require_administrator(actor, auction.workspace)
    reason = str(reason or "").strip()
    if not reason:
        raise PawnAuctionError("Auction cancellation requires a reason.")
    if auction.state == PawnLoanAuctionState.CANCELLED.value:
        if auction.cancellation_reason != reason:
            raise PawnAuctionError(
                "Auction was already cancelled with a different reason."
            )
        return auction
    if auction.state not in {
        PawnLoanAuctionState.INITIATED.value,
        PawnLoanAuctionState.IN_PROGRESS.value,
    }:
        raise PawnAuctionError("Only an open auction can be cancelled.")
    return _cancel_auction(auction, reason=reason, actor=actor)


def cancel_auction_for_redemption(auction, *, release, clearance_reference, actor):
    """Close the unsold attempt while the redemption command holds the loan lock."""
    return _cancel_auction(
        auction,
        reason="Redeemed before sale",
        actor=actor,
        metadata={"release_id": release.pk, "clearance_reference": clearance_reference},
    )


def _cancel_auction(auction, *, reason, actor, metadata=None):
    auction.state = PawnLoanAuctionState.CANCELLED.value
    auction.cancelled_at = timezone.now()
    auction.cancellation_reason = reason
    auction.save(
        update_fields=["state", "cancelled_at", "cancellation_reason", "updated_at"]
    )
    _audit(
        auction,
        PawnLoanEventKind.AUCTION_CANCELLED,
        actor,
        reason=reason,
        metadata=metadata,
    )
    return auction


@transaction.atomic
def complete_pawn_loan_auction(
    auction_id: int,
    *,
    recovery_amount=None,
    buyer_name: str,
    buyer_reference: str = "",
    current_sale=None,
    actor,
) -> PawnAuctionCompletionResult:
    auction = _locked_auction(auction_id)
    loan = auction.loan
    _require_administrator(actor, auction.workspace)
    buyer_name = str(buyer_name or "").strip()
    buyer_reference = str(buyer_reference or "").strip()
    if not buyer_name:
        raise PawnAuctionError("Auction completion requires the buyer name.")
    if auction.current_state_sale or (
        _current_balance(loan) and not auction.loan_event_id
    ):
        if auction.state not in (
            PawnLoanAuctionState.COMPLETED.value,
            PawnLoanAuctionState.IN_PROGRESS.value,
        ):
            raise PawnAuctionError("Only an auction in progress can be completed.")
        if pawn_auction_on_hold(loan):
            raise PawnAuctionError(
                "Auction is on hold. Resolve the release hold on the loan first."
            )
        if current_sale is None:
            raise PawnAuctionError(
                "Record the actual sale and signed auctioneer evidence."
            )
        return _complete_current_state_sale(
            auction,
            buyer_name=buyer_name,
            buyer_reference=buyer_reference,
            actor=actor,
            **current_sale,
        )
    if auction.state == PawnLoanAuctionState.COMPLETED.value:
        if (
            auction.recovery_amount != _money(recovery_amount, loan)
            or auction.buyer_name != buyer_name
            or auction.buyer_reference != str(buyer_reference or "").strip()
        ):
            raise PawnAuctionError(
                "Completed auction instructions do not match recorded evidence."
            )
        return PawnAuctionCompletionResult(loan, auction, auction.loan_event, True)
    if auction.state != PawnLoanAuctionState.IN_PROGRESS.value:
        raise PawnAuctionError("Only an auction in progress can be completed.")
    from .statutory_notices import require_statutory_readiness

    require_statutory_readiness(auction)
    effective_date = timezone.localdate()
    coverage = _servicing_coverage(loan, effective_date)
    amount = _money(recovery_amount, loan)
    from .recorded_collections import recording_for

    recorded = recording_for(loan)
    opening = loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists()
    collection_detail = opening_obligations = None
    collateral = tuple(PawnCollateralItem.objects.select_for_update().filter(loan=loan))
    if not collateral or any(
        item.custody_state != CollateralCustodyState.IN_VAULT.value
        for item in collateral
    ):
        raise PawnAuctionError(
            "Every collateral item must remain in the vault until completion."
        )
    try:
        from .settlement_preparation import _recognize_settlement_interest

        preparation, recognition = _recognize_settlement_interest(
            loan,
            operation="AUCTION",
            effective_date=effective_date,
            actor=actor,
            request_key=f"auction:{auction.pk}",
        )
        opening_obligations = preparation.opening_obligations
        partial = preparation.catch_up_accrual
        if opening:
            from .opening_servicing import payment_collection_detail
            from .pawn_release import _record_release_accrual

            collection_detail = payment_collection_detail(
                loan,
                as_of_date=effective_date,
                request_key=f"auction:{auction.pk}",
                operation="AUCTION_RECOVERY",
            )
            catch_up = (
                _record_release_accrual(
                    loan,
                    preview=partial,
                    actor=actor,
                    request_key=f"auction:{auction.pk}",
                    collection_detail=collection_detail,
                )
                if partial
                else None
            )
        else:
            catch_up = (
                _record_auction_accrual(loan, preview=partial, actor=actor)
                if partial
                else None
            )
        balance = get_pawn_loan_balance(loan.pk, as_of_date=effective_date)
        if amount != balance.total_due:
            raise PawnAuctionError(
                "Auction recovery must exactly clear the current debt of "
                f"{balance.total_due}; shortfall write-off and surplus distribution are not supported yet."
            )
    except PawnAuctionError:
        raise
    except Exception as exc:
        raise PawnAuctionError(str(exc)) from exc
    capitalized = min(
        balance.principal_outstanding,
        balance.capitalized_interest_principal_outstanding,
    )
    payload = auction_recovery_payload(
        loan,
        effective_date=effective_date,
        principal_amount=balance.principal_outstanding,
        interest_amount=balance.interest_outstanding,
        fee_amount=balance.fees_outstanding,
        original_principal_amount=balance.principal_outstanding - capitalized,
        capitalized_interest_principal_amount=capitalized,
    ).to_dict()
    payload["auction"] = {
        "auction_id": auction.pk,
        "auction_number": auction.auction_number,
        "buyer_name": buyer_name,
        "buyer_reference": str(buyer_reference or "").strip(),
        "full_debt_recovery": True,
    }
    if recorded:
        from .recorded_collections import PROFILE

        payload["auction"]["recorded_collection"] = dict(
            profile=PROFILE,
            coverage=coverage.evidence(),
            recognition_event_id=recognition.pk if recognition else None,
            request_key=f"auction:{auction.pk}",
        )
    writer = record_loan_event
    if opening:
        from .opening_servicing import _record_opening_servicing_event

        writer = _record_opening_servicing_event
        payload["opening_collection"] = collection_detail
    payload["auction"]["request_key"] = f"auction:{auction.pk}"
    event, _ = writer(
        loan.pk,
        event_kind=TransactionKind.AUCTION_RECOVERY,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
    )
    from .settlement_preparation import settlement_scheduled_interest

    allocate_event_to_obligations(
        source_event=event,
        principal_amount=balance.principal_outstanding,
        interest_amount=settlement_scheduled_interest(
            loan,
            effective_date=effective_date,
            amount=balance.interest_outstanding,
            opening_obligations=opening_obligations,
        ),
        actor=actor,
    )
    terminate_active_repayment_schedule(
        loan=loan,
        source_event=event,
        reason="AUCTION_RECOVERY",
        actor=actor,
    )
    now = timezone.now()
    auction.state = PawnLoanAuctionState.COMPLETED.value
    auction.completed_at = now
    auction.buyer_name = buyer_name
    auction.buyer_reference = str(buyer_reference or "").strip()
    auction.recovery_amount = amount
    auction.principal_amount = balance.principal_outstanding
    auction.interest_amount = balance.interest_outstanding
    auction.fee_amount = balance.fees_outstanding
    auction.loan_event = event
    auction.catch_up_accrual = catch_up
    auction.save()
    _dispose_auction_collateral(
        auction, collateral, effective_date=effective_date, actor=actor
    )
    loan.state = PawnLoanState.CLOSED.value
    loan.updated_by = actor
    loan.save(update_fields=["state", "updated_by", "updated_at"])
    if (
        coverage
        and coverage.book_review.complete
        and coverage.book_review.status != "ROKKAD_ONLY"
    ):
        from .transaction_reviews import _store

        _store(
            loan,
            actor,
            through_date=effective_date,
            confirmed_complete=True,
            source_reference=f"Current auction {auction.auction_number}; paper review {coverage.book_review.review_id}",
            request_key=f"auction:{auction.pk}",
        )
    _audit(
        auction,
        PawnLoanEventKind.AUCTION_COMPLETED,
        actor,
        from_state=PawnLoanState.ACTIVE.value,
        to_state=PawnLoanState.CLOSED.value,
        metadata={"loan_event_id": event.pk},
    )
    return PawnAuctionCompletionResult(loan, auction, event)


def _complete_current_state_sale(
    auction,
    *,
    buyer_name,
    buyer_reference,
    effective_date,
    gross_proceeds,
    sale_costs,
    sale_cost_reference,
    sale_reference,
    paid_by,
    expected_revision,
    actor,
    pawnbroker_is_buyer=False,
    received_on=None,
    received_amount=None,
    remittance_reference="",
    principal_applied=None,
    interest_applied=None,
    fees_applied=None,
):
    from .current_state_closure import check_current_state_release_readiness
    from .current_state_payments import (
        _invalidate_monitoring,
        current_balance_fingerprint,
        record_current_state_payment,
    )
    from .statutory_notices import require_statutory_readiness

    loan = auction.loan
    if type(effective_date) is not date or effective_date > timezone.localdate():
        raise PawnAuctionError("Enter the actual sale date, no later than today.")
    if type(pawnbroker_is_buyer) is not bool:
        raise PawnAuctionError("Confirm whether the pawnbroker was the buyer.")
    gross = _sale_amount(gross_proceeds, "Gross proceeds")
    costs = _sale_amount(sale_costs, "Sale costs")
    sale_reference = str(sale_reference or "").strip()
    sale_cost_reference = str(sale_cost_reference or "").strip()
    if gross <= 0 or costs > gross:
        raise PawnAuctionError(
            "Gross proceeds must be positive and cover the sale costs."
        )
    if not sale_reference or (costs and not sale_cost_reference):
        raise PawnAuctionError(
            "Record the signed sale reference and any sale-cost evidence."
        )
    if (
        max(map(len, (sale_reference, sale_cost_reference, buyer_name))) > 255
        or len(buyer_reference) > 120
    ):
        raise PawnAuctionError("One of the sale references or names is too long.")
    remittance = None
    previous = auction.current_state_sale or {}
    legacy_receipt = bool(
        previous.get("payment_id")
        and "receipt_at_sale_entry" not in previous
        and not received_on
        and received_amount is None
        and not remittance_reference
    )
    if not legacy_receipt and (
        received_on or received_amount is not None or paid_by or remittance_reference
    ):
        remittance = _remittance_evidence(
            sale_date=effective_date,
            net_proceeds=gross - costs,
            received_on=received_on,
            received_amount=received_amount,
            paid_by=paid_by,
            remittance_reference=remittance_reference,
        )
    evidence = {
        "effective_date": effective_date.isoformat(),
        "gross_proceeds": str(gross),
        "sale_costs": str(costs),
        "sale_reference": sale_reference,
        "sale_cost_reference": sale_cost_reference,
        "paid_by": remittance["paid_by"] if remittance else "",
        "pawnbroker_is_buyer": pawnbroker_is_buyer,
        "receipt_at_sale_entry": remittance,
    }
    amounts = (principal_applied, interest_applied, fees_applied)
    allocation = None
    if any(value is not None for value in amounts):
        allocation = tuple(
            _sale_amount(value if value is not None else 0, label)
            for value, label in zip(
                amounts,
                ("Principal applied", "Interest applied", "Fees applied"),
                strict=True,
            )
        )
        evidence["allocation"] = [str(amount) for amount in allocation]
    if legacy_receipt:
        evidence["paid_by"] = str(paid_by or "").strip()
        del evidence["receipt_at_sale_entry"]
    if auction.state == PawnLoanAuctionState.COMPLETED.value:
        if (
            any(previous.get(key) != value for key, value in evidence.items())
            or auction.buyer_name != buyer_name
            or auction.buyer_reference != buyer_reference
        ):
            raise PawnAuctionError(
                "Completed auction instructions do not match recorded evidence."
            )
        return PawnAuctionCompletionResult(loan, auction, None, True)
    if auction.state != PawnLoanAuctionState.IN_PROGRESS.value:
        raise PawnAuctionError("Only an auction in progress can be completed.")
    require_statutory_readiness(auction, as_of_date=effective_date)
    if effective_date < current_pawn_auction_eligible_on(loan):
        raise PawnAuctionError(
            "The sale date falls within the redemption or grace period."
        )
    balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    if balance.revision != expected_revision:
        raise PawnAuctionError("The recorded debt changed. Review the sale again.")
    collateral = tuple(
        PawnCollateralItem.objects.select_for_update().filter(loan=loan).order_by("pk")
    )
    check_current_state_release_readiness(
        loan, balance, collateral, effective_date=effective_date
    )
    debt = balance.total_due
    if not debt:
        raise PawnAuctionError(
            "The recorded debt is already settled. Review redemption before sale."
        )
    if pawnbroker_is_buyer and gross <= debt:
        raise PawnAuctionError(
            "The pawnbroker’s highest bid must exceed the amount due."
        )
    net = gross - costs
    recovery = min(net, debt)
    shortfall = debt - recovery
    accepted = (
        balance.principal_outstanding,
        balance.interest_outstanding,
        balance.fees_outstanding,
    )
    if shortfall and allocation is None:
        raise PawnAuctionError(
            "Enter how the net proceeds were split between principal, interest and fees to record the shortfall."
        )
    if allocation is not None and (
        sum(allocation) != recovery
        or any(applied > due for applied, due in zip(allocation, accepted, strict=True))
    ):
        raise PawnAuctionError(
            "The split must match the applied proceeds and fit the recorded debt in each category."
        )
    principal, interest, fees = allocation if allocation is not None else accepted
    payment = None
    if remittance and recovery:
        payment = record_current_state_payment(
            loan.pk,
            actor=actor,
            payment_date=received_on,
            principal_paid=principal,
            interest_paid=interest,
            fees_paid=fees,
            recognize_interest=False,
            expected_revision=expected_revision,
            paid_by=remittance["paid_by"],
            note=f"Auction proceeds applied to debt ({auction.auction_number})",
        )
        balance.refresh_from_db()
    else:
        balance.principal_outstanding -= principal
        balance.interest_outstanding -= interest
        balance.fees_outstanding -= fees
        balance.revision += 1
        balance.updated_by = actor
    auction.state = PawnLoanAuctionState.COMPLETED.value
    auction.completed_at = timezone.now()
    auction.buyer_name = buyer_name
    auction.buyer_reference = buyer_reference
    auction.recovery_amount = recovery
    auction.principal_amount = principal
    auction.interest_amount = interest
    auction.fee_amount = fees
    auction.current_state_sale = {
        **evidence,
        "surplus": str(net - recovery),
        "payment_id": payment.pk if payment else None,
        **({"shortfall": str(shortfall)} if shortfall else {}),
    }
    auction.save()
    _dispose_auction_collateral(
        auction, collateral, effective_date=effective_date, actor=actor
    )
    loan.state = PawnLoanState.ACTIVE.value if shortfall else PawnLoanState.CLOSED.value
    loan.updated_by = actor
    loan.save(update_fields=["state", "updated_by", "updated_at"])
    balance.position_date = effective_date
    balance.interest_position = None
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save(
        update_fields=[
            "principal_outstanding",
            "interest_outstanding",
            "fees_outstanding",
            "position_date",
            "revision",
            "updated_by",
            "interest_position",
            "source_fingerprint",
            "updated_at",
        ]
    )
    _invalidate_monitoring(loan)
    _audit(
        auction,
        PawnLoanEventKind.AUCTION_COMPLETED,
        actor,
        from_state=PawnLoanState.ACTIVE.value,
        to_state=loan.state,
        metadata={
            "payment_id": payment.pk if payment else None,
            "sale_date": effective_date.isoformat(),
        },
    )
    return PawnAuctionCompletionResult(loan, auction, None)


def _remittance_evidence(
    *,
    sale_date,
    net_proceeds,
    received_on,
    received_amount,
    paid_by,
    remittance_reference,
):
    if (
        type(received_on) is not date
        or not sale_date <= received_on <= timezone.localdate()
    ):
        raise PawnAuctionError(
            "Enter the actual receipt date between the sale date and today."
        )
    amount = _sale_amount(received_amount, "Net amount received")
    if net_proceeds <= 0:
        raise PawnAuctionError("This sale has no net proceeds to remit.")
    if amount != net_proceeds:
        raise PawnAuctionError(
            "The amount received must match net proceeds. Review any difference separately."
        )
    paid_by = str(paid_by or "").strip()
    reference = str(remittance_reference or "").strip()
    if not paid_by or not reference or max(len(paid_by), len(reference)) > 255:
        raise PawnAuctionError(
            "Record the remitter and receipt reference, up to 255 characters each."
        )
    return {
        "received_on": received_on.isoformat(),
        "amount": str(amount),
        "paid_by": paid_by,
        "reference": reference,
    }


@transaction.atomic
def record_auction_remittance(
    auction_id, *, actor, received_on, received_amount, paid_by, remittance_reference
):
    from .action_access import require_loan_action

    auction = _locked_auction(auction_id)
    _require_administrator(actor, auction.workspace)
    loan = auction.loan
    require_loan_action(loan, actor, "loan.repay")
    sale = auction.current_state_sale
    if (
        auction.state != "COMPLETED"
        or not sale
        or (
            loan.state != "CLOSED"
            and not (loan.state == "ACTIVE" and sale.get("shortfall"))
        )
    ):
        raise PawnAuctionError("Record the completed current-state sale first.")
    if sale.get("payment_id"):
        raise PawnAuctionError("The proceeds were already recorded with this sale.")
    remittance = _remittance_evidence(
        sale_date=date.fromisoformat(sale["effective_date"]),
        net_proceeds=Decimal(sale["gross_proceeds"]) - Decimal(sale["sale_costs"]),
        received_on=received_on,
        received_amount=received_amount,
        paid_by=paid_by,
        remittance_reference=remittance_reference,
    )
    if existing := auction.current_state_remittance:
        if any(existing.get(key) != value for key, value in remittance.items()):
            raise PawnAuctionError(
                "The proceeds already have different recorded receipt evidence."
            )
        return auction
    payment = PawnLoanPayment.objects.create(
        workspace=auction.workspace,
        loan=loan,
        payment_date=received_on,
        principal_paid=auction.principal_amount,
        interest_paid=auction.interest_amount,
        fees_paid=auction.fee_amount,
        recorded_by=actor,
        paid_by=remittance["paid_by"],
        note=f"Auction proceeds applied to debt ({auction.auction_number})",
    )
    auction.current_state_remittance = {**remittance, "payment_id": payment.pk}
    auction.save(update_fields=["current_state_remittance", "updated_at"])
    _audit(
        auction,
        PawnLoanEventKind.REPAYMENT_RECORDED,
        actor,
        metadata=auction.current_state_remittance,
    )
    return auction


def _sale_amount(value, label):
    try:
        amount = Decimal(str(value))
        cents = amount.quantize(Decimal("0.01"))
    except (ValueError, TypeError, InvalidOperation) as exc:
        raise PawnAuctionError(f"{label} must be a valid amount.") from exc
    if (
        not amount.is_finite()
        or amount != cents
        or cents < 0
        or cents >= Decimal("10000000000000000")
    ):
        raise PawnAuctionError(
            f"{label} must be a nonnegative amount with up to two decimal places."
        )
    return cents


def _dispose_auction_collateral(auction, collateral, *, effective_date, actor):
    now = auction.completed_at if effective_date == timezone.localdate() else None
    for item in collateral:
        PawnLoanAuctionItem.objects.create(
            auction=auction,
            collateral_item=item,
            snapshot={
                "description": item.description,
                "metal": item.metal,
                "gross_weight": str(item.gross_weight),
                "net_weight": str(item.net_weight),
                "purity_percentage": str(item.purity_percentage),
                "latest_appraised_value": (
                    str(item.latest_appraised_value)
                    if item.latest_appraised_value is not None
                    else None
                ),
            },
            disposed_at=now,
        )
        remove_collateral_from_storage(
            item,
            workflow_source="AUCTION",
            source_reference=str(auction.pk),
            actor=actor,
        )
        PawnCollateralCustodyEvent.objects.create(
            collateral_item=item,
            auction=auction,
            from_state=CollateralCustodyState.IN_VAULT.value,
            to_state=CollateralCustodyState.AUCTION_DISPOSED.value,
            effective_date=effective_date,
            actor=actor,
        )
        item.custody_state = CollateralCustodyState.AUCTION_DISPOSED.value
        item.save(update_fields=["custody_state", "updated_at"])


@transaction.atomic
def reverse_pawn_loan_auction(
    auction_id: int,
    *,
    reason: str,
    actor,
) -> PawnAuctionReversalResult:
    auction = _locked_auction(auction_id)
    _require_administrator(actor, auction.workspace)
    reason = str(reason or "").strip()
    if not reason:
        raise PawnAuctionError("Auction reversal requires a reason.")
    if auction.current_state_sale:
        raise PawnAuctionError(
            "Review the recorded sale and actual custody before correcting this auction."
        )
    try:
        existing = auction.reversal
    except ObjectDoesNotExist:
        existing = None
    if existing:
        if existing.reason != reason:
            raise PawnAuctionError(
                "Auction was already reversed with a different reason."
            )
        return PawnAuctionReversalResult(
            auction,
            existing,
            existing.loan_event,
            existing.catch_up_reversal_event,
            True,
        )
    if (
        auction.state != PawnLoanAuctionState.COMPLETED.value
        or not auction.loan_event_id
    ):
        raise PawnAuctionError("Only a completed auction can be reversed.")
    if auction.loan.state != PawnLoanState.CLOSED.value:
        raise PawnAuctionError("Auction reversal requires the loan to remain closed.")
    items = tuple(
        PawnCollateralItem.objects.select_for_update().filter(
            auction_items__auction=auction
        )
    )
    if not items or any(
        item.custody_state != CollateralCustodyState.AUCTION_DISPOSED.value
        for item in items
    ):
        raise PawnAuctionError(
            "Collateral custody changed after auction and cannot be restored safely."
        )
    from apps.tenant_apps.loans.services.pawn_reversal import reverse_pawn_loan_event

    recovery_result = reverse_pawn_loan_event(
        auction.loan_event_id,
        reason=reason,
        actor=actor,
        allow_auction_recovery=True,
    )
    catch_up_reversal_event = None
    recorded = auction.loan_event.payload.get("auction", {}).get(
        "recorded_collection", {}
    )
    recognition_id = recorded.get("recognition_event_id")
    if recognition_id:
        original = auction.loan.loan_events.get(
            pk=recognition_id,
            event_kind="INTEREST_ACCRUAL",
            reversed_by_event__isnull=True,
            payload__recorded_collection__request_key=f"auction:{auction.pk}",
        )
        payload = reversal_payload(
            auction.loan,
            effective_date=timezone.localdate(),
            original_event_id=original.pk,
            original_event_kind=original.event_kind,
            values=original.payload["values"],
            reason=reason,
        ).to_dict()
        payload["reversal"]["auction_id"] = auction.pk
        catch_up_reversal_event, _ = record_loan_event(
            auction.loan_id,
            event_kind=TransactionKind.REVERSAL,
            effective_date=timezone.localdate(),
            payload=payload,
            actor=actor,
            reversal_of=original,
        )
    if auction.catch_up_accrual_id and auction.catch_up_accrual.loan_event_id:
        original = auction.catch_up_accrual.loan_event
        payload = reversal_payload(
            auction.loan,
            effective_date=timezone.localdate(),
            original_event_id=original.pk,
            original_event_kind=original.event_kind,
            values=original.payload.get("values") or {},
            reason=reason,
        ).to_dict()
        payload["reversal"]["auction_id"] = auction.pk
        writer = record_loan_event
        if auction.loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
            from .opening_servicing import _record_opening_servicing_event

            writer = _record_opening_servicing_event
            # The immutable opening pairing guard retains the source spelling.
            payload["values"] = dict(original.payload["values"])
        catch_up_reversal_event, _ = writer(
            auction.loan_id,
            event_kind=TransactionKind.REVERSAL,
            effective_date=timezone.localdate(),
            payload=payload,
            actor=actor,
            reversal_of=original,
        )
    reversal = PawnLoanAuctionReversal.objects.create(
        auction=auction,
        loan_event=recovery_result.reversal_event,
        catch_up_reversal_event=(catch_up_reversal_event),
        reason=reason,
        created_by=actor,
    )
    effective_date = timezone.localdate()
    for item in items:
        PawnCollateralCustodyEvent.objects.create(
            collateral_item=item,
            auction=auction,
            auction_reversal=reversal,
            from_state=CollateralCustodyState.AUCTION_DISPOSED.value,
            to_state=CollateralCustodyState.IN_VAULT.value,
            effective_date=effective_date,
            actor=actor,
        )
        item.custody_state = CollateralCustodyState.IN_VAULT.value
        item.save(update_fields=["custody_state", "updated_at"])
    auction.loan.state = PawnLoanState.ACTIVE.value
    auction.loan.updated_by = actor
    auction.loan.save(update_fields=["state", "updated_by", "updated_at"])
    _audit(
        auction,
        PawnLoanEventKind.AUCTION_REVERSED,
        actor,
        reason=reason,
        from_state=PawnLoanState.CLOSED.value,
        to_state=PawnLoanState.ACTIVE.value,
        metadata={"auction_reversal_id": reversal.pk},
    )
    return PawnAuctionReversalResult(
        auction,
        reversal,
        recovery_result.reversal_event,
        catch_up_reversal_event,
    )


def _record_auction_accrual(loan, *, preview, actor):
    policy = loan.policy_snapshot
    event = None
    if should_record_pawn_accrual_event(preview, policy):
        payload = accrual_payload(
            loan,
            effective_date=preview.period_end,
            interest_amount=preview.recognized_interest,
            advance_interest_applied=preview.advance_interest_applied,
        ).to_dict()
        payload["accrual"] = build_pawn_accrual_detail(preview, policy)
        payload["accrual"]["auction_catch_up"] = True
        event, _ = record_loan_event(
            loan.pk,
            event_kind=TransactionKind.INTEREST_ACCRUAL,
            effective_date=preview.period_end,
            payload=payload,
            actor=actor,
        )
    from .agreement_corrections import agreement_revision

    accrual = PawnLoanInterestAccrual.objects.create(
        loan=loan,
        agreement_revision=agreement_revision(loan),
        period_number=preview.period_number,
        period_start=preview.period_start,
        period_end=preview.period_end,
        period_fraction=preview.period_fraction,
        calculation_base=preview.calculation_base,
        unrounded_interest=preview.unrounded_interest,
        recognized_interest=preview.recognized_interest,
        loan_event=event,
        finalized_by=actor,
    )
    persist_pawn_accrual_lines(accrual, preview)
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.ACCRUAL_FINALIZED.value,
        from_state=loan.state,
        to_state=loan.state,
        actor=actor,
        metadata={
            "period_number": preview.period_number,
            "recognized_interest": str(preview.recognized_interest),
            "auction_catch_up": True,
            "loan_event_id": event.pk if event else None,
        },
    )
    return accrual


def _locked_loan(loan_id):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnAuctionError("PawnLoan auction requires an active tenant schema.")
    try:
        return (
            PawnLoan.objects.select_for_update(of=("self",))
            .select_related("workspace", "borrower", "policy_snapshot")
            .get(pk=loan_id, workspace_id=workspace_id)
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnAuctionError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _locked_auction(auction_id):
    workspace_id = current_tenant_workspace_id()
    try:
        loan_id = PawnLoanAuction.objects.values_list("loan_id", flat=True).get(
            pk=auction_id, workspace_id=workspace_id
        )
        _locked_loan(loan_id)
        return (
            PawnLoanAuction.objects.select_for_update(of=("self",))
            .select_related(
                "workspace", "loan", "loan__policy_snapshot", "loan__borrower"
            )
            .get(pk=auction_id, workspace_id=workspace_id)
        )
    except PawnLoanAuction.DoesNotExist as exc:
        raise PawnAuctionError(
            "PawnLoan auction was not found in the active workspace."
        ) from exc


def _servicing_coverage(loan, day):
    from .servicing_eligibility import servicing_eligibility

    readiness = servicing_eligibility(
        loan, operation="AUCTION", purpose="CURRENT", effective_date=day
    )
    try:
        readiness.require()
    except ValueError as exc:
        raise PawnAuctionError(str(exc)) from exc
    coverage = readiness.transaction_coverage
    return coverage if coverage.required else None


def _request_key(value):
    value = str(value or "").strip()
    if not value or len(value) > 120:
        raise PawnAuctionError(
            "An auction request key of at most 120 characters is required."
        )
    return value


def _money(value, loan):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PawnAuctionError("Recovery amount must be a valid number.") from exc
    quantum = Decimal(str(loan.policy_snapshot.currency_quantum))
    if loan.policy_snapshot.policy_version == 2:
        quantum = Decimal("0.01")
    if not amount.is_finite() or amount <= 0 or amount != amount.quantize(quantum):
        raise PawnAuctionError(
            f"Recovery amount must be positive and use precision {quantum}."
        )
    return amount


def _require_administrator(actor, workspace):
    access = resolve_workspace_access(actor=actor, workspace=workspace)
    if not access.can(LOANS_ADMIN_ACTION):
        raise PawnAuctionError("PawnLoan auction requires an administrator.")
    from .action_access import require_workspace_action

    require_workspace_action(workspace, actor, "data.edit")


def _audit(
    auction,
    event_kind,
    actor,
    *,
    reason="",
    from_state=None,
    to_state=None,
    metadata=None,
):
    return LoanChangeLog.objects.create(
        loan=auction.loan,
        event_kind=event_kind.value,
        from_state=from_state or auction.loan.state,
        to_state=to_state or auction.loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "auction_id": auction.pk,
            "auction_number": auction.auction_number,
            **(metadata or {}),
        },
    )


__all__ = [
    "PawnAuctionCompletionResult",
    "PawnAuctionError",
    "PawnAuctionReversalResult",
    "cancel_pawn_loan_auction",
    "complete_pawn_loan_auction",
    "initiate_pawn_loan_auction",
    "record_auction_remittance",
    "reverse_pawn_loan_auction",
    "start_pawn_loan_auction",
]
