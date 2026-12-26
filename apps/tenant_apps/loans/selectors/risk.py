from datetime import date
from decimal import Decimal

from apps.tenant_apps.loans.domain import RiskPolicy, assess_pawn_loan_risk
from apps.tenant_apps.loans.models import current_tenant_workspace_id
from .collateral_valuation import get_pawn_loan_collateral_valuation
from .exposure import require_consistent_exposure
from .financial_inputs import PawnLoanFinancialInputs
from .current_position import CurrentLoanPosition, get_current_loan_position


from .monitoring_policy import LoanRiskAssessmentError, resolve_monitoring_policy


def get_pawn_loan_risk_assessment(
    loan_id: int,
    *,
    as_of_date: date,
    _delinquency=None,
    _collateral=None,
    _exposure=None,
    financial_inputs: PawnLoanFinancialInputs | None = None,
    current_position: CurrentLoanPosition | None = None,
):
    """Assess Loan Health from the canonical current operational position."""
    workspace_id = current_tenant_workspace_id()
    position = current_position or get_current_loan_position(
        loan_id,
        as_of_date=as_of_date,
        financial_inputs=financial_inputs,
        exposure=_exposure,
        delinquency=_delinquency,
    )
    position.require(loan_id, as_of_date)
    inputs = position.financial_inputs
    loan = position.loan
    for prepared in (_collateral,):
        if prepared is not None and (
            prepared.loan_id != loan.pk or prepared.as_of_date != as_of_date
        ):
            raise LoanRiskAssessmentError(
                "Prepared assessment must match the scoped loan and date."
            )
    exposure = position.exposure
    require_consistent_exposure(exposure)
    model = resolve_monitoring_policy(
        workspace_id=workspace_id, license_id=loan.license_id, as_of_date=as_of_date
    )
    collateral = (
        _collateral
        if _collateral is not None
        else get_pawn_loan_collateral_valuation(
            loan.pk, as_of_date=as_of_date, _exposure=exposure
        )
    )
    assessment = classify_position(position, collateral, model)
    from dataclasses import replace
    import hashlib
    from .transaction_coverage import recorded_position_coverage

    completeness = None
    if inputs is not None:
        completeness = (
            inputs.transaction_coverage
            if inputs.transaction_coverage is not None
            else recorded_position_coverage(
                loan, as_of_date, financial_inputs=inputs, exposure=exposure
            )
        )
    if completeness is not None and not completeness.complete:
        assessment = replace(
            assessment,
            flags=assessment.flags + ("TRANSACTIONS_UNCONFIRMED",),
            explanations=assessment.explanations + (completeness.message,),
            action_hint=(
                "RECONCILE_PAPER_RECORDS"
                if completeness.status == "INCOMPLETE"
                else assessment.action_hint
            ),
            fingerprint=hashlib.sha256(
                (assessment.fingerprint + str(completeness.evidence())).encode()
            ).hexdigest(),
        )
    return assessment


def classify_position(position, collateral, model):
    """Classify using the effective monitoring policy and canonical position."""
    as_of_date = position.as_of_date
    inputs = position.financial_inputs
    position.require(collateral.loan_id, collateral.as_of_date)
    if model.workspace_id != position.workspace_id or model.license_id not in (
        None,
        position.loan.license_id,
    ):
        raise LoanRiskAssessmentError("Monitoring policy does not match this position.")
    policy = RiskPolicy(
        identity=f"monitoring-policy:{model.pk}:v{model.version}:{model.compliance_profile}",
        maturity_warning_days=model.maturity_warning_days,
        dpd_watch_threshold=model.dpd_watch_threshold,
        dpd_substandard_threshold=model.dpd_substandard_threshold,
        ltv_warning_ratio=Decimal(model.ltv_warning_ratio),
        ltv_breach_ratio=Decimal(model.ltv_breach_ratio),
        ltv_critical_ratio=Decimal(model.ltv_critical_ratio),
    )
    delinquency = position.delinquency
    schedule = inputs.schedule if inputs is not None else None
    maturity_date = (
        schedule.maturity_date if schedule is not None else position.maturity_date
    )
    return assess_pawn_loan_risk(
        as_of_date=as_of_date,
        maturity_date=maturity_date,
        days_past_due=delinquency.assessment.days_past_due,
        ltv_ratio=collateral.ltv.ltv_ratio,
        valuation_blockers=collateral.ltv.blockers,
        overdue_interpretation_variance=delinquency.overdue_variance,
        policy=policy,
    )
