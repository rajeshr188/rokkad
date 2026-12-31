"""Guarded activation of a reconciled shadow balance as current-state authority."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.db import transaction

from apps.orgs.access import resolve_workspace_access
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoan,
    PawnLoanAuction,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.current_position import (
    accepted_maturity_and_dpd,
    get_current_loan_position,
)
from apps.tenant_apps.loans.selectors.financial_inputs import (
    get_pawn_loan_financial_inputs,
)
from apps.tenant_apps.loans.selectors.retained_agreement import (
    original_payout_deductions,
    retained_agreed_interest,
    retained_payout,
)
from apps.tenant_apps.loans.services.current_balance_shadow import shadow_fingerprint


class CurrentStateActivationError(ValueError):
    pass


def require_transferable_collateral(loan):
    states = list(loan.collateral_items.values_list("custody_state", flat=True))
    if not states or any(state != "IN_VAULT" for state in states):
        raise CurrentStateActivationError(f"Loan {loan.pk} requires custody review.")
    if PawnLoanAuction.objects.filter(
        loan=loan, state__in=("INITIATED", "IN_PROGRESS")
    ).exists():
        raise CurrentStateActivationError(f"Loan {loan.pk} has an open auction.")


def require_compatible_schedule(position):
    """An accepted balance represents a single maturity, never interim dues."""
    loan = position.loan
    terms = loan.agreed_repayment_terms
    inputs = position.financial_inputs
    if (
        not terms
        or terms["repayment_structure"]
        not in {
            "SINGLE_PAYMENT_BULLET",
            "FLEXIBLE_PARTIAL_PAYMENT",
        }
        or not loan.loan_date
        or not loan.tenure_months
        or inputs is None
        or inputs.operational_grace_days != terms["operational_grace_days"]
    ):
        raise CurrentStateActivationError(
            f"Loan {loan.pk} requires its original repayment schedule."
        )
    maturity, days = accepted_maturity_and_dpd(
        loan.loan_date,
        loan.tenure_months,
        position.collection_total_due,
        position.as_of_date,
    )
    if (
        position.maturity_date != maturity
        or position.days_past_due != days
        or any(
            row.total and row.due_date != maturity
            for row in inputs.obligation_state.obligations
        )
    ):
        raise CurrentStateActivationError(
            f"Loan {loan.pk} has due dates that differ from the accepted balance."
        )


@transaction.atomic
def activate_current_state_balance(
    loan_id: int,
    *,
    actor,
    as_of_date: date,
    expected_revision: int,
    expected_fingerprint: str,
    accepted_interest_outstanding=None,
) -> PawnLoanCurrentBalance:
    """Activate only an unchanged, complete shadow with no unrecorded interest."""
    if actor is None:
        raise CurrentStateActivationError("Activation requires an authorized actor.")
    if type(as_of_date) is not date:
        raise CurrentStateActivationError("Activation requires its business date.")

    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    resolve_workspace_access(actor=actor, workspace=loan.workspace).require(
        "workspace.settings.manage"
    )
    if loan.state != "ACTIVE":
        raise CurrentStateActivationError("Only an active loan can be activated.")
    require_transferable_collateral(loan)
    try:
        shadow = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStateActivationError(
            "Create and review a shadow balance first."
        ) from exc
    if shadow.source != PawnLoanCurrentBalance.Source.LEGACY_SHADOW:
        raise CurrentStateActivationError(
            "The loan is already current-state authoritative."
        )
    if (
        shadow.revision != expected_revision
        or shadow.source_fingerprint != expected_fingerprint
    ):
        raise CurrentStateActivationError(
            "The reviewed shadow changed; reconcile it again."
        )
    if shadow.position_date != as_of_date:
        raise CurrentStateActivationError(
            "Activation date must match the reviewed shadow date."
        )

    inputs = get_pawn_loan_financial_inputs(loan.pk, as_of_date=as_of_date)
    fingerprint = shadow_fingerprint(loan, inputs.balance, as_of_date)
    if fingerprint != shadow.source_fingerprint:
        raise CurrentStateActivationError(
            "Legacy recorded debt changed; reconcile it again."
        )
    position = get_current_loan_position(
        loan.pk, as_of_date=as_of_date, financial_inputs=inputs
    )
    if not position.complete:
        raise CurrentStateActivationError(
            "Current position has unresolved integrity warnings and cannot be activated."
        )
    require_compatible_schedule(position)
    accepted_interest = position.recorded_interest_outstanding
    if position.projected_interest != 0:
        try:
            accepted_interest = Decimal(str(accepted_interest_outstanding)).quantize(
                Decimal("0.01")
            )
        except (InvalidOperation, TypeError, ValueError) as exc:
            raise CurrentStateActivationError(
                "Accept the freshly calculated collection interest before activation."
            ) from exc
        if accepted_interest != position.collection_interest_outstanding:
            raise CurrentStateActivationError(
                "Accepted interest must match the freshly calculated collection interest."
            )

    before_interest = shadow.interest_outstanding
    payout = retained_payout(loan)
    if payout is not None:
        loan.agreed_interest_terms = (
            loan.agreed_interest_terms or retained_agreed_interest(loan, payout)
        )
        loan.advance_interest_deducted, loan.fees_deducted_at_payout = (
            original_payout_deductions(loan, payout)
        )
        loan.save(
            update_fields=(
                "agreed_interest_terms",
                "advance_interest_deducted",
                "fees_deducted_at_payout",
            )
        )
    shadow.interest_outstanding = accepted_interest
    shadow.source = PawnLoanCurrentBalance.Source.CURRENT_STATE
    shadow.revision += 1
    shadow.updated_by = actor
    shadow.save(
        update_fields=(
            "interest_outstanding",
            "source",
            "revision",
            "updated_by",
            "updated_at",
        )
    )
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_ACTIVATED",
        from_state=loan.state,
        to_state=loan.state,
        reason="",
        actor=actor,
        metadata={
            "profile": "current-state-activation/1",
            "balance_id": shadow.pk,
            "position_date": as_of_date.isoformat(),
            "fingerprint": fingerprint,
            "recorded_interest_before": format(before_interest, "f"),
            "accepted_interest": format(accepted_interest, "f"),
            "projected_interest_materialized": format(position.projected_interest, "f"),
            **({"retained_payout_snapshot_id": payout.pk} if payout else {}),
        },
    )
    return shadow
