"""A first-ticket path using existing layout and paired-activation services."""

from urllib.parse import urlencode

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentAssetValidator,
    DocumentLayoutValidator,
)
from apps.tenant_apps.loans.documents.ticket_setup import (
    TICKET_PAPER_PRESETS,
    TICKET_WORKFLOWS,
    TICKET_SAMPLE_CASES,
    custom_ticket_layout,
    sample_ticket_payload,
    setup_ticket_layout,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.services import LoanDocumentLayoutService
from apps.tenant_apps.loans.models import LoanDocumentLayoutRevision
from apps.tenant_apps.loans.services.ticket_setup import attach_ticket_background


class TicketSetupForm(forms.Form):
    workflow = forms.ChoiceField(
        choices=TICKET_WORKFLOWS,
        widget=forms.HiddenInput,
        initial="ready_made",
        required=False,
    )
    name = forms.CharField(label="Ticket name", max_length=120, initial="Loan ticket")
    preset = forms.ChoiceField(
        label="Paper and copies",
        choices=TICKET_PAPER_PRESETS,
        initial="A4_SIDE_BY_SIDE",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
            )

    def clean_workflow(self):
        return self.cleaned_data.get("workflow") or "ready_made"


class TicketArtworkForm(forms.Form):
    copy = forms.ChoiceField(
        label="Use this artwork for",
        choices=(
            ("ORIGINAL", "Original"),
            ("DUPLICATE", "Duplicate"),
            ("BOTH", "Both copies"),
        ),
    )
    artwork = forms.FileField(
        label="Blank form or stationery guide",
        help_text="One page per copy. PDF up to 10 MB; PNG/JPEG up to 5 MB.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["copy"].widget.attrs["class"] = "form-select"
        self.fields["artwork"].widget.attrs.update(
            {"class": "form-control", "accept": ".pdf,.png,.jpg,.jpeg"}
        )


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def ticket_setup(request):
    workflow = request.GET.get("workflow", "ready_made")
    if workflow not in dict(TICKET_WORKFLOWS):
        workflow = "ready_made"
    preset = "A5_BOTH_SIMPLEX" if workflow == "preprinted" else "A4_SIDE_BY_SIDE"
    form = TicketSetupForm(
        (
            request.POST
            if request.method == "POST"
            else (
                request.GET
                if "name" in request.GET or "preset" in request.GET
                else None
            )
        ),
        initial={"workflow": workflow, "preset": preset},
    )
    if form.is_bound and form.is_valid():
        preset = form.cleaned_data["preset"]
        workflow = form.cleaned_data["workflow"]
        if request.method == "POST" and request.POST.get("action") != "preview":
            try:
                revision = LoanDocumentLayoutService.create_layout(
                    workspace=request.loans_workspace,
                    document_type="loan_ticket",
                    name=form.cleaned_data["name"],
                    definition=(
                        setup_ticket_layout()
                        if workflow == "ready_made"
                        else custom_ticket_layout()
                    ).canonical_dict(),
                    actor=request.user,
                    request=request,
                )
                destination = (
                    "ticket_template_use"
                    if workflow == "ready_made"
                    else "ticket_setup_customize"
                )
                url = reverse(
                    f"workspace_loans:{destination}",
                    kwargs={
                        "workspace_slug": request.workspace.slug,
                        "revision_pk": revision.pk,
                    },
                )
                messages.info(
                    request,
                    "Ticket saved as a draft. Preview and test it before activating.",
                )
                if workflow == "ready_made":
                    return redirect(
                        url + "?" + urlencode({"profile": f"preset:{preset}"})
                    )
                return redirect(
                    url + "?" + urlencode({"workflow": workflow, "paper": preset})
                )
            except (ValueError, ValidationError) as exc:
                form.add_error(None, str(exc))
    return render(
        request,
        "loans/setup/documents/ticket_setup.html",
        {
            "form": form,
            "preset": preset,
            "workflow": workflow,
        },
    )


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def ticket_setup_customize(request, revision_pk):
    revision = get_object_or_404(
        LoanDocumentLayoutRevision.objects.select_related("layout"),
        pk=revision_pk,
        workspace=request.loans_workspace,
        layout__document_type="loan_ticket",
        definition__schema_version=4,
        state__in=["DRAFT", "PUBLISHED"],
    )
    workflow = (
        "preprinted" if request.GET.get("workflow") == "preprinted" else "own_form"
    )
    paper = request.GET.get(
        "paper", "A5_BOTH_SIMPLEX" if workflow == "preprinted" else "A4_SIDE_BY_SIDE"
    )
    if paper not in dict(TICKET_PAPER_PRESETS):
        paper = "A5_BOTH_SIMPLEX" if workflow == "preprinted" else "A4_SIDE_BY_SIDE"
    preset = f"PREPRINTED_{paper}" if workflow == "preprinted" else f"EXACT_{paper}"
    form = TicketArtworkForm(
        request.POST if request.method == "POST" else None, request.FILES or None
    )
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["artwork"]
        try:
            attach_ticket_background(
                workspace=request.loans_workspace,
                revision=revision,
                copy=form.cleaned_data["copy"],
                content=upload.read(DocumentAssetValidator.MAX_PDF_BYTES + 1),
                filename=upload.name,
                actor=request.user,
            )
            messages.success(
                request,
                "Artwork saved and selected. Review field positions and signature choices in the editor.",
            )
            return redirect(request.get_full_path())
        except (ValueError, ValidationError) as exc:
            form.add_error(None, str(exc))
    try:
        layout = DocumentLayoutValidator.load(revision.definition)
    except ValueError as exc:
        return HttpResponse(str(exc), status=409, content_type="text/plain")
    return render(
        request,
        "loans/setup/documents/ticket_customize.html",
        {
            "revision": revision,
            "workflow": workflow,
            "paper": paper,
            "preset": preset,
            "form": form,
            "sample_cases": TICKET_SAMPLE_CASES,
            "original_artwork": bool(layout.surface_background("ORIGINAL_FRONT")),
            "duplicate_artwork": bool(layout.surface_background("DUPLICATE_FRONT")),
        },
    )


@loans_setup_required
@never_cache
@require_GET
def ticket_setup_sample(request):
    try:
        workflow = request.GET.get("workflow", "ready_made")
        if workflow not in dict(TICKET_WORKFLOWS):
            raise ValueError("Choose an available printing workflow.")
        preset = request.GET.get(
            "preset",
            "A5_BOTH_SIMPLEX" if workflow == "preprinted" else "A4_SIDE_BY_SIDE",
        )
        if workflow == "preprinted" and preset in dict(TICKET_PAPER_PRESETS):
            preset = f"PREPRINTED_{preset}"
        elif workflow == "own_form" and preset in dict(TICKET_PAPER_PRESETS):
            preset = f"EXACT_{preset}"
        profile = ticket_paper_preset(preset)
        result = ConfigurableDocumentRenderer.render_with_print_profile(
            sample_ticket_payload(
                workspace_id=request.loans_workspace.pk,
                case=request.GET.get("sample_case", "standard"),
            ),
            (
                setup_ticket_layout()
                if workflow == "ready_made"
                else custom_ticket_layout()
            ),
            profile,
            preview=True,
        )
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = HttpResponse(result.pdf, content_type="application/pdf")
    disposition = "attachment" if request.GET.get("download") == "1" else "inline"
    response["Content-Disposition"] = (
        f'{disposition}; filename="loan-ticket-fictional-sample.pdf"'
    )
    response["X-Rokkad-Preview"] = "true"
    response["X-Rokkad-Sample"] = "true"
    return response
