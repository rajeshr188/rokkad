"""Cash evidence for ordinary loan reports; never infer refunds from reversals."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

ZERO = Decimal("0")
CASH_KINDS = {
    "DISBURSAL",
    "REPAYMENT",
    "RELEASE_RECEIPT",
    "RENEWAL_SETTLEMENT",
    "AUCTION_RECOVERY",
}


@dataclass(frozen=True)
class LoanCash:
    received: Decimal | None = ZERO
    paid: Decimal | None = ZERO
    principal: Decimal | None = ZERO
    interest: Decimal | None = ZERO
    fees: Decimal | None = ZERO
    withheld_interest: Decimal | None = ZERO
    withheld_fees: Decimal | None = ZERO
    note: str = ""


def _amount(values, key, default=None):
    value = values.get(key, default)
    if value is None:
        raise ValueError("Cash amount is not recorded")
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < ZERO:
        raise ValueError("Cash amount must be finite and nonnegative")
    return amount


def _unknown(note):
    return LoanCash(None, None, None, None, None, None, None, note)


def confirmed_payout_cash(payout):
    paid = _amount(payout, "net_cash")
    advance = _amount(payout, "advance_interest")
    fees = _amount(payout, "deducted_fees")
    if paid + advance + fees != _amount(payout, "principal"):
        raise ValueError("Payout deductions do not reconcile")
    return LoanCash(
        paid=paid,
        withheld_interest=advance,
        withheld_fees=fees,
        note="Confirmed net payout; upfront deductions recorded separately",
    )


def current_payout_cash(origin):
    """Read reconciled cash from protected origination evidence."""
    if getattr(origin, "issuance_cancelled", False):
        return LoanCash(
            note="Issuance cancelled. No money was paid and no pledge was received"
        )
    try:
        return confirmed_payout_cash(origin.metadata["payout"])
    except KeyError, TypeError, ValueError, InvalidOperation, AttributeError:
        return LoanCash(
            paid=None,
            withheld_interest=None,
            withheld_fees=None,
            note="Original cash payout and deductions are unconfirmed",
        )


def current_release_payment(release):
    """Find the saved receipt that exactly matches a current-state release."""
    return current_release_payments([release]).get(release.pk)


def current_release_payments(releases):
    """Match saved receipts to current-state releases in one payment query."""
    from apps.tenant_apps.loans.models import PawnLoanPayment

    candidates = []
    for release in releases:
        snapshot = release.valuation_snapshot or {}
        payment_id = snapshot.get("payment_id")
        if (
            release.loan_event_id is None
            and snapshot.get("profile") == "current-state-release/1"
            and type(payment_id) is int
            and payment_id > 0
            and release.settlement_amount
            and release.settlement_amount
            == release.principal_amount + release.interest_amount + release.fee_amount
        ):
            candidates.append((release, payment_id))
    if not candidates:
        return {}
    payments = PawnLoanPayment.objects.filter(
        workspace_id__in={release.workspace_id for release, _ in candidates},
        status=PawnLoanPayment.Status.RECORDED,
    ).in_bulk({payment_id for _, payment_id in candidates})
    return {
        release.pk: payment
        for release, payment_id in candidates
        if (payment := payments.get(payment_id)) is not None
        and payment.workspace_id == release.workspace_id
        and payment.loan_id == release.loan_id
        and payment.payment_date == release.effective_date
        and payment.principal_paid == release.principal_amount
        and payment.interest_paid == release.interest_amount
        and payment.fees_paid == release.fee_amount
    }


def current_renewal_cash(renewal):
    """Use the confirmed net cash and keep carried principal outside cash totals."""
    try:
        snapshot = renewal.valuation_snapshot
        if (
            snapshot.get("profile") != "current-state-renewal/1"
            or renewal.mode != "TOP_UP_RENEW"
        ):
            raise ValueError("Unknown renewal cash profile")
        net = Decimal(snapshot["net_cash_paid_to_customer"])
        advance = renewal.successor_advance_interest
        deductions = renewal.successor_deducted_fees
        if not net.is_finite() or net != (
            renewal.top_up_amount
            - renewal.interest_settled
            - renewal.fees_settled
            - advance
            - deductions
        ):
            raise ValueError("Renewal cash does not reconcile")
    except KeyError, TypeError, ValueError, InvalidOperation, AttributeError:
        return _unknown("Confirmed renewal cash is unavailable or does not reconcile")
    components = None if net < ZERO else ZERO
    note = (
        "Net renewal collection; principal, interest and fee split unavailable"
        if net < ZERO
        else "Net renewal payout; carried principal and offsets are non-cash"
    )
    return LoanCash(
        received=max(-net, ZERO),
        paid=max(net, ZERO),
        principal=components,
        interest=components,
        fees=components,
        withheld_interest=advance,
        withheld_fees=deductions,
        note=note,
    )


def current_auction_remittance_cash(auction):
    sale = auction.current_state_sale
    receipt = auction.current_state_remittance or sale.get("receipt_at_sale_entry")
    try:
        received = _amount(receipt, "amount")
        net = _amount(sale, "gross_proceeds") - _amount(sale, "sale_costs")
        if received <= ZERO or received != net:
            raise ValueError("Remittance amount does not reconcile")
    except ValueError, InvalidOperation, AttributeError:
        return _unknown(
            "Auction remittance amount is unavailable or does not reconcile"
        )
    principal, interest, fees = (
        auction.principal_amount,
        auction.interest_amount,
        auction.fee_amount,
    )
    if (
        not auction.matches_payment
        or not ZERO <= principal + interest + fees <= received
        or min(principal, interest, fees) < ZERO
    ):
        principal = interest = fees = None
    return LoanCash(
        received=received,
        principal=principal,
        interest=interest,
        fees=fees,
        note=f"Confirmed auction remittance ({receipt.get('reference', '')}); only the debt allocation is split into components",
    )


def current_auction_surplus_cash(evidence):
    action = evidence["action"]
    if action == "MONEY_ORDER_SENT":
        return LoanCash(
            paid=None, note="Money order sent; reconcile when funds left the business"
        )
    if action == "MONEY_ORDER_RETURNED":
        return LoanCash(
            received=None,
            note="Undelivered money order; refund and refund date are unconfirmed",
        )
    if action == "MONEY_ORDER_PAID":
        return LoanCash(
            note="Delivery confirmed; reconcile funding against the original money order"
        )
    try:
        paid = _amount(evidence, "amount")
        if paid <= ZERO:
            raise ValueError("Surplus payments must be positive")
    except ValueError, InvalidOperation:
        return LoanCash(paid=None, note="Surplus cash amount is unconfirmed")
    note = (
        "Surplus paid to pawn-ticket holder"
        if action == "CLAIM_PAID"
        else "Unclaimed surplus deposited with State Government"
    )
    return LoanCash(paid=paid, note=note)


def _restatement(event):
    evidence = event.payload.get("history_correction") or event.payload.get(
        "agreement_correction"
    )
    return isinstance(evidence, dict) and evidence.get("schema") in {
        "recorded-history-correction/1",
        "loan-agreement-correction/1",
    }


def _mistaken_release_reversal(reversal, original=None):
    from apps.tenant_apps.loans.services.mistaken_closures import PROFILE

    detail = reversal.payload.get("mistaken_closure")
    if (
        reversal.event_kind != "REVERSAL"
        or not isinstance(detail, dict)
        or detail.get("profile") != PROFILE
        or detail.get("cash_received") is not False
        or detail.get("collateral_never_left") is not True
    ):
        return False
    if original is None:
        original = reversal.reversal_of
    return (
        original is not None
        and original.event_kind == "RELEASE_RECEIPT"
        and original.payload.get("release", {}).get("is_full_release") is True
        and original.pk == reversal.reversal_of_id == detail.get("source_event_id")
        and original.loan_id == reversal.loan_id
        and original.workspace_id == reversal.workspace_id
        and original.effective_date == reversal.effective_date
        and original.payload["values"] == reversal.payload["values"]
    )


def event_cash(event):
    """Current corrected knowledge, on the source's actual business date.

    Superseded sources and historical compensation contribute no second cash.
    Ordinary reversals do not establish whether cash was refunded/never received;
    both sides remain unresolved. Renewal netting never invents cash allocations.
    """
    from django.core.exceptions import ObjectDoesNotExist

    try:
        kind, payload = event.event_kind, event.payload
        if (
            payload.get("history_correction") or payload.get("agreement_correction")
        ) and not _restatement(event):
            return _unknown("Unsupported correction cash profile; review the source")
        original_kind = (payload.get("reversal") or {}).get("original_event_kind")
        if kind == "REVERSAL":
            if original_kind not in CASH_KINDS:
                return LoanCash(note="Non-cash compensation")
            if original_kind == "RELEASE_RECEIPT" and _mistaken_release_reversal(event):
                return LoanCash(note="Mistaken closure correction; no cash received")
            if _restatement(event):
                return LoanCash(note="Historical compensation; no additional cash")
            return _unknown(
                "Financial reversal; actual cash resolution is not established"
            )
        try:
            reversal = event.reversed_by_event
        except AttributeError, ObjectDoesNotExist:
            reversal = None
        if reversal:
            if kind == "RELEASE_RECEIPT" and _mistaken_release_reversal(
                reversal, event
            ):
                return LoanCash(note="Settlement recorded by mistake; no cash received")
            if _restatement(reversal):
                return LoanCash(
                    note=f"Superseded by correction event #{reversal.pk}; no duplicate cash"
                )
            if kind in CASH_KINDS:
                return _unknown(
                    f"Reversed by event #{reversal.pk}; actual cash resolution is not established"
                )
        if kind not in CASH_KINDS:
            note = (
                "Opening position; earlier cash unavailable"
                if kind == "MIGRATION_OPENING"
                else "Non-cash financial evidence"
            )
            return LoanCash(note=note)
        values = payload["values"]
        if kind == "DISBURSAL":
            funding = payload.get("recording", {}).get("funding", {})
            if funding.get("basis") == "PROCEEDS":
                return _unknown(
                    "Original proceeds only; physical payout is unconfirmed"
                )
            paid = _amount(values, "net_cash")
            advance = _amount(values, "advance_interest", "0")
            fees = _amount(values, "fees", "0")
            if paid + advance + fees != _amount(values, "principal"):
                raise ValueError("Payout deductions do not reconcile")
            if funding and _amount(funding, "actual_cash_paid") != paid:
                raise ValueError("Original payout does not reconcile")
            return LoanCash(
                paid=paid,
                withheld_interest=advance,
                withheld_fees=fees,
                note="Net payout; upfront deductions are separate from cash received",
            )
        if kind in {"REPAYMENT", "RELEASE_RECEIPT", "AUCTION_RECOVERY"}:
            if (
                kind == "AUCTION_RECOVERY"
                and payload.get("auction", {}).get("full_debt_recovery") is not True
            ):
                return _unknown(
                    "Auction cash needs a supported full-debt recovery source"
                )
            if (
                payload.get("release", {}).get("paper_closure", {}).get("closure_basis")
                == "PAPER_SETTLEMENT"
            ):
                return _unknown(
                    "Recorded settlement; physical cash collection is unconfirmed"
                )
            principal, interest, fees = (
                _amount(values, key, "0") for key in ("principal", "interest", "fees")
            )
            total = principal + interest + fees
            received = payload.get("repayment", {}).get("amount_received")
            if (
                received is not None
                and _amount({"received": received}, "received") != total
            ):
                raise ValueError("Receipt allocations do not reconcile")
            return LoanCash(
                received=total,
                principal=principal,
                interest=interest,
                fees=fees,
                note=(
                    "Corrected historical receipt; not an additional receipt"
                    if _restatement(event)
                    else "Recorded receipt"
                ),
            )
        if kind == "RENEWAL_SETTLEMENT":
            renewal = payload["renewal"]
            cash = renewal.get("cash_evidence")
            if cash:
                received, paid = (
                    _amount(cash, key) for key in ("cash_received", "cash_paid")
                )
                # The source's saved cash contract distinguishes full redraw,
                # principal carry and net settlement. Do not allocate net cash
                # to interest/principal by inventing a payment priority.
                from apps.tenant_apps.loans.services.recorded_renewals import (
                    reconcile_renewal_cash,
                )

                reconcile_renewal_cash(
                    principal=_amount(cash, "source_principal"),
                    interest=_amount(cash, "interest_settled"),
                    new_principal=_amount(cash, "successor_principal"),
                    method=cash["method"],
                    received=received,
                    paid_out=paid,
                    offset=_amount(cash, "interest_offset"),
                    new_advance_interest=_amount(cash, "new_advance_interest", "0"),
                    new_document_charge=_amount(cash, "new_document_charge", "0"),
                )
            else:
                # Current renewal confirms the displayed net customer payment.
                required = sum(
                    (
                        _amount(renewal, key)
                        for key in (
                            "principal_paid",
                            "successor_advance_interest",
                            "successor_deducted_fees",
                        )
                    ),
                    ZERO,
                )
                required += _amount(values, "interest", "0") + _amount(
                    values, "fees", "0"
                )
                net = required - _amount(renewal, "top_up_amount")
                received, paid = max(net, ZERO), max(-net, ZERO)
            return LoanCash(
                received,
                paid,
                None,
                None,
                None,
                None,
                None,
                note="Renewal cash; component allocation unavailable. Carry and offsets are not cash",
            )
        return _unknown("Cash evidence needs a supported source contract")
    except ValueError, InvalidOperation, TypeError, KeyError, AttributeError:
        return _unknown(
            "Cash evidence is unavailable or does not reconcile; review the source"
        )
