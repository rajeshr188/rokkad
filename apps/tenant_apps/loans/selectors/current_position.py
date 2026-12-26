"""Canonical current operational position for one PawnLoan and date.

This compatibility boundary gives ordinary reads and monitoring one small current-
state vocabulary while existing records remain authoritative during transition.
It is request-local, read-only and never a posting or storage authority.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from apps.tenant_apps.loans.domain.delinquency import DelinquencyResult
from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    current_tenant_workspace_id,
)

from .delinquency import PawnLoanDelinquency, get_pawn_loan_delinquency
from .exposure import PawnLoanExposure, get_pawn_loan_exposure
from .financial_inputs import (
    PawnLoanFinancialInputs,
    PawnLoanFinancialReadError,
    get_pawn_loan_financial_inputs,
)
from .obligation_state import ObligationAmount


class CurrentLoanPositionError(ValueError):
    pass


class BeforeAcceptedBalanceDate(CurrentLoanPositionError):
    pass


@dataclass(frozen=True)
class CurrentLoanPosition:
    loan_id: int
    workspace_id: int
    as_of_date: date
    state: str
    maturity_date: date | None
    principal_outstanding: Decimal
    recorded_interest_outstanding: Decimal
    projected_interest: Decimal
    collection_interest_outstanding: Decimal
    fees_outstanding: Decimal
    recorded_total_due: Decimal
    collection_total_due: Decimal
    total_economic_exposure: Decimal
    collection_basis: str
    due_now: ObligationAmount
    overdue: ObligationAmount
    days_past_due: int
    collateral_state: str
    financial_history_from: date | None
    complete: bool
    warnings: tuple[str, ...]
    loan: PawnLoan = field(repr=False, compare=False)
    financial_inputs: PawnLoanFinancialInputs | None = field(repr=False, compare=False)
    exposure: PawnLoanExposure = field(repr=False, compare=False)
    delinquency: PawnLoanDelinquency = field(repr=False, compare=False)

    def require(self, loan_id: int, as_of_date: date) -> None:
        if (
            current_tenant_workspace_id() != self.workspace_id
            or self.loan_id != loan_id
            or type(as_of_date) is not date
            or self.as_of_date != as_of_date
        ):
            raise CurrentLoanPositionError(
                "Prepared current position must match the loan, date and active Workspace."
            )


@dataclass(frozen=True)
class CurrentStatePositionOverrides:
    positions: dict[int, CurrentLoanPosition]
    errors: dict[int, str]


def get_current_state_position_overrides(
    loan_ids,
    *,
    as_of_date: date,
) -> CurrentStatePositionOverrides:
    """Read all accepted current rows in a bounded set without legacy N+1 work."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None or type(as_of_date) is not date:
        raise CurrentLoanPositionError(
            "Current position overrides require an active Workspace and reporting date."
        )
    ids = tuple(dict.fromkeys(int(value) for value in loan_ids))
    if not ids:
        return CurrentStatePositionOverrides({}, {})
    balances = list(
        PawnLoanCurrentBalance.objects.select_related("loan")
        .filter(
            workspace_id=workspace_id,
            loan_id__in=ids,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        )
        .order_by("loan_id")
    )
    custody = {balance.loan_id: [] for balance in balances}
    if balances:
        for loan_id, state in PawnCollateralItem.objects.filter(
            workspace_id=workspace_id,
            loan_id__in=custody,
        ).values_list("loan_id", "custody_state"):
            custody[loan_id].append(state)
    positions, errors = {}, {}
    for balance in balances:
        try:
            positions[balance.loan_id] = position_from_accepted_balance(
                balance,
                as_of_date=as_of_date,
                custody_states=tuple(custody[balance.loan_id]),
            )
        except CurrentLoanPositionError as exc:
            errors[balance.loan_id] = str(exc)
    return CurrentStatePositionOverrides(positions, errors)


