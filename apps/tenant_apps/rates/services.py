"""Authorized append-only quote commands. No cache or loan posting side effects."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id

from .models import Rate, RateSource

QUOTE_FIELDS = (
    "metal",
    "currency",
    "purity",
    "buying_rate",
    "selling_rate",
    "effective_at",
)


def _authorize(workspace, actor, permission):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Quote changes require the active Workspace.")
    # Serialize writers while allowing the monitoring worker's foreign-key
    # checks to finish if we are waiting for its assessment row.
    current = Company.all_objects.select_for_update(no_key=True).get(pk=workspace.pk)
    resolve_workspace_access(actor=actor, workspace=current).require(permission)
    from apps.subscriptions.access_policy import require_business_write

    require_business_write(current)
    if current.lifecycle_state != "ACTIVE":
        raise PermissionDenied("Quote changes require an active Workspace.")


@transaction.atomic
def record_quote(*, workspace, actor, values, supersedes_id=None):
    _authorize(workspace, actor, "data.edit" if supersedes_id else "data.create")
    previous = _correctable(workspace, supersedes_id) if supersedes_id else None
    try:
        source = RateSource.objects.get(
            workspace=workspace, pk=values["rate_source"].pk
        )
    except RateSource.DoesNotExist as exc:
        raise ValidationError("Select an existing source in this Workspace.") from exc
    quote = Rate(
        workspace=workspace,
        rate_source=source,
        recorded_by=actor,
        supersedes=previous,
        reason=values.get("reason", "").strip(),
        **{name: values[name] for name in QUOTE_FIELDS},
    )
    quote.full_clean(exclude=("source_snapshot",))
    quote.save()
    return quote


def _correctable(workspace, pk):
    previous = Rate.objects.select_for_update().get(workspace=workspace, pk=pk)
    if previous.is_withdrawal or Rate.objects.filter(supersedes=previous).exists():
        raise ValidationError(
            "This quote has already been corrected or withdrawn. Open its latest record."
        )
    return previous


@transaction.atomic
def withdraw_quote(*, workspace, actor, quote_id, reason):
    _authorize(workspace, actor, "data.delete")
    previous = _correctable(workspace, quote_id)
    quote = Rate(
        workspace=workspace,
        rate_source=previous.rate_source,
        recorded_by=actor,
        supersedes=previous,
        is_withdrawal=True,
        reason=reason.strip(),
        **{name: getattr(previous, name) for name in QUOTE_FIELDS},
    )
    quote.full_clean(
        exclude=("buying_rate", "selling_rate", "purity", "source_snapshot")
    )
    quote.save()
    return quote


@transaction.atomic
def confirm_quote_unchanged(*, workspace, actor, quote_id):
    """Append today's explicit affirmation. The Workspace lock serializes writes."""
    from .facade import COMMODITY_TO_RATE_METAL, get_latest_commodity_valuation_rate

    _authorize(workspace, actor, "data.create")
    try:
        original = Rate.objects.get(workspace=workspace, pk=quote_id)
    except Rate.DoesNotExist as exc:
        raise ValidationError("Select a quote in this Workspace.") from exc
    if (
        original.metal not in COMMODITY_TO_RATE_METAL.values()
        or original.currency != "INR"
        or original.purity != "24k"
    ):
        raise ValidationError(
            "Daily loan-price confirmation requires an INR 100% reference quote for gold, silver or bronze."
        )
    now = timezone.now()
    today = timezone.localdate(now)
    current = get_latest_commodity_valuation_rate(
        commodity_code=original.metal.upper(), as_of=now
    ).rate
    if current and timezone.localdate(current.effective_at) == today:
        if current.pk == original.pk or current.confirmed_from_id == original.pk:
            return current
    if current is None or current.pk != original.pk:
        raise ValidationError(
            "The applicable quote changed. Reload Rates and review its latest price."
        )
    if timezone.localdate(original.effective_at) >= today:
        raise ValidationError(
            "Only an earlier applicable quote can be confirmed for today."
        )
    quote = Rate(
        workspace=workspace,
        rate_source=original.rate_source,
        recorded_by=actor,
        confirmed_from=original,
        effective_at=now,
        reason="Price confirmed unchanged for today.",
        **{
            name: getattr(original, name)
            for name in QUOTE_FIELDS
            if name != "effective_at"
        },
    )
    quote.full_clean(exclude=("source_snapshot",))
    quote.save()
    return quote
