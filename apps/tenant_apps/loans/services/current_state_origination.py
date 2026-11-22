"""Atomic origination and payout for the simple current-state loan path."""

from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanCurrentBalance,
    PawnLoanEvent,
)
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.services.current_balance_shadow import (
    shadow_fingerprint,
    shadow_values,
)
from apps.tenant_apps.loans.services.number_allocation import (
    allocate_pawn_loan_number,
)
from apps.tenant_apps.loans.services.origination_settings import (
    collateral_photos_required,
)
from apps.tenant_apps.loans.services.pawn_drafts import (
    CreatePawnDraftCommand,
    create_pawn_draft,
)


class CurrentStateOriginationError(ValueError):
    pass


def _money(value, label):
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CurrentStateOriginationError(f"{label} must be a valid amount.") from exc
    if not amount.is_finite() or amount < 0:
        raise CurrentStateOriginationError(f"{label} must be nonnegative.")
    return amount


@transaction.atomic
def originate_current_state_loan(
    command: CreatePawnDraftCommand,
    *,
    actor,
    initial_interest=0,
    initial_fees=0,
):
    """Create one paid-out loan without lifecycle evidence or event replay."""
    if actor is None:
        raise CurrentStateOriginationError("Origination requires an authorized actor.")
    interest = _money(initial_interest, "Initial interest")
    fees = _money(initial_fees, "Initial fees")
    loan = create_pawn_draft(command, actor=actor)
    return _activate_new_current_state_loan(
        loan, actor=actor, interest=interest, fees=fees
    )


def _activate_new_current_state_loan(loan, *, actor, interest=0, fees=0):
    require_loan_action(loan, actor, "loan.disburse")
    if loan.loan_date > timezone.localdate():
        raise CurrentStateOriginationError("Loan date cannot be in the future.")
    if collateral_photos_required(loan.workspace_id):
        for item in loan.collateral_items.prefetch_related("photos"):
            if not any(not photo.is_blank_legacy_image for photo in item.photos.all()):
                raise CurrentStateOriginationError(
                    f"Collateral {item.description} requires at least one photograph."
                )
    allocation = allocate_pawn_loan_number(series=loan.series, actor=actor)

    loan.loan_number = allocation.value
    loan.state = "ACTIVE"
    loan.updated_by = actor
    loan.full_clean()
    loan.save(update_fields=("loan_number", "state", "updated_by", "updated_at"))

    balance = PawnLoanCurrentBalance(
        workspace_id=loan.workspace_id,
        loan=loan,
        principal_outstanding=loan.principal_amount,
        interest_outstanding=interest,
        fees_outstanding=fees,
        position_date=loan.loan_date,
        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        source_fingerprint="",
        revision=1,
        updated_by=actor,
    )
    balance.source_fingerprint = shadow_fingerprint(
        shadow_values(loan, balance, loan.loan_date)
    )
    balance.save()

    # The helper's draft never commits as a business lifecycle stage.
    LoanChangeLog.objects.filter(loan=loan, event_kind="DRAFT_CREATED").delete()
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_ORIGINATED",
        from_state="",
        to_state="ACTIVE",
        actor=actor,
        metadata={
            "profile": "current-state-origination/1",
            "balance_id": balance.pk,
            "position_date": loan.loan_date.isoformat(),
            "principal": format(balance.principal_outstanding, "f"),
            "interest": format(balance.interest_outstanding, "f"),
            "fees": format(balance.fees_outstanding, "f"),
        },
    )
    if PawnLoanEvent.objects.filter(loan=loan).exists():
        raise CurrentStateOriginationError(
            "Current-state origination cannot create lifecycle events."
        )
    return loan
