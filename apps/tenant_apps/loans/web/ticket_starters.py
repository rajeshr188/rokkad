"""Preview a neutral example, then explicitly copy it as two inactive drafts."""

from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.documents import ConfigurableDocumentRenderer
from apps.tenant_apps.loans.documents.ticket_setup import (
    TICKET_SAMPLE_CASES,
    sample_ticket_payload,
)
from apps.tenant_apps.loans.documents.ticket_starters import (
    TICKET_STARTERS,
    ticket_starter_components,
)
from apps.tenant_apps.loans.services.ticket_starters import (
    create_ticket_from_starter,
    ticket_starter_pack,
)


class TicketStarterForm(forms.Form):
    starter = forms.ChoiceField(
        choices=[(item.key, item.name) for item in TICKET_STARTERS]
    )
    name = forms.CharField(max_length=100, required=False)


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def ticket_starter_library(request):
    form = TicketStarterForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            revision, paper = create_ticket_from_starter(
                workspace=request.loans_workspace,
                key=form.cleaned_data["starter"],
                name=form.cleaned_data["name"] or None,
                actor=request.user,
                request=request,
            )
            messages.success(
                request,
                "Example copied as an editable design and matching paper draft. Open the visual editor to review your business fields and both copies, then test print before activation. Existing printing settings are unchanged.",
            )
            return redirect(
                reverse(
                    "workspace_loans:ticket_template_use",
                    kwargs={
                        "workspace_slug": request.workspace.slug,
                        "revision_pk": revision.pk,
                    },
                )
                + "?"
                + urlencode({"profile": paper.pk})
            )
        except (ValueError, OSError, ValidationError) as exc:
            form.add_error(None, str(exc))
    return render(
        request,
        "loans/setup/documents/starter_library.html",
        {
            "starters": TICKET_STARTERS,
            "form": form,
            "sample_cases": TICKET_SAMPLE_CASES,
        },
    )


@loans_setup_required
@never_cache
@require_GET
def ticket_starter_sample(request, starter_key):
    try:
        if any(key in request.GET for key in ("loan", "profile", "preset")):
            raise ValueError(
                "Example previews use fictional data and their matching paper only."
            )
        layout, profile, assets = ticket_starter_components(
            starter_key, workspace_id=request.loans_workspace.pk
        )
        mode = request.GET.get("mode", "print")
        if mode == "artwork":
            copy = request.GET.get("copy", "ORIGINAL")
            if copy not in {"ORIGINAL", "DUPLICATE"}:
                raise ValueError("Choose Original or Duplicate blank artwork.")
            content = next(
                asset.content
                for asset in assets
                if asset.key == f"starter.{copy.lower()}"
            )
        elif mode in {"design", "print"}:
            content = ConfigurableDocumentRenderer.render_with_print_profile(
                sample_ticket_payload(
                    workspace_id=request.loans_workspace.pk,
                    case=request.GET.get("sample_case", "standard"),
                ),
                layout,
                profile,
                assets=assets,
                preview=True,
                design_preview=mode == "design",
            ).pdf
        else:
            raise ValueError("Choose Print preview, Design preview or blank artwork.")
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{starter_key}-{mode}.pdf"'
    response["X-Rokkad-Sample"] = "true"
    response["X-Rokkad-Preview"] = "true"
    return response


@loans_setup_required
@never_cache
@require_GET
def ticket_starter_download(request, starter_key):
    try:
        content = ticket_starter_pack(
            starter_key, workspace_id=request.loans_workspace.pk
        )
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(content, content_type="application/zip")
    response["Content-Disposition"] = (
        f'attachment; filename="{starter_key}-workflow.zip"'
    )
    return response
