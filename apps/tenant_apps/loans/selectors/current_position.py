"""Canonical current operational position for one PawnLoan and date.

This compatibility boundary gives ordinary reads and monitoring one small current-
state vocabulary while existing records remain authoritative during transition.
It is request-local, read-only and never a posting or storage authority.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from apps.tenant_apps.loans.models import current_tenant_workspace_id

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
    financial_inputs: PawnLoanFinancialInputs = field(repr=False, compare=False)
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


def get_current_loan_position(
    loan_id: int,
    *,
    as_of_date: date,
    financial_inputs: PawnLoanFinancialInputs | None = None,
    exposure: PawnLoanExposure | None = None,
    delinquency: PawnLoanDelinquency | None = None,
) -> CurrentLoanPosition:
    """Return the accepted current position without writing or caching it."""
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
        financial_inputs=inputs,
        exposure=resolved_exposure,
        delinquency=resolved_delinquency,
    )
