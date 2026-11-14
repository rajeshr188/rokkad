"""Retirement notice for the former generic model import/export URLs."""

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseGone
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from apps.orgs.access import resolve_workspace_access
from apps.orgs.tenant_context import resolve_request_workspace
from apps.tenancy.context import current_workspace_id


@login_required
@never_cache
def retired_model_tools(request, *args, **kwargs):
    workspace = resolve_request_workspace(request)
    if workspace is None or current_workspace_id() != workspace.pk:
        raise PermissionDenied("Select the matching Workspace.")
    resolve_workspace_access(actor=request.user, workspace=workspace).require(
        "data.view"
    )
    if request.method not in {"GET", "HEAD"}:
        # Do not inspect POST/FILES, parse a source, or replay it to another route.
        return HttpResponseGone(
            "Model-level import/export is retired. No data was imported or exported. "
            "Open a supported customer or loan workflow to start a new review."
        )
    return render(request, "data_import/retired.html", status=410)
