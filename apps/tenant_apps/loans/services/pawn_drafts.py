from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orgs.models import Company
from .action_access import require_loan_action, require_workspace_action
from apps.tenant_apps.loans.domain import (
    CollateralMetal,
    LoanRepaymentStructure,
    PawnLoanEventKind,
    PawnLoanState,
)
from apps.tenant_apps.loans.domain.agreed_interest import (
    INTEREST_TERM_FIELDS,
    normalize_agreed_interest_terms,
)
from apps.tenant_apps.loans.domain.collateral_economics import weighted_monthly_rate
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanLicense,
    LoanSeries,
    LegacyRepaymentTerms,
    PawnCollateralItem,
    PawnLoan,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.license_series import assert_series_can_issue
from apps.tenant_apps.loans.services.collateral_media import (
    _append_collateral_photo,
    validate_collateral_photo,
)
from apps.tenant_apps.loans.services.pawn_economics import (
    resolve_pawn_draft_economics,
)
from apps.tenant_apps.party.models import Party

logger = logging.getLogger(__name__)


class PawnDraftError(ValueError):
    """Raised when a PawnLoan draft command violates a workflow boundary."""


@dataclass(frozen=True)
class CollateralDraftInput:
    description: str
    metal: CollateralMetal | str
    gross_weight: Decimal
    net_weight: Decimal
    purity_percentage: Decimal
    latest_appraised_value: Decimal | None = None
    allocated_principal: Decimal | None = None
    collateral_item_id: int | None = None
    quantity: int | None = 1
    interest_rate_override: Decimal | None = None
    interest_override_reason: str = ""
    agreed_monthly_rate: Decimal | None = None


@dataclass(frozen=True)
class CreatePawnDraftCommand:
    workspace_id: int
    borrower_id: int
    license_id: int
    series_id: int
    product_version_id: int | None
    principal_amount: Decimal
    monthly_interest_rate: Decimal
    loan_date: date
    tenure_months: int
    collateral: tuple[CollateralDraftInput, ...]
    ltv_override_ratio: Decimal | None = None
    ltv_override_reason: str = ""
    defer_approval_checks: bool = False
    use_recorded_terms: bool = False
    confirm_ltv_exception: bool = False
    current_settings: bool = False
    agreed_interest_terms: dict | None = None
    advance_interest_deducted: Decimal | None = None
    fees_deducted_at_payout: Decimal | None = None
    payout_review: str | None = None


@dataclass(frozen=True)
class UpdatePawnDraftCommand:
    borrower_id: int
    principal_amount: Decimal
    monthly_interest_rate: Decimal
    loan_date: date
    tenure_months: int
    collateral: tuple[CollateralDraftInput, ...]
    series_id: int | None = None
    product_version_id: int | None = None
    ltv_override_ratio: Decimal | None = None
    ltv_override_reason: str = ""
    expected_revision: str | None = None
    defer_approval_checks: bool = False


@dataclass(frozen=True)
class DraftCollateralPhotoInput:
    collateral_item_id: int | None
    upload: object


def create_pawn_draft_with_photos(
    command: CreatePawnDraftCommand,
    *,
    photos: tuple[DraftCollateralPhotoInput, ...] = (),
    actor=None,
    submission_id=None,
    rollback_files=None,
) -> PawnLoan:
    return save_draft_with_photos(
        lambda: create_pawn_draft(command, actor=actor, submission_id=submission_id),
        rollback_files=rollback_files,
        photos=photos,
        actor=actor,
    )


def update_pawn_draft_with_photos(
    loan_id: int,
    command: UpdatePawnDraftCommand,
    *,
    photos: tuple[DraftCollateralPhotoInput, ...] = (),
    actor=None,
) -> PawnLoan:
    return save_draft_with_photos(
        lambda: update_pawn_draft(loan_id, command, actor=actor),
        photos=photos,
        actor=actor,
    )


