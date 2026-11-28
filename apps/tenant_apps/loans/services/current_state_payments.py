"""Simple atomic payments for balances already cut over to current-state authority."""

import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from apps.tenant_apps.loans.domain.monthly_contract import charge_count

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.services.current_state_payoff import (
    project_managed_interest,
    store_interest_position,
)


class CurrentStatePaymentError(ValueError):
    def __init__(self, message, *, field=None):
        super().__init__(message)
        self.field = field


def _amount(value, label):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CurrentStatePaymentError(f"{label} must be a valid amount.") from exc
    if not amount.is_finite() or amount < 0:
        raise CurrentStatePaymentError(f"{label} must be nonnegative.")
    return amount


def _values(balance):
    return {
        "principal": format(balance.principal_outstanding, "f"),
        "interest": format(balance.interest_outstanding, "f"),
        "fees": format(balance.fees_outstanding, "f"),
    }


def current_balance_fingerprint(balance, loan):
    payload = {
        **_values(balance),
        "position_date": balance.position_date.isoformat(),
        "revision": balance.revision,
        "state": loan.state,
    }
    if balance.interest_position is not None:
        payload["interest_position"] = balance.interest_position
    if balance.interest_review_required:
        payload["interest_review_required"] = True
    if balance.release_hold_reference:
        payload["release_hold"] = (
            balance.release_hold_reference,
            balance.release_hold_reason,
        )
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _locked_current_balance(loan):
    try:
        balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStatePaymentError(
            "The loan has not been cut over to a current-state balance."
        ) from exc
    if balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
        raise CurrentStatePaymentError("Payments cannot use a legacy shadow balance.")
    return balance


def _invalidate_monitoring(loan):
    from apps.tenant_apps.loans.models import LoanRiskSnapshot
    from apps.tenant_apps.loans.services.risk_scheduling import (
        invalidate_risk_snapshots,
    )

    invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(loan=loan),
        message="Current loan balance changed; refresh monitoring.",
    )


@transaction.atomic
def record_current_state_payment(
    loan_id: int,
    *,
    actor,
    payment_date: date,
    principal_paid=0,
    interest_paid=0,
    fees_paid=0,
    note="",
    paid_by="",
    expected_revision: int,
    recognize_interest=True,
) -> PawnLoanPayment:
    from .pawn_auctions import completed_auction_shortfall

    if actor is None:
        raise CurrentStatePaymentError("A payment requires an authorized actor.")
    if type(payment_date) is not date:
        raise CurrentStatePaymentError("A payment requires its business date.")
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "loan.repay")
    if loan.state != "ACTIVE":
        raise CurrentStatePaymentError("Only an active loan can receive a payment.")
    if payment_date < loan.loan_date or payment_date > timezone.localdate():
        raise CurrentStatePaymentError(
            "Payment date must be between the loan date and today.",
            field="payment_date",
        )
    balance = _locked_current_balance(loan)
    auction = completed_auction_shortfall(loan)
    if auction and payment_date < balance.position_date:
        raise CurrentStatePaymentError(
            "A shortfall payment cannot precede the recorded balance date.",
            field="payment_date",
        )
    if balance.revision != expected_revision:
        raise CurrentStatePaymentError(
            "The loan balance changed; reload before recording the payment."
        )
    if balance.interest_review_required:
        raise CurrentStatePaymentError(
            "Confirm outstanding interest before recording another payment."
        )

    principal = _amount(principal_paid, "Principal paid")
    interest = _amount(interest_paid, "Interest paid")
    fees = _amount(fees_paid, "Fees paid")
    paid_by = str(paid_by or "").strip()
    if len(paid_by) > 255:
        raise CurrentStatePaymentError("Payer name can contain up to 255 characters.")
    if principal + interest + fees <= 0:
        raise CurrentStatePaymentError("Enter a positive payment amount.")
    before = _values(balance)
    projected = (
        project_managed_interest(loan, balance, payoff_date=payment_date)
        if recognize_interest and not auction
        else None
    )
    recognized = Decimal("0.00")
    if projected is not None:
        recognized, next_position, item_ids = projected
        balance.interest_outstanding += recognized
    for label, paid, outstanding in (
        ("principal", principal, balance.principal_outstanding),
        ("interest", interest, balance.interest_outstanding),
        ("fees", fees, balance.fees_outstanding),
    ):
        if paid > outstanding:
            raise CurrentStatePaymentError(
                f"Payment exceeds outstanding {label}.", field=f"{label}_paid"
            )

    allocation = None
    if projected is not None:
        confirmed_revision = (balance.interest_position or {}).get(
            "confirmed_revision", balance.revision
        )
        balance.interest_position = store_interest_position(
            next_position, item_ids, principal_paid=principal
        )
        balance.interest_position["confirmed_revision"] = confirmed_revision
        if principal:
            allocation = {}
            for item_id, tranche in zip(item_ids, next_position.tranches, strict=True):
                key = str(item_id)
                remaining = Decimal(
                    balance.interest_position["items"][key]["principal"]
                )
                if tranche.principal != remaining:
                    allocation[key] = format(tranche.principal - remaining, "f")
    balance.principal_outstanding -= principal
    balance.interest_outstanding -= interest
    balance.fees_outstanding -= fees
    balance.position_date = max(balance.position_date, payment_date)
    balance.revision += 1
    balance.updated_by = actor
    if auction and not balance.total_due:
        loan.state = "CLOSED"
        loan.updated_by = actor
        loan.save(update_fields=["state", "updated_by", "updated_at"])
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    payment = PawnLoanPayment.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        payment_date=payment_date,
        principal_paid=principal,
        interest_paid=interest,
        fees_paid=fees,
        principal_allocation=(
            {
                "after": balance.source_fingerprint,
                "revision": balance.revision,
                "items": allocation,
            }
            if allocation is not None
            else None
        ),
        paid_by=paid_by,
        note=str(note).strip(),
        recorded_by=actor,
    )
    balance.save()
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="REPAYMENT_RECORDED",
        from_state="ACTIVE",
        to_state=loan.state,
        reason=payment.note,
        actor=actor,
        metadata={
            "profile": "current-state-payment/1",
            "payment_id": payment.pk,
            "before": before,
            **({"interest_recognized": format(recognized, "f")} if recognized else {}),
            "after": _values(balance),
        },
    )
    _invalidate_monitoring(loan)
    return payment


