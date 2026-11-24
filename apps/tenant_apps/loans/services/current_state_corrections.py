"""Owner corrections for accepted current loan, balance and collateral rows."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanRiskSnapshot,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.services.current_state_payments import (
    current_balance_fingerprint,
)
from apps.tenant_apps.loans.services.risk_scheduling import invalidate_risk_snapshots


class CurrentStateCorrectionError(ValueError):
    pass


def _decimal(value, label, quantum):
    try:
        result = Decimal(str(value)).quantize(quantum)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CurrentStateCorrectionError(f"{label} must be a valid number.") from exc
    if not result.is_finite():
        raise CurrentStateCorrectionError(f"{label} must be finite.")
    return result


def _reason(value):
    result = str(value).strip()
    if not result or len(result) > 500:
        raise CurrentStateCorrectionError(
            "Correction requires a reason up to 500 characters."
        )
    return result


def _locked_balance(loan, expected_revision):
    try:
        balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStateCorrectionError(
            "The loan has no current-state balance."
        ) from exc
    if balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
        raise CurrentStateCorrectionError("A legacy shadow cannot be corrected here.")
    if balance.revision != expected_revision:
        raise CurrentStateCorrectionError("The current row changed; review it again.")
    return balance


def _values(loan, balance):
    return {
        "loan_date": loan.loan_date.isoformat(),
        "principal_amount": format(loan.principal_amount, "f"),
        "monthly_interest_rate": format(loan.monthly_interest_rate, "f"),
        "tenure_months": loan.tenure_months,
        "principal_outstanding": format(balance.principal_outstanding, "f"),
        "interest_outstanding": format(balance.interest_outstanding, "f"),
        "fees_outstanding": format(balance.fees_outstanding, "f"),
        "position_date": balance.position_date.isoformat(),
    }


def _invalidate(loan):
    invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(loan=loan),
        message="Current loan facts changed; refresh monitoring.",
    )


@transaction.atomic
def correct_current_state_position(
    loan_id: int,
    *,
    actor,
    reason,
    expected_revision: int,
    loan_date: date,
    principal_amount,
    monthly_interest_rate,
    tenure_months: int,
    principal_outstanding,
    interest_outstanding,
    fees_outstanding,
    position_date: date,
):
    reason = _reason(reason)
    if actor is None:
        raise CurrentStateCorrectionError("Correction requires an authorized actor.")
    if type(loan_date) is not date or type(position_date) is not date:
        raise CurrentStateCorrectionError("Correction dates must be business dates.")
    if type(tenure_months) is not int or tenure_months <= 0:
        raise CurrentStateCorrectionError("Tenure months must be positive.")
    if not loan_date <= position_date <= timezone.localdate():
        raise CurrentStateCorrectionError(
            "Position date must be between the loan date and today."
        )

    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "data.edit")
    if loan.state != "ACTIVE":
        raise CurrentStateCorrectionError(
            "Only an active current-state loan can be corrected."
        )
    balance = _locked_balance(loan, expected_revision)
    latest_payment = (
        PawnLoanPayment.objects.filter(loan=loan).order_by("-payment_date").first()
    )
    if latest_payment is not None and latest_payment.payment_date > position_date:
        raise CurrentStateCorrectionError(
            "Position date cannot precede an existing payment."
        )

    original = _values(loan, balance)
    principal = _decimal(principal_amount, "Principal amount", Decimal("0.01"))
    rate = _decimal(monthly_interest_rate, "Monthly interest rate", Decimal("0.000001"))
    outstanding = _decimal(
        principal_outstanding, "Principal outstanding", Decimal("0.01")
    )
    interest = _decimal(interest_outstanding, "Interest outstanding", Decimal("0.01"))
    fees = _decimal(fees_outstanding, "Fees outstanding", Decimal("0.01"))
    if (
        principal <= 0
        or rate < 0
        or any(value < 0 for value in (outstanding, interest, fees))
    ):
        raise CurrentStateCorrectionError(
            "Principal must be positive and rate and balances must be nonnegative."
        )
    if outstanding > principal:
        raise CurrentStateCorrectionError(
            "Principal outstanding cannot exceed the corrected principal amount."
        )

    loan.loan_date = loan_date
    loan.principal_amount = principal
    loan.monthly_interest_rate = rate
    loan.tenure_months = tenure_months
    loan.updated_by = actor
    loan.full_clean()
    loan.save(
        update_fields=(
            "loan_date",
            "principal_amount",
            "monthly_interest_rate",
            "tenure_months",
            "updated_by",
            "updated_at",
        )
    )
    balance.principal_outstanding = outstanding
    balance.interest_outstanding = interest
    balance.fees_outstanding = fees
    balance.position_date = position_date
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save()
    current = _values(loan, balance)
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_CORRECTED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "profile": "current-state-position-correction/1",
            "before": original,
            "after": current,
            "balance_revision": balance.revision,
        },
    )
    _invalidate(loan)
    return balance


@transaction.atomic
def confirm_current_state_interest(
    loan_id, *, actor, reason, expected_revision, interest_outstanding, position_date
):
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "data.edit")
    balance = _locked_balance(loan, expected_revision)
    if type(position_date) is not date or position_date < balance.position_date:
        raise CurrentStateCorrectionError(
            "Interest confirmation cannot precede the recorded balance date."
        )
    return correct_current_state_position(
        loan_id,
        actor=actor,
        reason=reason,
        expected_revision=expected_revision,
        loan_date=loan.loan_date,
        principal_amount=loan.principal_amount,
        monthly_interest_rate=loan.monthly_interest_rate,
        tenure_months=loan.tenure_months,
        principal_outstanding=balance.principal_outstanding,
        interest_outstanding=interest_outstanding,
        fees_outstanding=balance.fees_outstanding,
        position_date=position_date,
    )


def _item_values(item):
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
def correct_current_state_collateral(
    item_id: int,
    *,
    actor,
    reason,
    expected_revision: int,
    description,
    quantity: int,
    metal,
    gross_weight,
    net_weight,
    purity_percentage,
    appraised_value,
):
    reason = _reason(reason)
    if actor is None:
        raise CurrentStateCorrectionError("Correction requires an authorized actor.")
    item = (
        PawnCollateralItem.objects.select_for_update()
        .select_related("loan")
        .get(pk=item_id)
    )
    loan = PawnLoan.objects.select_for_update().get(pk=item.loan_id)
    require_loan_action(loan, actor, "data.edit")
    if loan.state != "ACTIVE":
        raise CurrentStateCorrectionError(
            "Only active-loan collateral can be corrected."
        )
    balance = _locked_balance(loan, expected_revision)
    if type(quantity) is not int or not 1 <= quantity <= 10000:
        raise CurrentStateCorrectionError(
            "Collateral quantity must be between 1 and 10,000."
        )
    description = str(description).strip()
    if not description or len(description) > 255:
        raise CurrentStateCorrectionError(
            "Collateral description is required up to 255 characters."
        )

    before = _item_values(item)
    item.description = description
    item.quantity = quantity
    item.metal = str(metal).strip().upper()
    item.gross_weight = _decimal(gross_weight, "Gross weight", Decimal("0.0001"))
    item.net_weight = _decimal(net_weight, "Net weight", Decimal("0.0001"))
    item.purity_percentage = _decimal(
        purity_percentage, "Purity percentage", Decimal("0.0001")
    )
    item.latest_appraised_value = _decimal(
        appraised_value, "Appraised value", Decimal("0.01")
    )
    if (
        item.metal != before["metal"]
        and item.interest_rate_policy_id
        and item.interest_rate_policy.metal != item.metal
    ):
        item.interest_rate_policy = None
    item.full_clean()
    item.save()

    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save(
        update_fields=(
            "revision",
            "updated_by",
            "source_fingerprint",
            "updated_at",
        )
    )
    after = _item_values(item)
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_CORRECTED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "profile": "current-state-collateral-correction/1",
            "collateral_id": str(item.public_id),
            "before": before,
            "after": after,
            "balance_revision": balance.revision,
        },
    )
    _invalidate(loan)
    return item
