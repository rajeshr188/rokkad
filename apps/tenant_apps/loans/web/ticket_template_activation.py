"""One review page and explicit POST for paired ticket activation."""

from urllib.parse import urlencode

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
from apps.tenant_apps.loans.services.ticket_logo import save_ticket_logo, shop_logo
from apps.tenant_apps.loans.services.ticket_template_activation import (
    use_ticket_template,
    use_ticket_template_preset,
)
from apps.tenant_apps.loans.services.ticket_scope_review import (
    assignment_review_key,
    ticket_scope_review,
)


class TicketLogoForm(forms.Form):
    source = forms.ChoiceField(
        label="Logo source",
        choices=(
            ("profile", "Business Profile logo"),
            ("upload", "Ticket-only upload"),
        ),
    )
    upload = forms.FileField(
        label="Replacement image",
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/png,image/jpeg"}),
        help_text="PNG or JPEG up to 5 MB. Select Ticket-only upload above.",
    )
    scope = forms.ChoiceField(
        label="Print on",
        choices=(
            ("BOTH", "Both copies"),
            ("ORIGINAL", "Original only"),
            ("DUPLICATE", "Duplicate only"),
        ),
    )
    width = forms.DecimalField(
        label="Width (mm)", min_value=5, max_value=216, decimal_places=1, required=False
    )
    x = forms.DecimalField(
        label="From left (mm)",
        min_value=0,
        max_value=216,
        decimal_places=1,
        required=False,
    )
    y = forms.DecimalField(
        label="From top (mm)",
        min_value=0,
        max_value=297,
        decimal_places=1,
        required=False,
    )
    confirmed = forms.BooleanField(
        required=False,
        label="I checked for existing branding and space on the selected copies.",
    )

    def __init__(self, *args, current, **kwargs):
        super().__init__(*args, **kwargs)
        if current:
            self.fields["source"].choices = [
                ("keep", "Keep this ticket logo"),
                *self.fields["source"].choices,
                ("off", "Remove from ticket"),
            ]
            self.initial.update(
                source="keep",
                scope=current.copy_scope,
                x=current.x_mm,
                y=current.y_mm,
                width=current.width_mm,
            )
        for field in self.fields.values():
            if isinstance(field, forms.BooleanField):
                continue
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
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
    logo_form = logo = None
    logo_action = request.method == "POST" and request.POST.get("operation") == "logo"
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
            layout = DocumentLayoutValidator.load(revision.definition)
            ConfigurableDocumentRenderer.assert_print_profile_compatible(
                layout, profile
            )
            logo = shop_logo(layout)
            if (
                revision.state == "DRAFT"
                and layout.schema_version == 4
                and layout.layout_mode == "ABSOLUTE_OVERLAY"
            ):
                logo_form = TicketLogoForm(
                    request.POST if logo_action else None,
                    request.FILES if logo_action else None,
                    current=logo,
                    initial=(
                        {} if request.loans_workspace.logo else {"source": "upload"}
                    ),
                )
            if logo_action:
                if not logo_form:
                    raise ValueError("Edit a draft to change its logo.")
                if logo_form.is_valid():
                    try:
                        save_ticket_logo(
                            workspace=request.loans_workspace,
                            revision=revision,
                            actor=request.user,
                            request=request,
                            expected_hash=request.POST.get("layout_hash"),
                            **logo_form.cleaned_data,
                        )
                    except (ValueError, ValidationError) as exc:
                        logo_form.add_error(None, str(exc))
                    except OSError, ObjectDoesNotExist:
                        logo_form.add_error(
                            None, "Image unavailable. Check the source and try again."
                        )
                    else:
                        messages.success(
                            request,
                            _("Draft saved. Check both copies in print preview."),
                        )
                        return redirect(
                            request.path
                            + "?"
                            + urlencode(
                                {
                                    "profile": profile_value,
                                    "series": series.pk if series else "",
                                }
                            )
                        )
            elif request.method == "POST":
                if (
                    logo
                    and profile.stock_mode == "PREPRINTED"
                    and not request.POST.get("logo_on_stock")
                ):
                    raise ValueError(
                        "Check the logo on the preprinted stationery before activating."
                    )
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
            "logo_form": logo_form,
            "logo": logo,
            "logo_action": logo_action,
            "review_key": (
                assignment_review_key(
                    request.loans_workspace, series, revision, profile_value
                )
                if profile
                else ""
            ),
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
