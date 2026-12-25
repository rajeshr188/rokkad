"""Select commercially writable customer workspaces for automatic monitoring."""

from django.core.exceptions import PermissionDenied

from apps.orgs.models import Company
from apps.subscriptions.access_policy import workspace_activity
from apps.tenancy.context import current_workspace_id


def eligible_workspace_ids():
    if current_workspace_id() is not None:
        raise PermissionDenied("Monitoring discovery requires global worker context.")
    # Company.objects excludes non-active lifecycle states. Recovery-only
    # provisioning is never a reason to schedule automatic loan writes.
    candidates = Company.objects.exclude(slug="public").order_by("pk")
    return tuple(w.pk for w in candidates if workspace_activity(w).can_write)