def get_accepted_position(loan_id, *, as_of_date):
    """Return None only when no current balance governs this loan."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None or type(as_of_date) is not date:
        raise CurrentLoanPositionError(
            "Current position requires an active Workspace and reporting date."
        )
    balance = (
        PawnLoanCurrentBalance.objects.select_related("loan")
        .filter(
            loan_id=loan_id,
            workspace_id=workspace_id,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        )
        .first()
    )
    if balance is not None:
        return position_from_accepted_balance(balance, as_of_date=as_of_date)
    return None


def get_current_loan_position(
    loan_id: int,
    *,
    as_of_date: date,
    financial_inputs: PawnLoanFinancialInputs | None = None,
    exposure: PawnLoanExposure | None = None,
    delinquency: PawnLoanDelinquency | None = None,
) -> CurrentLoanPosition:
    """Return the accepted current position without writing or caching it."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None or type(as_of_date) is not date:
        raise CurrentLoanPositionError(
            "Current position requires an active Workspace and reporting date."
        )
    if all(value is None for value in (financial_inputs, exposure, delinquency)):
        current = get_accepted_position(loan_id, as_of_date=as_of_date)
        if current is not None:
            return current
    try:
        inputs = financial_inputs or get_pawn_loan_financial_inputs(
            loan_id, as_of_date=as_of_date
        )
        inputs.require(loan_id, as_of_date)
        resolved_exposure = exposure or get_pawn_loan_exposure(
            loan_id, as_of_date=as_of_date, financial_inputs=inputs
        )
        resolved_delinquency = delinquency or get_pawn_loan_delinquency(
            loan_id, as_of_date=as_of_date, financial_inputs=inputs
        )
    except ValueError as exc:
        raise CurrentLoanPositionError(str(exc)) from exc

    for prepared in (resolved_exposure, resolved_delinquency):
        if prepared.loan_id != loan_id or prepared.as_of_date != as_of_date:
            raise CurrentLoanPositionError(
                "Prepared current-position inputs must match the loan and date."
            )

    balance = inputs.position.recorded_balance
    maturity_date = (
        inputs.schedule.maturity_date
        if inputs.schedule is not None
        else balance.due_date
    )
    collateral_state = "HELD"
    if balance.collateral_return_complete:
        collateral_state = "RELEASED"
    elif balance.collateral_partially_returned:
        collateral_state = "PARTIALLY_RELEASED"

    warnings = list(resolved_exposure.integrity_findings)
    if resolved_delinquency.overdue_variance:
        warnings.append(
            "Contractual and recorded-balance overdue interpretations differ."
        )

    collection_eligible = inputs.position.recognition.collection_eligible
    collection_interest = resolved_exposure.recorded_interest + (
        resolved_exposure.projected_interest if collection_eligible else Decimal("0")
    )
    collection_total = resolved_exposure.recorded_total_due + (
        resolved_exposure.projected_interest if collection_eligible else Decimal("0")
    )

    return CurrentLoanPosition(
        loan_id=loan_id,
        workspace_id=inputs.loan.workspace_id,
        as_of_date=as_of_date,
        state=inputs.loan.state,
        maturity_date=maturity_date,
        principal_outstanding=resolved_exposure.principal_outstanding,
        recorded_interest_outstanding=resolved_exposure.recorded_interest,
        projected_interest=resolved_exposure.projected_interest,
        collection_interest_outstanding=collection_interest,
        fees_outstanding=resolved_exposure.fees_and_penalties,
        recorded_total_due=resolved_exposure.recorded_total_due,
        collection_total_due=collection_total,
        total_economic_exposure=resolved_exposure.total_economic_exposure,
        collection_basis=(
            "COLLECTION_WITH_UNPOSTED_INTEREST"
            if collection_eligible
            else "RECORDED_DEBT"
        ),
        due_now=resolved_exposure.due_now,
        overdue=resolved_exposure.overdue,
        days_past_due=resolved_delinquency.assessment.days_past_due,
        collateral_state=collateral_state,
        financial_history_from=resolved_exposure.financial_history_from,
        complete=not warnings,
        warnings=tuple(warnings),
        loan=inputs.loan,
        financial_inputs=inputs,
        exposure=resolved_exposure,
        delinquency=resolved_delinquency,
    )


def require_accepted_balance_on(balance, *, as_of_date):
    """Validate a loaded accepted balance for a date in the active Workspace."""
    workspace_id = current_tenant_workspace_id()
    if (
        workspace_id is None
        or balance.workspace_id != workspace_id
        or balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE
        or type(as_of_date) is not date
    ):
        raise CurrentLoanPositionError(
            "Choose an accepted balance in the active Workspace and a reporting date."
        )
    if as_of_date < balance.position_date:
        raise BeforeAcceptedBalanceDate(
            "Current rows cannot reconstruct a position before their position date."
        )


