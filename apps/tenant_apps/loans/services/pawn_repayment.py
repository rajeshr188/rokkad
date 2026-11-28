"""Current-date PawnLoan repayment allocation and source-event workflow."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.loans.domain import (
    PawnLoanEventKind,
    PawnLoanState,
    TransactionKind,
)
from apps.tenant_apps.loans.domain.current_state_interest import (
    allocate_principal_by_rate,
)
from apps.tenant_apps.loans.integrations import repayment_payload
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoan,
    PawnLoanEvent,
    PawnLoanRepaymentAllocationLine,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors import get_pawn_loan_balance
from apps.tenant_apps.loans.services.event_recording import (
    record_loan_event,
)
from apps.tenant_apps.loans.services.pawn_disbursal import (
    assert_pawn_loan_financial_actions_allowed,
)
from apps.tenant_apps.loans.services.pawn_tranches import (
    PawnTrancheBalanceError,
    get_pawn_principal_tranche_balances,
)
from apps.tenant_apps.loans.services.obligations import (
    allocate_event_to_obligations,
    installment_extra_principal_amount,
    supersede_installment_schedule,
)


class PawnRepaymentError(ValueError):
    pass


@dataclass(frozen=True)
class RepaymentAllocation:
    amount_received: Decimal
    fees: Decimal
    overdue_interest: Decimal
    current_interest: Decimal
    principal: Decimal

    @property
    def interest(self):
        return self.overdue_interest + self.current_interest


@dataclass(frozen=True)
class PawnRepaymentResult:
    loan: PawnLoan
    allocation: RepaymentAllocation
    loan_event: PawnLoanEvent
    already_recorded: bool = False
    item_allocations: tuple["ItemPrincipalAllocation", ...] = ()


@dataclass(frozen=True)
class PawnRepaymentPreview:
    allocation: RepaymentAllocation
    original_principal: Decimal
    capitalized_principal: Decimal
    item_allocations: tuple["ItemPrincipalAllocation", ...] = ()


@dataclass(frozen=True)
class ItemPrincipalAllocation:
    collateral_item_id: int
    allocation_order: int
    monthly_interest_rate: Decimal
    balance_before: Decimal
    principal_applied: Decimal
    balance_after: Decimal


def preview_pawn_loan_repayment(
    loan_id: int,
    *,
    amount,
) -> PawnRepaymentPreview:
    """Calculate the exact current-date allocation without recording money."""
    loan = _tenant_loan(loan_id)
    amount = _money_amount(amount, loan)
    if loan.state != PawnLoanState.ACTIVE.value:
        raise PawnRepaymentError("Only an active PawnLoan can receive repayment.")
    try:
        from .servicing_eligibility import servicing_eligibility

        servicing_eligibility(
            loan,
            operation="REPAYMENT",
            purpose="CURRENT",
            effective_date=timezone.localdate(),
        ).require()
        from apps.tenant_apps.loans.selectors.servicing_contract import (
            get_servicing_position,
        )

        balance = get_servicing_position(loan, as_of_date=timezone.localdate()).balance
        allocation = allocate_repayment(balance, amount)
        return _repayment_preview(loan, balance, allocation)
    except PawnRepaymentError:
        raise
    except Exception as exc:
        raise PawnRepaymentError(str(exc)) from exc


@transaction.atomic
def record_pawn_loan_repayment(
    loan_id: int,
    *,
    amount,
    request_key: str,
    actor=None,
) -> PawnRepaymentResult:
    return _record_pawn_loan_repayment_at(
        loan_id,
        amount=amount,
        request_key=request_key,
        actor=actor,
        effective_date=timezone.localdate(),
    )


def _record_pawn_loan_repayment_at(
    loan_id,
    *,
    amount,
    request_key,
    actor,
    effective_date,
    recording_evidence=None,
    admission_key=None,
    correction_evidence=None,
    replay_closed=False,
    occurred_at=None,
):
    """Atomic caller only; recorded date is also used by opening restoration."""
    loan = _locked_loan(loan_id)
    require_loan_action(loan, actor, "loan.repay")
    request_key = _request_key(request_key)
    amount = _money_amount(amount, loan)
    if recording_evidence is not None:
        from .paper_repayments import validate_paper_repayment_evidence

        validate_paper_repayment_evidence(
            recording_evidence, effective_date=effective_date, amount=amount
        )
    existing = _existing_result(loan, request_key, amount)
    if existing:
        if (
            existing.loan_event.payload["repayment"].get("recording")
            != recording_evidence
        ):
            raise PawnRepaymentError(
                "Repayment request key was already used for a different recording purpose."
            )
        if (
            existing.loan_event.payload.get("agreement_correction")
            or existing.loan_event.payload.get("history_correction")
        ) != correction_evidence:
            raise PawnRepaymentError(
                "Repayment request key was already used for different correction evidence."
            )
        return existing
    if replay_closed:
        from .recorded_collections import recording_for

        if (
            loan.state != "CLOSED"
            or not recording_for(loan)
            or not correction_evidence
            or correction_evidence.get("schema") != "recorded-history-correction/1"
            or not loan.loan_events.filter(
                event_kind__in=("RELEASE_RECEIPT", "RENEWAL_SETTLEMENT")
            ).exists()
            or loan.loan_events.filter(
                event_kind__in=("RELEASE_RECEIPT", "RENEWAL_SETTLEMENT"),
                reversed_by_event__isnull=True,
            ).exists()
        ):
            raise PawnRepaymentError(
                "Closed receipt replay requires a compensated recorded settlement inside its correction transaction."
            )
    elif loan.state != PawnLoanState.ACTIVE.value:
        raise PawnRepaymentError("Only an active PawnLoan can receive repayment.")

    if not replay_closed and not correction_evidence:
        from .servicing_eligibility import servicing_eligibility

        servicing_eligibility(
            loan,
            operation="REPAYMENT",
            purpose="PAPER" if recording_evidence else "CURRENT",
            effective_date=effective_date,
            occurred_at=(recording_evidence or {}).get("received_at", occurred_at),
        ).require()

    opening = loan.loan_events.filter(event_kind="MIGRATION_OPENING").exists()
    try:
        if opening:
            from .opening_servicing import opening_payment_balance

            balance, obligation_state = opening_payment_balance(
                loan, as_of_date=effective_date
            )
        else:
            assert_pawn_loan_financial_actions_allowed(loan.pk)
            from .recorded_collections import (
                recording_for,
                recognize_collection_interest,
            )

            if recording_for(loan):
                recognize_collection_interest(
                    loan,
                    effective_date,
                    actor=actor,
                    request_key=request_key,
                    correction_evidence=correction_evidence,
                )
            else:
                from .pawn_interest import recognize_due_monthly_interest

                recognize_due_monthly_interest(loan, effective_date, actor=actor)
            balance = get_pawn_loan_balance(loan.pk, as_of_date=effective_date)
        allocation = allocate_repayment(
            balance, amount, fees_paid=(recording_evidence or {}).get("fees_paid")
        )
        if recording_evidence:
            from .servicing_eligibility import paper_repayment_allocation_allowed

            paper_repayment_allocation_allowed(
                loan, balance, allocation, evidence=recording_evidence
            )
    except PawnRepaymentError:
        raise
    except Exception as exc:
        raise PawnRepaymentError(str(exc)) from exc

    preview = _repayment_preview(
        loan,
        balance,
        allocation,
        item_principal_split=(recording_evidence or {}).get("item_principal_split"),
        paper=recording_evidence is not None,
    )
    capitalized_principal = preview.capitalized_principal
    original_principal = preview.original_principal
    item_allocations = preview.item_allocations
    payload = repayment_payload(
        loan,
        effective_date=effective_date,
        principal_amount=allocation.principal,
        interest_amount=allocation.interest,
        overdue_interest_amount=allocation.overdue_interest,
        current_interest_amount=allocation.current_interest,
        fee_amount=allocation.fees,
        original_principal_amount=original_principal,
        capitalized_interest_principal_amount=capitalized_principal,
    ).to_dict()
    payload["repayment"] = {
        "request_key": request_key,
        "amount_received": _decimal_string(allocation.amount_received),
        "allocation_order": [
            (
                "EXPLICIT_FEE_COMPONENT"
                if (recording_evidence or {}).get("fees_paid") is not None
                else "fees"
            ),
            "overdue_interest",
            "current_interest",
            "principal",
        ],
        "item_principal_allocation_order": (
            "STAFF_SPECIFIED"
            if (recording_evidence or {}).get("item_principal_split") is not None
            else "HIGHEST_MONTHLY_RATE_FIRST"
        ),
        "item_principal_allocations": [
            {
                "collateral_item_id": item.collateral_item_id,
                "allocation_order": item.allocation_order,
                "monthly_interest_rate": _decimal_string(item.monthly_interest_rate),
                "balance_before": _decimal_string(item.balance_before),
                "principal_applied": _decimal_string(item.principal_applied),
                "balance_after": _decimal_string(item.balance_after),
            }
            for item in item_allocations
        ],
    }
    if recording_evidence is not None:
        payload["repayment"]["recording"] = recording_evidence
    if admission_key:
        payload["recorded_admission"] = admission_key
    if correction_evidence:
        payload[
            (
                "agreement_correction"
                if correction_evidence.get("schema") == "loan-agreement-correction/1"
                else "history_correction"
            )
        ] = correction_evidence
    writer = record_loan_event
    scheduled_interest = allocation.interest
    from .servicing_eligibility import shared_monthly_bullet

    if opening:
        from .opening_servicing import (
            opening_release_accrual_preview,
            payment_collection_detail,
            _record_opening_servicing_event,
        )
        from .pawn_release import _record_release_accrual

        detail = payment_collection_detail(
            loan,
            as_of_date=effective_date,
            request_key=request_key,
            operation="REPAYMENT",
            recording=recording_evidence,
            occurred_at=occurred_at,
        )
        catch_up = opening_release_accrual_preview(loan, as_of_date=effective_date)
        if catch_up:
            _record_release_accrual(
                loan,
                preview=catch_up,
                actor=actor,
                request_key=request_key,
                collection_detail=detail,
            )
        payload["opening_collection"] = detail
        scheduled_interest = min(
            allocation.interest, obligation_state.remaining.interest
        )
        payload["repayment"]["unscheduled_interest_paid"] = str(
            allocation.interest - scheduled_interest
        )
        writer = _record_opening_servicing_event
    elif recording_for(loan) or shared_monthly_bullet(loan):
        from .recorded_collections import (
            scheduled_interest as recorded_scheduled_interest,
        )

        scheduled_interest = recorded_scheduled_interest(
            loan, effective_date, allocation.interest
        )
        payload["repayment"]["unscheduled_interest_paid"] = str(
            allocation.interest - scheduled_interest
        )
    event, _ = writer(
        loan.pk,
        event_kind=TransactionKind.REPAYMENT,
        effective_date=effective_date,
        payload=payload,
        actor=actor,
    )
    extra_principal = installment_extra_principal_amount(
        loan=loan,
        effective_date=effective_date,
        principal_amount=allocation.principal,
    )
    allocate_event_to_obligations(
        source_event=event,
        principal_amount=allocation.principal,
        interest_amount=scheduled_interest,
        actor=actor,
    )
    supersede_installment_schedule(
        loan=loan,
        source_event=event,
        remaining_principal=balance.principal_outstanding - allocation.principal,
        extra_principal=extra_principal,
        currency_quantum=loan.policy_snapshot.currency_quantum,
        actor=actor,
    )
    for item in item_allocations:
        PawnLoanRepaymentAllocationLine.objects.create(
            loan_event=event,
            collateral_item_id=item.collateral_item_id,
            allocation_order=item.allocation_order,
            monthly_interest_rate=item.monthly_interest_rate,
            balance_before=item.balance_before,
            principal_applied=item.principal_applied,
            balance_after=item.balance_after,
        )
    LoanChangeLog.objects.create(
        loan=loan,
        event_kind=PawnLoanEventKind.REPAYMENT_RECORDED.value,
        from_state=PawnLoanState.ACTIVE.value,
        to_state=PawnLoanState.ACTIVE.value,
        actor=actor,
        metadata={
            "request_key": request_key,
            "amount_received": _decimal_string(allocation.amount_received),
            "allocation": {
                "fees": _decimal_string(allocation.fees),
                "overdue_interest": _decimal_string(allocation.overdue_interest),
                "current_interest": _decimal_string(allocation.current_interest),
                "principal": _decimal_string(allocation.principal),
            },
            "loan_event_id": event.pk,
            **(
                {"recording": recording_evidence}
                if recording_evidence is not None
                else {}
            ),
        },
    )
    return PawnRepaymentResult(
        loan,
        allocation,
        event,
        item_allocations=item_allocations,
    )


def _repayment_preview(
    loan, balance, allocation, *, item_principal_split=None, paper=False
):
    capitalized_principal = min(
        allocation.principal,
        balance.capitalized_interest_principal_outstanding,
    )
    original_principal = allocation.principal - capitalized_principal
    item_allocations = allocate_repayment_principal_to_tranches(
        loan,
        original_principal,
        expected_outstanding=balance.original_principal_outstanding,
        item_principal_split=item_principal_split,
        require_explicit=paper,
    )
    if item_allocations and balance.financial_history_from is not None:
        origin = loan.loan_events.filter(event_kind="MIGRATION_OPENING").first()
        if origin:
            from .opening_checkpoint import validate_future_payment

            validate_future_payment(
                origin.payload["opening"]["review"],
                on=balance.as_of_date,
                allocations=[
                    dict(
                        balance_after=row.balance_after,
                        monthly_interest_rate=row.monthly_interest_rate,
                    )
                    for row in item_allocations
                ],
            )
    return PawnRepaymentPreview(
        allocation=allocation,
        original_principal=original_principal,
        capitalized_principal=capitalized_principal,
        item_allocations=item_allocations,
    )


def allocate_repayment_principal_to_tranches(
    loan,
    principal_amount,
    *,
    expected_outstanding,
    item_principal_split=None,
    require_explicit=False,
) -> tuple[ItemPrincipalAllocation, ...]:
    """Allocate original principal to highest-rate collateral first."""
    amount = Decimal(str(principal_amount))
    if amount < 0:
        raise PawnRepaymentError("Item principal allocation cannot be negative.")
    try:
        balances = get_pawn_principal_tranche_balances(loan)
    except PawnTrancheBalanceError as exc:
        raise PawnRepaymentError(str(exc)) from exc
    if not balances:
        return ()
    total_outstanding = sum(
        (item.principal_outstanding for item in balances), Decimal("0")
    )
    if total_outstanding != Decimal(str(expected_outstanding)):
        raise PawnRepaymentError(
            "Item principal balances do not reconcile to original principal outstanding."
        )
    if item_principal_split is not None:
        from .paper_repayments import normalize_item_split

        item_principal_split = normalize_item_split(item_principal_split)
        if set(item_principal_split) - {
            str(item.collateral_item_id) for item in balances
        }:
            raise PawnRepaymentError(
                "The principal split references collateral outside this loan."
            )
    if amount == 0:
        if item_principal_split and any(
            Decimal(value) != 0 for value in item_principal_split.values()
        ):
            raise PawnRepaymentError(
                "This receipt pays no principal; remove the item principal amounts."
            )
        return ()
    if item_principal_split is not None:
        from .paper_repayments import normalize_item_split

        split = normalize_item_split(item_principal_split)
        if set(split) - {str(item.collateral_item_id) for item in balances}:
            raise PawnRepaymentError(
                "The principal split references collateral outside this loan."
            )
        if sum((Decimal(value) for value in split.values()), Decimal("0")) != amount:
            raise PawnRepaymentError(
                f"Item principal amounts must total {amount:.2f}, the principal portion of this receipt."
            )
        results = []
        for order, item in enumerate(
            sorted(balances, key=lambda row: row.collateral_item_id), start=1
        ):
            applied = Decimal(split.get(str(item.collateral_item_id), "0"))
            if applied > item.principal_outstanding:
                raise PawnRepaymentError(
                    "An item principal amount exceeds that item's outstanding balance."
                )
            results.append(
                ItemPrincipalAllocation(
                    item.collateral_item_id,
                    order,
                    item.monthly_interest_rate,
                    item.principal_outstanding,
                    applied,
                    item.principal_outstanding - applied,
                )
            )
        return tuple(results)
    if (
        require_explicit
        and sum(item.principal_outstanding > 0 for item in balances) > 1
    ):
        raise PawnRepaymentError(
            "Paper principal payments across multiple items need staff to specify the item allocation."
        )
    ordered = sorted(balances, key=lambda item: item.collateral_item_id)
    try:
        allocations = allocate_principal_by_rate(
            amount,
            tuple(
                (item.principal_outstanding, item.monthly_interest_rate)
                for item in ordered
            ),
        )
    except ValueError as exc:
        raise PawnRepaymentError(str(exc)) from exc
    results = []
    for order, (index, applied) in enumerate(allocations, start=1):
        item = ordered[index]
        results.append(
            ItemPrincipalAllocation(
                collateral_item_id=item.collateral_item_id,
                allocation_order=order,
                monthly_interest_rate=item.monthly_interest_rate,
                balance_before=item.principal_outstanding,
                principal_applied=applied,
                balance_after=item.principal_outstanding - applied,
            )
        )
    return tuple(results)


def allocate_repayment(
    balance, amount: Decimal, *, fees_paid=None
) -> RepaymentAllocation:
    """Allocate fees, overdue interest, current interest, then principal."""
    remaining = Decimal(amount)
    if remaining <= 0:
        raise PawnRepaymentError("Repayment amount must be positive.")
    fees = min(remaining, balance.fees_outstanding)
    if fees_paid is not None:
        try:
            fees = Decimal(str(fees_paid))
            valid = (
                fees.is_finite()
                and 0 <= fees <= min(remaining, balance.fees_outstanding)
                and fees == fees.quantize(Decimal("0.01"))
            )
        except InvalidOperation, TypeError, ValueError:
            valid = False
        if not valid:
            raise PawnRepaymentError(
                "The actual fee payment must be a non-negative paise amount within this receipt and outstanding fees."
            )
    remaining -= fees
    overdue_interest = min(remaining, balance.overdue_interest_outstanding)
    remaining -= overdue_interest
    current_interest = min(remaining, balance.current_interest_outstanding)
    remaining -= current_interest
    principal = min(remaining, balance.principal_outstanding)
    remaining -= principal
    if remaining:
        raise PawnRepaymentError(
            f"Repayment exceeds total due by {_decimal_string(remaining)}."
        )
    return RepaymentAllocation(
        amount, fees, overdue_interest, current_interest, principal
    )


def _locked_loan(loan_id):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnRepaymentError("PawnLoan repayment requires an active tenant schema.")
    try:
        return PawnLoan.objects.select_for_update().get(
            pk=loan_id, workspace_id=workspace_id
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnRepaymentError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _tenant_loan(loan_id):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise PawnRepaymentError("PawnLoan repayment requires an active tenant schema.")
    try:
        return PawnLoan.objects.select_related("borrower", "policy_snapshot").get(
            pk=loan_id, workspace_id=workspace_id
        )
    except PawnLoan.DoesNotExist as exc:
        raise PawnRepaymentError(
            "PawnLoan was not found in the active workspace."
        ) from exc


def _existing_result(loan, request_key, amount):
    event = loan.loan_events.filter(
        event_kind=TransactionKind.REPAYMENT.value,
        payload__repayment__request_key=request_key,
    ).first()
    if event is None:
        return None
    recorded = Decimal(str(event.payload["repayment"]["amount_received"]))
    if recorded != amount:
        raise PawnRepaymentError(
            "Repayment request key was already used with a different amount."
        )
    values = event.payload["values"]
    allocation = RepaymentAllocation(
        amount_received=recorded,
        fees=Decimal(values.get("fees", "0")),
        overdue_interest=Decimal(values.get("overdue_interest", "0")),
        current_interest=Decimal(values.get("current_interest", "0")),
        principal=Decimal(values.get("principal", "0")),
    )
    item_allocations = tuple(
        ItemPrincipalAllocation(
            collateral_item_id=line.collateral_item_id,
            allocation_order=line.allocation_order,
            monthly_interest_rate=line.monthly_interest_rate,
            balance_before=line.balance_before,
            principal_applied=line.principal_applied,
            balance_after=line.balance_after,
        )
        for line in event.repayment_allocation_lines.order_by("allocation_order")
    )
    return PawnRepaymentResult(
        loan,
        allocation,
        event,
        already_recorded=True,
        item_allocations=item_allocations,
    )


def _request_key(value):
    value = str(value or "").strip()
    if not value or len(value) > 120:
        raise PawnRepaymentError(
            "A repayment request key of at most 120 characters is required."
        )
    return value


def _money_amount(value, loan):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise PawnRepaymentError("Repayment amount must be a valid number.") from exc
    quantum = Decimal(str(loan.policy_snapshot.currency_quantum)).normalize()
    if loan.policy_snapshot.policy_version == 2:
        # Interest rounding is an agreement term, not the precision of cash/principal.
        quantum = Decimal("0.01")
    if not amount.is_finite() or amount <= 0 or amount >= Decimal("1e16"):
        raise PawnRepaymentError(
            "Repayment amount must be a positive finite amount below 10,000,000,000,000,000."
        )
    try:
        rounded = amount.quantize(quantum)
    except InvalidOperation as exc:
        raise PawnRepaymentError(
            "Repayment amount must use the loan's currency precision."
        ) from exc
    if amount != rounded:
        raise PawnRepaymentError(
            f"Repayment amount must use the currency precision {quantum}."
        )
    return rounded


def _decimal_string(value):
    return format(Decimal(value).normalize(), "f")
