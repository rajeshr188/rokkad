"""Read-only business setup composition; no separate general checklist."""

from django.utils.translation import gettext_lazy as _


def build_business_setup(*, workspace):
    """Resume from persisted lending configuration; GET never creates setup records."""
    from django.urls import reverse
    from apps.tenant_apps.loans.selectors.setup import get_pawn_setup_checklist

    lending = get_pawn_setup_checklist(workspace)
    steps = [
        {
            "key": "business_profile",
            "title": _("Business details"),
            "complete": bool(workspace.name),
            "description": _("Review your business name. Branding is optional."),
            "action_label": _("Review business details"),
            "action_url": reverse(
                "workspace_update", kwargs={"workspace_id": workspace.pk}
            ),
        },
        *lending["steps"],
    ]
    from apps.tenant_apps.loans.services.entry_purpose import (
        new_loan_entry_purpose,
        WorkspaceEntryPathConflict,
    )

    try:
        entry_purpose, entry_error = new_loan_entry_purpose(workspace=workspace), ""
    except WorkspaceEntryPathConflict as exc:
        entry_purpose, entry_error = None, str(exc)
    return {
        "entry_purpose": entry_purpose,
        "entry_error": entry_error,
        **lending,
        "steps": steps,
        "next_step": next((step for step in steps if not step["complete"]), None),
        "completed_count": sum(step["complete"] for step in steps),
        "total_count": len(steps),
        "ready": all(step["complete"] for step in steps),
    }
