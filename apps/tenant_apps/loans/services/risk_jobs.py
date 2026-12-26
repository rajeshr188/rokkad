"""Worker-only bounded refresh with one committed Workspace context per loan."""

from datetime import timedelta
from django.db import connection
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.monitoring_comparison import compare_batch
from apps.tenant_apps.loans.selectors.monitoring_policy import LoanRiskAssessmentError

from apps.tenancy.context import current_workspace_id, workspace_context
from .risk_scheduling import next_midnight, scheduled_loan_ids, reconcile_risk_schedule
from .risk_snapshots import (
    RiskSnapshotRefreshError,
    _require_active_workspace,
    reassess_pawn_loans_batch,
    require_current_assessment_date,
)


def reassess_pawn_loans_pass(
    *, workspace_id, as_of_date, batch_size=100, reconcile=True, defer_quiet=False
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
    require_current_assessment_date(as_of_date)
    with workspace_context(workspace_id):
        _require_active_workspace(workspace_id)
        if reconcile:
            reconcile_risk_schedule(
                workspace_id=workspace_id,
                as_of_date=as_of_date,
                batch_size=batch_size,
                defer_quiet=defer_quiet,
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
        if defer_quiet and row["current"]:
            refreshed.append(loan_id)
    if refreshed:
        with workspace_context(workspace_id):
            _schedule_quiet(workspace_id, as_of_date, refreshed)
    return result


def _schedule_quiet(workspace_id, day, refreshed):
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
    snapshots = {
        row.loan_id: row
        for row in LoanRiskSnapshot.objects.select_for_update(skip_locked=True)
        .filter(
            workspace_id=workspace_id,
            loan_id__in=refreshed,
            status="CURRENT",
            as_of_date=day,
            failure_count=0,
            severity="LOW",
            flags=[],
            refresh_due_at=next_midnight(day),
        )
        .order_by("pk")
    }
    if not snapshots or timezone.localdate() != day:
        return
    try:
        _, quiet = compare_batch(workspace_id, tuple(snapshots), day)
    except LoanRiskAssessmentError:
        return
    changed = []
    for pk, nights in quiet.items():
        row = snapshots[pk]
        deadline = next_midnight(day + timedelta(days=min(nights, 7)))
        row.refresh_due_at = deadline
        row.source_provenance["quiet_until_v1"] = deadline.astimezone(
            connection.timezone
        ).isoformat()
        changed.append(row)
    if changed and timezone.localdate() == day:
        LoanRiskSnapshot.objects.filter(workspace_id=workspace_id).bulk_update(
            changed, ["refresh_due_at", "source_provenance"]
        )