def save_draft_with_photos(save_draft, *, photos, actor, rollback_files=None):
    """Save a draft and its current photos atomically, compensating failed uploads."""
    photos = tuple(photos)
    for photo in photos:
        if photo.upload:
            validate_collateral_photo(photo.upload)
    stored_files = []
    try:
        with transaction.atomic():
            loan = save_draft()
            supplied_ids = {
                photo.collateral_item_id
                for photo in photos
                if photo.collateral_item_id is not None
            }
            new_items = iter(
                loan.collateral_items.exclude(pk__in=supplied_ids).order_by("pk")
            )
            for photo in photos:
                if photo.collateral_item_id is None:
                    try:
                        item = next(new_items)
                    except StopIteration as exc:
                        raise PawnDraftError(
                            "A collateral photograph could not be matched to its item."
                        ) from exc
                else:
                    try:
                        item = loan.collateral_items.get(pk=photo.collateral_item_id)
                    except PawnCollateralItem.DoesNotExist as exc:
                        raise PawnDraftError(
                            "Collateral photograph identity does not belong to this draft."
                        ) from exc
                if not photo.upload:
                    continue
                persisted = _append_collateral_photo(
                    item.pk,
                    upload=photo.upload,
                    actor=actor,
                    workflow_source="DRAFT",
                )
                stored_files.append((persisted.file.storage, persisted.file.name))
        # The enclosing submission still has to activate the loan and commit.
        if rollback_files is not None:
            rollback_files.extend(stored_files)
        return loan
    except Exception:
        for storage, name in stored_files:
            if name:
                try:
                    storage.delete(name)
                except Exception as cleanup_error:
                    # A storage outage may also prevent compensation. Preserve
                    # the original error and record the orphan for reconciliation.
                    logger.error(
                        "Rolled-back draft photo cleanup failed: %s (%s).",
                        name,
                        type(cleanup_error).__name__,
                    )
        raise


@transaction.atomic
def create_pawn_draft(
    command: CreatePawnDraftCommand, *, actor=None, submission_id=None
) -> PawnLoan:
    workspace_id = _require_active_workspace(command.workspace_id)
    require_workspace_action(Company.objects.get(pk=workspace_id), actor, "data.create")
    return _create_pawn_draft(command, actor=actor, submission_id=submission_id)


def _create_pawn_draft(
    command: CreatePawnDraftCommand, *, actor, submission_id=None
) -> PawnLoan:
    if command.product_version_id is None:
        raise PawnDraftError("Legacy drafts require repayment terms.")
    loan, collateral = _build_pawn_loan(
        command, actor=actor, submission_id=submission_id
    )
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.DRAFT_CREATED.value,
        to_state=PawnLoanState.DRAFT.value,
        actor=actor,
        metadata={
            "loan_number": loan.loan_number,
            "numbering": "AT_APPROVAL",
            "collateral_count": len(collateral),
            "draft": _draft_snapshot(loan, collateral),
        },
    )
    return loan


def prepare_pawn_loan_for_issue(
    command: CreatePawnDraftCommand, *, actor, submission_id=None
):
    """Build the loan and collateral for an enclosing atomic issue or renewal."""
    if not transaction.get_connection().in_atomic_block:
        raise PawnDraftError("Loan preparation requires an atomic issue or renewal.")
    workspace_id = _require_active_workspace(command.workspace_id)
    require_workspace_action(Company.objects.get(pk=workspace_id), actor, "data.create")
    loan, _ = _build_pawn_loan(command, actor=actor, submission_id=submission_id)
    return loan


