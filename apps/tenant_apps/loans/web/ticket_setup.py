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
    TICKET_READY_MADE_DESIGNS,
    custom_ticket_layout,
    sample_ticket_payload,
    setup_ticket_layout,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.services import LoanDocumentLayoutService
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutRevision,
    LoanDocumentLayoutAssignment,
)
from apps.tenant_apps.loans.services.ticket_setup import (
    attach_ticket_background,
    render_classic_ticket_sample,
)


class TicketSetupForm(forms.Form):
    ready_made_design = forms.ChoiceField(
        label="Ready-made design",
        choices=TICKET_READY_MADE_DESIGNS,
        initial="compact_a5",
        required=False,
    )
    workflow = forms.ChoiceField(
        choices=TICKET_WORKFLOWS,
        widget=forms.HiddenInput,
        initial="ready_made",
        required=False,
    )
    name = forms.CharField(label="Ticket name", max_length=120, initial="Loan ticket")
    preset = forms.ChoiceField(
        label="Paper and copies",
        choices=(
            ("A4_SIDE_BY_SIDE", "A4 landscape - one sheet"),
            ("A5_BOTH_SIMPLEX", "A5 portrait - two sheets"),
        ),
        initial="A4_SIDE_BY_SIDE",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        workflow = self.data.get("workflow") or self.initial.get(
            "workflow", "ready_made"
        )
        design = self.data.get("ready_made_design") or self.initial.get(
            "ready_made_design"
        )
        if workflow != "ready_made":
            self.fields["ready_made_design"].widget = forms.HiddenInput()
        elif design == "classic_a4":
            for name in ("name", "preset"):
                self.fields[name].required = False
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
            )

    def clean_workflow(self):
        return self.cleaned_data.get("workflow") or "ready_made"

    def clean_ready_made_design(self):
        return self.cleaned_data.get("ready_made_design") or "compact_a5"

    def clean(self):
        cleaned = super().clean()
        if (
            cleaned.get("workflow") != "ready_made"
            and cleaned.get("ready_made_design") == "classic_a4"
        ):
            raise forms.ValidationError(
                "Classic A4 is a ready-made design; choose the ready-made workflow to use it."
            )
        return cleaned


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
    if request.POST.get("workflow") == "standard" or (
        request.method == "GET"
        and request.GET.get("workflow", "standard") == "standard"
        and not {"ready_made_design", "preset", "name"}.intersection(request.GET)
    ):
        from .standard_ticket import standard_setup

        return standard_setup(request)
    workflow = request.GET.get("workflow", "ready_made")
    if workflow not in dict(TICKET_WORKFLOWS):
        workflow = "ready_made"
    design = (request.POST if request.method == "POST" else request.GET).get(
        "ready_made_design", "compact_a5"
    )
    if design not in dict(TICKET_READY_MADE_DESIGNS):
        design = "compact_a5"
    preset = "A5_BOTH_SIMPLEX" if workflow == "preprinted" else "A4_SIDE_BY_SIDE"
    form = TicketSetupForm(
        (
            {**request.POST.dict(), "name": "Sample"}
            if request.POST.get("action") in {"sample", "alignment"}
            else (
                request.POST
                if request.method == "POST"
                else (
                    request.GET
                    if "name" in request.GET or "preset" in request.GET
                    else None
                )
            )
        ),
        initial={"workflow": workflow, "preset": preset, "ready_made_design": design},
    )
    if form.is_bound and form.is_valid():
        preset = form.cleaned_data["preset"]
        workflow = form.cleaned_data["workflow"]
        design = form.cleaned_data["ready_made_design"]
        action = request.POST.get("action")
        if action in {"sample", "alignment"}:
            params = {"workflow": workflow, "ready_made_design": design}
            endpoint = "ticket_setup_sample"
            if design != "classic_a4":
                params["preset"] = preset
                if action == "alignment":
                    endpoint = "ticket_alignment"
                    params = {"preset": preset}
            url = reverse(
                f"workspace_loans:{endpoint}",
                kwargs={"workspace_slug": request.workspace.slug},
            )
            return redirect(f"{url}?{urlencode(params)}")
        if request.method == "POST" and action != "preview":
            if workflow == "ready_made" and design == "classic_a4":
                if LoanDocumentLayoutAssignment.objects.filter(
                    workspace=request.loans_workspace,
                    document_type="loan_ticket",
                    is_active=True,
                    revision__state="PUBLISHED",
                ).exists():
                    form.add_error(
                        None,
                        "Custom tickets are already assigned. Review Current ticket settings and their retirement impact before changing them. Classic A4 has not replaced your assignments.",
                    )
                else:
                    messages.success(
                        request,
                        "Classic A4 is already available as your built-in loan ticket. Open an eligible approved loan and choose Print loan ticket. No template or paper settings were changed.",
                    )
                    return redirect(
                        "workspace_loans:document_layout_list",
                        workspace_slug=request.workspace.slug,
                    )
            else:
                return _prepare_ticket_draft(request, form, workflow, preset)
    return render(
        request,
        "loans/setup/documents/ticket_setup.html",
        {
            "form": form,
            "preset": preset,
            "workflow": workflow,
            "ready_made_design": design,
            "classic": workflow == "ready_made" and design == "classic_a4",
        },
    )


def _prepare_ticket_draft(request, form, workflow, preset):
    """Keep both custom workflows and the existing compact draft behavior intact."""
    error = ""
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
            request, "Ticket saved as a draft. Preview and test it before activating."
        )
        params = (
            {"profile": f"preset:{preset}"}
            if workflow == "ready_made"
            else {"workflow": workflow, "paper": preset}
        )
        if request.GET.get("series"):
            params["series"] = request.GET["series"]
        return redirect(url + "?" + urlencode(params))
    except (ValueError, ValidationError) as exc:
        error = str(exc)
    form.add_error(None, error)
    return render(
        request,
        "loans/setup/documents/ticket_setup.html",
        {
            "form": form,
            "preset": preset,
            "workflow": workflow,
            "ready_made_design": form.cleaned_data["ready_made_design"],
            "classic": False,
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
        design = request.GET.get("ready_made_design", "compact_a5")
        if design not in dict(TICKET_READY_MADE_DESIGNS):
            raise ValueError("Choose an available ready-made ticket design.")
        if design == "classic_a4":
            if workflow != "ready_made":
                raise ValueError("Classic A4 requires the ready-made workflow.")
            if any(request.GET.get(key) for key in ("preset", "profile", "loan")):
                raise ValueError(
                    "Classic A4 samples use built-in A4 packaging and fictional data only."
                )
            content = render_classic_ticket_sample(
                workspace_id=request.loans_workspace.pk,
                case=request.GET.get("sample_case", "standard"),
            )
            return _ticket_sample_response(request, content, design)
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
    return _ticket_sample_response(
        request, result.pdf, design if workflow == "ready_made" else workflow
    )


def _ticket_sample_response(request, content, design):
    response = HttpResponse(content, content_type="application/pdf")
    disposition = "attachment" if request.GET.get("download") == "1" else "inline"
    response["Content-Disposition"] = (
        f'{disposition}; filename="loan-ticket-fictional-sample.pdf"'
    )
    response["X-Rokkad-Preview"] = "true"
    response["X-Rokkad-Sample"] = "true"
    response["X-Rokkad-Ticket-Design"] = design
    return response
