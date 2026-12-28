"""Worker-only bounded refresh with one committed Workspace context per loan."""

from datetime import timedelta
from django.db import connection
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.monitoring_comparison import compare_batch
from apps.tenant_apps.loans.selectors.monitoring_policy import LoanRiskAssessmentError

from apps.tenant_apps.loans.selectors.risk_portfolio import (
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


def _schedule_deadlines(workspace_id, day, refreshed, *, material=False):
    """Optional post-pass. Absent, failed or interrupted work stays daily."""
    # Acquire in writer order. Skip contention with setup, quotes or a
    # concurrent refresh. Source writes invalidate the snapshot in their
    # transaction. Never lock a loan while holding its projection here.
    if (
        not Company.objects.select_for_update(no_key=True, skip_locked=True)
        .filter(pk=workspace_id, lifecycle_state=Company.LifecycleState.ACTIVE)
        .exists()
    ):
        return
    _require_active_workspace(workspace_id)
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
        stamp = deadline.astimezone(connection.timezone).isoformat()
        if material:
            if {
                a["kind"]: a["severity"] for a in row.open_conditions
            } != expected_open_alerts(row):
                continue
            row.source_provenance["material_v1"] = {
                "until": stamp,
                "alerts": row.open_conditions,
                "fingerprint": row.assessment_fingerprint,
            }
        else:
            row.source_provenance["quiet_until_v1"] = stamp
        changed.append(row)
    if changed and timezone.localdate() == day:
        LoanRiskSnapshot.objects.filter(workspace_id=workspace_id).bulk_update(
            changed, ["refresh_due_at", "source_provenance"]
        )
