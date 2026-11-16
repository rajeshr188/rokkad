"""Atomic PawnLoan disbursal source-event workflow."""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

from django.db import transaction

from .action_access import require_loan_action
from apps.tenant_apps.loans.selectors.origination_rates import (
    assert_approved_quotes_current,
)
from apps.tenant_apps.loans.domain import (
    InterestMethod,
    PawnLoanEventKind,
    PawnLoanState,
    PartialMonthMethod,
    RoundingMethod,
    TransactionKind,
    ValuationMethod,
    WorkspacePolicyDefaults,
    resolve_policy,
)
from apps.tenant_apps.loans.integrations import disbursal_payload
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanPolicySnapshot,
    PawnLoan,
    PawnLoanEvent,
    PawnLoanDisbursalSnapshot,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services.event_recording import (
    record_loan_event,
)
from apps.tenant_apps.loans.services.obligations import (
    persist_disbursal_repayment_schedule,
)
from apps.tenant_apps.loans.services.license_series import assert_series_can_issue


class PawnDisbursalError(ValueError):
    """Raised when a PawnLoan cannot be safely disbursed."""


@dataclass(frozen=True)
class PawnDisbursalResult:
    loan: PawnLoan
    policy_snapshot: LoanPolicySnapshot
    loan_event: PawnLoanEvent
    disbursal_snapshot: PawnLoanDisbursalSnapshot | None = None
    already_disbursed: bool = False


@transaction.atomic
def disburse_pawn_loan(
    loan_id: int,
    *,
    effective_date: date,
    actor=None,
    earlier_payout_reason=None,
) -> PawnDisbursalResult:
    """Activate an approved loan; a fully reversed attempt may be replaced."""
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "loan.disburse")
    if loan.state not in {PawnLoanState.APPROVED.value, PawnLoanState.ACTIVE.value}:
        raise PawnDisbursalError("Only an approved PawnLoan can be disbursed.")
    return _record_pawn_disbursal(
        loan,
        effective_date=effective_date,
        actor=actor,
        earlier_payout_reason=earlier_payout_reason,
    )


