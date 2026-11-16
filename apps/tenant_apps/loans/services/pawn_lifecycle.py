from __future__ import annotations

import hashlib
import json
from datetime import datetime, time

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from apps.orgs.models import Company

from .action_access import require_loan_action
from apps.tenant_apps.loans.domain import (
    PawnLoanEventKind,
    PawnLoanState,
    can_transition,
)
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    CollateralAppraisal,
    LoanLicense,
    LoanSeries,
    PawnLoan,
    PawnLoanApprovalSnapshot,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.license_series import assert_series_can_issue
from apps.tenant_apps.loans.services.number_allocation import allocate_pawn_loan_number
from apps.tenant_apps.loans.services.pawn_economics import (
    resolve_pawn_draft_economics,
)
from apps.tenant_apps.loans.selectors.origination_rates import (
    RULE,
    get_origination_quote_rows,
    require_fresh_quotes,
    requires_quotes,
    assert_approved_quotes_current,
    require_current_origination_date,
)
from apps.tenant_apps.loans.domain import resolve_policy


class PawnLifecycleError(ValueError):
    """Raised when a PawnLoan lifecycle command is not allowed."""


@transaction.atomic
def approve_pawn_loan(
    loan_id: int,
    *,
    actor=None,
    earlier_payout_reason=None,
    earlier_review_digest="",
    valuation_review=None,
    combined_review=None,
) -> PawnLoanApprovalSnapshot:
    """Compatibility writer for retained unpaid approvals and recovery callers."""
    snapshot, allocation = _capture_pawn_agreement(
        loan_id,
        actor=actor,
        earlier_payout_reason=earlier_payout_reason,
        earlier_review_digest=earlier_review_digest,
        valuation_review=valuation_review,
        combined_review=combined_review,
    )
    loan = snapshot.loan
    _set_state(loan, PawnLoanState.APPROVED, actor)
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.APPROVED.value,
        from_state=PawnLoanState.DRAFT.value,
        to_state=PawnLoanState.APPROVED.value,
        actor=actor,
        reason=earlier_payout_reason or "",
        metadata={
            "loan_number": loan.loan_number,
            "sequence_id": allocation.sequence_id if allocation else None,
            "approval_snapshot_id": snapshot.pk,
            "approval_version": snapshot.version,
            "fingerprint": snapshot.fingerprint,
        },
    )
    return snapshot


