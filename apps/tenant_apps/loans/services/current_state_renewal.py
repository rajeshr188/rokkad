"""Renew an accepted current-state loan with all collateral still held."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
import hashlib

from django.db import transaction
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanSeries,
    PawnCollateralCustodyEvent,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanRenewal,
)
from .action_access import require_loan_action
from .collateral_media import _inherit_collateral_photos
from .current_state_closure import release_custody_revision
from .current_state_origination import _activate_new_current_state_loan, _money
from .risk_scheduling import invalidate_loan_monitoring
from .current_state_payoff import has_unconfirmed_projected_interest
from .license_series import assert_series_can_issue
from .pawn_drafts import (
    CollateralDraftInput,
    CreatePawnDraftCommand,
    prepare_pawn_loan_for_issue,
    validate_pawn_tenure,
)
from .pawn_economics import resolve_pawn_draft_economics
from .physical_verification import assert_physical_verification_clear
from .storage_operations import carry_storage_to_renewal_successor


@dataclass(frozen=True)
class RenewalReview:
    command: CreatePawnDraftCommand
    items: tuple
    carried_principal: Decimal
    top_up: Decimal
    old_interest: Decimal
    old_fees: Decimal
    advance_interest: Decimal
    deducted_fees: Decimal
    opening_fees: Decimal
    item_values: tuple
    revision: str
    interest_basis: str | None

    @property
    def net_payout(self):
        return (
            self.top_up
            - self.old_interest
            - self.old_fees
            - self.advance_interest
            - self.deducted_fees
        )

    @property
    def cash_to_collect(self):
        return max(-self.net_payout, Decimal("0"))


def _review(loan, balance, items, *, top_up, series_id, tenure_months):
    today = timezone.localdate()
    if (
        loan.state != "ACTIVE"
        or balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE
    ):
        raise ValueError("Renewal requires an active loan with an accepted balance.")
    if today < balance.position_date or balance.principal_outstanding <= 0:
        raise ValueError("Renewal requires outstanding principal as of today.")
    if balance.release_hold_reference:
        raise ValueError(
            "Renewal is on hold. Review the authority reference on the loan."
        )
    if balance.interest_review_required:
        raise ValueError(
            "Confirm outstanding interest after the payment void before renewing."
        )
    if has_unconfirmed_projected_interest(loan, balance, payoff_date=today):
        raise ValueError(
            "Confirm the outstanding interest through the renewal date first."
        )
    if loan.auctions.filter(state__in=("INITIATED", "IN_PROGRESS")).exists():
        raise ValueError("Resolve the active auction before renewing.")
    if not items or any(item.custody_state != "IN_VAULT" for item in items):
        raise ValueError("All collateral must be in the vault to renew.")
    assert_physical_verification_clear(
        (item.pk for item in items), operation="current-state renewal"
    )
    top_up = _money(top_up, "Top-up")
    if top_up == 0 and balance.interest_outstanding:
        raise ValueError(
            "Record outstanding interest separately before renewing without a top-up."
        )
    if any(
        i.net_weight is None or i.purity_percentage is None or i.gross_weight is None
        for i in items
    ):
        raise ValueError(
            "Verify and record the collateral measurements before issuing a new agreement."
        )
    series = (
        LoanSeries.objects.filter(pk=series_id, workspace_id=loan.workspace_id)
        .select_related("license")
        .first()
    )
    if series is None:
        raise ValueError("Choose a numbering series in this workspace.")
    assert_series_can_issue(series)
    validate_pawn_tenure(today, tenure_months)
    principal = balance.principal_outstanding + top_up
    weights = [item.allocated_principal or Decimal("0") for item in items]
    if any(weight <= 0 for weight in weights):
        raise ValueError("Each retained item needs a recorded principal allocation.")
    total_weight = sum(weights)
    allocations = [
        (principal * weight / total_weight).quantize(
            Decimal("0.01"), rounding=ROUND_DOWN
        )
        for weight in weights
    ]
    allocations[weights.index(max(weights))] += principal - sum(allocations)
    collateral = tuple(
        CollateralDraftInput(
            description=item.description,
            quantity=item.quantity,
            metal=item.metal,
            gross_weight=item.gross_weight,
            net_weight=item.net_weight,
            purity_percentage=item.purity_percentage,
            latest_appraised_value=item.latest_appraised_value,
            allocated_principal=allocation,
        )
        for item, allocation in zip(items, allocations, strict=True)
    )
    resolved = resolve_pawn_draft_economics(
        workspace_id=loan.workspace_id,
        license_id=series.license_id,
        series_id=series.pk,
        as_of_date=today,
        collateral=collateral,
        require_fresh_rates=True,
        current_settings=True,
    )
    amounts = resolved.economics
    opening_fees = sum(
        (fee.amount for fee in amounts.fees if not fee.deducted_at_disbursal),
        Decimal("0"),
    )
    command = CreatePawnDraftCommand(
        workspace_id=loan.workspace_id,
        borrower_id=loan.borrower_id,
        license_id=series.license_id,
        series_id=series.pk,
        product_version_id=None,
        principal_amount=principal,
        monthly_interest_rate=amounts.effective_monthly_rate,
        loan_date=today,
        tenure_months=tenure_months,
        collateral=collateral,
        current_settings=True,
    )
    revision = hashlib.sha256(
        repr(
            (
                loan.pk,
                loan.updated_at,
                balance.revision,
                release_custody_revision(items),
                command,
                amounts,
                resolved.economic_policy.pk if resolved.economic_policy else None,
                resolved.current_settings_values,
                tuple(p.pk if p is not None else None for p in resolved.rate_policies),
                tuple(p.pk for p in resolved.fee_policies),
                resolved.valuation_quotes,
            )
        ).encode()
    ).hexdigest()
    return RenewalReview(
        command,
        items,
        balance.principal_outstanding,
        top_up,
        balance.interest_outstanding,
        balance.fees_outstanding,
        amounts.advance_interest,
        amounts.deducted_fees,
        opening_fees,
        tuple(t.selected_value for t in amounts.tranches),
        revision,
        resolved.policy_terms.get("interest_basis"),
    )


def preview_current_state_renewal(loan, *, actor, top_up, series_id, tenure_months):
    require_loan_action(loan, actor, "loan.release", "loan.disburse", "data.create")
    balance = PawnLoanCurrentBalance.objects.get(loan=loan)
    review = _review(
        loan,
        balance,
        tuple(loan.collateral_items.order_by("pk")),
        top_up=top_up,
        series_id=series_id,
        tenure_months=tenure_months,
    )
    if review.net_payout < 0:
        require_loan_action(loan, actor, "loan.repay")
    return review


@transaction.atomic
def renew_current_state_loan(
    loan_id,
    *,
    actor,
    expected_revision,
    top_up,
    series_id,
    product_version_id=None,
    tenure_months,
):
    loan = PawnLoan.objects.select_related("workspace").get(pk=loan_id)
    require_loan_action(loan, actor, "loan.release", "loan.disburse", "data.create")
    Company.objects.select_for_update(no_key=True).get(pk=loan.workspace_id)
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    existing = PawnLoanRenewal.objects.filter(
        source_loan=loan, is_current_state=True
    ).first()
    if existing:
        successor = existing.successor_loan
        if (
            existing.request_key != expected_revision
            or existing.top_up_amount != top_up
            or successor.series_id != series_id
            or successor.product_version_id != product_version_id
            or successor.tenure_months != tenure_months
        ):
            raise ValueError("This loan has already been renewed.")
        return existing
    if product_version_id is not None:
        raise ValueError("Review this loan before confirming renewal.")
    balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    items = tuple(loan.collateral_items.select_for_update().order_by("pk"))
    review = _review(
        loan,
        balance,
        items,
        top_up=top_up,
        series_id=series_id,
        tenure_months=tenure_months,
    )
    if review.revision != expected_revision:
        raise ValueError("The renewal changed. Review the updated settlement.")
    if review.net_payout < 0:
        require_loan_action(loan, actor, "loan.repay")

    successor = prepare_pawn_loan_for_issue(review.command, actor=actor)
    if (successor.agreed_interest_terms or {}).get(
        "interest_basis"
    ) != review.interest_basis:
        raise ValueError("Interest settings changed. Review the renewal again.")
    successor_items = tuple(successor.collateral_items.order_by("pk"))
    for old, new in zip(items, successor_items, strict=True):
        new.renewed_from = old
        new.save(update_fields=("renewed_from", "updated_at"))
        _inherit_collateral_photos(old, new, actor=actor)
    _activate_new_current_state_loan(
        successor, actor=actor, fees=review.opening_fees, record_payout=False
    )
    today = review.command.loan_date
    renewal = PawnLoanRenewal.objects.create(
        workspace_id=loan.workspace_id,
        source_loan=loan,
        successor_loan=successor,
        renewal_number=PawnLoanRenewal.number_for(loan),
        request_key=review.revision,
        renewal_date=today,
        mode="TOP_UP_RENEW",
        is_current_state=True,
        source_principal_amount=review.carried_principal,
        source_capitalized_principal_amount=0,
        interest_settled=review.old_interest,
        fees_settled=review.old_fees,
        principal_paid=0,
        top_up_amount=review.top_up,
        successor_principal_amount=review.command.principal_amount,
        successor_capitalized_principal_amount=0,
        successor_advance_interest=review.advance_interest,
        successor_deducted_fees=review.deducted_fees,
        valuation_snapshot={
            "profile": "current-state-renewal/1",
            "net_cash_paid_to_customer": str(review.net_payout),
            "items": [
                {"source_item_id": item.pk, "valuation_amount": str(value)}
                for item, value in zip(items, review.item_values, strict=True)
            ],
        },
        created_by=actor,
    )
    for old, new in zip(items, successor_items, strict=True):
        carry_storage_to_renewal_successor(old, new, renewal=renewal, actor=actor)
        PawnCollateralCustodyEvent.objects.create(
            collateral_item=old,
            renewal=renewal,
            actor=actor,
            effective_date=today,
            from_state="IN_VAULT",
            to_state="RENEWAL_TRANSFERRED",
        )
        old.custody_state = "RENEWAL_TRANSFERRED"
        old.save(update_fields=("custody_state", "updated_at"))
    loan.state = "CLOSED"
    loan.updated_by = actor
    loan.save(update_fields=("state", "updated_by", "updated_at"))
    balance.principal_outstanding = balance.interest_outstanding = (
        balance.fees_outstanding
    ) = Decimal("0")
    balance.position_date = today
    balance.interest_position = None
    balance.revise_accepted(loan.state, actor=actor)
    balance.save()
    invalidate_loan_monitoring(loan)
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="RENEWAL_COMPLETED",
        from_state="ACTIVE",
        to_state="CLOSED",
        actor=actor,
        metadata={"renewal_id": renewal.pk, "successor_loan_id": successor.pk},
    )
    return renewal
