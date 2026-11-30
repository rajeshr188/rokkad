"""Correct the assertion of a full current-state release that never happened."""

from datetime import date

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanRiskSnapshot,
    PawnCollateralCustodyEvent,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanReleaseReversal,
)
from apps.tenant_apps.loans.selectors.loan_cash import current_release_payment

from .action_access import require_loan_action
from .current_state_closure import release_custody_revision
from .current_state_payments import current_balance_fingerprint
from .physical_verification import assert_physical_verification_clear
from .risk_scheduling import invalidate_risk_snapshots


def current_release_correction_source(release):
    return (
        release.is_full_release
        and release.loan_event_id is None
        and (release.valuation_snapshot or {}).get("profile")
        == "current-state-release/1"
    )


@transaction.atomic
def correct_mistaken_current_release(
    release_id,
    *,
    actor,
    reason,
    no_payment_received,
    collateral_never_left,
    expected_revision,
    expected_custody_revision,
):
    release = PawnLoanRelease.objects.get(pk=release_id)
    loan = PawnLoan.objects.select_for_update().get(pk=release.loan_id)
    require_loan_action(loan, actor, "workspace.settings.manage")
    reason = str(reason or "").strip()
    if (
        not reason
        or len(reason) > 500
        or no_payment_received is not True
        or collateral_never_left is not True
    ):
        raise ValueError("Confirm the cash and custody facts and enter a reason.")
    if not current_release_correction_source(release):
        raise ValueError("This correction requires a full current-state release.")
    existing = PawnLoanReleaseReversal.objects.filter(release=release).first()
    if existing is not None:
        if (
            existing.loan_event_id is None
            and existing.created_by_id == actor.pk
            and existing.reason == reason
        ):
            return existing
        raise ValueError("This release has already been corrected.")

    balance = (
        PawnLoanCurrentBalance.objects.select_for_update()
        .filter(loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE)
        .first()
    )
    snapshot = release.valuation_snapshot
    closed_revision = snapshot.get("balance_revision")
    if (
        balance is None
        or loan.state != "CLOSED"
        or balance.total_due
        or balance.revision != expected_revision
        or type(closed_revision) is not int
        or balance.revision != closed_revision + 1
        or loan.releases.filter(pk__gt=release.pk).exists()
        or hasattr(loan, "renewal_as_source")
        or loan.auctions.exists()
    ):
        raise ValueError(
            "This release no longer matches the latest closed loan. Review later activity before correcting it."
        )
    items = list(loan.collateral_items.select_for_update().order_by("pk"))
    item_ids = {item.pk for item in items}
    latest_custody = list(
        PawnCollateralCustodyEvent.objects.filter(collateral_item_id__in=item_ids)
        .order_by("collateral_item_id", "-pk")
        .distinct("collateral_item_id")
    )
    if (
        not items
        or release_custody_revision(items) != expected_custody_revision
        or item_ids != set(release.items.values_list("collateral_item_id", flat=True))
        or any(
            item.custody_state != "WITH_CUSTOMER" or item.current_storage_location_id
            for item in items
        )
        or len(latest_custody) != len(items)
        or any(
            row.release_id != release.pk
            or row.release_reversal_id
            or row.from_state != "IN_VAULT"
            or row.to_state != "WITH_CUSTOMER"
            or row.effective_date != release.effective_date
            for row in latest_custody
        )
    ):
        raise ValueError(
            "The recorded custody no longer matches this release. Review the items again."
        )
    assert_physical_verification_clear(item_ids, operation="Release correction")

    payment = current_release_payment(release)
    if (release.settlement_amount and payment is None) or (
        not release.settlement_amount and snapshot.get("payment_id") is not None
    ):
        raise ValueError("The original settlement does not match its payment receipt.")

    position = snapshot.get("position_before")
    if position is not None:
        position_date = date.fromisoformat(position["date"])
        if not loan.loan_date <= position_date <= release.effective_date:
            raise ValueError(
                "The saved balance date cannot be restored from this release."
            )
        balance.position_date = position_date
        balance.interest_position = position["interest_position"]
    else:
        balance.interest_review_required = True

    reversal = PawnLoanReleaseReversal.objects.create(
        workspace_id=loan.workspace_id, release=release, reason=reason, created_by=actor
    )
    if payment is not None:
        payment.status = PawnLoanPayment.Status.VOID
        payment.void_reason = reason
        payment.voided_by = actor
        payment.voided_at = timezone.now()
        payment.save(update_fields=("status", "void_reason", "voided_by", "voided_at"))
    for item in items:
        PawnCollateralCustodyEvent.objects.create(
            workspace_id=loan.workspace_id,
            collateral_item=item,
            release=release,
            release_reversal=reversal,
            from_state="WITH_CUSTOMER",
            to_state="IN_VAULT",
            effective_date=release.effective_date,
            actor=actor,
        )
        item.custody_state = "IN_VAULT"
        item.save(update_fields=("custody_state", "updated_at"))
    loan.state = "ACTIVE"
    loan.updated_by = actor
    loan.save(update_fields=("state", "updated_by", "updated_at"))
    balance.principal_outstanding = release.principal_amount
    balance.interest_outstanding = release.interest_amount
    balance.fees_outstanding = release.fee_amount
    balance.revision += 1
    balance.updated_by = actor
    balance.source_fingerprint = current_balance_fingerprint(balance, loan)
    balance.save()
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="REVERSAL_RECORDED",
        from_state="CLOSED",
        to_state="ACTIVE",
        actor=actor,
        reason=reason,
        metadata={
            "profile": "current-state-release-correction/1",
            "release_id": release.pk,
            "release_reversal_id": reversal.pk,
            "payment_id": payment.pk if payment else None,
            "no_payment_received": True,
            "collateral_never_left": True,
            "before": {"due": "0", "custody": "WITH_CUSTOMER"},
            "after": {"due": str(balance.total_due), "custody": "IN_VAULT"},
        },
    )
    invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(loan=loan),
        message="Release corrected; refresh monitoring.",
    )
    return reversal
