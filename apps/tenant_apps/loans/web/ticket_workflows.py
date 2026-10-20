"""Alignment aid and draft-only reuse for ticket printing workflows."""

from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.documents import PrintProfileValidator
from apps.tenant_apps.loans.documents.packs import MAX_PACK_BYTES
from apps.tenant_apps.loans.documents.ticket_alignment import ticket_alignment_pdf
from apps.tenant_apps.loans.documents.ticket_setup import ticket_paper_preset
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileRevision,
)
from apps.tenant_apps.loans.services.ticket_workflow_packs import (
    export_ticket_workflow_pack,
    import_ticket_workflow_pack,
)
from .document_forms import LoanDocumentLayoutPackImportForm
from .ticket_template_activation import TicketTemplateSelectionForm


@loans_setup_required
@never_cache
@require_GET
def ticket_alignment(request):
    try:
        if request.GET.get("profile") and request.GET.get("preset"):
            raise ValueError("Choose one paper profile or preset.")
        if request.GET.get("profile"):
            revision = get_object_or_404(
                LoanDocumentPrintProfileRevision,
                pk=request.GET["profile"],
                workspace=request.loans_workspace,
                profile__document_type="loan_ticket",
                state__in=["DRAFT", "PUBLISHED"],
            )
            profile = PrintProfileValidator.load(revision.definition)
        else:
            profile = ticket_paper_preset(request.GET.get("preset", "A4_SIDE_BY_SIDE"))
        content = ticket_alignment_pdf(profile)
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = 'inline; filename="ticket-printer-alignment.pdf"'
    response["X-Rokkad-Alignment-Test"] = "true"
    return response


@loans_setup_required
@never_cache
@require_GET
def ticket_workflow_export(request, revision_pk):
    revision = get_object_or_404(
        LoanDocumentLayoutRevision,
        pk=revision_pk,
        workspace=request.loans_workspace,
        layout__document_type="loan_ticket",
        state__in=["DRAFT", "PUBLISHED"],
    )
    form = TicketTemplateSelectionForm(request.GET, workspace=request.loans_workspace)
    if not form.is_valid():
        return HttpResponse(
            "Review the template and paper selection before exporting.",
            status=400,
            content_type="text/plain",
        )
    selection = form.cleaned_data["profile"]
    try:
        profile = (
            ticket_paper_preset(selection.removeprefix("preset:"))
            if isinstance(selection, str)
            else PrintProfileValidator.load(selection.definition)
        )
        content = export_ticket_workflow_pack(
            revision=revision, profile=profile, actor=request.user
        )
    except (ValueError, OSError, ValidationError) as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    response = HttpResponse(content, content_type="application/zip")
    response["Content-Disposition"] = (
        'attachment; filename="ticket-printing-workflow.zip"'
    )
    return response


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def ticket_workflow_import(request):
    form = LoanDocumentLayoutPackImportForm(
        request.POST if request.method == "POST" else None, request.FILES or None
    )
    if request.method == "POST" and form.is_valid():
        try:
            revision, paper = import_ticket_workflow_pack(
                workspace=request.loans_workspace,
                content=form.cleaned_data["pack"].read(MAX_PACK_BYTES + 1),
                name=form.cleaned_data["name"] or None,
                actor=request.user,
                request=request,
            )
            messages.success(
                request,
                "Workflow imported as two inactive drafts. Review your business wording, artwork, stationery and signature choices before activation.",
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
    return render(request, "loans/setup/documents/workflow_import.html", {"form": form})
