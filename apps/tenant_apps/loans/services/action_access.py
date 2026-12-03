"""Workspace scope and actor authorization for loan commands."""

from django.core.exceptions import PermissionDenied

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.tenant_apps.loans.models import PawnLoan, current_tenant_workspace_id


def get_scoped_pawn_loan(queryset, loan_id, *, error, missing_workspace):
    """Apply the active Workspace to the caller's read or locking query."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise error(missing_workspace)
    try:
        return queryset.get(pk=loan_id, workspace_id=workspace_id)
    except PawnLoan.DoesNotExist as exc:
        raise error("PawnLoan was not found in the active workspace.") from exc


def require_loan_action(loan, actor, *actions):
    require_workspace_action(loan.workspace, actor, *actions)


def require_workspace_action(workspace, actor, *actions):
    access = resolve_workspace_access(actor=actor, workspace=workspace)
    access.require("data.view")
    for action in actions:
        access.require(action)
    if any(action not in {"data.view", "data.export"} for action in actions):
        from apps.subscriptions.access_policy import require_business_write

        require_business_write(workspace)


def require_setup_administration(workspace_id, actor):
    """Authorize configuration writes in the active Workspace."""
    if workspace_id is None or current_tenant_workspace_id() != workspace_id:
        raise PermissionDenied("Setup requires the matching active workspace.")
    workspace = Company.objects.get(pk=workspace_id)
    resolve_workspace_access(actor=actor, workspace=workspace).require(
        "workspace.settings.manage"
    )
    from apps.subscriptions.access_policy import require_business_write

    require_business_write(workspace)