def accepted_maturity_and_dpd(loan_date, tenure_months, total, as_of_date):
    maturity = add_calendar_months(loan_date, tenure_months)
    days = (as_of_date - maturity).days if total and as_of_date > maturity else 0
    return maturity, days


def position_from_accepted_balance(balance, *, as_of_date, custody_states=None):
    """Resolve a dated position using an already loaded accepted balance."""
    require_accepted_balance_on(balance, as_of_date=as_of_date)
    loan = balance.loan
    if loan.loan_date is None:
        raise CurrentLoanPositionError(
            "The accepted position has no loan date for calculating maturity."
        )
    zero = Decimal("0")
    total = balance.total_due
    maturity_date, days_past_due = accepted_maturity_and_dpd(
        loan.loan_date, loan.tenure_months, total, as_of_date
    )
    due = total if as_of_date >= maturity_date else zero
    overdue = total if days_past_due else zero
    due_amount = ObligationAmount(
        principal=balance.principal_outstanding if due else zero,
        interest=balance.interest_outstanding if due else zero,
        fees=balance.fees_outstanding if due else zero,
    )
    overdue_amount = ObligationAmount(
        principal=balance.principal_outstanding if overdue else zero,
        interest=balance.interest_outstanding if overdue else zero,
        fees=balance.fees_outstanding if overdue else zero,
    )
    delinquency = PawnLoanDelinquency(
        loan_id=loan.pk,
        as_of_date=as_of_date,
        assessment=DelinquencyResult(
            due=due,
            overdue=overdue,
            oldest_unpaid_due_date=maturity_date if overdue else None,
            days_past_due=days_past_due,
            dpd_bucket=(
                "CURRENT"
                if days_past_due == 0
                else (
                    "DPD_1_29"
                    if days_past_due < 30
                    else (
                        "DPD_30_59"
                        if days_past_due < 60
                        else "DPD_60_89" if days_past_due < 90 else "DPD_90_PLUS"
                    )
                )
            ),
            operational_grace_days=0,
            escalation_eligible=bool(overdue),
        ),
        legacy_is_overdue=bool(overdue),
        overdue_variance=False,
    )
    exposure = PawnLoanExposure(
        loan_id=loan.pk,
        as_of_date=as_of_date,
        original_principal=loan.principal_amount,
        principal_repaid=max(
            loan.principal_amount - balance.principal_outstanding, zero
        ),
        principal_outstanding=balance.principal_outstanding,
        recorded_interest=balance.interest_outstanding,
        projected_interest=zero,
        fees_and_penalties=balance.fees_outstanding,
        due_now=due_amount,
        overdue=overdue_amount,
        recorded_total_due=total,
        total_economic_exposure=total,
        cash_receivable_basis=(
            balance.principal_outstanding + balance.fees_outstanding
        ),
        maturity_payoff=total,
        ltv_exposure_basis=total,
        projection_periods=(),
        provenance=("current-state:accepted-row/1",),
        integrity_findings=(),
        ltv_basis_label="Current accepted balance",
        principal_history_basis="CURRENT_ROW",
        financial_history_from=balance.position_date,
        servicing_profile="current-state/1",
    )
    custody = (
        tuple(loan.collateral_items.values_list("custody_state", flat=True))
        if custody_states is None
        else custody_states
    )
    held = sum(state in {"IN_VAULT", "WITH_FUNDING_LENDER"} for state in custody)
    collateral_state = (
        "HELD"
        if held == len(custody)
        else "RELEASED" if held == 0 else "PARTIALLY_RELEASED"
    )
    return CurrentLoanPosition(
        loan_id=loan.pk,
        workspace_id=loan.workspace_id,
        as_of_date=as_of_date,
        state=loan.state,
        maturity_date=maturity_date,
        principal_outstanding=balance.principal_outstanding,
        recorded_interest_outstanding=balance.interest_outstanding,
        projected_interest=zero,
        collection_interest_outstanding=balance.interest_outstanding,
        fees_outstanding=balance.fees_outstanding,
        recorded_total_due=total,
        collection_total_due=total,
        total_economic_exposure=total,
        collection_basis="CURRENT_ACCEPTED_BALANCE",
        due_now=due_amount,
        overdue=overdue_amount,
        days_past_due=days_past_due,
        collateral_state=collateral_state,
        financial_history_from=balance.position_date,
        complete=True,
        warnings=(),
        loan=loan,
        financial_inputs=None,
        exposure=exposure,
        delinquency=delinquency,
    )
