from django import forms
from django.utils import timezone

from apps.tenant_apps.loans.models import PawnCollateralItem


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


class CurrentStatePayoffForm(forms.Form):
    payoff_date = forms.DateField(
        label="Payoff date", widget=forms.DateInput(attrs={"type": "date"})
    )


class CurrentStateInterestConfirmationForm(forms.Form):
    position_date = forms.DateField(
        label="Interest calculated through",
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    interest_outstanding = forms.DecimalField(
        label="Total outstanding interest", min_value=0, max_digits=18, decimal_places=2
    )
    reason = forms.CharField(max_length=500)
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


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
    settlement_amount = forms.DecimalField(
        min_value=0,
        max_digits=20,
        decimal_places=2,
        widget=forms.HiddenInput,
    )
    expected_custody_revision = forms.CharField(
        max_length=64,
        widget=forms.HiddenInput,
    )
    confirmed = forms.BooleanField(
        label="I confirm the displayed amount has been collected and all collateral is being returned."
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