def _build_pawn_loan(command: CreatePawnDraftCommand, *, actor, submission_id=None):
    workspace_id = _require_active_workspace(command.workspace_id)
    borrower = _active_party(command.borrower_id)
    license, series = _setup_for_workspace(
        workspace_id=workspace_id,
        license_id=command.license_id,
        series_id=command.series_id,
    )
    product_version = None
    if command.current_settings:
        if command.product_version_id is not None:
            raise PawnDraftError(
                "Use saved terms for current lending. Review the loan again."
            )
        validate_pawn_tenure(command.loan_date, command.tenure_months)
    else:
        product_version = _legacy_terms_for_entry(
            workspace_id,
            command.product_version_id,
            command.loan_date,
            command.tenure_months,
            recorded_terms=command.use_recorded_terms,
        )
    assert_series_can_issue(
        series,
        as_of_date=(
            command.loan_date
            if command.current_settings or command.use_recorded_terms
            else None
        ),
    )
    _require_interest_override_access(license.workspace, actor, command.collateral)
    from .ltv_exceptions import ACTION, require_change

    if command.confirm_ltv_exception:
        if (
            command.use_recorded_terms
            or command.defer_approval_checks
            or command.ltv_override_ratio is not None
            or command.ltv_override_reason
        ):
            raise PawnDraftError("Use LTV confirmation when recording a new loan.")
        require_workspace_action(license.workspace, actor, ACTION)
    require_change(
        license.workspace,
        actor,
        command.ltv_override_ratio,
        command.ltv_override_reason,
    )
    license_revision = license.revisions.order_by("-revision_number").first()

    resolved = (
        None
        if command.use_recorded_terms
        else _resolve_new_economics(
            workspace_id=workspace_id,
            license_id=license.pk,
            series_id=series.pk,
            as_of_date=command.loan_date,
            collateral=command.collateral,
            ltv_override_ratio=command.ltv_override_ratio,
            ltv_override_reason=command.ltv_override_reason,
            for_preparation=command.defer_approval_checks,
            confirm_ltv_exception=command.confirm_ltv_exception,
            current_settings=command.current_settings,
        )
    )
    if command.payout_review is not None:
        from .current_state_payout_review import require_payout_review

        require_payout_review(
            command.payout_review,
            resolved,
            workspace_id=workspace_id,
            series_id=series.pk,
            loan_date=command.loan_date,
            actor_id=actor.pk,
            submission_id=submission_id,
        )
    if resolved and resolved.confirmed_ltv_exception:
        command = replace(
            command,
            ltv_override_ratio=resolved.effective_ltv_ratio,
            ltv_override_reason="Confirmed above the policy limit at loan entry.",
        )
    principal_amount, monthly_interest_rate = _aggregate_terms(command, resolved)
    interest_terms = (
        command.agreed_interest_terms if command.use_recorded_terms else None
    )
    advance_interest_deducted = fees_deducted_at_payout = None
    if command.use_recorded_terms:
        advance_interest_deducted = command.advance_interest_deducted
        fees_deducted_at_payout = command.fees_deducted_at_payout
    if command.current_settings and resolved is not None:
        interest_terms = {
            name: resolved.policy_terms[name] for name in INTEREST_TERM_FIELDS
        }
        if "interest_basis" in resolved.policy_terms:
            interest_terms["interest_basis"] = resolved.policy_terms["interest_basis"]
        advance_interest_deducted = resolved.economics.advance_interest
        fees_deducted_at_payout = resolved.economics.deducted_fees
    if command.use_recorded_terms:
        allocations = [item.allocated_principal for item in command.collateral]
        if not allocations or any(
            amount is None or amount <= 0 for amount in allocations
        ):
            raise PawnDraftError(
                "Enter the agreed principal for every collateral item."
            )
        if command.ltv_override_ratio is not None or any(
            item.interest_rate_override is not None for item in command.collateral
        ):
            raise PawnDraftError(
                "Use the agreed monthly rate and principal for earlier entry."
            )
        rates = [item.agreed_monthly_rate for item in command.collateral]
        if any(
            rate is None or not rate.is_finite() or not 0 <= rate <= 100
            for rate in rates
        ):
            raise PawnDraftError(
                "Enter the agreed monthly interest rate for every collateral item, including zero when applicable."
            )
        principal_amount = sum(allocations, Decimal("0"))
        monthly_interest_rate = weighted_monthly_rate(
            zip(allocations, rates, strict=True), principal=principal_amount
        )
    loan = PawnLoan(
        creation_submission_id=submission_id,
        workspace_id=workspace_id,
        license=license,
        license_revision=license_revision,
        series=series,
        borrower=borrower,
        product_version=product_version,
        loan_number=None,
        state=PawnLoanState.DRAFT.value,
        principal_amount=principal_amount,
        monthly_interest_rate=monthly_interest_rate,
        loan_date=command.loan_date,
        tenure_months=command.tenure_months,
        agreed_interest_terms=normalize_agreed_interest_terms(interest_terms),
        unknown_rules_recorded_on=(
            timezone.localdate()
            if command.use_recorded_terms
            and product_version is None
            and interest_terms is None
            else None
        ),
        advance_interest_deducted=advance_interest_deducted,
        fees_deducted_at_payout=fees_deducted_at_payout,
        created_by=actor,
        updated_by=actor,
        ltv_override_ratio=command.ltv_override_ratio,
        ltv_override_reason=command.ltv_override_reason.strip(),
    )
    loan.full_clean(exclude={"loan_number"})
    collateral = _validated_collateral(
        loan,
        command.collateral,
        resolved=resolved,
        use_recorded_terms=command.use_recorded_terms,
    )

    loan.full_clean()
    loan.save()
    for item in collateral:
        item.loan = loan
    PawnCollateralItem.objects.bulk_create(collateral)
    if resolved and resolved.confirmed_ltv_exception:
        eligible_value = sum(
            item.selected_value for item in resolved.economics.tranches
        )
        loan.entry_ltv_confirmation = {
            "policy_ltv_ratio": str(resolved.policy_terms["maximum_ltv_ratio"]),
            "actual_loan_ltv_ratio": str(principal_amount / eligible_value),
            "approved_item_ltv_ratio": str(resolved.effective_ltv_ratio),
        }
    return loan, collateral


