"""Small operator forms over existing scoped policy services."""

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.tenant_apps.loans.models import LoanLicense, LoanMonitoringPolicy, LoanSeries
from apps.tenant_apps.loans.services.current_lending_settings import SETTING_FIELDS
from .economic_forms import PawnEconomicConfigurationForm, GroupedPolicyForm
from .lending_rule_fields import lending_rule_field


class BusinessLendingTermsForm(PawnEconomicConfigurationForm):
    # Keep the old wire field for open forms/reviews; new UI has a separate action.
    groups = (
        (
            _("1. Monthly interest and usual tenure"),
            (
                "metals_to_configure",
                "gold_monthly_interest_rate",
                "silver_monthly_interest_rate",
                "bronze_monthly_interest_rate",
                "default_tenure_months",
                "advance_interest_periods",
            ),
        ),
        (
            _("2. Collateral value and lending limit"),
            ("valuation_method", "maximum_ltv_ratio"),
        ),
        (_("3. Applies from"), ("effective_from",)),
        (
            _("Advanced: licence, register or end date"),
            ("license", "series", "effective_until"),
        ),
        (
            _("Advanced: interest calculation and rounding"),
            (
                "interest_method",
                "partial_month_method",
                "partial_month_cutoff_days",
                "partial_month_lower_fraction",
                "capitalization_interval_periods",
                "rounding_method",
                "currency_quantum",
            ),
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["default_entry_purpose"].widget = forms.HiddenInput()


class LendingScopeForm(GroupedPolicyForm, forms.Form):
    license = forms.ModelChoiceField(
        queryset=LoanLicense.objects.none(),
        required=False,
        label="Licence (optional)",
        empty_label="Business default",
    )
    series = forms.ModelChoiceField(
        queryset=LoanSeries.objects.none(),
        required=False,
        label="Register (optional)",
        empty_label="All registers in this scope",
    )
    effective_from = forms.DateField(
        initial=timezone.localdate,
        label="Applies from",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(workspace=workspace)
            .select_related("license")
            .prefetch_related("number_sequences")
        )
        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                (
                    "form-select"
                    if isinstance(field, forms.ChoiceField)
                    else "form-control"
                ),
            )

    def clean(self):
        data = super().clean()
        license, series = data.get("license"), data.get("series")
        if series:
            if license and series.license_id != license.pk:
                self.add_error("series", "Choose a register under this licence.")
            data["license"] = series.license
        return data


class CurrentLendingScopeForm(LendingScopeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["effective_from"]


class CurrentLendingDefaultsForm(forms.Form):
    revision = forms.CharField(widget=forms.HiddenInput)
    common_settings = (
        "gold_monthly_interest_rate",
        "silver_monthly_interest_rate",
        "default_tenure_months",
        "interest_method",
        "valuation_method",
        "maximum_ltv_ratio",
    )
    additional_settings = (
        "bronze_monthly_interest_rate",
        "advance_interest_periods",
        "minimum_first_month",
        "partial_month_method",
        "partial_month_cutoff_days",
        "partial_month_lower_fraction",
        "capitalization_interval_periods",
        "rounding_method",
        "currency_quantum",
    )
    current_help = {
        "gold_monthly_interest_rate": _("Enter 2 for 2% per month."),
        "silver_monthly_interest_rate": _("Enter 2 for 2% per month."),
        "bronze_monthly_interest_rate": _("Enter 2 for 2% per month."),
        "default_tenure_months": _("Suggested tenure for new loans, in months."),
        "maximum_ltv_ratio": _("Enter 0.80 for 80% of the collateral value."),
        "valuation_method": _(
            "Calculate metal value from net weight, purity and the buying price. Choose an appraisal method when staff appraisal is required."
        ),
        "partial_month_method": _("Choose how to charge interest for part of a month."),
    }
    current_labels = {
        "gold_monthly_interest_rate": _("Gold monthly interest (%)"),
        "silver_monthly_interest_rate": _("Silver monthly interest (%)"),
        "bronze_monthly_interest_rate": _("Bronze monthly interest (%)"),
        "default_tenure_months": _("Standard tenure (months)"),
        "maximum_ltv_ratio": _("Standard lending LTV"),
        "valuation_method": _("Lending valuation method"),
        "advance_interest_periods": _("Months of interest collected upfront"),
    }

    def __init__(self, *args, defaults, can_inherit, **kwargs):
        initial = dict(defaults.local_values, revision=defaults.revision)
        if "minimum_first_month" in initial:
            initial["minimum_first_month"] = (
                "yes" if initial["minimum_first_month"] else "no"
            )
        super().__init__(*args, initial=initial, **kwargs)
        if not can_inherit:
            self.fields["interest_basis"] = forms.ChoiceField(
                choices=(
                    ("OUTSTANDING", "Outstanding principal"),
                    ("ORIGINAL", "Original principal"),
                ),
                widget=forms.RadioSelect,
                required=False,
                initial=defaults.local_values.get("interest_basis", "OUTSTANDING"),
            )
        for name in SETTING_FIELDS:
            if name == "minimum_first_month":
                field = forms.TypedChoiceField(
                    label="Minimum first month",
                    choices=(("yes", "Yes"), ("no", "No")),
                    coerce={"yes": True, "no": False}.get,
                    empty_value=None,
                )
            else:
                field = lending_rule_field(name)
            if name == "valuation_method":
                labels = dict(LoanMonitoringPolicy.ValuationBasis.choices)
                field.choices = [(key, labels[key]) for key, _label in field.choices]
            if isinstance(field, forms.ChoiceField):
                empty_label = "Inherit" if can_inherit else "Select a value"
                field.choices = [("", empty_label), *field.choices]
            field.help_text = self.current_help.get(name, field.help_text)
            field.label = self.current_labels.get(name, field.label)
            field.initial = None
            field.required = False
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
            )
            self.fields[name] = field
        if can_inherit:
            self.fields["no_standard_tenure"] = forms.BooleanField(
                label="No suggested tenure",
                required=False,
                initial=(
                    "default_tenure_months" in defaults.local_values
                    and defaults.local_values["default_tenure_months"] is None
                ),
            )

    def clean(self):
        data = super().clean()
        if not data.get("interest_basis"):
            data.pop("interest_basis", None)
        no_standard_tenure = data.pop("no_standard_tenure", False)
        if (
            "no_standard_tenure" in self.fields
            and data.get("default_tenure_months") is None
        ):
            if not no_standard_tenure:
                data.pop("default_tenure_months", None)
        elif no_standard_tenure:
            self.add_error(
                "default_tenure_months",
                "Enter a suggested tenure or select No suggested tenure.",
            )
        return data

    def setting_rows(self, names, defaults):
        for name in names:
            field = self[name]
            value = defaults.values.get(name)
            if isinstance(value, bool):
                value = "Yes" if value else "No"
            elif isinstance(field.field, forms.ChoiceField):
                value = dict(field.field.choices).get(value, value)
            yield {"field": field, "value": value, "source": defaults.sources.get(name)}


class LendingRatesForm(LendingScopeForm):
    def __init__(self, *args, legacy_series_rates=False, **kwargs):
        self.legacy_series_rates = legacy_series_rates
        super().__init__(*args, **kwargs)
        if legacy_series_rates:
            # Already-open forms keep their original fields and signed values.
            del self.fields["license"], self.fields["bronze_monthly_interest_rate"]
            for name in (
                "series",
                "gold_monthly_interest_rate",
                "silver_monthly_interest_rate",
            ):
                self.fields[name].required = True
            self.groups = tuple(
                (title, tuple(name for name in names if name in self.fields))
                for title, names in self.groups
            )

    def clean(self):
        data = super().clean()
        if self.legacy_series_rates:
            data.pop("license", None)
        return data

    gold_monthly_interest_rate = forms.DecimalField(
        required=False,
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        label="Gold monthly interest (%)",
    )
    silver_monthly_interest_rate = forms.DecimalField(
        required=False,
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        label="Silver monthly interest (%)",
    )
    bronze_monthly_interest_rate = forms.DecimalField(
        required=False,
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        label="Bronze monthly interest (%)",
    )
    groups = (
        ("Scope and date", ("license", "series", "effective_from")),
        (
            "Change only these rates; blank metals keep their current rates",
            (
                "gold_monthly_interest_rate",
                "silver_monthly_interest_rate",
                "bronze_monthly_interest_rate",
            ),
        ),
    )


class LendingTermsAmendForm(LendingScopeForm):
    default_tenure_months = forms.IntegerField(
        required=False, min_value=1, max_value=600, label="Standard tenure (months)"
    )
    advance_interest_periods = forms.IntegerField(
        required=False,
        min_value=0,
        max_value=12,
        label="Months of interest collected upfront",
    )
    groups = (
        ("Scope and date", ("license", "series", "effective_from")),
        (
            "Change only these terms; blanks keep the applicable value",
            ("default_tenure_months", "advance_interest_periods"),
        ),
    )


class LoanEntryPreferenceForm(LendingScopeForm):
    purpose = forms.ChoiceField(
        choices=(
            ("DIRECT", "New loan; payout not yet made"),
            ("PAPER", "Record loans whose payout is already completed"),
        ),
        label="New loan entry path",
    )
    groups = (("Workspace default for every new loan", ("purpose",)),)

    def __init__(self, *args, **kwargs):
        initial = dict(kwargs.get("initial") or {})
        initial.update(license=None, series=None, effective_from=timezone.localdate())
        kwargs["initial"] = initial
        super().__init__(*args, **kwargs)
        for name in ("license", "series", "effective_from"):
            self.fields[name].widget = forms.HiddenInput()

    def clean(self):
        data = super().clean()
        data["license"] = None
        data["series"] = None
        return data


class LendingTermsPreviewForm(LendingScopeForm):
    groups = (("View the effective terms", ("license", "series", "effective_from")),)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["effective_from"].label = "View terms as of"
        self.fields["effective_from"].help_text = (
            "Shows the terms for this agreement date. Viewing does not change setup."
        )
