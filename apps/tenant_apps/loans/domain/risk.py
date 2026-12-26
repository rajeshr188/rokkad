from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json

from .vocabulary import CollateralCustodyState


def monitoring_custody_eligible(custody_state, policy):
    """Limit valuation to held collateral admitted by the monitoring policy."""
    return custody_state in (
        CollateralCustodyState.IN_VAULT,
        CollateralCustodyState.WITH_FUNDING_LENDER,
    ) and (policy is None or custody_state in policy.eligible_custody_states)


@dataclass(frozen=True)
class RiskPolicy:
    identity: str
    maturity_warning_days: int
    dpd_watch_threshold: int
    dpd_substandard_threshold: int
    ltv_warning_ratio: Decimal
    ltv_breach_ratio: Decimal
    ltv_critical_ratio: Decimal


@dataclass(frozen=True)
class PawnLoanRiskAssessment:
    as_of_date: date
    days_to_maturity: int
    performance_class: str
    flags: tuple[str, ...]
    severity: str
    action_hint: str
    explanations: tuple[str, ...]
    policy_identity: str
    fingerprint: str


def monitoring_ltv_flag(ltv_ratio, policy):
    if ltv_ratio >= policy.ltv_critical_ratio:
        return "LTV_CRITICAL"
    if ltv_ratio > policy.ltv_breach_ratio:
        return "LTV_BREACH"
    if ltv_ratio >= policy.ltv_warning_ratio:
        return "LTV_WARNING"
    return None


def monitoring_maturity_flag(days_to_maturity, policy):
    if days_to_maturity < 0:
        return "PAST_MATURITY"
    if days_to_maturity <= policy.maturity_warning_days:
        return "MATURITY_APPROACHING"
    return None


def monitoring_performance(days_past_due, policy):
    if days_past_due >= policy.dpd_substandard_threshold:
        return "SUBSTANDARD", "DPD_SUBSTANDARD"
    if days_past_due >= policy.dpd_watch_threshold:
        return "WATCH", "PAYMENT_OVERDUE"
    return "STANDARD", None


def assess_pawn_loan_risk(
    *,
    as_of_date,
    maturity_date,
    days_past_due,
    ltv_ratio,
    valuation_blockers=(),
    overdue_interpretation_variance=False,
    policy,
):
    flags, explanations = [], []
    days_to_maturity = (maturity_date - as_of_date).days
    maturity_flag = monitoring_maturity_flag(days_to_maturity, policy)
    if maturity_flag == "PAST_MATURITY":
        flags.append(maturity_flag)
        explanations.append(f"Contract maturity passed {-days_to_maturity} day(s) ago.")
    elif maturity_flag:
        flags.append(maturity_flag)
        explanations.append(f"Contract matures in {days_to_maturity} day(s).")
    performance, dpd_flag = monitoring_performance(days_past_due, policy)
    if dpd_flag:
        flags.append(dpd_flag)
    if performance == "SUBSTANDARD":
        explanations.append(f"DPD {days_past_due} reached the substandard threshold.")
    elif performance == "WATCH":
        explanations.append(
            f"Oldest unpaid obligation is {days_past_due} day(s) past due."
        )
    if valuation_blockers or ltv_ratio is None:
        flags.append("VALUATION_UNKNOWN")
        explanations.append(
            "Collateral valuation is unavailable: "
            + (", ".join(valuation_blockers) or "LTV is unknown")
            + "."
        )
    else:
        code = monitoring_ltv_flag(ltv_ratio, policy)
        if code:
            percent = (ltv_ratio * 100).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            flags.append(code)
            explanations.append(
                f"Monitoring LTV {percent}% triggered {code.lower().replace('_', ' ')}."
            )
    if overdue_interpretation_variance:
        flags.append("OVERDUE_INTERPRETATION_VARIANCE")
        explanations.append(
            "Contractual schedule and recorded-balance overdue interpretations differ."
        )
    severity = _severity(flags)
    action = {
        "CRITICAL": "IMMEDIATE_REVIEW",
        "HIGH": "PRIORITY_REVIEW",
        "MEDIUM": "MONITOR",
        "LOW": "NONE",
    }[severity]
    payload = {
        "as_of": as_of_date.isoformat(),
        "maturity": maturity_date.isoformat(),
        "dpd": days_past_due,
        "ltv": str(ltv_ratio) if ltv_ratio is not None else None,
        "blockers": list(valuation_blockers),
        "overdue_interpretation_variance": overdue_interpretation_variance,
        "policy": policy.identity,
        "flags": flags,
    }
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return PawnLoanRiskAssessment(
        as_of_date,
        days_to_maturity,
        performance,
        tuple(flags),
        severity,
        action,
        tuple(explanations),
        policy.identity,
        fingerprint,
    )


def _severity(flags):
    values = set(flags)
    if values & {"LTV_CRITICAL", "DPD_SUBSTANDARD"}:
        return "CRITICAL"
    if values & {
        "LTV_BREACH",
        "VALUATION_UNKNOWN",
        "OVERDUE_INTERPRETATION_VARIANCE",
        "PAST_MATURITY",
    }:
        return "HIGH"
    if values & {"LTV_WARNING", "PAYMENT_OVERDUE", "MATURITY_APPROACHING"}:
        return "MEDIUM"
    return "LOW"