@transaction.atomic
def update_pawn_draft(
    loan_id: int, command: UpdatePawnDraftCommand, *, actor=None
) -> PawnLoan:
    workspace_id = _require_active_workspace()
    try:
        loan = (
            PawnLoan.objects.select_for_update()
            .select_related("license", "series", "borrower")
            .get(pk=loan_id, workspace_id=workspace_id)
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnDraftError(
            "PawnLoan draft was not found in the active workspace."
        ) from exc
    require_loan_action(loan, actor, "data.edit")
    if command.expected_revision is not None:
        from .draft_preparation import require_draft_revision

        require_draft_revision(loan, command.expected_revision)
    if loan.state != PawnLoanState.DRAFT.value:
        raise PawnDraftError("Only a draft PawnLoan can be edited.")
    if loan.recording_preparation:
        raise PawnDraftError(
            "Edit this completed-payout preparation through its saved agreement form."
        )

    series_id = command.series_id if command.series_id is not None else loan.series_id
    product_id = (
        command.product_version_id
        if command.product_version_id is not None
        else loan.product_version_id
    )
    scope_changed = (series_id, product_id) != (loan.series_id, loan.product_version_id)
    if scope_changed and loan.loan_number is not None:
        raise PawnDraftError(
            "An issued number keeps its register and repayment terms. Use the linked draft replacement."
        )
    before = _draft_snapshot(loan, tuple(loan.collateral_items.all()))
    from .ltv_exceptions import require_change

    require_change(
        loan.workspace,
        actor,
        command.ltv_override_ratio,
        command.ltv_override_reason,
        loan=loan,
    )
    if scope_changed and command.ltv_override_ratio is not None:
        raise PawnDraftError(
            "Clear the LTV exception before changing register or repayment terms, then review a new exception in the destination scope."
        )
    if scope_changed:
        _require_unconnected_preparation(loan)
        try:
            series = LoanSeries.objects.select_related("license").get(
                pk=series_id, workspace_id=workspace_id
            )
        except LoanSeries.DoesNotExist as exc:
            raise PawnDraftError("Series must belong to the active workspace.") from exc
        assert_series_can_issue(series)
        loan.series = series
        loan.license = series.license
        loan.license_revision = series.license.revisions.order_by(
            "-revision_number"
        ).first()
    # Date and tenure edits must also obey the selected product's availability.
    loan.product_version = _legacy_terms_for_entry(
        workspace_id, product_id, command.loan_date, command.tenure_months
    )
    borrower = _active_party(command.borrower_id)
    _require_interest_override_access(
        loan.workspace, actor, command.collateral, loan.collateral_items.all()
    )
    resolved = _resolve_new_economics(
        workspace_id=workspace_id,
        license_id=loan.license_id,
        series_id=loan.series_id,
        as_of_date=command.loan_date,
        collateral=command.collateral,
        ltv_override_ratio=command.ltv_override_ratio,
        ltv_override_reason=command.ltv_override_reason,
        for_preparation=command.defer_approval_checks,
    )
    principal_amount, monthly_interest_rate = _aggregate_terms(command, resolved)
    candidate = PawnLoan(
        pk=loan.pk,
        workspace_id=workspace_id,
        license=loan.license,
        license_revision=loan.license_revision,
        series=loan.series,
        borrower=borrower,
        product_version=loan.product_version,
        loan_number=loan.loan_number,
        state=loan.state,
        principal_amount=principal_amount,
        monthly_interest_rate=monthly_interest_rate,
        loan_date=command.loan_date,
        tenure_months=command.tenure_months,
        created_by=loan.created_by,
        updated_by=actor,
        ltv_override_ratio=command.ltv_override_ratio,
        ltv_override_reason=command.ltv_override_reason.strip(),
    )
    candidate._state.adding = False
    candidate.full_clean()
    collateral = _validated_collateral(candidate, command.collateral, resolved=resolved)

    loan.borrower = borrower
    loan.principal_amount = principal_amount
    loan.monthly_interest_rate = monthly_interest_rate
    loan.loan_date = command.loan_date
    loan.tenure_months = command.tenure_months
    loan.updated_by = actor
    loan.ltv_override_ratio = candidate.ltv_override_ratio
    loan.ltv_override_reason = candidate.ltv_override_reason
    loan.save(
        update_fields=[
            "license",
            "license_revision",
            "series",
            "product_version",
            "borrower",
            "principal_amount",
            "monthly_interest_rate",
            "loan_date",
            "tenure_months",
            "updated_by",
            "updated_at",
            "ltv_override_ratio",
            "ltv_override_reason",
        ]
    )
    persisted = persist_draft_collateral(loan, collateral)
    after = _draft_snapshot(loan, tuple(persisted))
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.DRAFT_UPDATED.value,
        from_state=PawnLoanState.DRAFT.value,
        to_state=PawnLoanState.DRAFT.value,
        actor=actor,
        metadata={"before": before, "after": after},
    )
    return loan


