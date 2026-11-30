"""Atomic origination and payout for the simple current-state loan path."""

from datetime import date
from dataclasses import replace
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanNumberSequence,
    PawnLoanCurrentBalance,
    PawnLoanEvent,
)
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.services.chronological_issuance import (
    chronological_ticket_identity,
)
from apps.tenant_apps.loans.services.current_balance_shadow import (
    shadow_fingerprint,
    shadow_values,
)
from apps.tenant_apps.loans.services.number_allocation import (
    allocate_number,
    preserve_paper_loan_number,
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
    initial_interest=None,
    initial_fees=None,
    accepted_principal=None,
    accepted_balance_date=None,
    historical_net_payout=None,
    paper_loan_number="",
    sequence_number=None,
):
    """Create one paid-out loan without lifecycle evidence or event replay."""
    if actor is None:
        raise CurrentStateOriginationError("Origination requires an authorized actor.")
    command = prepare_current_state_draft(command, paper_loan_number=paper_loan_number)
    loan = create_pawn_draft(command, actor=actor)
    return _activate_new_current_state_loan(
        loan,
        actor=actor,
        interest=initial_interest,
        fees=initial_fees,
        accepted_principal=accepted_principal,
        accepted_balance_date=accepted_balance_date,
        historical_net_payout=historical_net_payout,
        paper_loan_number=paper_loan_number,
        sequence_number=sequence_number,
        recorded_terms=command.use_recorded_terms and not paper_loan_number,
    )


def prepare_current_state_draft(command, *, paper_loan_number):
    if command.use_recorded_terms and not paper_loan_number:
        if (
            command.loan_date >= timezone.localdate()
            or not LoanNumberSequence.objects.filter(
                workspace_id=command.workspace_id,
                series_id=command.series_id,
                document_kind=LoanDocumentKind.PAWN_LOAN,
                chronological=True,
                is_active=True,
            ).exists()
        ):
            raise CurrentStateOriginationError(
                "Agreed item rates require an earlier loan date in a chronological register."
            )
    if paper_loan_number and not command.use_recorded_terms:
        # Existing internal paper admissions carry a single recorded loan rate.
        command = replace(
            command,
            use_recorded_terms=True,
            collateral=tuple(
                replace(item, agreed_monthly_rate=command.monthly_interest_rate)
                for item in command.collateral
            ),
        )
    return replace(command, defer_approval_checks=False, current_settings=True)


