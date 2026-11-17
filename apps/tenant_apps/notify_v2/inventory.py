"""Privacy-bounded aggregate inventory; never returns notification content or identity."""

from django.db.models import Count, Max, Q

from .models import (
    NotificationArtifact,
    NotificationAttemptLog,
    NotificationBatch,
    NotificationEvent,
    NotificationEventType,
    NotificationJob,
    NotificationPolicy,
    NotificationRecipient,
    NotificationTemplate,
    WhatsAppAcceptanceResult,
    WhatsAppAcceptanceRun,
    WhatsAppCloudIntegration,
    WhatsAppCloudWebhookReceipt,
)


def _groups(queryset, *fields, dates=()):
    annotations = {"count": Count("pk")}
    annotations.update({f"latest_{field}": Max(field) for field in dates})
    return list(queryset.values(*fields).annotate(**annotations).order_by(*fields))


def notify_v2_inventory():
    """Return only enums, counts and maximum dates for the active Workspace."""

    return {
        "contract": "notify-v2-aggregate-inventory/1",
        "event_types": _groups(
            NotificationEventType.objects.all(),
            "domain",
            "is_active",
            dates=("created", "modified"),
        ),
        "events": _groups(
            NotificationEvent.objects.all(),
            "event_type__domain",
            dates=("created", "modified"),
        ),
        "policies": _groups(
            NotificationPolicy.objects.all(),
            "event_type__domain",
            "channel",
            "is_active",
            dates=("created", "modified"),
        ),
        "templates": _groups(
            NotificationTemplate.objects.all(),
            "event_type__domain",
            "channel",
            "renderer_type",
            "is_active",
            dates=("created", "modified"),
        ),
        "recipients": NotificationRecipient.objects.aggregate(
            count=Count("pk"),
            active_count=Count("pk", filter=Q(is_active=True)),
            latest_created=Max("created"),
            latest_modified=Max("modified"),
        ),
        "batches": _groups(
            NotificationBatch.objects.all(),
            "event_type__domain",
            "status",
            dates=("created", "modified", "printed_at", "posted_at"),
        ),
        "jobs": _groups(
            NotificationJob.objects.all(),
            "event__event_type__domain",
            "channel",
            "status",
            dates=(
                "created",
                "modified",
                "scheduled_for",
                "sent_at",
                "last_attempt_at",
            ),
        ),
        "attempts": _groups(
            NotificationAttemptLog.objects.all(),
            "job__channel",
            "status_after",
            dates=("created_at",),
        ),
        "artifacts": _groups(
            NotificationArtifact.objects.all(),
            "job__channel",
            "artifact_type",
            dates=("created", "modified"),
        ),
        "whatsapp": {
            "integrations": WhatsAppCloudIntegration.objects.aggregate(
                count=Count("pk"),
                enabled_count=Count("pk", filter=Q(is_enabled=True)),
                latest_modified=Max("modified"),
                latest_identity_check=Max("identity_checked_at"),
                latest_callback_verification=Max("callback_verified_at"),
            ),
            "acceptance_runs": WhatsAppAcceptanceRun.objects.aggregate(
                count=Count("pk"),
                claimed_count=Count("pk", filter=Q(claimed_at__isnull=False)),
                latest_created=Max("created_at"),
                latest_claimed=Max("claimed_at"),
            ),
            "acceptance_results": _groups(
                WhatsAppAcceptanceResult.objects.all(),
                "outcome",
                dates=("created_at",),
            ),
            "receipts": _groups(
                WhatsAppCloudWebhookReceipt.objects.all(),
                "processing_status",
                "external_status",
                dates=("received_at", "last_received_at"),
            ),
        },
    }


def merge_notify_v2_inventories(reports):
    """Merge Workspace reports without exposing a Workspace identifier or cohort."""

    reports = list(reports)
    merged = {
        "contract": "notify-v2-aggregate-inventory/1",
        "workspace_count": len(reports),
    }
    for key in (
        "event_types",
        "events",
        "policies",
        "templates",
        "batches",
        "jobs",
        "attempts",
        "artifacts",
    ):
        merged[key] = _merge_group_rows(report.get(key, ()) for report in reports)
    merged["recipients"] = _merge_summary_rows(
        report.get("recipients", {}) for report in reports
    )
    merged["whatsapp"] = {
        "integrations": _merge_summary_rows(
            report.get("whatsapp", {}).get("integrations", {}) for report in reports
        ),
        "acceptance_runs": _merge_summary_rows(
            report.get("whatsapp", {}).get("acceptance_runs", {}) for report in reports
        ),
        "acceptance_results": _merge_group_rows(
            report.get("whatsapp", {}).get("acceptance_results", ())
            for report in reports
        ),
        "receipts": _merge_group_rows(
            report.get("whatsapp", {}).get("receipts", ()) for report in reports
        ),
    }
    return merged


def _merge_group_rows(row_groups):
    grouped = {}
    for rows in row_groups:
        for row in rows:
            dimensions = tuple(
                sorted(
                    (key, value)
                    for key, value in row.items()
                    if key != "count" and not key.startswith("latest_")
                )
            )
            target = grouped.setdefault(
                dimensions,
                {key: value for key, value in dimensions} | {"count": 0},
            )
            target["count"] += row.get("count", 0)
            for key, value in row.items():
                if key.startswith("latest_") and value is not None:
                    target[key] = max(value, target.get(key) or value)
    return sorted(
        grouped.values(),
        key=lambda row: tuple(
            str(value)
            for key, value in sorted(row.items())
            if key != "count" and not key.startswith("latest_")
        ),
    )


def _merge_summary_rows(rows):
    merged = {}
    for row in rows:
        for key, value in row.items():
            if key.endswith("_count") or key == "count":
                merged[key] = merged.get(key, 0) + (value or 0)
            elif key.startswith("latest_") and value is not None:
                merged[key] = max(value, merged.get(key) or value)
    return merged


__all__ = ["merge_notify_v2_inventories", "notify_v2_inventory"]