def _capture_pawn_agreement(
    loan_id,
    *,
    actor,
    earlier_payout_reason=None,
    earlier_review_digest="",
    valuation_review=None,
    combined_review=None,
):
    """Capture the existing immutable agreement inside an atomic recording command.

    The caller must complete payout/renewal or the legacy approval transition in
    the same transaction. This helper does not create an intermediate loan state.
    """
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnLifecycleError(
            "PawnLoan transitions require an active tenant schema."
        )
    # Match paper admission: Workspace, loan, series, then number sequence.
    # Taking this after the loan/series locks can deadlock historical backfill.
    Company.all_objects.select_for_update(no_key=True).get(pk=workspace_id)
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "loan.approve")
    if loan.recording_preparation:
        raise PawnLifecycleError(
            "This draft records a completed payout. Review and record those facts instead of approving a new advance."
        )
    if loan.ltv_override_ratio is not None:
        require_loan_action(loan, actor, "loan.ltv.override")
    if loan.state != PawnLoanState.DRAFT.value:
        raise PawnLifecycleError("Only a draft can capture a new loan agreement.")
    historical = None
    if earlier_payout_reason is not None:
        from .historical_origination import authorize, historical_basis

        authorize(loan, actor)
        historical = historical_basis(loan)
    assert_series_can_issue(
        loan.series, as_of_date=loan.loan_date if historical else None, for_update=True
    )
    loan.full_clean()
    collateral = tuple(loan.collateral_items.all())
    if not collateral:
        raise PawnLifecycleError("A PawnLoan requires collateral before approval.")
    from .origination_settings import collateral_photos_required

    photos_required = collateral_photos_required(loan.workspace_id)
    for item in collateral:
        item.full_clean()
        if photos_required and not any(
            not photo.is_blank_legacy_image for photo in item.photos.all()
        ):
            raise PawnLifecycleError(
                f"Collateral {item.description} requires at least one photograph before approval."
            )
    resolved_economics = _validate_collateral_economics(
        loan, collateral, historical_context=historical
    )
    quote_evidence = approval_quote_evidence(loan, collateral, resolved_economics)
    appraisals = _freeze_approved_appraisals(loan, collateral, actor=actor)

    allocation = None
    if loan.loan_number is None:
        allocation = allocate_pawn_loan_number(series=loan.series, actor=actor)
        loan.loan_number = allocation.value
        loan.save(update_fields=["loan_number", "updated_at"])
    payload = _approval_payload(
        loan, collateral, resolved_economics, appraisals=appraisals
    )
    if loan.ltv_override_ratio is not None:
        from .ltv_exceptions import PROFILE

        payload["ltv_exception_authorization"] = {
            "profile": PROFILE,
            "actor_id": actor.pk,
            "actor_label": actor.get_username()
            or getattr(actor, "email", "")
            or f"User {actor.pk}",
            "authorized_at": timezone.now().isoformat(),
        }
    payload["origination_rates"] = quote_evidence
    payload["collateral_photo_policy"] = {"required": photos_required}
    if valuation_review is not None:
        payload["valuation_review"] = valuation_review
    if combined_review is not None:
        payload["combined_review"] = combined_review
    if historical is not None:
        from .historical_origination import (
            RULE as EARLIER_RULE,
            recording_evidence,
            assert_historical_approval,
        )

        quote_evidence["rule"] = EARLIER_RULE
        payload["earlier_payout"] = recording_evidence(
            loan,
            historical,
            actor=actor,
            reason=earlier_payout_reason,
            review_digest=earlier_review_digest,
        )
        assert_historical_approval(
            loan,
            actor=actor,
            evidence=quote_evidence,
            recording=payload["earlier_payout"],
            effective_date=loan.loan_date,
        )
    else:
        assert_approved_quotes_current(
            workspace_id=loan.workspace_id,
            method=quote_evidence["valuation_method"],
            evidence=quote_evidence,
            effective_date=loan.loan_date,
        )
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    version = (
        PawnLoanApprovalSnapshot.objects.filter(loan=loan).aggregate(Max("version"))[
            "version__max"
        ]
        or 0
    ) + 1
    snapshot = PawnLoanApprovalSnapshot.objects.create(
        loan=loan,
        version=version,
        payload=payload,
        fingerprint=fingerprint,
        approved_by=actor,
    )
    return snapshot, allocation


@transaction.atomic
def reopen_pawn_loan(
    loan_id: int, *, reason: str, actor=None, valuation_review=None
) -> PawnLoan:
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "data.edit")
    if valuation_review is not None:
        require_loan_action(loan, actor, "loan.approve")
        if loan.ltv_override_ratio is not None:
            require_loan_action(loan, actor, "loan.ltv.override")
    _require_reason(reason)
    _require_transition(loan, PawnLoanState.DRAFT)
    previous = loan.state
    _set_state(loan, PawnLoanState.DRAFT, actor)
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.RETURNED_TO_DRAFT.value,
        from_state=previous,
        to_state=PawnLoanState.DRAFT.value,
        reason=reason.strip(),
        actor=actor,
        metadata=(
            {"valuation_review": valuation_review}
            if valuation_review is not None
            else {}
        ),
    )
    return loan


@transaction.atomic
def cancel_pawn_loan(loan_id: int, *, reason: str, actor=None) -> PawnLoan:
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "data.edit")
    _require_reason(reason)
    _require_transition(loan, PawnLoanState.CANCELLED)
    previous = loan.state
    _set_state(loan, PawnLoanState.CANCELLED, actor)
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.CANCELLED.value,
        from_state=previous,
        to_state=PawnLoanState.CANCELLED.value,
        reason=reason.strip(),
        actor=actor,
    )
    return loan


