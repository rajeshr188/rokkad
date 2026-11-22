from django import forms
from django.forms import BaseFormSet, formset_factory
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanProductVersion,
    LoanSeries,
    PawnCollateralItem,
)
from apps.tenant_apps.party.models import Party


class CurrentStateOriginationForm(forms.Form):
    borrower = forms.ModelChoiceField(queryset=Party.objects.none())
    license = forms.ModelChoiceField(queryset=LoanLicense.objects.none())
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    product_version = forms.ModelChoiceField(
        queryset=LoanProductVersion.objects.none(), label="Loan product"
    )
    principal_amount = forms.DecimalField(
        min_value=0.01, max_digits=18, decimal_places=2
    )
    monthly_interest_rate = forms.DecimalField(
        min_value=0,
        max_digits=9,
        decimal_places=6,
        help_text="Monthly percentage rate, for example 2 for 2%.",
    )
    loan_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    tenure_months = forms.IntegerField(min_value=1, max_value=600, initial=3)
    initial_interest = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, initial=0
    )
    initial_fees = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, initial=0
    )

    def __init__(self, *args, workspace, **kwargs):
        kwargs.setdefault("initial", {})
        kwargs["initial"].setdefault("loan_date", timezone.localdate())
        super().__init__(*args, **kwargs)
        self.fields["borrower"].queryset = Party.objects.filter(
            workspace=workspace, status="ACTIVE"
        ).order_by("display_name", "party_code")
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace, is_active=True
        ).order_by("license_number")
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(workspace=workspace, is_active=True)
            .select_related("license")
            .order_by("license_id", "code")
        )
        self.fields["product_version"].queryset = (
            LoanProductVersion.objects.filter(
                product__workspace=workspace, product__is_active=True, status="ACTIVE"
            )
            .select_related("product")
            .order_by("product__code", "version")
        )
        _style(self)

    def clean(self):
        data = super().clean()
        license_ = data.get("license")
        series = data.get("series")
        if license_ and series and series.license_id != license_.pk:
            self.add_error(
                "series", "Choose a series belonging to the selected licence."
            )
        if data.get("loan_date") and data["loan_date"] > timezone.localdate():
            self.add_error("loan_date", "Loan date cannot be in the future.")
        return data


class CurrentStateCollateralForm(forms.Form):
    description = forms.CharField(max_length=255)
    quantity = forms.IntegerField(min_value=1, max_value=10000, initial=1)
    metal = forms.ChoiceField(
        choices=PawnCollateralItem._meta.get_field("metal").choices
    )
    gross_weight = forms.DecimalField(min_value=0.0001, max_digits=14, decimal_places=4)
    net_weight = forms.DecimalField(min_value=0.0001, max_digits=14, decimal_places=4)
    purity_percentage = forms.DecimalField(
        min_value=0.0001, max_value=100, max_digits=7, decimal_places=4
    )
    appraised_value = forms.DecimalField(
        min_value=0.01, max_digits=18, decimal_places=2
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)

    def clean(self):
        data = super().clean()
        gross, net = data.get("gross_weight"), data.get("net_weight")
        if gross is not None and net is not None and net > gross:
            self.add_error("net_weight", "Net weight cannot exceed gross weight.")
        return data


class RequiredCollateralFormSet(BaseFormSet):
    def clean(self):
        super().clean()
        if not any(form.cleaned_data for form in self.forms if not form.errors):
            raise forms.ValidationError("Enter at least one collateral item.")


CurrentStateCollateralFormSet = formset_factory(
    CurrentStateCollateralForm,
    formset=RequiredCollateralFormSet,
    extra=3,
    max_num=20,
    validate_max=True,
)


class CurrentStatePaymentForm(forms.Form):
    payment_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    principal_paid = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, initial=0
    )
    interest_paid = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, initial=0
    )
    fees_paid = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, initial=0
    )
    note = forms.CharField(max_length=500, required=False)
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("initial", {})
        kwargs["initial"].setdefault("payment_date", timezone.localdate())
        super().__init__(*args, **kwargs)
        _style(self)


class CurrentStatePositionCorrectionForm(forms.Form):
    loan_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    principal_amount = forms.DecimalField(
        min_value=0.01, max_digits=18, decimal_places=2
    )
    monthly_interest_rate = forms.DecimalField(
        min_value=0, max_digits=9, decimal_places=6
    )
    tenure_months = forms.IntegerField(min_value=1, max_value=600)
    principal_outstanding = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2
    )
    interest_outstanding = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2
    )
    fees_outstanding = forms.DecimalField(min_value=0, max_digits=18, decimal_places=2)
    position_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    reason = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 2}))
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class CurrentStateCollateralCorrectionForm(CurrentStateCollateralForm):
    reason = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 2}))
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


class CurrentStateClosureForm(forms.Form):
    effective_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    confirmed = forms.BooleanField(
        label="I confirm the accepted balance is zero and all collateral is being returned."
    )

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("initial", {})
        kwargs["initial"].setdefault("effective_date", timezone.localdate())
        super().__init__(*args, **kwargs)
        _style(self)


class CurrentStateVoidPaymentForm(forms.Form):
    reason = forms.CharField(max_length=500)
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


def _style(form):
    for field in form.fields.values():
        field.widget.attrs["class"] = (
            "form-check-input"
            if isinstance(field.widget, forms.CheckboxInput)
            else (
                "form-select"
                if isinstance(field.widget, forms.Select)
                else "form-control"
            )
        )
