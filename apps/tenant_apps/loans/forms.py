from copy import deepcopy
from decimal import Decimal

from django import forms
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_select2 import forms as s2forms

from apps.tenant_apps.loans.domain import (
    STAFF_CREATABLE_PAWN_LOAN_NOTICE_KINDS,
    CollateralMetal,
    LoanProductVersionStatus,
    PawnLoanNoticeChannel,
    PawnLoanNoticeKind,
    PawnLoanRenewalMode,
    RoundingMethod,
)
from apps.tenant_apps.loans.domain.agreed_interest import (
    INTEREST_TERM_FIELDS,
    normalize_agreed_interest_terms,
)
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    LoanProductVersion,
    PawnCollateralItem,
)
from apps.tenant_apps.loans.web.custody_forms import (
    PawnStorageLocationForm,
    PawnStorageTransferForm,
    PawnPhysicalVerificationStartForm,
    PawnPhysicalVerificationObservationForm,
    PawnPhysicalVerificationResolutionForm,
)
from apps.tenant_apps.loans.web.document_forms import (
    LoanDocumentLayoutCreateForm,
    LoanDocumentLayoutDefinitionForm,
    LoanDocumentFlowSettingsForm,
    LoanDocumentFlowBlockForm,
    LoanDocumentOverlaySettingsForm,
    LoanDocumentOverlayLogicalSettingsForm,
    LoanDocumentOverlayBlockForm,
    LoanDocumentAssetUploadForm,
    LoanDocumentAssignmentForm,
    LoanDocumentLayoutPackImportForm,
    LoanDocumentPrintProfileDefinitionForm,
    LoanDocumentPrintProfileCreateForm,
    LoanDocumentPrintProfileAssignmentForm,
)
from apps.tenant_apps.loans.web.economic_forms import (
    PawnEconomicConfigurationForm,
    LoanMonitoringPolicyForm,
    PawnFeePolicyForm,
)
from apps.tenant_apps.loans.web.funding_forms import (
    FundingLoanDraftForm,
    FundingLoanDraftInputsForm,
    FundingLoanCancellationForm,
    FundingLoanActivationForm,
    FundingLoanClosureForm,
    FundingCorrectionForm,
    FundingLoanRepaymentForm,
    FundingCollateralReturnForm,
)
from apps.tenant_apps.loans.web.license_forms import (
    LoanLicenseForm,
    LoanLicenseRenewalForm,
    LoanSeriesSetupForm,
)
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.party.widgets import PartyAutocompleteWidget


class LoanProductVersionDraftForm(forms.ModelForm):
    class Meta:
        model = LoanProductVersion
        fields = (
            "available_from",
            "available_until",
            "repayment_structure",
            "amortisation_method",
            "payment_frequency",
            "minimum_tenor_months",
            "maximum_tenor_months",
            "operational_grace_days",
            "extra_payment_rule",
            "calculation_contract_version",
        )
        widgets = {
            "available_from": forms.DateInput(attrs={"type": "date"}),
            "available_until": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                (
                    "form-select"
                    if isinstance(field.widget, forms.Select)
                    else "form-control"
                ),
            )


class LoanSeriesChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        label = f"{obj.license.license_number} / {obj.pawn_display_name}"
        if not getattr(self, "show_availability", False):
            return label
        from .selectors.series import series_new_loan_status

        status = series_new_loan_status(obj)
        return label if status["running"] else f"{label} — {status['label']}"


