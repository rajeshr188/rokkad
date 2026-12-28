"""Derivative due hints; canonical snapshot currentness remains authoritative."""

from datetime import datetime, time, timedelta

from django.db.models import (
    Case,
    DateTimeField,
    Exists,
    F,
    OuterRef,
    Q,
    TextField,
    Value,
    When,
)
from django.db.models.functions import JSONObject
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    LoanRiskSnapshot,
    PawnLoan,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import current_snapshot_filter

RECONCILE_SECONDS = 300
RETRY_MINUTES = (5, 15, 60)


def next_midnight(as_of_date):
    return timezone.make_aware(
        datetime.combine(as_of_date + timedelta(days=1), time.min),
        timezone.get_current_timezone(),
    )


def successful_due_at(as_of_date, next_evidence_at):
    midnight = next_midnight(as_of_date)
    return min(midnight, next_evidence_at) if next_evidence_at else midnight


def failed_due_at(as_of_date, failure_count, now):
    failures = min(max(failure_count, 0) + 1, len(RETRY_MINUTES))
    return failures, min(
        now + timedelta(minutes=RETRY_MINUTES[failures - 1]), next_midnight(as_of_date)
    )


def invalidate_risk_snapshots(queryset, *, message):
    """Keep the source transaction's row-lock fence, including failed snapshots."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Monitoring invalidation requires an active Workspace.")
    now = timezone.now()
    return queryset.filter(workspace_id=workspace_id).update(
        # Repeated writes still take the same row-lock fence; they must not
        # move already queued work behind newer work on every source burst.
        refresh_due_at=Case(
            When(refresh_due_at__lte=now, then=F("refresh_due_at")),
            default=Value(now),
            output_field=DateTimeField(),
        ),
        failure_count=0,
        status=Case(When(status="ERROR", then=Value("ERROR")), default=Value("STALE")),
        error_message=Case(
            When(status="ERROR", then=F("error_message")),
            default=Value(message),
            output_field=TextField(),
        ),
    )


def invalidate_loan_monitoring(
    loan, *, message="Current loan balance changed; refresh monitoring."
):
    return invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(workspace_id=loan.workspace_id, loan=loan),
        message=message,
    )


def scheduled_loan_ids(*, workspace_id, as_of_date, batch_size):
    """Advisory candidates only. The worker claims and rechecks each separately."""
    _require_workspace(workspace_id, as_of_date, batch_size)
    missing = tuple(
        PawnLoan.objects.filter(
            workspace_id=workspace_id,
            state="ACTIVE",
            risk_snapshot__isnull=True,
        )
        .order_by("pk")
        .values_list("pk", flat=True)[:batch_size]
    )
    remaining = batch_size - len(missing)
    if not remaining:
        return missing
    due = (
        LoanRiskSnapshot.objects.filter(
            workspace_id=workspace_id,
            loan__state="ACTIVE",
        )
        .filter(Q(refresh_due_at__lte=timezone.now()) | Q(refresh_due_at__isnull=True))
        .filter(_not_current(workspace_id, as_of_date))
        .order_by(F("refresh_due_at").asc(nulls_first=True), "pk")
    )
    return missing + tuple(due.values_list("loan_id", flat=True)[:remaining])


def reconcile_risk_schedule(*, workspace_id, as_of_date, batch_size, defer_quiet=False):
    """Repair missed/older invalidation hints without bypassing ERROR backoff."""
    _require_workspace(workspace_id, as_of_date, batch_size)
    now = timezone.now()
    rows = (
        LoanRiskSnapshot.objects.filter(
            workspace_id=workspace_id,
            loan__state="ACTIVE",
            refresh_due_at__gt=now,
        )
        .exclude(status="ERROR")
        .filter(_not_current(workspace_id, as_of_date))
        .order_by("pk")
    )
    if defer_quiet:
        # Only the exact deadline saved after parity checks can cross midnight.
        # A changed hint, expired quote, contract change or new alert cancels it.
        intentional = LoanRiskSnapshot.objects.filter(
            current_snapshot_filter(F("as_of_date")),
            workspace_id=workspace_id,
            pk=OuterRef("pk"),
            as_of_date__lt=as_of_date,
            as_of_date__gte=as_of_date - timedelta(days=7),
            failure_count=0,
            flags=[],
            severity="LOW",
            action_hint="NONE",
            source_provenance__contains=JSONObject(quiet_until_v1=F("refresh_due_at")),
        ).exclude(
            loan_id__in=LoanRiskAlert.objects.filter(
                workspace_id=workspace_id, status=LoanRiskAlert.Status.OPEN
            ).values("loan_id")
        )
        rows = rows.filter(~Exists(intentional))
    # Lock only the bounded repair rows. SKIP LOCKED avoids competing refreshes;
    # no writer can install ERROR/backoff between this check and the UPDATE.
    # No loan lock is taken here, so existing loan->snapshot ordering is intact.
    ids = tuple(
        rows.select_for_update(skip_locked=True, of=("self",)).values_list(
            "pk", flat=True
        )[:batch_size]
    )
    return LoanRiskSnapshot.objects.filter(
        workspace_id=workspace_id, pk__in=ids
    ).update(refresh_due_at=now, failure_count=0)


def _require_workspace(workspace_id, as_of_date, batch_size):
    if current_tenant_workspace_id() != workspace_id:
        raise ValueError("Monitoring scheduling requires the matching Workspace.")
    if not 1 <= batch_size <= 1000:
        raise ValueError("Monitoring scheduling requires a batch size from 1 to 1000.")
    from .risk_snapshots import require_current_assessment_date

    require_current_assessment_date(as_of_date)


def _not_current(workspace_id, as_of_date):
    # Positive currentness in a correlated EXISTS handles absent JSON keys
    # conservatively and looks up only this snapshot's unique identity.
    return ~Exists(
        LoanRiskSnapshot.objects.filter(
            current_snapshot_filter(as_of_date),
            workspace_id=workspace_id,
            pk=OuterRef("pk"),
        )
    )
