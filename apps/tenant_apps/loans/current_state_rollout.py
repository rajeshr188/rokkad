from django.conf import settings


def current_state_lending_enabled(workspace):
    workspace_slugs = settings.CURRENT_STATE_LENDING_WORKSPACE_SLUGS
    return (
        settings.CURRENT_STATE_LENDING_ENABLED
        and workspace is not None
        and ("*" in workspace_slugs or workspace.slug in workspace_slugs)
    )


def workspace_uses_current_lending(workspace):
    from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

    if workspace is None:
        return False
    return (
        current_state_lending_enabled(workspace)
        or PawnLoanCurrentBalance.objects.filter(
            workspace=workspace, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        ).exists()
    )