class PawnDraftForm(forms.Form):
    ltv_override_ratio = forms.DecimalField(
        max_digits=7,
        decimal_places=6,
        min_value=Decimal("0.000001"),
        max_value=1,
        required=False,
        label=_("Maximum LTV for this loan"),
        help_text=_(
            "Enter 0.90 for 90%. Must exceed the normal policy limit; at most 1.00 (100%)."
        ),
    )
    ltv_override_reason = forms.CharField(
        max_length=500,
        required=False,
        label=_("Reason for this LTV exception"),
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    borrower = forms.ModelChoiceField(
        label=_("Customer"),
        queryset=Party.objects.none(),
        widget=PartyAutocompleteWidget(
            attrs={
                "autofocus": True,
                "data-placeholder": _(
                    "Search by name, party code, phone, relation, or email"
                ),
            },
            select2_options={"width": "100%"},
        ),
    )
    series = LoanSeriesChoiceField(
        label=_("Series (license / register)"),
        help_text=_("Choose the series for the license and loan number."),
        queryset=LoanSeries.objects.none(),
        widget=s2forms.Select2Widget(
            attrs={"data-placeholder": "Search by license number or series"},
        ),
    )
    product_version = forms.ModelChoiceField(
        label=_("Loan product"),
        queryset=LoanProductVersion.objects.none(),
    )
    loan_date = forms.DateField(
        label=_("Loan date"), widget=forms.DateInput(attrs={"type": "date"})
    )
    tenure_months = forms.IntegerField(
        label=_("Tenure (months)"), min_value=1, initial=3
    )

    def __init__(
        self,
        *args,
        workspace,
        instance=None,
        can_override_ltv=False,
        confirm_ltv=False,
        automatic_product=False,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.automatic_product = automatic_product
        self.recorded_terms = False
        self.product_workspace = workspace
        self.fields["borrower"].widget.data_url = reverse(
            "workspace_party:party_autocomplete", args=[workspace.slug]
        )
        self.fields["borrower"].queryset = Party.objects.filter(
            workspace=workspace, status=Party.PartyStatus.ACTIVE
        ).order_by("display_name", "party_code")
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(license__workspace=workspace)
            .select_related("license")
            .prefetch_related("number_sequences")
            .order_by("license__license_number", "code")
        )
        if instance is None:
            from .selectors.series import running_series

            self.fields["series"].queryset = running_series(workspace)
            self.fields["series"].help_text += " Only running series are listed."
        self.fields["product_version"].queryset = (
            LoanProductVersion.objects.filter(
                product__workspace=workspace,
                product__is_active=True,
                status=LoanProductVersionStatus.ACTIVE.value,
            )
            .select_related("product")
            .order_by("product__name", "version")
        )
        if instance is not None:
            self.initial.update(
                {
                    "borrower": instance.borrower_id,
                    "series": instance.series_id,
                    "product_version": instance.product_version_id,
                    "loan_date": instance.loan_date,
                    "tenure_months": instance.tenure_months,
                    "ltv_override_ratio": instance.ltv_override_ratio,
                    "ltv_override_reason": instance.ltv_override_reason,
                }
            )
            self.fields["series"].disabled = instance.loan_number is not None
            self.fields["product_version"].disabled = instance.loan_number is not None
        elif not self.is_bound:
            self._select_single_options()
        if automatic_product:
            del self.fields["product_version"]
            if (
                self.fields["series"]
                .queryset.filter(number_sequences__chronological=True)
                .exists()
            ):
                self.fields["sequence_number"] = forms.IntegerField(
                    label=_("Ticket number"),
                    min_value=1,
                    max_value=9223372036854775807,
                    required=False,
                    help_text=_(
                        "Use the suggested number or enter the numeric part of the ticket."
                    ),
                )
                try:
                    selected = self.fields["series"].clean(self["series"].value())
                    loan_date = self.fields["loan_date"].clean(
                        self["loan_date"].value()
                    )
                except forms.ValidationError:
                    pass
                else:
                    self.recorded_terms = loan_date < timezone.localdate() and any(
                        sequence.chronological and sequence.is_active
                        for sequence in selected.number_sequences.all()
                    )
        for name in ("ltv_override_ratio", "ltv_override_reason"):
            if confirm_ltv:
                del self.fields[name]
            else:
                self.fields[name].disabled = not can_override_ltv
        if confirm_ltv and can_override_ltv and not self.recorded_terms:
            self.fields["confirm_ltv_exception"] = forms.BooleanField(
                label=_("Proceed above the LTV limit"),
                required=False,
                widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
            )
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                (
                    "form-select"
                    if isinstance(field, forms.ModelChoiceField)
                    else "form-control"
                ),
            )

    def clean(self):
        values = super().clean()
        if self.automatic_product and values.get("loan_date"):
            from .services.product_catalog import current_state_product_version

            try:
                values["product_version"] = current_state_product_version(
                    self.product_workspace.pk,
                    (
                        timezone.localdate()
                        if self.recorded_terms
                        else values["loan_date"]
                    ),
                )
            except ValueError as exc:
                self.add_error(None, str(exc))
        if values.get("ltv_override_ratio") is not None and not values.get(
            "ltv_override_reason"
        ):
            self.add_error(
                "ltv_override_reason",
                _("Explain why this loan needs a higher LTV limit."),
            )
        if (
            values.get("ltv_override_reason")
            and values.get("ltv_override_ratio") is None
        ):
            self.add_error(
                "ltv_override_ratio",
                _("Enter the exception limit or clear its reason."),
            )
        return values

    def _select_single_options(self):
        from django.core.exceptions import ValidationError
        from django.db.models import Q
        from django.utils import timezone
        from .services.number_allocation import (
            EarlierTicketGapsOnlyError,
            preview_number,
        )
        from .domain import LoanDocumentKind

        try:
            loan_date = self.fields["loan_date"].clean(
                self.initial.get("loan_date", timezone.localdate())
            )
        except ValidationError:
            return
        series_field = self.fields["series"]
        selected_series = None
        if "series" in self.initial:
            if self.initial["series"] not in series_field.empty_values:
                try:
                    selected_series = series_field.clean(self.initial["series"])
                except ValidationError:
                    self.initial.pop("series")
                    series_field.help_text = _(
                        "The linked series is unavailable. Choose a running series."
                    )
        else:
            candidates = []
            for series in series_field.queryset.filter(
                is_active=True,
                license__is_active=True,
                license__issued_on__lte=loan_date,
                license__expires_on__gte=loan_date,
            ):
                try:
                    preview_number(
                        series=series, document_kind=LoanDocumentKind.PAWN_LOAN
                    )
                except EarlierTicketGapsOnlyError:
                    pass
                except ValueError:
                    continue
                candidates.append(series)
                if len(candidates) > 1:
                    break
            if len(candidates) == 1:
                selected_series = candidates[0]
                self.initial["series"] = selected_series.pk
                series_field.help_text = _(
                    "Selected automatically; check it matches the loan date."
                )
        if not self.automatic_product and "product_version" not in self.initial:
            candidates = list(
                self.fields["product_version"]
                .queryset.filter(
                    Q(available_from__isnull=True) | Q(available_from__lte=loan_date),
                )
                .filter(
                    Q(available_until__isnull=True) | Q(available_until__gte=loan_date),
                )
                .values_list("pk", flat=True)[:2]
            )
            if len(candidates) == 1:
                self.initial["product_version"] = candidates[0]
                self.fields["product_version"].help_text = (
                    "The only product available for this date is selected. Review its terms and tenure."
                )
        if selected_series is not None and "tenure_months" not in self.initial:
            from .services.current_lending_settings import (
                resolve_entry_lending_terms,
            )
            from .services.economic_policies import PawnEconomicPolicyError

            try:
                terms = resolve_entry_lending_terms(
                    workspace_id=selected_series.workspace_id,
                    license_id=selected_series.license_id,
                    series_id=selected_series.pk,
                    as_of_date=loan_date,
                    current_settings=self.automatic_product,
                )
            except PawnEconomicPolicyError:
                return
            if terms["default_tenure_months"]:
                self.initial["tenure_months"] = terms["default_tenure_months"]