@transaction.atomic
def transfer_expired_draft_setup(
    loan_id: int,
    *,
    license_id: int,
    series_id: int,
    reason: str,
    actor=None,
) -> PawnLoan:
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "data.edit")
    _require_reason(reason)
    if loan.state != PawnLoanState.DRAFT.value:
        raise PawnLifecycleError("Only a reopened draft can transfer license setup.")
    if loan.license.is_active and not loan.license.is_expired():
        raise PawnLifecycleError(
            "License transfer is only allowed after the current license becomes unavailable."
        )
    try:
        license = LoanLicense.objects.get(pk=license_id, workspace_id=loan.workspace_id)
        series = LoanSeries.objects.select_related("license").get(
            pk=series_id, license=license
        )
    except (LoanLicense.DoesNotExist, LoanSeries.DoesNotExist) as exc:
        raise PawnLifecycleError(
            "Replacement license and series must belong to this workspace."
        ) from exc
    assert_series_can_issue(series)
    if loan.loan_number is not None:
        raise PawnLifecycleError(
            "An issued number cannot move registers. Use the linked draft replacement."
        )
    from .pawn_drafts import _require_unconnected_preparation

    _require_unconnected_preparation(loan)
    old = {
        "license_id": loan.license_id,
        "license_revision_id": loan.license_revision_id,
        "series_id": loan.series_id,
        "loan_number": loan.loan_number,
    }
    loan.license = license
    loan.license_revision = license.revisions.order_by("-revision_number").first()
    loan.series = series
    loan.updated_by = actor
    loan.full_clean()
    loan.save(
        update_fields=[
            "license",
            "license_revision",
            "series",
            "loan_number",
            "updated_by",
            "updated_at",
        ]
    )
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.LICENSE_TRANSFERRED.value,
        from_state=PawnLoanState.DRAFT.value,
        to_state=PawnLoanState.DRAFT.value,
        reason=reason.strip(),
        actor=actor,
        metadata={
            "before": old,
            "after": {
                "license_id": license.pk,
                "license_revision_id": loan.license_revision_id,
                "series_id": series.pk,
                "loan_number": None,
            },
        },
    )
    return loan


