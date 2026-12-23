"""One review page and explicit POST for paired ticket activation."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _, gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PrintProfileValidator,
)
from apps.tenant_apps.loans.documents.ticket_setup import (
    TICKET_PAPER_PRESETS,
    TICKET_PREPRINTED_PRESETS,
    TICKET_EXACT_PRESETS,
    TICKET_SAMPLE_CASES,
    ticket_paper_preset,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileRevision,
    LoanSeries,
    PawnLoan,
)
from apps.tenant_apps.loans.services.ticket_template_activation import (
    use_ticket_template,
    use_ticket_template_preset,
)
from apps.tenant_apps.loans.services.ticket_scope_review import (
    assignment_review_key,
    ticket_scope_review,
)


class TicketScopeForm(forms.Form):
    series = forms.ModelChoiceField(
        queryset=LoanSeries.objects.none(),
        required=False,
        label=gettext_lazy("Register"),
        empty_label=gettext_lazy("Workspace default"),
        help_text=gettext_lazy("Choose a register to see what will print."),
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(workspace=workspace)
            .select_related("license")
            .order_by("license__license_number", "code")
        )
        self.fields["series"].widget.attrs["class"] = "form-select"


class TicketTemplateSelectionForm(TicketScopeForm):
    profile = forms.ChoiceField(
        label=gettext_lazy("Paper and copies"), initial="preset:A4_SIDE_BY_SIDE"
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, workspace=workspace, **kwargs)
        self.order_fields(["profile", "series"])
        self.fields["series"].help_text = gettext_lazy(
            "Choose a register to change only that register. Workspace defaults keep existing exceptions."
        )
        self.profile_revisions = (
            LoanDocumentPrintProfileRevision.objects.filter(
                workspace=workspace,
                profile__document_type="loan_ticket",
                state__in=["DRAFT", "PUBLISHED"],
            )
            .select_related("profile")
            .order_by("profile__name", "-version")
        )
        self.fields["profile"].choices = [
            (
                _("Standard paper presets"),
                [(f"preset:{key}", label) for key, label in TICKET_PAPER_PRESETS],
            ),
            (
                _("Custom forms at actual size"),
                [(f"preset:{key}", label) for key, label in TICKET_EXACT_PRESETS],
            ),
            (
                _("Preprinted stationery presets"),
                [(f"preset:{key}", label) for key, label in TICKET_PREPRINTED_PRESETS],
            ),
            (
                _("Saved paper settings"),
                [
                    (
                        str(obj.pk),
                        _("%(name)s — revision %(version)s (%(state)s)")
                        % {
                            "name": obj.profile.name,
                            "version": obj.version,
                            "state": obj.get_state_display(),
                        },
                    )
                    for obj in self.profile_revisions
                ],
            ),
        ]
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-select"

    def clean_profile(self):
        value = self.cleaned_data["profile"]
        if value.startswith("preset:"):
            return value
        try:
            return self.profile_revisions.get(pk=value)
        except LoanDocumentPrintProfileRevision.DoesNotExist as exc:
            raise forms.ValidationError(
                _("The paper settings are no longer available.")
            ) from exc


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def ticket_template_use(request, revision_pk):
    revision = get_object_or_404(
        LoanDocumentLayoutRevision.objects.select_related("layout"),
        pk=revision_pk,
        workspace=request.loans_workspace,
        layout__document_type="loan_ticket",
        state__in=["DRAFT", "PUBLISHED"],
        definition__schema_version__gte=3,
    )
    form = TicketTemplateSelectionForm(
        request.POST if request.method == "POST" else request.GET or None,
        workspace=request.loans_workspace,
    )
    profile_revision = profile = series = None
    profile_value = preset = ""
    if form.is_bound and form.is_valid():
        selection = form.cleaned_data["profile"]
        series = form.cleaned_data["series"]
        try:
            if isinstance(selection, str):
                profile_value = selection
                preset = selection.removeprefix("preset:")
                profile = ticket_paper_preset(preset)
            else:
                profile_revision = selection
                profile_value = str(selection.pk)
                profile = PrintProfileValidator.load(profile_revision.definition)
            ConfigurableDocumentRenderer.assert_print_profile_compatible(
                DocumentLayoutValidator.load(revision.definition), profile
            )
            if request.method == "POST":
                kwargs = dict(
                    workspace=request.loans_workspace,
                    revision=revision,
                    series=series,
                    actor=request.user,
                    request=request,
                    review_key=request.POST.get("review_key", ""),
                    layout_hash=request.POST.get("layout_hash"),
                    profile_hash=request.POST.get("profile_hash"),
                )
                if preset:
                    use_ticket_template_preset(preset=preset, **kwargs)
                else:
                    use_ticket_template(profile_revision=profile_revision, **kwargs)
                messages.success(
                    request,
                    _(
                        "Template and paper settings are now assigned together. Previously issued PDFs are unchanged."
                    ),
                )
                url = reverse(
                    "workspace_loans:document_layout_list",
                    kwargs={"workspace_slug": request.workspace.slug},
                )
                return redirect(url + (f"?series={series.pk}" if series else ""))
        except (ValueError, ValidationError, ObjectDoesNotExist) as exc:
            profile = None
            form.add_error(
                None,
                (
                    str(exc)
                    if not isinstance(exc, ObjectDoesNotExist)
                    else _("The selection is no longer available. Review it again.")
                ),
            )
    surfaces = {
        "ORIGINAL_FRONT": _("Original"),
        "DUPLICATE_FRONT": _("Duplicate"),
        "ORIGINAL_TERMS": _("Original reverse: terms"),
        "DUPLICATE_D3": _("Duplicate reverse: D3"),
    }
    flip = {
        "LONG_EDGE": _("Flip on long edge"),
        "SHORT_EDGE": _("Flip on short edge"),
        "VERIFY_ON_PRINTER": _("Verify on the physical printer"),
        "NOT_APPLICABLE": "",
    }
    return render(
        request,
        "loans/setup/documents/use_template.html",
        {
            "revision": revision,
            "form": form,
            "editing_selection": request.GET.get("change") == "1",
            "profile_revision": profile_revision,
            "profile": profile,
            "series": series,
            "profile_value": profile_value,
            "review_key": assignment_review_key(
                request.loans_workspace, series, revision, profile_value
            )
            if profile
            else "",
            "preset": preset,
            "sample_cases": TICKET_SAMPLE_CASES,
            "scope_review": (
                ticket_scope_review(
                    workspace=request.loans_workspace,
                    revision=revision,
                    profile=profile,
                    series=series,
                )
                if profile
                else None
            ),
            "approved_loans": (
                PawnLoan.objects.filter(
                    workspace=request.loans_workspace,
                    approval_snapshots__isnull=False,
                )
                .distinct()
                .order_by("-pk")[:20]
                if request.loans_workspace_access.can("data.view")
                else PawnLoan.objects.none()
            ),
            "sheets": (
                [[surfaces[surface] for surface in sheet] for sheet in profile.sheets]
                if profile
                else []
            ),
            "flip_guidance": flip[profile.flip_edge_guidance] if profile else "",
        },
    )