class PawnCollateralDraftForm(forms.ModelForm):
    quantity = forms.IntegerField(
        min_value=1,
        max_value=10000,
        initial=1,
        required=False,
        help_text=_(
            "Number of pieces. Weights and amounts below are totals for this row."
        ),
    )
    interest_rate_override = forms.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        required=False,
        label=_("Override monthly interest (%)"),
        help_text=_(
            "Leave blank to use the policy rate shown below. Changing it requires loan approval permission."
        ),
    )
    collateral_item_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    photograph = forms.FileField(
        required=False,
        help_text=_(
            "JPEG or PNG, up to 10 MB. Optional for drafts; your workspace may require a photo before approval."
        ),
    )

    class Meta:
        model = PawnCollateralItem
        fields = (
            "description",
            "quantity",
            "metal",
            "gross_weight",
            "net_weight",
            "purity_percentage",
            "latest_appraised_value",
            "allocated_principal",
            "interest_rate_override",
            "interest_override_reason",
        )

    def __init__(
        self, *args, can_override_interest=True, recorded_terms=False, **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.fields["purity_percentage"].initial = Decimal("75")
        self.fields["interest_override_reason"].label = _(
            "Reason for interest override"
        )
        if recorded_terms:
            self.fields["agreed_monthly_rate"] = forms.DecimalField(
                max_digits=9,
                decimal_places=6,
                min_value=0,
                max_value=100,
                label=_("Agreed monthly interest (%)"),
            )
        if not can_override_interest or recorded_terms:
            for name in ("interest_rate_override", "interest_override_reason"):
                self.fields[name].disabled = True
        for name, label in {
            "description": _("Item description"),
            "metal": _("Metal"),
            "gross_weight": _("Gross weight (g)"),
            "net_weight": _("Net weight (g)"),
            "purity_percentage": _("Purity (%)"),
            "latest_appraised_value": _("Appraised value (INR)"),
            "allocated_principal": _("Principal for this item (INR)"),
            "photograph": _("Item photograph"),
        }.items():
            self.fields[name].label = label
        self.fields["allocated_principal"].required = True
        self.fields["photograph"].widget.attrs.update(
            {
                "class": "form-control js-collateral-photo-input",
                "accept": "image/jpeg,image/png",
                "capture": "environment",
            }
        )
        self.fields["metal"].choices = [
            (item.value, item.name.title())
            for item in CollateralMetal
            if item
            in {CollateralMetal.GOLD, CollateralMetal.SILVER, CollateralMetal.BRONZE}
        ]
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                "form-select" if field is self.fields["metal"] else "form-control",
            )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("quantity") is None and not cleaned.get("collateral_item_id"):
            cleaned["quantity"] = 1
        override = cleaned.get("interest_rate_override")
        reason = (cleaned.get("interest_override_reason") or "").strip()
        if override is not None and not reason:
            self.add_error(
                "interest_override_reason",
                _("Explain why this item needs a different interest rate."),
            )
        if override is None:
            cleaned["interest_override_reason"] = ""
        return cleaned

    def has_changed(self):
        # Default quantity/purity must not turn an untouched optional renewal row
        # into a partially completed item, including older open forms without them.
        if self.is_bound and self.empty_permitted:
            defaults = {
                "quantity": (None, "", "1", 1),
                "purity_percentage": (None, "", "75", "75.0000", 75),
                "metal": (None, "", "GOLD"),
            }
            if all(
                self[name].value() in defaults.get(name, (None, "", False))
                for name in self.fields
            ):
                return False
        return super().has_changed()


