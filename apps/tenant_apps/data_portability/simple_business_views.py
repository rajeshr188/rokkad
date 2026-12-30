from datetime import timedelta

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.db import IntegrityError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.tenant_apps.loans.current_state_rollout import workspace_uses_current_lending
from apps.subscriptions import entitlements

from .access import require_access
from .copy_file import CopyError, copy_path
from .models import SimpleBusinessWorkbookJob
from .simple_business_forms import SimpleBusinessImportForm
from .simple_business_import import MAX_FILE_BYTES, SimpleBusinessImportConfig
from .simple_business_jobs import (
    confirm_preview,
    queue_copy,
    queue_workbook,
    require_workbook_access,
)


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
    lending = workspace_uses_current_lending(request.workspace)
    jewellery = entitlements.enabled(request.workspace, "jewellery.core")
    if not lending and (not jewellery or request.method == "POST"):
        raise Http404("Current-state servicing is not enabled for this Workspace.")
    can_import = True
    try:
        require_access(request.workspace.pk, request.user, "commit")
    except PermissionDenied:
        if request.method == "POST":
            raise
        require_access(request.workspace.pk, request.user, "export")
        can_import = False
    if request.method == "POST" and request.POST.get("action") == "confirm":
        try:
            job = confirm_preview(
                request.workspace.pk, request.user, request.POST.get("review"), "IMPORT"
            )
        except CopyError, IntegrityError, ValidationError:
            return HttpResponse(
                "Check the latest preview before applying.",
                status=409,
                content_type="text/plain",
            )
        return _status_redirect(request, job)
    form = (
        SimpleBusinessImportForm(
            request.POST if request.method == "POST" else None,
            request.FILES if request.method == "POST" else None,
            workspace=request.workspace,
        )
        if can_import and lending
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
        try:
            job = queue_workbook(
                workspace_id=request.workspace.pk,
                actor=request.user,
                operation=SimpleBusinessWorkbookJob.Operation.PREVIEW,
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
            "can_restore": can_import,
            "lending": lending,
            "jewellery": jewellery,
            "owner": request.workspace.owner_id == request.user.pk,
            "jobs": _owned_jobs(request).defer("workbook").order_by("-pk")[:8],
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
            jewellery_report=request.POST.get("jewellery_report"),
            filters=request.GET,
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
    require_workbook_access(
        request.workspace.pk,
        request.user,
        job.operation,
        jewellery_report=job.parameters.get("jewellery_report"),
    )
    checking = (
        job.operation == job.Operation.EXPORT
        and job.status == job.Status.QUEUED
        and timezone.now() < job.created_at + timedelta(minutes=1)
    )
    if checking and request.headers.get("HX-Trigger") == "export-progress":
        return HttpResponse(status=204)
    return render(
        request,
        "data_portability/simple_business_status.html",
        {"job": job, "checking": checking},
    )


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
        jewellery_report=job.parameters.get("jewellery_report"),
    )
    response = HttpResponse(
        bytes(job.workbook),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="rokkad-business-data.xlsx"'
    if job.parameters.get("jewellery_report"):
        response["Content-Disposition"] = (
            'attachment; filename="jewellery-'
            + job.parameters["jewellery_report"]
            + '.xlsx"'
        )
    return response


@login_required
@never_cache
@sensitive_post_parameters("copy_password")
@require_POST
def business_copy(request, restoring=False):
    _require_enabled()
    operation = request.POST.get("operation")
    if operation not in (("CHECK", "RESTORE") if restoring else ("COPY",)):
        return HttpResponse("Invalid copy request.", status=400)
    try:
        job = queue_copy(
            workspace_id=request.workspace.pk,
            actor=request.user,
            operation=operation,
            password=request.POST.get("copy_password", ""),
            upload=request.FILES.get("copy_file"),
            job_id=request.POST.get("review"),
        )
    except CopyError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    except ValidationError, IntegrityError:
        return HttpResponse(
            "Check the latest Business Data request and try again.",
            status=409,
            content_type="text/plain",
        )
    return _status_redirect(request, job)


@login_required
@never_cache
@require_GET
def download_copy(request, job_id):
    _require_enabled()
    job = get_object_or_404(
        _owned_jobs(request).defer("workbook"),
        public_id=job_id,
        operation=SimpleBusinessWorkbookJob.Operation.COPY,
        status=SimpleBusinessWorkbookJob.Status.READY,
    )
    require_workbook_access(
        request.workspace.pk,
        request.user,
        job.operation,
        jewellery_report=job.parameters.get("jewellery_report"),
    )
    try:
        stream = default_storage.open(copy_path(job), "rb")
    except FileNotFoundError as exc:
        raise Http404("Request another business copy.") from exc
    return FileResponse(
        stream,
        as_attachment=True,
        filename=f"rokkad-{job.created_at:%Y%m%d-%H%M}.rokkad",
        content_type="application/octet-stream",
    )