def _locked_loan(loan_id):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnLifecycleError(
            "PawnLoan transitions require an active tenant schema."
        )
    try:
        return (
            PawnLoan.objects.select_for_update()
            .select_related("license", "series", "borrower")
            .get(pk=loan_id, workspace_id=workspace_id)
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnLifecycleError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _require_transition(loan, target):
    if not can_transition(loan.state, target):
        raise PawnLifecycleError(
            f"PawnLoan cannot transition from {loan.state} to {target.value}."
        )


def _require_reason(reason):
    if not reason or not reason.strip():
        raise PawnLifecycleError("A reason is required for this transition.")


def _set_state(loan, state, actor):
    loan.state = state.value
    loan.updated_by = actor
    loan.save(update_fields=["state", "updated_by", "updated_at"])


def _validate_collateral_economics(loan, collateral, *, historical_context=None):
    allocations = [item.allocated_principal for item in collateral]
    if not any(value is not None for value in allocations):
        if historical_context is not None:
            raise PawnLifecycleError(
                "Earlier payouts require itemized collateral allocations."
            )
        return None
    if any(value is None for value in allocations):
        raise PawnLifecycleError(
            "Every collateral item requires an allocated principal before approval."
        )
    resolved = resolve_pawn_draft_economics(
        workspace_id=loan.workspace_id,
        license_id=loan.license_id,
        series_id=loan.series_id,
        as_of_date=loan.loan_date,
        collateral=collateral,
        require_fresh_rates=True,
        historical_context=historical_context,
        ltv_override_ratio=loan.ltv_override_ratio,
        ltv_override_reason=loan.ltv_override_reason,
    )
    if resolved.economics.gross_principal != loan.principal_amount:
        raise PawnLifecycleError(
            "Collateral allocations no longer reconcile to the loan principal; resave the draft."
        )
    if resolved.economics.effective_monthly_rate != loan.monthly_interest_rate:
        raise PawnLifecycleError(
            "Resolved collateral rates changed; resave the draft before approval."
        )
    for item, tranche, rate_policy in zip(
        collateral,
        resolved.economics.tranches,
        resolved.rate_policies,
        strict=True,
    ):
        if (
            item.monthly_interest_rate != tranche.monthly_interest_rate
            or item.interest_rate_policy_id != rate_policy.pk
        ):
            raise PawnLifecycleError(
                "Resolved collateral rates changed; resave the draft before approval."
            )
    return resolved


def approval_quote_evidence(loan, collateral, resolved):
    """Also cover legacy drafts without itemized economic evidence."""
    method = (
        resolved.economic_policy.valuation_method
        if resolved
        else resolve_policy().valuation_method.value
    )
    at = resolved.evaluated_at if resolved else timezone.now()
    quotes = resolved.valuation_quotes if resolved else {}
    limit = resolved.maximum_quote_age_days if resolved else None
    if resolved is None and requires_quotes(method):
        require_current_origination_date(loan.loan_date, at=at)
        rows = get_origination_quote_rows(
            workspace_id=loan.workspace_id,
            loan_date=loan.loan_date,
            metals=tuple(item.metal for item in collateral),
            at=at,
        )
        require_fresh_quotes(rows)
        quotes = {row["metal"]: row["evidence"] for row in rows}
        limit = rows[0]["maximum_age_days"] if rows else None
    evidence = {
        "rule": RULE,
        "valuation_method": str(method),
        "loan_date": loan.loan_date.isoformat(),
        "evaluated_at": at.isoformat(),
        "quotes": quotes,
    }
    if limit is not None:
        from django.utils.dateparse import parse_datetime

        evidence.update(
            maximum_quote_age_days=limit,
            age_basis="LOCAL_CALENDAR_DAYS",
            quote_ages_days={
                metal: (
                    timezone.localdate(at)
                    - timezone.localdate(parse_datetime(quote["effective_at"]))
                ).days
                for metal, quote in quotes.items()
            },
        )
    return evidence


def _freeze_approved_appraisals(loan, collateral, *, actor):
    """Append the appraisal evidence accepted by this approval."""

    approved = {}
    effective_at = timezone.make_aware(datetime.combine(loan.loan_date, time.min))
    for item in collateral:
        if item.latest_appraised_value is None:
            continue
        previous = item.appraisals.order_by("-version").first()
        appraisal = CollateralAppraisal.objects.create(
            workspace=loan.workspace,
            collateral_item=item,
            version=(previous.version + 1 if previous else 1),
            effective_at=effective_at,
            appraised_value=item.latest_appraised_value,
            status=CollateralAppraisal.Status.APPROVED,
            method="ORIGINATION_APPROVAL",
            evidence_reference=f"PawnLoan:{loan.pk}:approval",
            review_notes="Appraisal value accepted at PawnLoan approval.",
            supersedes=previous,
            created_by=actor,
        )
        approved[item.pk] = appraisal
    return approved


def _approval_payload(loan, collateral, resolved_economics=None, *, appraisals=None):
    appraisals = appraisals or {}
    payload = {
        "loan_id": loan.pk,
        "loan_number": loan.loan_number,
        "workspace_id": loan.workspace_id,
        "borrower_id": loan.borrower_id,
        "license_id": loan.license_id,
        "license_revision_id": loan.license_revision_id,
        "series_id": loan.series_id,
        "principal_amount": str(loan.principal_amount),
        "monthly_interest_rate": str(loan.monthly_interest_rate),
        "loan_date": loan.loan_date.isoformat(),
        "tenure_months": loan.tenure_months,
        "collateral": [
            {
                "item_id": item.pk,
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
                "approved_appraisal_id": (
                    appraisals[item.pk].pk if item.pk in appraisals else None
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
                "photo_evidence": [
                    {
                        "photo_id": photo.pk,
                        "sha256": photo.sha256,
                        "workflow_source": photo.workflow_source,
                        "captured_at": photo.captured_at.isoformat(),
                    }
                    for photo in item.photos.all()
                ],
            }
            for item in collateral
        ],
    }
    if resolved_economics is not None:
        economics = resolved_economics.economics
        payload["collateral_economics"] = {
            "policy_version": 2,
            "economic_policy_id": resolved_economics.economic_policy.pk,
            "valuation_method": resolved_economics.economic_policy.valuation_method,
            "maximum_ltv_ratio": str(resolved_economics.effective_ltv_ratio),
            "advance_interest_periods": (
                resolved_economics.economic_policy.advance_interest_periods
            ),
            "interest_method": resolved_economics.economic_policy.interest_method,
            "minimum_first_month": resolved_economics.economic_policy.minimum_first_month,
            "partial_month_method": (
                resolved_economics.economic_policy.partial_month_method
            ),
            "partial_month_cutoff_days": (
                resolved_economics.economic_policy.partial_month_cutoff_days
            ),
            "partial_month_lower_fraction": str(
                resolved_economics.economic_policy.partial_month_lower_fraction
            ),
            "capitalization_interval_periods": (
                resolved_economics.economic_policy.capitalization_interval_periods
            ),
            "rounding_method": resolved_economics.economic_policy.rounding_method,
            "currency_quantum": str(
                resolved_economics.economic_policy.currency_quantum
            ),
            "monthly_interest": str(economics.monthly_interest),
            "advance_interest": str(economics.advance_interest),
            "deducted_fees": str(economics.deducted_fees),
            "net_disbursed": str(economics.net_disbursed),
            "tranches": [
                {
                    "collateral_item_id": item.pk,
                    "interest_rate_policy_id": rate_policy.pk,
                    "policy_monthly_interest_rate": str(
                        rate_policy.monthly_interest_rate
                    ),
                    "interest_rate_override": (
                        str(item.interest_rate_override)
                        if item.interest_rate_override is not None
                        else None
                    ),
                    "interest_override_reason": item.interest_override_reason,
                    "metal": tranche.metal.value,
                    "allocated_principal": str(tranche.allocated_principal),
                    "monthly_interest_rate": str(tranche.monthly_interest_rate),
                    "calculated_metal_value": (
                        str(tranche.calculated_metal_value)
                        if tranche.calculated_metal_value is not None
                        else None
                    ),
                    "latest_appraised_value": (
                        str(tranche.latest_appraised_value)
                        if tranche.latest_appraised_value is not None
                        else None
                    ),
                    "selected_value": str(tranche.selected_value),
                    "maximum_principal": str(tranche.maximum_principal),
                    "monthly_interest": str(tranche.monthly_interest),
                    "advance_interest": str(tranche.advance_interest),
                }
                for item, tranche, rate_policy in zip(
                    collateral,
                    economics.tranches,
                    resolved_economics.rate_policies,
                    strict=True,
                )
            ],
            "fees": [
                {
                    "fee_policy_id": fee_policy.pk,
                    "code": fee.code,
                    "name": fee.name,
                    "calculation_type": fee_policy.calculation_type,
                    "policy_value": str(fee_policy.value),
                    "amount": str(fee.amount),
                    "deducted_at_disbursal": fee.deducted_at_disbursal,
                }
                for fee, fee_policy in zip(
                    economics.fees,
                    resolved_economics.fee_policies,
                    strict=True,
                )
            ],
        }
        if loan.ltv_override_ratio is not None:
            from .ltv_exceptions import PROFILE

            payload["collateral_economics"]["ltv_exception"] = {
                "profile": PROFILE,
                "normal_ltv_ratio": str(
                    resolved_economics.economic_policy.maximum_ltv_ratio
                ),
                "approved_ltv_ratio": str(resolved_economics.effective_ltv_ratio),
                "reason": loan.ltv_override_reason,
            }
    return payload