def _record_pawn_disbursal(
    loan,
    *,
    effective_date,
    actor,
    approval_snapshot=None,
    allocation=None,
    earlier_payout_reason=None,
):
    """Shared financial writer; atomic callers capture a draft's agreement first."""
    require_loan_action(loan, actor, "loan.disburse")
    if loan.disbursal_snapshots.filter(basis="RECORDED").exists():
        raise PawnDisbursalError(
            "A recorded origin cannot be reissued through native approval and disbursal."
        )
    if loan.state == PawnLoanState.ACTIVE.value:
        return _existing_disbursal_result(loan)
    if loan.state != PawnLoanState.APPROVED.value and not (
        loan.state == PawnLoanState.DRAFT.value and approval_snapshot is not None
    ):
        raise PawnDisbursalError("Only an approved PawnLoan can be disbursed.")
    if loan.loan_events.filter(
        event_kind="DISBURSAL", reversed_by_event__isnull=True
    ).exists():
        raise PawnDisbursalError(
            "Reverse the existing disbursal before disbursing again."
        )

    latest_approval = loan.approval_snapshots.order_by("-version").first()
    if approval_snapshot is not None and (
        approval_snapshot.loan_id != loan.pk
        or approval_snapshot.workspace_id != loan.workspace_id
        or latest_approval is None
        or latest_approval.pk != approval_snapshot.pk
    ):
        raise PawnDisbursalError(
            "The captured agreement does not belong to this loan's current recording."
        )
    approval_snapshot = latest_approval
    if approval_snapshot is None:
        raise PawnDisbursalError("Approved PawnLoan is missing its approval snapshot.")
    economics = _approved_economics(loan, approval_snapshot)
    resolved_policy = _approved_disbursal_policy(economics)

    def validate_approval():
        recording = approval_snapshot.payload.get("earlier_payout")
        if recording is not None:
            from .historical_origination import assert_historical_approval

            if (
                earlier_payout_reason is None
                or earlier_payout_reason.strip() != recording.get("reason")
            ):
                raise PawnDisbursalError(
                    "Use the earlier-payout review to confirm this historical recording."
                )
            assert_historical_approval(
                loan,
                actor=actor,
                evidence=approval_snapshot.payload.get("origination_rates"),
                recording=recording,
                effective_date=effective_date,
            )
        else:
            if earlier_payout_reason is not None:
                raise PawnDisbursalError(
                    "Historical recording requires an earlier-payout approval."
                )
            assert_approved_quotes_current(
                workspace_id=loan.workspace_id,
                method=resolved_policy.valuation_method,
                evidence=approval_snapshot.payload.get("origination_rates"),
                effective_date=effective_date,
            )

    validate_approval()
    try:
        assert_series_can_issue(loan.series, as_of_date=effective_date, for_update=True)
    except Exception as exc:
        if isinstance(exc, PawnDisbursalError):
            raise
        raise PawnDisbursalError(str(exc)) from exc

    policy_snapshot = _persist_policy_snapshot(loan, resolved_policy)
    loan.policy_snapshot = policy_snapshot
    if economics is None:
        payload = disbursal_payload(
            loan,
            effective_date=effective_date,
            principal_amount=loan.principal_amount,
        ).to_dict()
    else:
        payload = disbursal_payload(
            loan,
            effective_date=effective_date,
            principal_amount=economics["gross_principal"],
            net_cash_amount=economics["net_disbursed"],
            advance_interest_amount=economics["advance_interest"],
            deducted_fee_amount=economics["deducted_fees"],
        ).to_dict()
        payload["disbursal"] = {
            "approval_snapshot_id": approval_snapshot.pk,
            "policy_snapshot_id": policy_snapshot.pk,
            "advance_interest_periods": economics["advance_interest_periods"],
            "monthly_interest": str(economics["monthly_interest"]),
            "tranches": economics["evidence"].get("tranches", []),
            "fees": economics["evidence"].get("fees", []),
        }
    # Attempt identity also distinguishes equal-amount corrections on the same
    # date. Retrying an ACTIVE loan returns the original result above instead.
    payload.setdefault("disbursal", {}).update(
        {
            "approval_snapshot_id": approval_snapshot.pk,
            "policy_snapshot_id": policy_snapshot.pk,
        }
    )
    if approval_snapshot.payload.get("earlier_payout"):
        payload["earlier_payout"] = approval_snapshot.payload["earlier_payout"]
    event, _ = record_loan_event(
        loan.pk,
        event_kind=TransactionKind.DISBURSAL,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
    )
    repayment_schedule = persist_disbursal_repayment_schedule(
        loan,
        source_event=event,
        disbursed_on=effective_date,
        currency_quantum=policy_snapshot.currency_quantum,
        actor=actor,
    )
    disbursal_snapshot = None
    if economics is not None:
        disbursal_snapshot = PawnLoanDisbursalSnapshot.objects.create(
            loan=loan,
            approval_snapshot=approval_snapshot,
            policy_snapshot=policy_snapshot,
            loan_event=event,
            gross_principal=economics["gross_principal"],
            monthly_interest=economics["monthly_interest"],
            advance_interest_periods=economics["advance_interest_periods"],
            advance_interest=economics["advance_interest"],
            deducted_fees=economics["deducted_fees"],
            net_disbursed=economics["net_disbursed"],
            evidence=economics["evidence"],
            created_by=actor,
        )
    previous_state = loan.state
    loan.state = PawnLoanState.ACTIVE.value
    loan.policy_snapshot = policy_snapshot
    loan.disbursal_snapshot = disbursal_snapshot
    loan.updated_by = actor
    loan.save(
        update_fields=[
            "state",
            "policy_snapshot",
            "disbursal_snapshot",
            "updated_by",
            "updated_at",
        ]
    )
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.DISBURSED.value,
        from_state=previous_state,
        to_state=PawnLoanState.ACTIVE.value,
        actor=actor,
        reason=earlier_payout_reason or "",
        metadata={
            "effective_date": effective_date.isoformat(),
            "loan_number": loan.loan_number,
            "sequence_id": allocation.sequence_id if allocation else None,
            "approval_snapshot_id": approval_snapshot.pk,
            "approval_version": approval_snapshot.version,
            "fingerprint": approval_snapshot.fingerprint,
            "policy_snapshot_id": policy_snapshot.pk,
            "loan_event_id": event.pk,
            "idempotency_key": event.idempotency_key,
            "disbursal_snapshot_id": (
                disbursal_snapshot.pk if disbursal_snapshot is not None else None
            ),
            "repayment_schedule_version_id": repayment_schedule.pk,
        },
    )
    validate_approval()
    return PawnDisbursalResult(loan, policy_snapshot, event, disbursal_snapshot)