class PawnDraftSplitForm(forms.Form):
    split_mode = forms.ChoiceField(
        choices=(
            ("selected", "Move selected collateral to one new loan"),
            ("each", "One loan per collateral"),
        ),
        initial="selected",
        label="How to split",
        widget=forms.RadioSelect,
    )
    collateral_items = forms.ModelMultipleChoiceField(
        queryset=PawnCollateralItem.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text="Selected items move to one new draft. At least one item stays here.",
    )
    retained_collateral = forms.ModelChoiceField(
        queryset=PawnCollateralItem.objects.none(),
        required=False,
        label="Collateral to keep on the original loan",
        help_text="For one loan per collateral: every other entry moves to its own draft. Quantity within an entry stays together.",
    )
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    product_version = forms.ModelChoiceField(
        queryset=LoanProductVersion.objects.none(), label=_("Loan product")
    )
    loan_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    tenure_months = forms.IntegerField(min_value=1, initial=3)

    def __init__(self, *args, workspace, source, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["collateral_items"].queryset = source.collateral_items.order_by(
            "pk"
        )
        completed = None
        # A successful confirmation can be retried after its items have moved.
        # Only identities in that source's persisted split may be accepted.
        if (
            self.is_bound
            and self.data.get("action") == "confirm"
            and self.data.get("fingerprint")
        ):
            completed = source.change_log.filter(
                metadata__draft_split_out__fingerprint=self.data["fingerprint"],
            ).first()
            if completed:
                self.fields["collateral_items"].queryset = (
                    PawnCollateralItem.objects.filter(
                        workspace=workspace,
                        pk__in=completed.metadata["draft_split_out"][
                            "original_collateral_item_ids"
                        ],
                    ).order_by("pk")
                )
        self.fields["retained_collateral"].queryset = self.fields[
            "collateral_items"
        ].queryset

        def item_label(item):
            return (
                f"{item.description} — {item.metal.title()}, {item.net_weight:g} g; "
                f"principal ₹{item.allocated_principal:,.2f}"
            )

        self.fields["collateral_items"].label_from_instance = item_label
        self.fields["retained_collateral"].label_from_instance = item_label
        first = self.fields["retained_collateral"].queryset.first()
        self.initial.setdefault("retained_collateral", first.pk if first else None)
        self.fields["series"].queryset = LoanSeries.objects.filter(
            license__workspace=workspace, is_active=True
        ).select_related("license")
        self.fields["product_version"].queryset = LoanProductVersion.objects.filter(
            product__workspace=workspace,
            product__is_active=True,
            status=LoanProductVersionStatus.ACTIVE.value,
        ).select_related("product")
        if completed:
            details = completed.metadata["draft_split_out"]
            self.fields["series"].queryset = (
                LoanSeries.objects.filter(license__workspace=workspace)
                .filter(Q(is_active=True) | Q(pk=details["series_id"]))
                .select_related("license")
            )
            self.fields["product_version"].queryset = (
                LoanProductVersion.objects.filter(product__workspace=workspace)
                .filter(
                    Q(
                        product__is_active=True,
                        status=LoanProductVersionStatus.ACTIVE.value,
                    )
                    | Q(pk=details["product_version_id"])
                )
                .select_related("product")
            )
        for field in (
            "retained_collateral",
            "series",
            "product_version",
            "loan_date",
            "tenure_months",
        ):
            self.fields[field].widget.attrs.setdefault(
                "class",
                (
                    "form-select"
                    if field in {"series", "product_version"}
                    else "form-control"
                ),
            )

    def clean(self):
        values = super().clean()
        if values.get("split_mode") == "each":
            retained = values.get("retained_collateral")
            if retained is None:
                self.add_error(
                    "retained_collateral",
                    "Choose the collateral to keep on the original loan.",
                )
            else:
                values["collateral_items"] = self.fields[
                    "collateral_items"
                ].queryset.exclude(pk=retained.pk)
                if not values["collateral_items"].exists():
                    self.add_error(
                        "retained_collateral",
                        "Splitting needs at least two collateral entries.",
                    )
        elif "collateral_items" in values:
            selected = values["collateral_items"]
            if not selected:
                self.add_error("collateral_items", "Select collateral to move.")
            elif len(selected) >= self.fields["collateral_items"].queryset.count():
                self.add_error(
                    "collateral_items",
                    "At least one collateral item must remain on the source draft.",
                )
        return values


class PawnCollateralPhotoForm(forms.Form):
    photograph = forms.FileField(help_text="JPEG or PNG, up to 10 MB.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photograph"].widget.attrs.update(
            {
                "class": "form-control js-collateral-photo-input",
                "accept": "image/jpeg,image/png",
                "capture": "environment",
            }
        )


PawnCollateralDraftFormSet = forms.formset_factory(
    PawnCollateralDraftForm,
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=True,
)

PawnAdditionalCollateralFormSet = forms.formset_factory(
    PawnCollateralDraftForm,
    extra=1,
    can_delete=True,
    min_num=0,
    validate_min=False,
)


def collateral_draft_inputs(formset):
    """Convert validated collateral rows for draft and renewal commands."""
    from apps.tenant_apps.loans.services.pawn_drafts import CollateralDraftInput

    return tuple(
        CollateralDraftInput(
            collateral_item_id=row.get("collateral_item_id"),
            description=row["description"],
            quantity=row.get("quantity"),
            interest_rate_override=row.get("interest_rate_override"),
            interest_override_reason=row.get("interest_override_reason", ""),
            metal=row["metal"],
            gross_weight=row["gross_weight"],
            net_weight=row["net_weight"],
            purity_percentage=row["purity_percentage"],
            latest_appraised_value=row.get("latest_appraised_value"),
            allocated_principal=row["allocated_principal"],
            agreed_monthly_rate=row.get("agreed_monthly_rate"),
        )
        for row in formset.cleaned_data
        if row and not row.get("DELETE")
    )


class PawnTransitionReasonForm(forms.Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"})
    )


class PawnSetupTransferForm(forms.Form):
    license = forms.ModelChoiceField(queryset=LoanLicense.objects.none())
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    reason = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        self.fields["series"].queryset = LoanSeries.objects.filter(
            license__workspace=workspace
        ).select_related("license")
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                (
                    "form-select"
                    if isinstance(field, forms.ModelChoiceField)
                    else "form-control"
                ),
            )

    def clean(self):
        cleaned = super().clean()
        license = cleaned.get("license")
        series = cleaned.get("series")
        if license and series and series.license_id != license.pk:
            self.add_error("series", "Series must belong to the selected license.")
        return cleaned


