"""Independent dated evidence disclosures; these never authorize an action."""

from datetime import date
from apps.tenant_apps.loans.models import current_tenant_workspace_id
from .transaction_completeness import transaction_completeness, capture_expectation
from .transaction_coverage import recorded_position_coverage


def live_loan_evidence_quality(loan, *, as_of_date, _book_review=None, _position=None):
    """Calculate a current report disclosure without consulting historical risk rows."""
    from django.utils import timezone
    from .live_risk import individual_position

    if loan.workspace_id != current_tenant_workspace_id():
        raise ValueError("Evidence requires the matching Workspace.")
    evidence = {}
    if loan.state == "ACTIVE" and as_of_date == timezone.localdate():
        try:
            position, observation, risk = individual_position(
                loan.pk, as_of_date, position=_position
            )
        except ValueError as exc:
            evidence = {"live_error": str(exc)}
        else:
            evidence = dict(
                exposure=position.exposure, observation=observation, risk=risk
            )
    return loan_evidence_quality(
        loan, as_of_date=as_of_date, _book_review=_book_review, **evidence
    )


def loan_evidence_quality(
    loan,
    *,
    as_of_date,
    calculation_status=None,
    calculation_message="",
    financial_history_from=None,
    principal_history_basis=None,
    exposure=None,
    observation=None,
    risk=None,
    live_error="",
    transaction_coverage=None,
    _book_review=None,
):
    workspace_id = current_tenant_workspace_id()
    if (
        workspace_id is None
        or workspace_id != loan.workspace_id
        or type(as_of_date) is not date
    ):
        raise ValueError(
            "Evidence quality requires the loan's Workspace and a reporting date."
        )
    not_required = loan.state == "CLOSED" or getattr(
        loan, "is_imported_closed_position", False
    )
    assessment = "CURRENT" if risk is not None else "UNAVAILABLE"
    calculation = calculation_status or "UNAVAILABLE"
    valuation = dict(status="UNAVAILABLE", basis="LIVE", blockers=[], items=[])
    if exposure is not None:
        calculation = "INCONSISTENT" if exposure.integrity_findings else "SUPPORTED"
        calculation_message = " ".join(exposure.integrity_findings)
        financial_history_from = exposure.financial_history_from
        principal_history_basis = exposure.principal_history_basis
    elif live_error and calculation_status is None:
        calculation, calculation_message = "UNAVAILABLE", live_error
    if observation is not None:
        ltv = getattr(observation, "ltv", None)
        usable_ltv = ltv is not None and ltv.ltv_ratio is not None and not ltv.blockers
        valuation = dict(
            status=(
                "ELIGIBLE"
                if usable_ltv
                else (
                    "OBSERVED"
                    if observation.eligible_collateral_value is not None
                    else "UNAVAILABLE"
                )
            ),
            basis="LIVE",
            blockers=list(
                dict.fromkeys(
                    code for row in observation.items for code in row.blockers
                )
            ),
            items=[
                dict(
                    item_id=row.collateral_item_id,
                    rate_status=row.rate_status,
                    appraisal_status=row.appraisal_status,
                    rate_at=row.rate_effective_at,
                    appraisal_at=row.appraisal_effective_at,
                )
                for row in observation.items
            ],
        )
    method = (
        (
            getattr(observation, "valuation_method", None)
            or getattr(getattr(observation, "inputs", None), "method", None)
        )
        if observation is not None
        else None
    )
    valuation["rate_required"] = method != "LATEST_APPRAISAL"
    valuation["appraisal_required"] = method != "CALCULATED_METAL_VALUE"
    result = risk
    flags = tuple(result.flags) if result is not None else ()
    evidence_flags = tuple(
        flag
        for flag in flags
        if flag
        in {
            "VALUATION_UNKNOWN",
            "TRANSACTIONS_UNCONFIRMED",
            "OVERDUE_INTERPRETATION_VARIANCE",
        }
    )
    measured_flags = tuple(flag for flag in flags if flag not in evidence_flags)
    risk_label = (
        "Measured risk and evidence need attention"
        if evidence_flags and measured_flags
        else (
            "Evidence needs attention"
            if evidence_flags
            else (
                "Measured risk needs attention"
                if measured_flags
                else (
                    "No identified risk flags"
                    if result is not None
                    else "Risk unavailable"
                )
            )
        )
    )
    if not_required:
        risk_label = "Monitoring not required for a closed loan"
    if transaction_coverage is not None:
        book_review = transaction_coverage.book_review
    else:
        book_review = _book_review or transaction_completeness(loan, as_of_date)
    if transaction_coverage is not None:
        transactions = transaction_coverage.evidence()
    else:
        transactions = recorded_position_coverage(
            loan, as_of_date, book_review=book_review
        ).evidence()
    book_evidence = book_review.evidence()
    if book_review.status in {"UNCONFIRMED", "BEHIND", "CHANGED"}:
        book_evidence["message"] = (
            "No current complete external book check is recorded. This optional assurance is separate from usability of the represented position."
        )
    if financial_history_from is None:
        events = getattr(loan, "_prefetched_objects_cache", {}).get("loan_events")
        opening = (
            next((e for e in events if e.event_kind == "MIGRATION_OPENING"), None)
            if events is not None
            else loan.loan_events.filter(event_kind="MIGRATION_OPENING").first()
        )
        admitted = opening or (
            any(e.event_kind in {"DISBURSAL", "RENEWAL_OPENING"} for e in events)
            if events is not None
            else loan.loan_events.filter(
                event_kind__in=("DISBURSAL", "RENEWAL_OPENING")
            ).exists()
        )
        if admitted:
            financial_history_from = (
                opening.effective_date if opening else loan.loan_date
            )
            principal_history_basis = (
                "VERIFIED_TERMINAL_POSITION"
                if opening
                and opening.payload.get("opening", {}).get("profile")
                in {
                    "loan-terminal-evidence/1",
                    "loan-closed-position-evidence/1",
                    "loan-closed-position-evidence/2",
                }
                else "OPENING_CHECKPOINT" if opening else "ORIGINAL_PAYOUT"
            )
    return dict(
        risk=dict(
            label=risk_label,
            basis="LIVE",
            severity=result.severity if result is not None else "UNKNOWN",
            measured_flags=measured_flags,
            evidence_flags=evidence_flags,
            message=live_error,
        ),
        basis="LIVE",
        capture=capture_expectation(loan, book_review),
        assessment=dict(
            status="NOT_REQUIRED" if not_required else assessment,
            as_of_date=as_of_date if risk is not None else None,
            last_severity="",
        ),
        transactions=transactions,
        book_review=book_evidence,
        valuation=dict(
            valuation, status="NOT_REQUIRED" if not_required else valuation["status"]
        ),
        calculation=dict(
            status=calculation,
            message=calculation_message,
            basis="LIVE",
        ),
        history=dict(
            from_date=financial_history_from,
            principal_basis=principal_history_basis,
        ),
    )
