"""Worker-only bounded refresh with one committed Workspace context per loan."""

from datetime import timedelta
from django.db import connection
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenant_apps.loans.domain.delinquency import dpd_bucket
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.live_risk import live_risk, safe_midnights
from apps.tenant_apps.loans.selectors.monitoring_comparison import (
    aligned_positions,
    compare_batch,
)
from apps.tenant_apps.loans.selectors.monitoring_policy import LoanRiskAssessmentError

from apps.tenant_apps.loans.selectors.risk_portfolio import (
    rate_only_stale,
    with_open_alerts,
    without_risk_notices,
)
from apps.tenancy.context import current_workspace_id, workspace_context
from .risk_alerts import expected_open_alerts
from .risk_scheduling import next_midnight, scheduled_loan_ids, reconcile_risk_schedule
from .risk_snapshots import (
    RiskSnapshotRefreshError,
    _require_active_workspace,
    reassess_pawn_loans_batch,
    require_current_assessment_date,
)


def reassess_pawn_loans_pass(
    *,
    workspace_id,
    as_of_date,
    batch_size=100,
    reconcile=True,
    defer_quiet=False,
    material=False,
):
    """Select bounded candidates, then claim/recheck each inside its own transaction.

    A claim is the loan row lock, held through calculation and projection writes.
    Crash/rollback releases it and leaves the loan due; no external queue needed.
    This entry point cannot be wrapped in a request or caller transaction.
    """
    if connection.in_atomic_block or current_workspace_id() is not None:
        raise RiskSnapshotRefreshError(
            "Worker pass requires no surrounding transaction or Workspace context."
        )
    workspace_id, batch_size = int(workspace_id), int(batch_size)
    if workspace_id < 1 or not 1 <= batch_size <= 1000:
        raise RiskSnapshotRefreshError(
            "Use a positive Workspace ID and batch size from 1 to 1000."
        )
    if material and defer_quiet:
        raise RiskSnapshotRefreshError("Choose one scheduling mode.")
    require_current_assessment_date(as_of_date)
    with workspace_context(workspace_id):
        _require_active_workspace(workspace_id)
        if reconcile:
            reconcile_risk_schedule(
                workspace_id=workspace_id,
                as_of_date=as_of_date,
                batch_size=batch_size,
                defer_quiet=defer_quiet,
                material=material,
            )
        candidates = scheduled_loan_ids(
            workspace_id=workspace_id, as_of_date=as_of_date, batch_size=batch_size
        )
    result = {"selected": 0, "current": 0, "errors": []}
    if material and candidates:
        with workspace_context(workspace_id):
            screened = _screen_repricing(workspace_id, as_of_date, candidates)
        if screened:
            result["selected"] = result["screened"] = len(screened)
            candidates = [pk for pk in candidates if pk not in screened]
    refreshed = []
    for loan_id in candidates:
        # Another worker may have assessed it, or servicing may have closed it,
        # since selection. The batch service rechecks state/currentness and skips
        # locked loans. Each candidate is attempted at most once in this pass.
        with workspace_context(workspace_id):
            row = reassess_pawn_loans_batch(
                workspace_id=workspace_id,
                as_of_date=as_of_date,
                batch_size=1,
                loan_ids=(loan_id,),
                scheduled_only=True,
            )
        result["selected"] += row["selected"]
        result["current"] += row["current"]
        result["errors"].extend(row["errors"])
        if (defer_quiet or material) and row["current"]:
            refreshed.append(loan_id)
    if refreshed:
        with workspace_context(workspace_id):
            _schedule_deadlines(workspace_id, as_of_date, refreshed, material=material)
    return result


def _claim_workspace(workspace_id):
    # Match quote and policy writer order. Never wait on a competing writer.
    claimed = (
        Company.objects.select_for_update(no_key=True, skip_locked=True)
        .filter(pk=workspace_id, lifecycle_state=Company.LifecycleState.ACTIVE)
        .exists()
    )
    if claimed:
        _require_active_workspace(workspace_id)
    return claimed


def _same_condition(saved, reading, day):
    risk = reading.assessment
    value = reading.collateral.eligible_collateral_value
    return (
        saved.exposure == reading.exposure > 0
        and saved.collateral_value is not None
        and value is not None
        and (saved.collateral_value < saved.exposure) == (value < reading.exposure)
        and reading.collateral.ltv.ltv_ratio is not None
        and saved.policy_identity == risk.policy_identity
        and saved.performance_class == risk.performance_class
        and saved.days_to_maturity is not None
        and saved.days_to_maturity - (day - saved.as_of_date).days
        == risk.days_to_maturity
        and dpd_bucket(saved.days_past_due) == dpd_bucket(reading.days_past_due)
        and saved.flags == list(risk.flags)
        and saved.severity == risk.severity
        and saved.action_hint == risk.action_hint
    )


