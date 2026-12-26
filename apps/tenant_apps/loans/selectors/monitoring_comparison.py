"""Compare live coverage and current V14 evidence for one scoped batch."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    PawnLoan,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors.live_risk import live_risk, quiet_midnights
from apps.tenant_apps.loans.selectors.rate_impact import (
    get_loan_coverage,
    projected_positions,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import current_snapshot_filter


def _coverage_matches(reading, directory, result):
    if (
        reading is None
        or directory is None
        or reading.saved_at is not None
        or directory.saved_at is not None
        or directory.ltv != reading.ltv
        or directory.exposure != reading.exposure
        or directory.collateral != reading.collateral
        or directory.ltv_flag != reading.ltv_flag
    ):
        return False
    ratio = result.collateral.ltv.ltv_ratio
    return (
        reading.recorded_due == result.exposure
        and reading.flags == result.assessment.flags
        and reading.reference_ltv == result.collateral.ltv.allowed_ltv_ratio
        and reading.days_past_due == result.days_past_due
        and reading.performance_class == result.assessment.performance_class
        and reading.ltv == ratio
        and reading.exposure == (result.exposure if ratio is not None else None)
        and reading.collateral
        == (result.collateral.eligible_collateral_value if ratio is not None else None)
    )


def compare_batch(workspace_id, batch, day):
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Comparison requires the matching Workspace.")
    counts = Counter()
    rows, errors = live_risk(batch)
    counts["active"] += len(batch)
    counts["excluded"] += len(errors)
    counts["historical"] += len(batch) - len(rows) - len(errors)
    if not rows:
        return counts, {}
    loans = PawnLoan.objects.filter(workspace_id=workspace_id, pk__in=rows)
    readings, _ = projected_positions(loans, today=day)
    directory = get_loan_coverage(loans, workspace_id=workspace_id, today=day)
    aligned = set()
    for pk, result in rows.items():
        same = _coverage_matches(readings.get(pk), directory.get(pk), result)
        counts["coverage_matched" if same else "coverage_different"] += 1
        if same:
            aligned.add(pk)
    saved = LoanRiskSnapshot.objects.filter(
        current_snapshot_filter(day),
        workspace_id=workspace_id,
        loan_id__in=rows,
    ).defer("source_provenance", "error_message", "explanations")
    counts["no_current_snapshot"] += len(rows) - len(saved)
    matched = {}
    for snapshot in saved:
        result = rows[snapshot.loan_id]
        ratio = result.collateral.ltv.ltv_ratio
        if ratio is not None:
            ratio = ratio.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        assessment = result.assessment
        same = (
            snapshot.exposure == result.exposure
            and snapshot.days_past_due == result.days_past_due
            and snapshot.days_to_maturity == assessment.days_to_maturity
            and snapshot.collateral_value == result.collateral.eligible_collateral_value
            and snapshot.ltv_ratio == ratio
            and snapshot.assessment_fingerprint == assessment.fingerprint
            and snapshot.performance_class == assessment.performance_class
            and snapshot.flags == list(assessment.flags)
            and snapshot.action_hint == assessment.action_hint
            and snapshot.severity == assessment.severity
        )
        counts["matched" if same else "different"] += 1
        if same and snapshot.loan_id in aligned:
            matched[snapshot.loan_id] = result
    quiet = quiet_midnights(matched, day=day)
    return counts, quiet