def persist_draft_collateral(loan, collateral):
    """Write validated ordinary draft rows while preserving item/photo identity."""
    existing = {
        item.pk: item
        for item in PawnCollateralItem.objects.select_for_update().filter(loan=loan)
    }
    supplied_ids = [item.pk for item in collateral if item.pk is not None]
    if len(supplied_ids) != len(set(supplied_ids)) or any(
        item_id not in existing for item_id in supplied_ids
    ):
        raise PawnDraftError("Collateral identity does not belong to this draft.")
    removed = [
        item for item_id, item in existing.items() if item_id not in supplied_ids
    ]
    for item in removed:
        _delete_draft_collateral(item)
    persisted = []
    editable_fields = (
        "description",
        "quantity",
        "interest_rate_override",
        "interest_override_reason",
        "metal",
        "gross_weight",
        "net_weight",
        "purity_percentage",
        "latest_appraised_value",
        "allocated_principal",
        "monthly_interest_rate",
        "interest_rate_policy",
    )
    for candidate in collateral:
        if candidate.pk is None:
            candidate.loan = loan
            candidate.save()
            persisted.append(candidate)
            continue
        target = existing[candidate.pk]
        for field in editable_fields:
            setattr(target, field, getattr(candidate, field))
        target.full_clean()
        target.save(update_fields=(*editable_fields, "updated_at"))
        persisted.append(target)
    return persisted


def _require_unconnected_preparation(loan):
    from apps.tenant_apps.loans import models as m

    if (
        loan.approval_snapshots.exists()
        or loan.loan_events.exists()
        or m.PawnLoanRenewal.objects.filter(source_loan=loan).exists()
        or m.PawnLoanRenewal.objects.filter(successor_loan=loan).exists()
        or m.FundingLoanDraftCollateral.objects.filter(
            collateral_item__loan=loan
        ).exists()
        or m.FundingPledgeItem.objects.filter(collateral_item__loan=loan).exists()
        or loan.collateral_items.exclude(custody_state="IN_VAULT").exists()
        or m.PawnCollateralStorageMovement.objects.filter(
            collateral_item__loan=loan
        ).exists()
        or m.PawnCollateralCustodyEvent.objects.filter(
            collateral_item__loan=loan
        ).exists()
    ):
        raise PawnDraftError(
            "Connected approval, funding or custody evidence requires its supported recovery workflow."
        )


