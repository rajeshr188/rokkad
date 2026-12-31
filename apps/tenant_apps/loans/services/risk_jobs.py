"""Worker-only bounded refresh with one committed Workspace context per loan."""

from collections import defaultdict
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from apps.tenant_apps.loans.domain.delinquency import dpd_bucket
from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    LoanRiskSnapshot,
    PawnLoan,
    PawnLoanNotice,
)
from apps.tenant_apps.loans.selectors.live_risk import live_risk
from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT
from apps.tenant_apps.loans.selectors.monitoring_policy import LoanRiskAssessmentError

from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenancy.checks import check_restricted_runtime_role
from .risk_alerts import expected_open_alerts
from .risk_scheduling import scheduled_loan_ids, reconcile_risk_schedule
from .risk_snapshots import (
    RiskSnapshotRefreshError,
    _pending_loans,
    _publish_review,
    _source_fingerprints,
    _require_active_workspace,
    reassess_pawn_loans_batch,
    require_current_assessment_date,
)


def reassess_pawn_loans_pass(
    *, workspace_id, as_of_date, batch_size=100, reconcile=True, review_portfolio=False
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
    if review_portfolio:
        return _review(workspace_id, as_of_date, batch_size)
    with workspace_context(workspace_id):
        _require_active_workspace(workspace_id)
        if reconcile:
            reconcile_risk_schedule(
                workspace_id=workspace_id,
                as_of_date=as_of_date,
                batch_size=batch_size,
            )
        candidates = scheduled_loan_ids(
            workspace_id=workspace_id, as_of_date=as_of_date, batch_size=batch_size
        )
    return _refresh(workspace_id, as_of_date, candidates, scheduled=True)


def _refresh(workspace_id, as_of_date, candidates, *, scheduled, prepared=None):
    result = {"selected": 0, "current": 0, "errors": []}
    for loan_id in candidates:
        if prepared and loan_id in prepared:
            try:
                with workspace_context(workspace_id):
                    changed = _publish_review(
                        workspace_id, as_of_date, loan_id, prepared[loan_id]
                    )
                if changed is not None:
                    result["selected"] += changed
                    result["current"] += changed
                    continue
            except RiskSnapshotRefreshError as exc:
                result["selected"] += 1
                result["errors"].append({"loan_id": loan_id, "error": str(exc)})
                continue
        with workspace_context(workspace_id):
            row = reassess_pawn_loans_batch(
                workspace_id=workspace_id,
                as_of_date=as_of_date,
                batch_size=1,
                loan_ids=(loan_id,),
                scheduled_only=scheduled,
            )
        result["selected"] += row["selected"]
        result["current"] += row["current"]
        result["errors"].extend(row["errors"])
    return result


def _unchanged(saved, live, alerts):
    """Compare conditions only. Never promote earlier evidence to current."""
    risk = live.assessment
    value = live.collateral.eligible_collateral_value
    if live.collateral.ltv.ltv_ratio is None and saved.ltv_ratio is None:
        # Neither observation can resolve an earlier coverage breach.
        alerts = {k: v for k, v in alerts.items() if k != LoanRiskAlert.Kind.LTV_BREACH}
    return (
        saved.exposure == live.exposure
        and saved.policy_identity == risk.policy_identity
        and saved.performance_class == risk.performance_class
        and saved.severity == risk.severity
        and saved.action_hint == risk.action_hint
        and saved.flags == list(risk.flags)
        and dpd_bucket(saved.days_past_due) == dpd_bucket(live.days_past_due)
        and (saved.ltv_ratio is None) == (live.collateral.ltv.ltv_ratio is None)
        and (
            saved.collateral_value is not None
            and saved.exposure > saved.collateral_value
        )
        == (value is not None and live.exposure > value)
        and expected_open_alerts(saved) == alerts
    )


def _exceptions(workspace_id, day, batch):
    # Only the locked writer may change evidence or resolve an alert.
    rows = list(
        _pending_loans(PawnLoan.objects, workspace_id, day, loan_ids=batch)
        .order_by("pk")
        .values_list(
            "pk",
            "risk_snapshot__pk",
            Q(
                risk_snapshot__status="ERROR",
                risk_snapshot__refresh_due_at__gt=timezone.now(),
            ),
        )
    )
    # A failed assessment still needs attention while waiting for its retry.
    pending = tuple(pk for pk, _, waiting in rows if not waiting)
    deferred = len(rows) - len(pending)
    if not pending:
        return (), deferred, {}
    try:
        live, _ = live_risk(pending)
    except LoanRiskAssessmentError:
        return pending, deferred, {}
    saved = (
        LoanRiskSnapshot.objects.filter(
            workspace_id=workspace_id,
            loan_id__in=live,
            source_provenance__calculation_contract=SNAPSHOT_CONTRACT,
            status__in=("CURRENT", "STALE"),
            as_of_date__lte=day,
        )
        .exclude(
            loan_id__in=PawnLoanNotice.objects.filter(
                workspace_id=workspace_id,
                loan_id__in=live,
                source_risk_alert__isnull=False,
            ).values("loan_id")
        )
        .only(
            "loan_id",
            "status",
            "exposure",
            "collateral_value",
            "ltv_ratio",
            "days_past_due",
            "policy_identity",
            "performance_class",
            "severity",
            "action_hint",
            "flags",
        )
    )
    # Only comparable snapshots consume alert evidence in _unchanged.
    # For a first review this empty IN list avoids the alert query entirely.
    alerts = defaultdict(dict)
    for pk, kind, severity in LoanRiskAlert.objects.filter(
        workspace_id=workspace_id,
        loan_id__in=[row.loan_id for row in saved],
        status="OPEN",
    ).values_list("loan_id", "alert_kind", "severity"):
        alerts[pk][kind] = severity
    # Missing observations have no linked alert. Failed, incompatible and
    # notice-linked rows must still pass through the detailed reader.
    eligible = {pk for pk, snapshot_id, _ in rows if snapshot_id is None}
    eligible.update(row.loan_id for row in saved)
    unchanged = {
        row.loan_id
        for row in saved
        if _unchanged(row, live[row.loan_id], alerts[row.loan_id])
    }
    candidates = tuple(pk for pk in pending if pk not in unchanged)
    # The live metal selector deliberately omits appraisal history. Keep the
    # full evidence reader for loans where that history must be preserved.
    to_save = [pk for pk in candidates if pk in eligible and pk in live]
    before = _source_fingerprints(to_save, workspace_id, day) if to_save else {}
    prepared = {
        pk: (sources, live[pk])
        for pk, sources in before.items()
        if sources.valuation is not None
    }
    return candidates, deferred, prepared


def _review(workspace_id, day, batch_size):
    """One finite keyset scan. No saved cursor or per-loan deadline changes."""
    if check_restricted_runtime_role(None, databases=["default"]):
        raise RiskSnapshotRefreshError(
            "Portfolio review requires a restricted runtime role."
        )
    with workspace_context(workspace_id):
        _require_active_workspace(workspace_id)
        loans = PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE")
        end = loans.order_by("-pk").values_list("pk", flat=True).first() or 0
    result = dict(
        selected=0, current=0, errors=[], reviewed=0, skipped=0, error_count=0
    )
    last = 0
    while last < end:
        # Read each page at one instant so only changed positions need
        # source fingerprints. Release the read before claiming any loan.
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            with workspace_context(workspace_id):
                _require_active_workspace(workspace_id)
                require_current_assessment_date(day)
                batch = tuple(
                    loans.filter(pk__gt=last, pk__lte=end)
                    .order_by("pk")
                    .values_list("pk", flat=True)[:batch_size]
                )
                if not batch:
                    break
                candidates, deferred, prepared = _exceptions(workspace_id, day, batch)
        row = _refresh(
            workspace_id, day, candidates, scheduled=False, prepared=prepared
        )
        result["reviewed"] += len(batch)
        result["skipped"] += deferred + len(candidates) - row["selected"]
        result["selected"] += row["selected"]
        result["current"] += row["current"]
        result["error_count"] += len(row["errors"])
        result["errors"].extend(row["errors"][: batch_size - len(result["errors"])])
        last = batch[-1]
    require_current_assessment_date(day)
    return result