class PawnDisbursalForm(forms.Form):
    effective_date = forms.DateField(
        label=_("Payment date"),
        help_text=_("Enter the date the money was paid to the customer."),
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["effective_date"].widget.attrs["class"] = "form-control"


class PawnImmediateCompletionForm(PawnDisbursalForm):
    confirmed = forms.BooleanField(
        label=_(
            "I reviewed this agreement and have paid the borrower the amount shown."
        ),
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class PawnCurrentStateConfirmationForm(forms.Form):
    confirmed = forms.BooleanField(
        label=_("I paid the borrower the net payout shown."),
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    accepted_balance_date = forms.DateField(
        label=_("Balance date"),
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )
    accepted_principal = forms.DecimalField(
        label=_("Principal outstanding (INR)"),
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    initial_interest = forms.DecimalField(
        label=_("Interest outstanding (INR)"),
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    initial_fees = forms.DecimalField(
        label=_("Fees outstanding (INR)"),
        min_value=0,
        max_digits=18,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    advance_interest_deducted = forms.DecimalField(
        label=_("Advance interest deducted (INR)"),
        min_value=0,
        max_digits=20,
        decimal_places=4,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    fees_deducted_at_payout = forms.DecimalField(
        label=_("Fees deducted from proceeds (INR)"),
        min_value=0,
        max_digits=20,
        decimal_places=4,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    historical_net_payout = forms.DecimalField(
        label=_("Actual cash paid at issue (INR)"),
        min_value=Decimal("0.01"),
        max_digits=18,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )

    payout_fields = (
        "advance_interest_deducted",
        "fees_deducted_at_payout",
        "historical_net_payout",
    )
    balance_fields = (
        "accepted_balance_date",
        "accepted_principal",
        "initial_interest",
        "initial_fees",
    )
    calculation_fields = tuple(
        name for name in INTEREST_TERM_FIELDS if name != "rounding_method"
    )

    def __init__(self, *args, recorded_terms=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.recorded_terms = recorded_terms
        if recorded_terms:
            self.fields["confirmed"].label = _(
                "I confirm the original agreement, payout and balance entered above."
            )
            for name in self.calculation_fields:
                if name == "minimum_first_month":
                    field = forms.TypedChoiceField(
                        label=_("Minimum first month"),
                        choices=(("", _("Choose")), ("yes", _("Yes")), ("no", _("No"))),
                        coerce={"yes": True, "no": False}.get,
                        empty_value=None,
                    )
                else:
                    field = deepcopy(PawnEconomicConfigurationForm.base_fields[name])
                    if isinstance(field, forms.ChoiceField):
                        field.choices = [("", _("Choose")), *field.choices]
                field.initial = None
                field.required = False
                self.fields[name] = field
        else:
            for name in self.balance_fields + self.payout_fields:
                del self.fields[name]

    def accepted_balance_controls(self):
        return (self[name] for name in self.balance_fields)

    def calculation_controls(self):
        return (self[name] for name in self.calculation_fields)

    def payout_controls(self):
        return (self[name] for name in self.payout_fields)

    def clean(self):
        data = super().clean()
        historical_fields = (
            "earlier_loan_number",
            "paper_loan_number",
        )
        if not self.recorded_terms:
            historical_fields += (
                self.balance_fields + self.calculation_fields + self.payout_fields
            )
        if self.data.get("numbering_lane") == "earlier" or any(
            self.data.get(field) for field in historical_fields
        ):
            raise forms.ValidationError(
                "Use historical import for existing numbers or opening balances."
            )
        if self.recorded_terms and not self.errors:
            terms = {
                name: data[name]
                for name in self.calculation_fields
                if data.get(name) not in (None, "")
            }
            if terms:
                terms["rounding_method"] = RoundingMethod.PER_ACCRUAL_PERIOD.value
                try:
                    data["agreed_interest_terms"] = normalize_agreed_interest_terms(
                        terms
                    )
                except ValueError as exc:
                    raise forms.ValidationError(str(exc)) from exc
        return data


class PawnRepaymentForm(forms.Form):
    recording_purpose = forms.ChoiceField(
        label=_("Payment entry"),
        required=False,
        choices=(
            ("CURRENT", _("Receive and record now")),
            ("PAPER", _("Record a payment already received")),
        ),
        initial="CURRENT",
    )
    amount = forms.DecimalField(
        label=_("Amount received (INR)"),
        help_text=_(
            "Use Preview allocation to check the split before recording payment."
        ),
        max_digits=18,
        decimal_places=2,
        min_value=0.01,
    )
    received_on = forms.DateField(
        label=_("Actual paper receipt date"),
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        help_text=_(
            "For paper entry only. Interest is calculated at this date using the recorded loan terms."
        ),
    )
    receipt_reference = forms.CharField(
        label=_("Paper receipt or book/page reference"),
        max_length=255,
        required=False,
        help_text=_("Identify this receipt within this loan. A scan is not required."),
    )
    fees_paid = forms.DecimalField(
        label=_("Actual paper payment toward fees"),
        required=False,
        max_digits=18,
        decimal_places=2,
        min_value=0,
        help_text=_(
            "Required if fees are outstanding. Enter the actual fee component, including zero; the remaining receipt pays interest, then principal."
        ),
    )
    received_at = forms.DateTimeField(
        label=_("Actual receipt time, if known"),
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        help_text=_(
            "Required for a receipt on a precise checkpoint's cutover day. Use the actual source time; do not estimate it."
        ),
    )
    confirmed_received = forms.BooleanField(
        label=_(
            "I confirm this total was already received on the stated paper date and have checked the allocation."
        ),
        required=False,
    )
    review_token = forms.CharField(required=False, widget=forms.HiddenInput())
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput())

    def __init__(self, *args, allow_paper=False, collateral_items=(), **kwargs):
        super().__init__(*args, **kwargs)
        if allow_paper and len(collateral_items) > 1:
            for item in collateral_items:
                self.fields[f"item_principal_{item.pk}"] = forms.DecimalField(
                    required=False,
                    max_digits=18,
                    decimal_places=2,
                    min_value=0,
                    label=_("Paper principal applied: %(item)s")
                    % {"item": item.description},
                    help_text=_(
                        "For paper receipts only. Enter principal paid against this item, after interest. Leave blank for an interest-only receipt."
                    ),
                )
        if not allow_paper:
            self.fields["recording_purpose"].choices = (
                ("CURRENT", _("Receive and record now")),
            )
            self.fields["recording_purpose"].widget = forms.HiddenInput()
            for name in (
                "received_on",
                "receipt_reference",
                "fees_paid",
                "received_at",
                "confirmed_received",
                "review_token",
            ):
                self.fields.pop(name)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-check-input"
                if isinstance(field.widget, forms.CheckboxInput)
                else (
                    "form-select"
                    if isinstance(field.widget, forms.Select)
                    else "form-control"
                )
            )

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("recording_purpose") == "PAPER":
            for name in ("received_on", "receipt_reference"):
                if not cleaned.get(name):
                    self.add_error(
                        name, _("This is required when recording a paper payment.")
                    )
        return cleaned

    @property
    def paper_item_split(self):
        values = {
            name.removeprefix("item_principal_"): value
            for name, value in self.cleaned_data.items()
            if name.startswith("item_principal_")
        }
        return (
            {key: str(value or Decimal("0")) for key, value in values.items()}
            if any(value is not None for value in values.values())
            else None
        )

    @property
    def paper_receipt_fields(self):
        return [
            self[name]
            for name in (
                "received_on",
                "receipt_reference",
                "fees_paid",
                "received_at",
                "confirmed_received",
            )
            if name in self.fields
        ]

    @property
    def paper_receipt_open(self):
        return self["recording_purpose"].value() == "PAPER" or any(
            field.errors for field in self.paper_receipt_fields + self.paper_item_fields
        )

    @property
    def paper_item_fields(self):
        return [
            self[name] for name in self.fields if name.startswith("item_principal_")
        ]


class PawnAccrualForm(forms.Form):
    period_number = forms.IntegerField(min_value=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["period_number"].widget.attrs["class"] = "form-control"


class PawnCapitalizationForm(forms.Form):
    through_period_number = forms.IntegerField(min_value=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["through_period_number"].widget.attrs["class"] = "form-control"


class PawnFullReleaseForm(forms.Form):
    settlement_amount = forms.DecimalField(
        label=_("Cash collected (INR)"),
        help_text=_(
            "Enter the actual amount received. Cash plus any authorized interest concession must equal the exact settlement."
        ),
        max_digits=18,
        decimal_places=2,
        min_value=0,
    )
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput())
    interest_concession = forms.DecimalField(
        label=_("Interest lost / concession"),
        required=False,
        max_digits=18,
        decimal_places=2,
        min_value=0,
        initial=0,
        help_text=_(
            "Interest you explicitly agree to forgo. Requires Workspace administration permission."
        ),
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )
    concession_reason = forms.CharField(
        label=_("Reason for interest concession"),
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    confirm_collateral_handoff = forms.BooleanField(
        label=_(
            "I confirm the stated cash amount was collected and every listed "
            "collateral item was physically returned to the customer."
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["settlement_amount"].widget.attrs["class"] = "form-control"
        self.fields["confirm_collateral_handoff"].widget.attrs[
            "class"
        ] = "form-check-input"

    def clean(self):
        data = super().clean()
        concession = data.get("interest_concession") or Decimal("0")
        reason = data.get("concession_reason", "").strip()
        if concession and not reason:
            self.add_error(
                "concession_reason", _("Explain the interest you agree to forgo.")
            )
        elif reason and not concession:
            self.add_error(
                "interest_concession", _("Enter the interest concession amount.")
            )
        return data


class PawnReversalForm(forms.Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
        help_text="This reason becomes immutable correction evidence.",
    )
    confirm_reversal = forms.BooleanField(
        label=(
            "I confirm this is the newest unreversed event and understand that "
            "the correction is compensating evidence, not an edit or deletion."
        ),
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class PawnLoanNoticeForm(forms.Form):
    notice_kind = forms.ChoiceField(
        choices=[
            (kind.value, kind.name.replace("_", " ").title())
            for kind in PawnLoanNoticeKind
            if kind in STAFF_CREATABLE_PAWN_LOAN_NOTICE_KINDS
        ]
    )
    channel = forms.ChoiceField(
        choices=[
            (channel.value, channel.name.title()) for channel in PawnLoanNoticeChannel
        ]
    )
    scheduled_for = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        help_text="Leave blank to send immediately after saving.",
    )
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput())
    confirm_notice_snapshot = forms.BooleanField(
        label=(
            "I confirm the borrower, delivery channel, due amounts, and schedule "
            "shown for this notice."
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["notice_kind"].widget.attrs["class"] = "form-select"
        self.fields["channel"].widget.attrs["class"] = "form-select"
        self.fields["scheduled_for"].widget.attrs["class"] = "form-control"


class PawnAuctionInitiateForm(forms.Form):
    scheduled_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    channel = forms.ChoiceField(
        required=False,
        label="Optional courtesy reminder (separate from statutory postal notice)",
        choices=[("", "No digital reminder")]
        + [(channel.value, channel.name.title()) for channel in PawnLoanNoticeChannel],
    )
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_date"].widget.attrs["class"] = "form-control"
        self.fields["channel"].widget.attrs["class"] = "form-select"


class PawnAuctionCompletionForm(forms.Form):
    recovery_amount = forms.DecimalField(
        max_digits=18, decimal_places=2, min_value=0.01
    )
    buyer_name = forms.CharField(max_length=255)
    buyer_reference = forms.CharField(max_length=120, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class CurrentPawnAuctionSaleForm(PawnAuctionCompletionForm):
    recovery_amount = None
    effective_date = forms.DateField(
        label="Actual sale date", widget=forms.DateInput(attrs={"type": "date"})
    )
    gross_proceeds = forms.DecimalField(
        label="Gross sale proceeds",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    sale_costs = forms.DecimalField(
        label="Permitted sale costs and sale charges",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        initial=0,
    )
    sale_cost_reference = forms.CharField(
        label="Sale-cost evidence reference", max_length=255, required=False
    )
    sale_reference = forms.CharField(
        label="Signed auctioneer sale record reference", max_length=255
    )
    principal_applied = forms.DecimalField(
        label="Principal recovered",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        required=False,
        help_text="If the sale falls short, enter how the net proceeds were applied. Leave these three fields blank for full recovery.",
    )
    interest_applied = forms.DecimalField(
        label="Interest recovered",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    fees_applied = forms.DecimalField(
        label="Loan fees recovered",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        required=False,
    )
    received_on = forms.DateField(
        label="Date net proceeds received",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    received_amount = forms.DecimalField(
        label="Net proceeds received",
        required=False,
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    paid_by = forms.CharField(
        label="Who remitted the proceeds", max_length=255, required=False
    )
    remittance_reference = forms.CharField(
        label="Remittance evidence reference", max_length=255, required=False
    )
    pawnbroker_is_buyer = forms.BooleanField(
        label="The pawnbroker was the buyer", required=False
    )
    confirmed = forms.BooleanField(
        label="I checked the signed auctioneer record, the collateral handover and prescribed charges. If I entered receipt details, I checked those against the remittance evidence."
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("pawnbroker_is_buyer", "confirmed"):
            self.fields[name].widget.attrs["class"] = "form-check-input"


class PawnAuctionRemittanceForm(forms.Form):
    received_on = forms.DateField(
        label="Actual receipt date", widget=forms.DateInput(attrs={"type": "date"})
    )
    received_amount = forms.DecimalField(
        label="Net amount received",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )
    paid_by = forms.CharField(label="Who remitted the proceeds", max_length=255)
    remittance_reference = forms.CharField(
        label="Remittance evidence reference", max_length=255
    )
    confirmed = forms.BooleanField(
        label="I checked the supporting records and confirm these proceeds were received."
    )


class PawnAuctionSurplusForm(forms.Form):
    action = forms.ChoiceField(label="Event")
    occurred_on = forms.DateField(
        label="Actual event date", widget=forms.DateInput(attrs={"type": "date"})
    )
    amount = forms.DecimalField(
        label="Actual amount",
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
        help_text="Enter the full amount for a money order, return, payment or deposit.",
    )
    reference = forms.CharField(max_length=255, label="Evidence reference")
    recipient = forms.CharField(
        max_length=255,
        required=False,
        label="Verified pawn-ticket holder",
        help_text="For a demand or payment to the ticket holder, enter their name.",
    )
    confirmed = forms.BooleanField(
        label="I checked the supporting records and confirm this already happened."
    )
    no_demand_confirmed = forms.BooleanField(
        label="I confirm the surplus is unpaid and no demand was received within six months of the sale.",
        required=False,
    )

    def __init__(self, *args, choices, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["action"].choices = (("", "Choose an event"), *choices)
        self.fields["action"].widget.attrs["class"] = "form-select"
        self.fields["confirmed"].widget.attrs["class"] = "form-check-input"
        if "DEPOSITED" in dict(choices):
            self.fields["no_demand_confirmed"].widget.attrs[
                "class"
            ] = "form-check-input"
        else:
            del self.fields["no_demand_confirmed"]
        for name in ("occurred_on", "amount", "reference", "recipient"):
            self.fields[name].widget.attrs["class"] = "form-control"


class PawnRenewalForm(forms.Form):
    successor_product_version = forms.ModelChoiceField(
        queryset=LoanProductVersion.objects.none(), label="New loan product"
    )
    mode = forms.ChoiceField(
        choices=[
            (PawnLoanRenewalMode.PAY_AND_RENEW.value, "Pay and renew"),
            (PawnLoanRenewalMode.TOP_UP_RENEW.value, "Top-up renewal"),
        ],
        widget=forms.RadioSelect,
        initial=PawnLoanRenewalMode.PAY_AND_RENEW.value,
    )
    principal_paid = forms.DecimalField(
        label="Principal paid now",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        initial=0,
    )
    top_up_amount = forms.DecimalField(
        label="Additional principal paid to borrower",
        max_digits=18,
        decimal_places=2,
        min_value=0,
        initial=0,
    )
    successor_license = forms.ModelChoiceField(queryset=LoanLicense.objects.none())
    successor_series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    tenure_months = forms.IntegerField(min_value=1, max_value=600)
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput())
    preview_fingerprint = forms.CharField(
        max_length=64,
        required=False,
        widget=forms.HiddenInput(),
    )
    confirm_renewal_plan = forms.BooleanField(
        label=(
            "I confirm the source settlement, returned items, retained items, "
            "additional collateral, and successor allocations shown here."
        )
    )

    def __init__(self, *args, workspace, opening=False, **kwargs):
        super().__init__(*args, **kwargs)
        if opening:
            self.fields["successor_product_version"].queryset = (
                LoanProductVersion.objects.filter(
                    product__workspace=workspace,
                    product__is_active=True,
                    status=LoanProductVersionStatus.ACTIVE.value,
                )
            )
        else:
            del self.fields["successor_product_version"]
        self.fields["successor_license"].queryset = LoanLicense.objects.filter(
            workspace=workspace,
            is_active=True,
        ).order_by("name")
        self.fields["successor_series"].queryset = (
            LoanSeries.objects.filter(
                license__workspace=workspace,
                license__is_active=True,
                is_active=True,
            )
            .select_related("license")
            .order_by("license__name", "name")
        )
        for name, field in self.fields.items():
            if isinstance(field, forms.BooleanField):
                field.widget.attrs.setdefault("class", "form-check-input")
            elif name != "mode":
                field.widget.attrs.setdefault(
                    "class",
                    (
                        "form-select"
                        if name in {"successor_license", "successor_series"}
                        else "form-control"
                    ),
                )

    def clean(self):
        cleaned = super().clean()
        license = cleaned.get("successor_license")
        series = cleaned.get("successor_series")
        if license and series and series.license_id != license.pk:
            self.add_error(
                "successor_series",
                "Successor series must belong to the selected license.",
            )
        mode = cleaned.get("mode")
        principal_paid = cleaned.get("principal_paid")
        top_up_amount = cleaned.get("top_up_amount")
        if (
            mode == PawnLoanRenewalMode.PAY_AND_RENEW.value
            and top_up_amount is not None
            and top_up_amount != 0
        ):
            self.add_error("top_up_amount", "Pay and renew cannot include a top-up.")
        if mode == PawnLoanRenewalMode.TOP_UP_RENEW.value:
            if top_up_amount is not None and top_up_amount <= 0:
                self.add_error(
                    "top_up_amount", "Top-up renewal requires a positive amount."
                )
            if principal_paid is not None and principal_paid != 0:
                self.add_error(
                    "principal_paid",
                    "Top-up renewal cannot include a simultaneous principal payment.",
                )
        return cleaned


class PawnRenewalRetainedItemForm(forms.Form):
    collateral_item_id = forms.IntegerField(widget=forms.HiddenInput())
    retain = forms.BooleanField(required=False, initial=True)
    allocated_principal = forms.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal("0.01"),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["retain"].widget.attrs["class"] = "form-check-input"
        self.fields["allocated_principal"].widget.attrs["class"] = "form-control"

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("retain") and cleaned.get("allocated_principal") is None:
            self.add_error(
                "allocated_principal",
                "Retained collateral requires a successor principal allocation.",
            )
        return cleaned


PawnRenewalRetainedItemFormSet = forms.formset_factory(
    PawnRenewalRetainedItemForm,
    extra=0,
)
