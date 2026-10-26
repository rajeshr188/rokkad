"""Bounded subscription first attempts, using native source and dispatch rules."""

from datetime import datetime, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context

from .configuration import template_mapping, transport_blockers
from .controls import ZONE, pilot
from .dispatch import _standalone, dispatch_one
from .intents import TEMPLATE_REVISION
from .models import Delivery
from .reminders import queue_trial_reminder

PURPOSES = (Delivery.Purpose.TRIAL, Delivery.Purpose.PAID, Delivery.Purpose.ENDING)


def process_subscription_queue(*, workspace_id, limit=10):
    """Never reconstruct old confirmations, promote previews or retry attempts."""
    if type(workspace_id) is not int or workspace_id <= 0:
        raise ValidationError("positive_workspace_required")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("bounded_limit_required")
    _standalone()
    if (
        not getattr(settings, "PLATFORM_WHATSAPP_INTENTS_ENABLED", False)
        or transport_blockers()
    ):
        raise ValidationError("subscription_worker_unavailable")
    policy = pilot()
    workspace = Company.all_objects.get(pk=workspace_id)
    purposes = [purpose for purpose in PURPOSES if purpose in policy["purposes"]]
    if (
        not purposes
        or {
            "workspace_id": workspace_id,
            "owner_id": workspace.owner_id,
        }
        not in policy["cohort"]
    ):
        raise ValidationError("outside_named_subscription_pilot")
    for purpose in purposes:
        template_mapping(purpose, TEMPLATE_REVISION)

    now = timezone.now()
    report = {"window_open": False, "reminder_delivery_id": None, "results": []}
    if not time(9) <= now.astimezone(ZONE).time().replace(tzinfo=None) < time(18):
        return report
    report["window_open"] = True
    # Only this current-policy source is scheduled. Confirmation sources must
    # already have committed with a new trial/payment, never a history scan.
    if Delivery.Purpose.ENDING in purposes:
        reminder = queue_trial_reminder(workspace_id=workspace_id)
        report["reminder_delivery_id"] = reminder.pk if reminder else None
    with workspace_context(workspace_id):
        ids = list(
            Delivery.objects.filter(
                workspace_id=workspace_id,
                owner_id=workspace.owner_id,
                purpose__in=purposes,
                capture_only=False,
                redacted_at__isnull=True,
                source_recorded_at__gte=datetime.fromisoformat(policy["starts_at"]),
                expires_at__gt=now,
                attempts__isnull=True,
            )
            .order_by("created_at", "pk")
            .values_list("pk", flat=True)[:limit]
        )
    for delivery_id in ids:
        try:
            status = dispatch_one(
                workspace_id=workspace_id,
                delivery_id=delivery_id,
                first_attempt_only=True,
            )
        except ValidationError:
            # Consent/source changes block this row without preventing another
            # current source in the bounded turn. Never expose private details.
            status = "blocked"
        report["results"].append({"delivery_id": delivery_id, "status": status})
        if status not in {"blocked", "already_attempted", "captured", "redacted"}:
            # Review a bounded stale prefix, but make at most one new attempt
            # per turn. A stale confirmation must not monopolize the worker.
            break
    return report
