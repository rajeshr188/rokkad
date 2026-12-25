"""Owner review of one register. GET never persists artwork or assignments."""

from base64 import b64encode
from urllib.parse import urlencode
import fitz

from django import forms
from django.db import transaction
from django.http import Http404
from ..services.standard_ticket import (
    record_overrides,
    undo_key,
    undo_state,
    restore_register,
)
from ..services.ticket_compatibility import lock_ticket_settings
from django.contrib import messages
from django.core import signing
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from ..documents import (
    ConfigurableDocumentRenderer,
    DocumentAssetValidator,
    DocumentLayoutValidator,
)
from ..documents.standard import PAPERS, generate_faces, practice_enabled
from ..documents.ticket_setup import sample_ticket_payload, ticket_paper_preset
from ..models import LoanDocumentLayoutRevision, LoanSeries
from ..services.document_assets import revision_assets
from ..services.standard_ticket import (
    source,
    matching_revision,
    prepare_standard,
    saved_logo,
)
from ..services.ticket_scope_review import ticket_registers, assignment_review_key
from ..services.ticket_template_activation import use_ticket_template_preset


class StandardForm(forms.Form):
    paper = forms.ChoiceField(
        label="Paper and printing",
        choices=PAPERS,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    regional = forms.CharField(
        label="Tamil or regional business name (optional)",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    branding = forms.ChoiceField(
        label="Shop logo", widget=forms.Select(attrs={"class": "form-select"})
    )
    upload = forms.FileField(
        label="Ticket logo · PNG or JPEG, up to 5 MB",
        required=False,
        widget=forms.FileInput(
            attrs={"class": "form-control", "accept": "image/png,image/jpeg"}
        ),
    )

    def __init__(self, *args, workspace, override, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [("none", "No logo")]
        if workspace.logo:
            choices.append(("business", "Use Business Profile logo"))
        if override:
            choices.append(("keep", "Keep current ticket logo"))
        choices.append(("ticket", "Upload a ticket logo"))
        self.fields["branding"].choices = choices

    def clean(self):
        data = super().clean()
        if data.get("branding") == "ticket" and not data.get("upload"):
            self.add_error("upload", "Choose a PNG or JPEG for this ticket.")
        if data.get("branding") != "ticket" and data.get("upload"):
            self.add_error("branding", "Choose Upload a ticket logo to use this file.")
        return data


def review(workspace, series, revision, paper, user):
    return (
        workspace.pk,
        series.pk,
        revision.pk,
        user.pk,
        paper,
        revision.content_hash,
        ticket_paper_preset(paper).content_hash,
        assignment_review_key(workspace, series, revision, "preset:" + paper),
    )


@transaction.atomic
def confirm(request, workspace, series):
    lock_ticket_settings(workspace.pk)
    try:
        values = signing.loads(
            request.POST.get("approval", ""), salt="standard.preview", max_age=3600
        )
    except signing.BadSignature as exc:
        raise ValueError("Preview expired. Review the sample again.") from exc
    revision = get_object_or_404(
        LoanDocumentLayoutRevision,
        workspace=workspace,
        pk=values[2],
        state__in=["DRAFT", "PUBLISHED"],
    )
    if not revision.definition.get("standard") or tuple(values) != review(
        workspace, series, revision, values[4], request.user
    ):
        raise ValueError("Ticket settings changed. Review the sample again.")
    old = record_overrides(workspace, series, request.user)
    use_ticket_template_preset(
        workspace=workspace,
        series=series,
        actor=request.user,
        revision=revision,
        preset=values[4],
        layout_hash=values[5],
        profile_hash=values[6],
        review_key=values[7],
        request=request,
    )
    state = undo_state(workspace, series, revision)
    if values[7] != assignment_review_key(
        workspace, series, revision, "preset:" + values[4]
    ):
        request.session[undo_key(workspace, series)] = {**old, "state": state}
    messages.success(
        request,
        f"Standard printing saved for {series.code}. Earlier tickets keep their original PDF.",
    )
    if request.GET.get("setup_step") == "review":
        return redirect(
            reverse("workspace_slug_settings_setup", args=[workspace.slug])
            + "?"
            + urlencode({"step": "review", "path": request.GET.get("setup_path", "")})
        )
    return redirect(
        reverse("workspace_loans:document_layout_list", args=[workspace.slug])
        + "?"
        + urlencode({"series": series.pk})
    )


def standard_setup(request):
    workspace = request.loans_workspace
    registers = list(
        LoanSeries.objects.filter(
            workspace=workspace, is_active=True, license__is_active=True
        )
        .select_related("license")
        .order_by("code", "pk")
    )
    selected = request.GET.get("series")
    series = (
        next((r for r in registers if str(r.pk) == selected), None)
        if selected
        else next(iter(registers), None)
    )
    context = {"registers": registers, "series": series, "practice": practice_enabled()}
    template = "loans/setup/documents/standard.html"
    if not series:
        if selected:
            context["error"] = "Choose an active register for this business."
        return render(request, template, context)
    current = next(ticket_registers(workspace, [series]))
    active = current["design"]
    saved = active
    previous_id = request.GET.get("previous")
    if previous_id:
        if not previous_id.isdecimal() or len(previous_id) > 18:
            raise Http404
        saved = get_object_or_404(
            LoanDocumentLayoutRevision,
            workspace=workspace,
            pk=previous_id,
            definition__standard__version=1,
        )
        context["saved"] = saved
    previous = saved.definition.get("standard", {}) if saved else {}
    profile = current["paper"]
    paper = (
        "EXACT_" + profile.definition["composition"]
        if active and active.definition.get("standard") and profile
        else PAPERS[0][0]
    )
    keep = previous.get("branding") == "ticket"
    branding = (
        "keep"
        if keep
        else previous.get("branding", "business" if workspace.logo else "none")
    )
    if branding == "business" and not workspace.logo:
        branding = "none"
    initial = dict(
        branding=branding, regional=previous.get("regional", ""), paper=paper
    )
    action = request.POST.get("action")
    form = StandardForm(
        request.POST if action == "review" else None,
        request.FILES or None,
        initial=initial,
        workspace=workspace,
        override=keep,
    )
    context.update(current=current, form=form)
    try:
        if action == "restore":
            restore_register(
                workspace=workspace, series=series, actor=request.user, request=request
            )
            messages.success(
                request, "Previous printing settings restored for " + series.code + "."
            )
            return redirect(
                reverse("workspace_loans:document_layout_list", args=[workspace.slug])
                + "?series="
                + str(series.pk)
            )
        if action == "confirm":
            return confirm(request, workspace, series)
        if request.method == "POST":
            if action != "review" or not form.is_valid():
                return render(request, template, context)
            data = form.cleaned_data
        else:
            data = initial
        branding = data["branding"]
        logo = None
        if branding == "keep":
            logo = saved_logo(saved)
            branding = "ticket"
        elif branding == "ticket":
            logo = data["upload"].read(DocumentAssetValidator.MAX_IMAGE_BYTES + 1)
        paper = data["paper"]
        profile = ticket_paper_preset(paper)
        if action == "review":
            revision = prepare_standard(
                workspace=workspace,
                series=series,
                actor=request.user,
                request=request,
                regional=data["regional"],
                branding=branding,
                logo=logo,
            )
        else:
            shop, meta = source(
                workspace, series.license, data["regional"], branding, logo
            )
            revision = matching_revision(workspace, meta)
            context["changed"] = previous and previous["identity"] != meta["identity"]
        if revision:
            layout = DocumentLayoutValidator.load(revision.definition)
            assets = revision_assets(revision)
        else:
            layout, assets = generate_faces(workspace.pk, shop, meta)
        sample = sample_ticket_payload(workspace_id=workspace.pk, case="tamil")
        pdf = ConfigurableDocumentRenderer.render_with_print_profile(
            sample, layout, profile, assets=assets, preview=True
        ).pdf
        with fitz.open(stream=pdf, filetype="pdf") as doc:
            page = doc[0]
            clip = fitz.Rect(page.rect)
            if profile.paper_size == "A4":
                clip.x1 = clip.width / 2
            context["thumb"] = b64encode(
                page.get_pixmap(clip=clip, matrix=fitz.Matrix(1.6, 1.6)).tobytes("png")
            ).decode()
        context.update(pdf=b64encode(pdf).decode(), paper_label=dict(PAPERS)[paper])
        if action == "review":
            context["approval"] = signing.dumps(
                review(workspace, series, revision, paper, request.user),
                salt="standard.preview",
            )
    except (ValueError, ValidationError) as exc:
        context["error"] = str(exc)
    except OSError, RuntimeError, LoanSeries.DoesNotExist:
        context["error"] = (
            "Could not prepare this ticket. Check the register, artwork and logo, then retry."
        )
    return render(request, template, context)