def _restore_item_principal(payment, balance, loan_date):
    allocation = payment.principal_allocation
    if not allocation:
        return False
    position = balance.interest_position
    if allocation["after"] != balance.source_fingerprint:
        through = date.fromisoformat(position["through"])
        if (
            allocation.get("revision", 0)
            <= position.get("confirmed_revision", balance.revision)
            or payment.payment_date > through
            or charge_count(loan_date, payment.payment_date)
            != charge_count(loan_date, through)
        ):
            return False
    items = position["items"]
    restored = {}
    for item_id, amount in allocation["items"].items():
        item = items.get(item_id)
        if item is None:
            return False
        principal = Decimal(item["principal"]) + Decimal(amount)
        if principal > Decimal(item["period_principal"]):
            return False
        restored[item_id] = format(principal, "f")
    for item_id, principal in restored.items():
        items[item_id]["principal"] = principal
    return True


@transaction.atomic
def void_current_state_payment(
    payment_id: int,
    *,
    actor,
    reason: str,
    expected_revision: int,
) -> PawnLoanPayment:
    from .pawn_auctions import completed_auction_shortfall

    if actor is None:
        raise CurrentStatePaymentError("Voiding a payment requires an actor.")
    reason = str(reason).strip()
    if not reason:
        raise CurrentStatePaymentError("Voiding a payment requires a reason.")
    loan_id = PawnLoanPayment.objects.values_list("loan_id", flat=True).get(
        pk=payment_id
    )
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "workspace.settings.manage")
    if loan.state != "ACTIVE":
        raise CurrentStatePaymentError("Only an active loan payment can be voided.")
    payment = PawnLoanPayment.objects.select_for_update().get(pk=payment_id, loan=loan)
    auction = completed_auction_shortfall(loan)
    if auction and payment.pk in (
        auction.current_state_sale.get("payment_id"),
        (auction.current_state_remittance or {}).get("payment_id"),
    ):
        raise CurrentStatePaymentError(
            "Review the auction evidence before correcting its remittance."
        )
    if payment.status != PawnLoanPayment.Status.RECORDED:
        raise CurrentStatePaymentError("This payment is already void.")
    balance = _locked_current_balance(loan)
    if balance.revision != expected_revision:
        raise CurrentStatePaymentError(
            "The loan balance changed; reload before voiding the payment."
        )

    before = _values(balance)
    interest_position_retained = None
    if payment.principal_paid and balance.interest_position is not None:
        interest_position_retained = _restore_item_principal(
            payment, balance, loan.loan_date
        )
        if not interest_position_retained:
            balance.interest_position = None
            balance.interest_review_required = True
    balance.principal_outstanding += payment.principal_paid
    balance.interest_outstanding += payment.interest_paid
    balance.fees_outstanding += payment.fees_paid
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save()
    payment.status = PawnLoanPayment.Status.VOID
    payment.void_reason = reason
    payment.voided_by = actor
    payment.voided_at = timezone.now()
    payment.save(update_fields=("status", "void_reason", "voided_by", "voided_at"))
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="REVERSAL_RECORDED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "profile": "current-state-payment-void/1",
            "payment_id": payment.pk,
            "before": before,
            **(
                {"interest_position_retained": interest_position_retained}
                if interest_position_retained is not None
                else {}
            ),
            "after": _values(balance),
        },
    )
    _invalidate_monitoring(loan)
    return payment
