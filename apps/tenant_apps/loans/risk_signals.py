from datetime import timedelta

from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenant_apps.rates.models import Rate
from .models import (
    CollateralAppraisal,
    LoanMonitoringPolicy,
    LoanRiskSnapshot,
    ObligationAllocation,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanEvent,
    RepaymentObligation,
    RepaymentScheduleChange,
    RepaymentScheduleVersion,
    current_tenant_workspace_id,
)
from .services.risk_scheduling import invalidate_risk_snapshots, next_midnight

LOAN_SOURCES = (
    PawnLoan,
    PawnLoanEvent,
    RepaymentScheduleVersion,
    RepaymentObligation,
    ObligationAllocation,
    RepaymentScheduleChange,
    PawnCollateralItem,
    CollateralAppraisal,
)


def _loan_id(instance):
    if isinstance(instance, PawnLoan):
        return instance.pk
    if isinstance(instance, CollateralAppraisal):
        return instance.collateral_item.loan_id
    return instance.loan_id


def _mark_loan(sender, instance, **kwargs):
    loan_id = _loan_id(instance)
    # Invalidate inside the source transaction while its RLS context is active.
    invalidate_risk_snapshots(
        LoanRiskSnapshot.objects.filter(
            workspace_id=instance.workspace_id, loan_id=loan_id, loan__state="ACTIVE"
        ),
        message="Source evidence changed; reassessment required.",
    )


for source in LOAN_SOURCES:
    post_save.connect(
        _mark_loan,
        sender=source,
        weak=False,
        dispatch_uid=f"loans-risk-stale-{source.__name__}",
    )


def _advance_later_hints(queryset, day):
    """Keep today's evidence intact and wake before a scheduled change."""
    workspace = current_tenant_workspace_id()
    if workspace is None:
        raise ValueError("Monitoring scheduling requires an active Workspace.")
    deadline = next_midnight(day - timedelta(days=1))
    # Keep the time predicate on the UPDATE target, outside the joined
    # scope subquery. Recheck it after any wait for a concurrent writer.
    LoanRiskSnapshot.objects.filter(
        workspace_id=workspace,
        pk__in=queryset.values("pk"),
        refresh_due_at__gt=deadline,
    ).update(refresh_due_at=deadline)


def _active_snapshots(workspace_id):
    # A first observation can still be invisible to the invalidating UPDATE.
    # Serialize even direct saves with risk_snapshots._lock_for_publication.
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Monitoring invalidation requires the matching Workspace.")
    Company.objects.select_for_update(no_key=True).only("pk").get(pk=workspace_id)
    return LoanRiskSnapshot.objects.filter(
        workspace_id=workspace_id, loan__state="ACTIVE"
    )


@receiver(
    post_save,
    sender=LoanMonitoringPolicy,
    dispatch_uid="loans-risk-stale-monitoring-policy",
)
def _mark_policy_scope(sender, instance, **kwargs):
    queryset = _active_snapshots(instance.workspace_id)
    if instance.license_id:
        queryset = queryset.filter(loan__license_id=instance.license_id)
    # A worker holding yesterday's row can publish today's assessment after
    # its final input check. Include both dates in the same locking UPDATE.
    today = timezone.localdate()
    if instance.effective_from > today:
        _advance_later_hints(queryset, instance.effective_from)
    if instance.effective_from > today or (
        instance.effective_until and instance.effective_until < today
    ):
        queryset = queryset.filter(as_of_date__gte=instance.effective_from)
        if instance.effective_until:
            queryset = queryset.filter(as_of_date__lte=instance.effective_until)
    invalidate_risk_snapshots(
        queryset, message="Monitoring policy changed; reassessment required."
    )


@receiver(post_save, sender=Rate, dispatch_uid="loans-risk-stale-rate")
def _mark_rate_change(sender, instance, **kwargs):
    signatures = {
        signature
        for signature in (
            _rate_signature(instance.supersedes) if instance.supersedes_id else None,
            _rate_signature(instance),
        )
        if signature is not None
    }

    if not signatures:
        return
    scope = Q()
    today = timezone.localdate()
    snapshots = _active_snapshots(instance.workspace_id)
    for metal, effective_date in sorted(signatures):
        affected = Q(loan__collateral_items__metal=metal)
        # Keep the rollover lock even when the visible row predates the rate.
        if effective_date > today:
            _advance_later_hints(snapshots.filter(affected), effective_date)
            affected &= Q(as_of_date__gte=effective_date)
        scope |= affected
    invalidate_risk_snapshots(
        snapshots.filter(scope),
        message="Applicable valuation rate changed; reassessment required.",
    )


def _rate_signature(rate):
    if (
        rate is None
        or rate.currency != Rate.Currency.INR
        or rate.purity != Rate.Purity.K24
    ):
        return None
    metal = {
        Rate.Metal.GOLD: "GOLD",
        Rate.Metal.SILVER: "SILVER",
        Rate.Metal.BRONZE: "BRONZE",
    }.get(rate.metal)
    if metal is None or rate.effective_at is None:
        return None
    return metal, timezone.localtime(rate.effective_at).date()