def _delete_draft_collateral(item):
    """Remove draft rows; retain stored media for reference-aware operator review."""
    if item.loan.state != PawnLoanState.DRAFT.value:
        raise PawnDraftError("Only draft collateral can be deleted.")
    item.label_issues.all().delete()
    item.photos.all().delete()
    item.delete()


def _require_active_workspace(expected_workspace_id=None) -> int:
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnDraftError(
            "PawnLoan draft operations require an active tenant schema."
        )
    if expected_workspace_id is not None and workspace_id != expected_workspace_id:
        raise PawnDraftError("Draft workspace must match the active tenant.")
    return workspace_id


def _active_party(borrower_id: int) -> Party:
    try:
        return Party.objects.get(pk=borrower_id, status=Party.PartyStatus.ACTIVE)
    except Party.DoesNotExist as exc:
        raise PawnDraftError(
            "Borrower must be an active Party in this workspace."
        ) from exc


def _setup_for_workspace(*, workspace_id, license_id, series_id):
    try:
        license = LoanLicense.objects.get(pk=license_id, workspace_id=workspace_id)
    except LoanLicense.DoesNotExist as exc:
        raise PawnDraftError("License must belong to the active workspace.") from exc
    try:
        series = LoanSeries.objects.select_related("license").get(
            pk=series_id,
            license=license,
        )
    except LoanSeries.DoesNotExist as exc:
        raise PawnDraftError("Series must belong to the selected license.") from exc
    return license, series


def validate_pawn_tenure(loan_date, months):
    if (
        type(months) is not int
        or months < 1
        or (loan_date.year * 12 + loan_date.month - 1 + months) // 12 > date.max.year
    ):
        raise PawnDraftError("Enter an agreed tenure with a valid maturity date.")


def _legacy_terms_for_entry(
    workspace_id,
    product_version_id,
    loan_date,
    tenure_months,
    *,
    recorded_terms=False,
):
    from .legacy_repayment import available_legacy_terms, allows_legacy_tenor

    applicable_date = timezone.localdate() if recorded_terms else loan_date
    try:
        version = available_legacy_terms(workspace_id).get(pk=product_version_id)
    except LegacyRepaymentTerms.DoesNotExist as exc:
        raise PawnDraftError(
            "The repayment schedule must be active in the current workspace."
        ) from exc
    if version.available_from and applicable_date < version.available_from:
        raise PawnDraftError(
            "The repayment schedule is not yet available on the loan date."
        )
    if version.available_until and applicable_date > version.available_until:
        raise PawnDraftError(
            "The repayment schedule is no longer available on the loan date."
        )
    if recorded_terms:
        if (
            version.repayment_structure
            != LoanRepaymentStructure.FLEXIBLE_PARTIAL_PAYMENT.value
        ):
            raise PawnDraftError("Recorded lending requires flexible pawn loans.")
        validate_pawn_tenure(loan_date, tenure_months)
    elif not allows_legacy_tenor(version, tenure_months):
        raise PawnDraftError(
            "Loan tenor is outside the selected repayment schedule limits."
        )
    return version


def _validated_collateral(loan, inputs, *, resolved=None, use_recorded_terms=False):
    if not inputs:
        raise PawnDraftError("At least one collateral item is required.")
    items = []
    errors = []
    for index, item in enumerate(inputs):
        try:
            tranche = resolved.economics.tranches[index] if resolved else None
            rate_policy = resolved.rate_policies[index] if resolved else None
            model = PawnCollateralItem(
                pk=item.collateral_item_id,
                workspace_id=loan.workspace_id,
                loan=loan,
                description=item.description,
                quantity=item.quantity,
                interest_rate_override=item.interest_rate_override,
                interest_override_reason=(
                    item.interest_override_reason.strip()
                    if item.interest_rate_override is not None
                    else ""
                ),
                metal=CollateralMetal(item.metal).value,
                gross_weight=item.gross_weight,
                net_weight=item.net_weight,
                purity_percentage=item.purity_percentage,
                latest_appraised_value=item.latest_appraised_value,
                allocated_principal=(
                    item.allocated_principal
                    if use_recorded_terms
                    else (tranche.allocated_principal if tranche is not None else None)
                ),
                monthly_interest_rate=(
                    item.agreed_monthly_rate
                    if use_recorded_terms
                    else (
                        tranche.monthly_interest_rate if tranche is not None else None
                    )
                ),
                interest_rate_policy=(
                    rate_policy if rate_policy and rate_policy.pk else None
                ),
            )
            if model.pk is not None:
                model._state.adding = False
            model.full_clean(exclude={"loan"})
            items.append(model)
        except (ValidationError, ValueError) as exc:
            errors.append(f"collateral[{index}]: {exc}")
    if errors:
        raise ValidationError(errors)
    return items