def _activate_new_current_state_loan(
    loan,
    *,
    actor,
    interest=None,
    fees=None,
    accepted_principal=None,
    accepted_balance_date=None,
    historical_net_payout=None,
    paper_loan_number="",
    sequence_number=None,
    recorded_terms=False,
    record_payout=True,
):
    require_loan_action(loan, actor, "loan.disburse")
    if loan.loan_date > timezone.localdate():
        raise CurrentStateOriginationError("Loan date cannot be in the future.")
    if recorded_terms and any(
        value is None
        for value in (accepted_principal, accepted_balance_date, interest, fees)
    ):
        raise CurrentStateOriginationError(
            "Enter the accepted principal, interest, fees and balance date."
        )
    paid_at_issue = None
    advance = loan.advance_interest_deducted
    withheld_fees = loan.fees_deducted_at_payout
    if historical_net_payout is not None:
        if (
            not record_payout
            or not recorded_terms
            or loan.loan_date >= timezone.localdate()
        ):
            raise CurrentStateOriginationError(
                "Enter historical payout only for an earlier loan agreement."
            )
        if advance is None or withheld_fees is None:
            raise CurrentStateOriginationError(
                "Enter both original deductions to confirm the cash paid. Use zero for a confirmed absence of a deduction."
            )
        paid_at_issue = _money(historical_net_payout, "Actual cash paid")
        if (
            paid_at_issue <= 0
            or paid_at_issue != Decimal(str(historical_net_payout))
            or paid_at_issue + advance + withheld_fees != loan.principal_amount
        ):
            raise CurrentStateOriginationError(
                "Actual cash paid plus the original deductions must equal the original principal."
            )
    elif (
        record_payout
        and not recorded_terms
        and not paper_loan_number
        and loan.loan_date == timezone.localdate()
        and advance is not None
        and withheld_fees is not None
    ):
        paid_at_issue = loan.principal_amount - advance - withheld_fees
    interest = _money(0 if interest is None else interest, "Interest outstanding")
    fees = _money(0 if fees is None else fees, "Fees outstanding")
    custom_balance = accepted_principal is not None or accepted_balance_date is not None
    principal, balance_date = loan.principal_amount, loan.loan_date
    if custom_balance:
        principal = _money(accepted_principal, "Accepted principal")
        if principal > loan.principal_amount:
            raise CurrentStateOriginationError(
                "Accepted principal cannot exceed original principal."
            )
        if type(accepted_balance_date) is not date or not (
            loan.loan_date <= accepted_balance_date <= timezone.localdate()
        ):
            raise CurrentStateOriginationError(
                "Balance date must be between the loan date and today."
            )
        balance_date = accepted_balance_date
    if collateral_photos_required(loan.workspace_id):
        for item in loan.collateral_items.prefetch_related("photos"):
            if not any(not photo.is_blank_legacy_image for photo in item.photos.all()):
                raise CurrentStateOriginationError(
                    f"Collateral {item.description} requires at least one photograph."
                )
    identity = chronological_ticket_identity(
        loan, number=sequence_number, paper_reference=paper_loan_number
    )
    if identity is not None:
        loan.sequence_number, loan.loan_number = identity
    else:
        loan.loan_number = (
            preserve_paper_loan_number(
                series=loan.series,
                reference=paper_loan_number,
                loan_date=loan.loan_date,
            )
            if paper_loan_number
            else allocate_number(
                series=loan.series,
                document_kind=LoanDocumentKind.PAWN_LOAN,
                actor=actor,
                skip_occupied_pawn_numbers=True,
            ).value
        )
    loan.state = "ACTIVE"
    loan.updated_by = actor
    loan.full_clean()
    try:
        loan.save(
            update_fields=(
                "loan_number",
                "sequence_number",
                "state",
                "updated_by",
                "updated_at",
            )
        )
    except IntegrityError as exc:
        constraint = getattr(
            getattr(exc.__cause__, "diag", None), "constraint_name", None
        )
        if identity is not None and constraint in {
            "loans_pawn_series_printed_uniq",
            "loans_pawn_series_sequence_uniq",
        }:
            raise CurrentStateOriginationError(
                "That ticket was just taken. Review the register before saving again."
            ) from exc
        raise

    balance = PawnLoanCurrentBalance(
        workspace_id=loan.workspace_id,
        loan=loan,
        principal_outstanding=principal,
        interest_outstanding=interest,
        fees_outstanding=fees,
        position_date=balance_date,
        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        source_fingerprint="",
        revision=1,
        updated_by=actor,
    )
    balance.source_fingerprint = shadow_fingerprint(
        shadow_values(loan, balance, balance_date)
    )
    balance.save()

    # The helper's draft never commits as a business lifecycle stage.
    original_appraisals = {}
    if not recorded_terms and loan.loan_date == timezone.localdate():
        original_appraisals = {
            str(item_id): str(value)
            for item_id, value in loan.collateral_items.filter(
                latest_appraised_value__isnull=False
            ).values_list("pk", "latest_appraised_value")
        }
    LoanChangeLog.objects.filter(loan=loan, event_kind="DRAFT_CREATED").delete()
    payout = {}
    if paid_at_issue is not None:
        payout = {
            "payout": {
                "date": loan.loan_date.isoformat(),
                "principal": str(loan.principal_amount),
                "advance_interest": str(advance),
                "deducted_fees": str(withheld_fees),
                "net_cash": str(paid_at_issue),
            }
        }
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
            "position_date": balance_date.isoformat(),
            "principal": format(balance.principal_outstanding, "f"),
            **(
                {"original_appraisals": original_appraisals}
                if original_appraisals
                else {}
            ),
            "interest": format(balance.interest_outstanding, "f"),
            "fees": format(balance.fees_outstanding, "f"),
            **payout,
            **({"recorded_agreement": True} if recorded_terms else {}),
            **(
                {"ltv_confirmation": loan.entry_ltv_confirmation}
                if hasattr(loan, "entry_ltv_confirmation")
                else {}
            ),
        },
    )
    if PawnLoanEvent.objects.filter(loan=loan).exists():
        raise CurrentStateOriginationError(
            "Current-state origination cannot create lifecycle events."
        )
    return loan
