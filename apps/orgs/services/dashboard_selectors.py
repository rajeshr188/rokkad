"""Read selectors for workspace dashboard composition."""

from apps.orgs.models import CompanyInvitation


def get_workspace_dashboard_context(*, workspace, access):
    """Compose authorized Workspace administration and setup information."""
    context = {}
    if access.can("team.view"):
        context["team_count"] = workspace.memberships.count()
        context["pending_invitations"] = workspace.invitations.filter(
            status=CompanyInvitation.Status.PENDING,
            accepted=False,
        ).count()
    if access.can("workspace.settings.manage"):
        context["can_manage_setup"] = True

    return context
