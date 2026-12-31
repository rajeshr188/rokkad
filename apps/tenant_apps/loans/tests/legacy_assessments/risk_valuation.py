"""Reusable collateral evidence for saved monitoring assessments."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.tenant_apps.loans.domain import ValuationMethod, calculate_ltv
from apps.tenant_apps.loans.domain.ltv import LtvAssessment
from apps.tenant_apps.loans.domain.valuation_freshness import evidence_freshness
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.tests.legacy_assessments.risk_portfolio import (
    SNAPSHOT_CONTRACT,
)


@dataclass(frozen=True)
class ReusedCollateralValuation:
    loan_id: int
    as_of_date: date
    eligible_collateral_value: Decimal
    ltv: LtvAssessment
    next_evidence_at: datetime | None
    provenance: dict


def reusable_metal_valuation(*, workspace_id, exposure, evidence_at, source_key):
    if source_key is None:
        return None
    previous = (
        LoanRiskSnapshot.objects.filter(
            workspace_id=workspace_id,
            loan_id=exposure.loan_id,
            status__in=(LoanRiskSnapshot.Status.CURRENT, LoanRiskSnapshot.Status.STALE),
            source_provenance__valuation_source__key=source_key,
            collateral_value__gt=0,
        )
        .values_list("collateral_value", "source_provenance")
        .first()
    )
    if previous is None:
        return None
    amount, provenance = previous
    if provenance.get("calculation_contract") != SNAPSHOT_CONTRACT:
        return None
    valuation = provenance.get("valuation")
    if (
        not isinstance(valuation, dict)
        or valuation.get("method") != ValuationMethod.CALCULATED_METAL_VALUE
    ):
        return None
    try:
        previous_at = parse_datetime(valuation["evidence_at"])
        deadline_text = valuation["next_evidence_at"]
        deadline = parse_datetime(deadline_text) if deadline_text is not None else None
        if (
            previous_at is None
            or timezone.is_naive(previous_at)
            or previous_at > evidence_at
            or (
                deadline_text is not None
                and (
                    deadline is None
                    or timezone.is_naive(deadline)
                    or deadline <= evidence_at
                )
            )
        ):
            return None
        evidence = provenance["evidence"]
        if (
            not evidence
            or provenance["appraisal_ids"]
            or not provenance["valuation_rate_ids"]
        ):
            return None
        for item in evidence:
            rate_at = parse_datetime(item["rate_at"])
            if (
                rate_at is None
                or timezone.is_naive(rate_at)
                or rate_at > evidence_at
                or item["messages"]
                or item["rate_status"] != "CURRENT"
                or item["appraisal_status"] != "MISSING"
                or item["appraisal_at"] is not None
                or evidence_freshness(
                    value=amount,
                    effective_date=timezone.localdate(rate_at),
                    as_of_date=exposure.as_of_date,
                    maximum_age_days=valuation["rate_freshness_days"],
                )[0]
                != "CURRENT"
            ):
                return None
        exact_amount = Decimal(provenance["valuation_source"]["amount"])
        if not exact_amount.is_finite() or exact_amount != amount:
            return None
        ltv = calculate_ltv(
            exposure=exposure.ltv_exposure_basis,
            collateral_value=exact_amount,
            allowed_ltv_ratio=valuation["reference_ltv_ratio"],
            blockers=(
                ("FINANCIAL_EVIDENCE_INCONSISTENT",)
                if exposure.integrity_findings
                else ()
            ),
        )
        saved = {
            key: provenance[key]
            for key in (
                "evidence",
                "appraisal_ids",
                "valuation_rate_ids",
                "collateral_item_ids",
                "collateral_policy_identity",
            )
        }
    except AttributeError, InvalidOperation, KeyError, TypeError, ValueError:
        return None
    saved["valuation"] = {**valuation, "evidence_at": evidence_at.isoformat()}
    return ReusedCollateralValuation(
        exposure.loan_id, exposure.as_of_date, exact_amount, ltv, deadline, saved
    )


def collateral_valuation_provenance(collateral):
    if isinstance(collateral, ReusedCollateralValuation):
        return collateral.provenance
    return {
        "valuation": {
            "method": collateral.valuation_method,
            "method_label": collateral.valuation_method_label,
            "basis": collateral.valuation_basis,
            "original_method": collateral.original_valuation_method,
            "currency_quantum": (
                str(collateral.currency_quantum)
                if collateral.currency_quantum is not None
                else None
            ),
            "precision_source": collateral.precision_source,
            "reference_ltv_ratio": (
                str(collateral.ltv.allowed_ltv_ratio)
                if collateral.ltv.allowed_ltv_ratio is not None
                else None
            ),
            "reference_limit_source": collateral.reference_limit_source,
            "monitoring_policy_id": collateral.monitoring_policy_id,
            "rate_freshness_days": collateral.rate_freshness_days,
            "appraisal_freshness_days": collateral.appraisal_freshness_days,
            "evidence_at": (
                collateral.evidence_at.isoformat() if collateral.evidence_at else None
            ),
            "next_evidence_at": (
                collateral.next_evidence_at.isoformat()
                if collateral.next_evidence_at
                else None
            ),
        },
        "evidence": [
            {
                "item_id": row.collateral_item_id,
                "rate_at": (
                    row.rate_effective_at.isoformat() if row.rate_effective_at else None
                ),
                "appraisal_at": (
                    row.appraisal_effective_at.isoformat()
                    if row.appraisal_effective_at
                    else None
                ),
                "rate_status": row.rate_status,
                "appraisal_status": row.appraisal_status,
                "messages": list(row.blocker_messages),
            }
            for row in collateral.items
        ],
        "collateral_policy_identity": collateral.compliance_profile,
        "appraisal_ids": sorted(
            {
                row.appraisal_id
                for row in collateral.items
                if row.appraisal_id is not None
            }
        ),
        "valuation_rate_ids": sorted(
            {row.rate_id for row in collateral.items if row.rate_id is not None}
        ),
        "collateral_item_ids": sorted(
            row.collateral_item_id for row in collateral.items
        ),
    }
