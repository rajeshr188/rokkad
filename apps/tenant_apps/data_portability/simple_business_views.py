from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled

from .access import require_access
from .simple_business_data import export_simple_business_data
from .simple_business_forms import SimpleBusinessImportForm
from .simple_business_import import (
    MAX_FILE_BYTES,
    SimpleBusinessImportConfig,
    SimpleBusinessImportError,
    apply_simple_business_data,
    preview_historical_business_data,
)


def _require_enabled():
    if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED:
        raise Http404("Simple business exchange is not enabled.")


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def exchange(request):
    _require_enabled()
    if not current_state_lending_enabled(request.workspace):
        raise Http404("Current-state servicing is not enabled for this Workspace.")
    require_access(request.workspace.pk, request.user, "commit")
    form = SimpleBusinessImportForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        workspace=request.workspace,
    )
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["file"]
        content = upload.read(MAX_FILE_BYTES + 1)
        config = SimpleBusinessImportConfig(
            workspace_id=request.workspace.pk,
            license_id=getattr(form.cleaned_data["license"], "pk", None),
            series_id=getattr(form.cleaned_data["series"], "pk", None),
            product_version_id=getattr(
                form.cleaned_data["product_version"], "pk", None
            ),
            historical=form.cleaned_data["import_mode"] == "historical",
        )
        if request.POST.get("action") == "preview":
            try:
                if not config.historical:
                    raise SimpleBusinessImportError(
                        "Choose the historical import purpose to preview a workbook."
                    )
                preview = preview_historical_business_data(
                    content, config=config, actor=request.user
                )
            except SimpleBusinessImportError as exc:
                form.add_error(None, str(exc))
            else:
                return render(
                    request,
                    "data_portability/simple_business_exchange.html",
                    {"form": form, "preview": preview},
                )
            return render(
                request,
                "data_portability/simple_business_exchange.html",
                {"form": form},
            )
        try:
            result = apply_simple_business_data(
                content, config=config, actor=request.user
            )
        except SimpleBusinessImportError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                "Business data imported: "
                + ", ".join(
                    f"{count} {name.lower()}" for name, count in result.counts.items()
                ),
            )
            return redirect(
                "workspace_portability:simple_business_exchange",
                workspace_slug=request.workspace.slug,
            )
    return render(
        request,
        "data_portability/simple_business_exchange.html",
        {"form": form},
    )


@login_required
@never_cache
@require_GET
def export(request):
    _require_enabled()
    require_access(request.workspace.pk, request.user, "export")
    content = export_simple_business_data(workspace_id=request.workspace.pk)
    response = HttpResponse(
        content,
        content_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )
    response["Content-Disposition"] = 'attachment; filename="rokkad-business-data.xlsx"'
    return response
