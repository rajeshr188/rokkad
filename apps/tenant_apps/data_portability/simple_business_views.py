from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from apps.tenant_apps.loans.current_state_rollout import workspace_uses_current_lending

from .access import require_access
from .models import SimpleBusinessWorkbookJob
from .simple_business_forms import SimpleBusinessImportForm
from .simple_business_import import MAX_FILE_BYTES, SimpleBusinessImportConfig
from .simple_business_jobs import queue_workbook, require_workbook_access


def _require_enabled():
    if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED:
        raise Http404("Simple business exchange is not enabled.")


def _owned_jobs(request):
    return SimpleBusinessWorkbookJob.objects.filter(
        workspace=request.workspace,
        requested_by=request.user,
        expires_at__gt=timezone.now(),
    )


def _status_redirect(request, job):
    return redirect(
        "workspace_portability:simple_business_status",
        workspace_slug=request.workspace.slug,
        job_id=job.public_id,
    )


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def exchange(request):
    _require_enabled()
    if not workspace_uses_current_lending(request.workspace):
        raise Http404("Current-state servicing is not enabled for this Workspace.")
    can_import = True
    try:
        require_access(request.workspace.pk, request.user, "commit")
    except PermissionDenied:
        if request.method == "POST":
            raise
        require_access(request.workspace.pk, request.user, "export")
        can_import = False
    form = (
        SimpleBusinessImportForm(
            request.POST if request.method == "POST" else None,
            request.FILES if request.method == "POST" else None,
            workspace=request.workspace,
        )
        if can_import
        else None
    )
    if request.method == "POST" and form.is_valid():
        config = SimpleBusinessImportConfig(
            workspace_id=request.workspace.pk,
            license_id=getattr(form.cleaned_data["license"], "pk", None),
            series_id=getattr(form.cleaned_data["series"], "pk", None),
            product_version_id=getattr(
                form.cleaned_data["product_version"], "pk", None
            ),
            historical=form.cleaned_data["import_mode"] == "historical",
        )
        preview = request.POST.get("action") == "preview"
        try:
            job = queue_workbook(
                workspace_id=request.workspace.pk,
                actor=request.user,
                operation=(
                    SimpleBusinessWorkbookJob.Operation.PREVIEW
                    if preview
                    else SimpleBusinessWorkbookJob.Operation.IMPORT
                ),
                config=config,
                content=form.cleaned_data["file"].read(MAX_FILE_BYTES + 1),
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            return _status_redirect(request, job)
    return render(
        request,
        "data_portability/simple_business_exchange.html",
        {
            "form": form,
            "latest_job": _owned_jobs(request)
            .defer("workbook")
            .order_by("-pk")
            .first(),
        },
    )


@login_required
@never_cache
@require_POST
def export(request):
    _require_enabled()
    try:
        job = queue_workbook(
            workspace_id=request.workspace.pk,
            actor=request.user,
            operation=SimpleBusinessWorkbookJob.Operation.EXPORT,
            form_e_review=request.POST.get("form_e_review") == "1",
        )
    except ValueError as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    return _status_redirect(request, job)


@login_required
@never_cache
@require_GET
def status(request, job_id):
    _require_enabled()
    job = get_object_or_404(_owned_jobs(request).defer("workbook"), public_id=job_id)
    require_workbook_access(request.workspace.pk, request.user, job.operation)
    return render(request, "data_portability/simple_business_status.html", {"job": job})


@login_required
@never_cache
@require_GET
def download(request, job_id):
    _require_enabled()
    job = get_object_or_404(
        _owned_jobs(request),
        public_id=job_id,
        operation=SimpleBusinessWorkbookJob.Operation.EXPORT,
        status=SimpleBusinessWorkbookJob.Status.READY,
    )
    require_workbook_access(
        request.workspace.pk,
        request.user,
        job.operation,
        auction_evidence=job.parameters.get("auction_evidence", False),
        form_e_review=job.parameters.get("form_e_review", False),
    )
    response = HttpResponse(
        bytes(job.workbook),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="rokkad-business-data.xlsx"'
    return response