def _resolve_new_economics(
    *,
    workspace_id,
    license_id,
    series_id,
    as_of_date,
    collateral,
    ltv_override_ratio=None,
    ltv_override_reason="",
    for_preparation=False,
    confirm_ltv_exception=False,
    current_settings=False,
):
    allocations = [item.allocated_principal for item in collateral]
    if not any(value is not None for value in allocations):
        if (
            ltv_override_ratio is not None
            or ltv_override_reason
            or confirm_ltv_exception
        ):
            raise PawnDraftError(
                "LTV exceptions require allocated collateral principal and a policy."
            )
        if any(item.interest_rate_override is not None for item in collateral):
            raise PawnDraftError(
                "Interest overrides require allocated collateral principal and a policy."
            )
        return None
    if any(value is None for value in allocations):
        raise PawnDraftError("Every collateral item requires an allocated principal.")
    return resolve_pawn_draft_economics(
        workspace_id=workspace_id,
        license_id=license_id,
        series_id=series_id,
        as_of_date=as_of_date,
        collateral=collateral,
        ltv_override_ratio=ltv_override_ratio,
        ltv_override_reason=ltv_override_reason,
        for_preparation=for_preparation,
        confirm_ltv_exception=confirm_ltv_exception,
        current_settings=current_settings,
    )


def _aggregate_terms(command, resolved):
    if resolved is None:
        return command.principal_amount, command.monthly_interest_rate
    return (
        resolved.economics.gross_principal,
        resolved.economics.effective_monthly_rate,
    )


def _draft_snapshot(loan, collateral):
    return {
        **(
            {
                "ltv_override_ratio": str(loan.ltv_override_ratio),
                "ltv_override_reason": loan.ltv_override_reason,
            }
            if loan.ltv_override_ratio is not None
            else {}
        ),
        "borrower_id": loan.borrower_id,
        "license_id": loan.license_id,
        "license_revision_id": loan.license_revision_id,
        "series_id": loan.series_id,
        "product_version_id": loan.product_version_id,
        "principal_amount": str(loan.principal_amount),
        "monthly_interest_rate": str(loan.monthly_interest_rate),
        "loan_date": loan.loan_date.isoformat(),
        "tenure_months": loan.tenure_months,
        "collateral": [
            {
                "collateral_item_id": item.pk,
                "public_id": str(item.public_id),
                "description": item.description,
                "quantity": item.quantity,
                "interest_rate_override": (
                    str(item.interest_rate_override)
                    if item.interest_rate_override is not None
                    else None
                ),
                "interest_override_reason": item.interest_override_reason,
                "metal": item.metal,
                "gross_weight": str(item.gross_weight),
                "net_weight": str(item.net_weight),
                "purity_percentage": str(item.purity_percentage),
                "latest_appraised_value": (
                    str(item.latest_appraised_value)
                    if item.latest_appraised_value is not None
                    else None
                ),
                "allocated_principal": (
                    str(item.allocated_principal)
                    if item.allocated_principal is not None
                    else None
                ),
                "monthly_interest_rate": (
                    str(item.monthly_interest_rate)
                    if item.monthly_interest_rate is not None
                    else None
                ),
                "interest_rate_policy_id": item.interest_rate_policy_id,
            }
            for item in collateral
        ],
    }


def _require_interest_override_access(workspace, actor, inputs, existing=()):
    previous = {item.pk: item for item in existing}
    for item in inputs:
        old = previous.get(item.collateral_item_id)
        before = (
            (old.interest_rate_override, old.interest_override_reason)
            if old
            else (None, "")
        )
        after = (
            item.interest_rate_override,
            (
                item.interest_override_reason.strip()
                if item.interest_rate_override is not None
                else ""
            ),
        )
        if before != after:
            require_workspace_action(workspace, actor, "loan.approve")
            return