def assert_pawn_loan_financial_actions_allowed(
    loan_id: int,
    *,
    lock: bool = True,
) -> PawnLoan:
    """Load and optionally lock the loan for an operational financial action.

    Mutation commands retain the default row lock. Read-only previews must pass
    ``lock=False`` so they remain safe outside an atomic request.
    """
    loan = _locked_loan(loan_id) if lock else _tenant_loan(loan_id)
    if loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists():
        raise PawnDisbursalError(
            "General migration opening servicing is not enabled; use the dedicated payment, full release or reversal workflow."
        )
    return loan


def _locked_loan(loan_id: int) -> PawnLoan:
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnDisbursalError("PawnLoan disbursal requires an active tenant schema.")
    try:
        return (
            PawnLoan.objects.select_for_update()
            .select_related("license", "series", "series__license", "borrower")
            .get(pk=loan_id, workspace_id=workspace_id)
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnDisbursalError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _tenant_loan(loan_id: int) -> PawnLoan:
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnDisbursalError("PawnLoan disbursal requires an active tenant schema.")
    try:
        return PawnLoan.objects.select_related(
            "license", "series", "series__license", "borrower"
        ).get(pk=loan_id, workspace_id=workspace_id)
    except PawnLoan.DoesNotExist as exc:
        raise PawnDisbursalError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _persist_policy_snapshot(
    loan: PawnLoan, resolved_policy=None
) -> LoanPolicySnapshot:
    policy = (resolved_policy or resolve_policy()).to_disbursal_snapshot()
    values = {
        "policy_version": policy.policy_version,
        "minimum_first_month": policy.minimum_first_month,
        "interest_method": policy.interest_method.value,
        "partial_month_method": policy.partial_month_method.value,
        "partial_month_cutoff_days": policy.partial_month_cutoff_days,
        "partial_month_lower_fraction": policy.partial_month_lower_fraction,
        "capitalization_interval_periods": policy.capitalization_interval_periods,
        "valuation_method": policy.valuation_method.value,
        "maximum_ltv_ratio": policy.maximum_ltv_ratio,
        "rounding_method": policy.rounding_method.value,
        "currency_quantum": policy.currency_quantum,
    }
    return LoanPolicySnapshot.objects.create(loan=loan, **values)


def preview_approved_disbursal(loan):
    """Read the same frozen amounts used by disbursal without recording payment."""
    if loan.state != "APPROVED":
        raise PawnDisbursalError("Only an approved loan can be disbursed.")
    approval = loan.approval_snapshots.order_by("-version").first()
    if approval is None:
        raise PawnDisbursalError("Approved PawnLoan is missing its approval snapshot.")
    return _approved_economics(loan, approval)


def _approved_economics(loan, approval_snapshot):
    """Parse and reconcile the exact collateral economics frozen at approval."""
    evidence = approval_snapshot.payload.get("collateral_economics")
    if evidence is None:
        # Compatibility for internal legacy callers whose collateral allocations
        # are all null. No economic facts are invented for those development rows.
        return None
    from .ltv_exceptions import validate_evidence

    validate_evidence(evidence)
    try:
        values = {
            "gross_principal": Decimal(
                str(approval_snapshot.payload["principal_amount"])
            ),
            "monthly_interest": Decimal(str(evidence["monthly_interest"])),
            "advance_interest_periods": int(evidence["advance_interest_periods"]),
            "advance_interest": Decimal(str(evidence["advance_interest"])),
            "deducted_fees": Decimal(str(evidence["deducted_fees"])),
            "net_disbursed": Decimal(str(evidence["net_disbursed"])),
            "evidence": evidence,
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise PawnDisbursalError(
            "Approval has incomplete collateral economics."
        ) from exc
    if not evidence.get("tranches"):
        raise PawnDisbursalError(
            "Approval predates immutable tranche evidence; reopen and approve the loan again."
        )
    if values["gross_principal"] != loan.principal_amount:
        raise PawnDisbursalError("Approved gross principal no longer matches the loan.")
    if (
        values["net_disbursed"] + values["advance_interest"] + values["deducted_fees"]
        != values["gross_principal"]
    ):
        raise PawnDisbursalError("Approved gross-to-net disbursal does not reconcile.")
    return values


def _approved_disbursal_policy(economics):
    """Rehydrate frozen policy, with compatibility for pre-itemized approvals."""
    if economics is None:
        return replace(resolve_policy().to_disbursal_snapshot(), policy_version=1)
    evidence = economics["evidence"]
    required = {
        "interest_method",
        "partial_month_method",
        "partial_month_cutoff_days",
        "partial_month_lower_fraction",
        "capitalization_interval_periods",
        "valuation_method",
        "maximum_ltv_ratio",
        "rounding_method",
        "currency_quantum",
    }
    if not required.issubset(evidence):
        return replace(resolve_policy().to_disbursal_snapshot(), policy_version=1)
    try:
        defaults = WorkspacePolicyDefaults(
            minimum_first_month=evidence.get("minimum_first_month", False),
            interest_method=InterestMethod(evidence["interest_method"]),
            partial_month_method=PartialMonthMethod(evidence["partial_month_method"]),
            partial_month_cutoff_days=int(evidence["partial_month_cutoff_days"]),
            partial_month_lower_fraction=Decimal(
                str(evidence["partial_month_lower_fraction"])
            ),
            capitalization_interval_periods=int(
                evidence["capitalization_interval_periods"]
            ),
            valuation_method=ValuationMethod(evidence["valuation_method"]),
            maximum_ltv_ratio=Decimal(str(evidence["maximum_ltv_ratio"])),
            rounding_method=RoundingMethod(evidence["rounding_method"]),
            currency_quantum=Decimal(str(evidence["currency_quantum"])),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise PawnDisbursalError("Approval has an invalid frozen loan policy.") from exc
    version = evidence.get("policy_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise PawnDisbursalError(
            "Approval has an unsupported frozen interest policy version."
        )
    return replace(
        resolve_policy(workspace_defaults=defaults).to_disbursal_snapshot(),
        policy_version=version,
    )


def _existing_disbursal_result(loan: PawnLoan) -> PawnDisbursalResult:
    try:
        event = loan.loan_events.get(
            event_kind=TransactionKind.DISBURSAL.value, reversed_by_event__isnull=True
        )
        snapshot = loan.policy_snapshot
        disbursal_snapshot = loan.disbursal_snapshot
        if snapshot is None or (
            disbursal_snapshot is not None
            and disbursal_snapshot.loan_event_id != event.pk
        ):
            raise PawnDisbursalError(
                "Active PawnLoan has inconsistent disbursal evidence."
            )
        return PawnDisbursalResult(
            loan=loan,
            policy_snapshot=snapshot,
            loan_event=event,
            disbursal_snapshot=disbursal_snapshot,
            already_disbursed=True,
        )
    except (
        PawnLoanEvent.DoesNotExist,
        PawnLoanEvent.MultipleObjectsReturned,
        LoanPolicySnapshot.DoesNotExist,
    ) as exc:
        raise PawnDisbursalError(
            "Active PawnLoan is missing its required disbursal event records."
        ) from exc