def _screen_repricing(workspace_id, day, candidates):
    """Resume a proven deadline only. Never publish, clear or redate stale evidence."""
    rows = LoanRiskSnapshot.objects.filter(
        rate_only_stale(),
        workspace_id=workspace_id,
        loan_id__in=candidates,
        loan__state="ACTIVE",
        failure_count=0,
        refresh_due_at__lte=timezone.now(),
        as_of_date__range=(day - timedelta(days=7), day),
    )
    if not rows.exists() or not _claim_workspace(workspace_id):
        return set()
    rows = with_open_alerts(without_risk_notices(rows, workspace_id), workspace_id)
    saved = {
        row.loan_id: row
        for row in rows.select_related("loan")
        .select_for_update(of=("self", "loan"), skip_locked=True)
        .order_by("loan_id")
    }
    if not saved:
        return set()
    try:
        readings, _ = live_risk(tuple(saved))
        unchanged = {
            pk: row
            for pk, row in readings.items()
            if _same_condition(saved[pk], row, day)
        }
        if not unchanged:
            return set()
        scopes = {
            pk: saved[pk].loan.license_id
            for pk in aligned_positions(workspace_id, unchanged, day)
        }
        safe = safe_midnights(unchanged, scopes, day=day)
    except LoanRiskAssessmentError:
        return set()
    # Never extend the old window, even for a newer or longer-lived quote.
    deadlines = [next_midnight(day + timedelta(days=i)) for i in range(8)]
    changed = []
    for pk, nights in safe.items():
        row = saved[pk]
        if not _alerts_match(row):
            continue
        for deadline in deadlines[: nights + 1]:
            if row.source_provenance["material_v1"] == _proof(row, deadline):
                row.refresh_due_at = deadline
                changed.append(row)
                break
    if not changed or timezone.localdate() != day:
        return set()
    LoanRiskSnapshot.objects.filter(workspace_id=workspace_id).bulk_update(
        changed, ["refresh_due_at"]
    )
    return {row.loan_id for row in changed}


def _alerts_match(row):
    return {
        a["kind"]: a["severity"] for a in row.open_conditions
    } == expected_open_alerts(row)


def _proof(row, deadline):
    return {
        "until": deadline.astimezone(connection.timezone).isoformat(),
        "alerts": row.open_conditions,
        "fingerprint": row.assessment_fingerprint,
    }


def _schedule_deadlines(workspace_id, day, refreshed, *, material=False):
    """Optional post-pass. Absent, failed or interrupted work stays daily."""
    if not _claim_workspace(workspace_id):
        return
    rows = (
        LoanRiskSnapshot.objects.select_for_update(skip_locked=True)
        .filter(
            workspace_id=workspace_id,
            loan_id__in=refreshed,
            status="CURRENT",
            as_of_date=day,
            failure_count=0,
            refresh_due_at=next_midnight(day),
        )
        .order_by("pk")
    )
    if material:
        rows = with_open_alerts(without_risk_notices(rows, workspace_id), workspace_id)
    else:
        rows = rows.filter(severity="LOW", flags=[])
    snapshots = {row.loan_id: row for row in rows}
    if not snapshots or timezone.localdate() != day:
        return
    try:
        _, deferrals = compare_batch(
            workspace_id, tuple(snapshots), day, material=material
        )
    except LoanRiskAssessmentError:
        return
    changed = []
    for pk, nights in deferrals.items():
        row = snapshots[pk]
        deadline = next_midnight(day + timedelta(days=min(nights, 7)))
        row.refresh_due_at = deadline
        if material:
            if not _alerts_match(row):
                continue
            row.source_provenance["material_v1"] = _proof(row, deadline)
        else:
            row.source_provenance["quiet_until_v1"] = deadline.astimezone(
                connection.timezone
            ).isoformat()
        changed.append(row)
    if changed and timezone.localdate() == day:
        LoanRiskSnapshot.objects.filter(workspace_id=workspace_id).bulk_update(
            changed, ["refresh_due_at", "source_provenance"]
        )
