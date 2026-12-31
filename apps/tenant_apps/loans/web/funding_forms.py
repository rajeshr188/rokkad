"""Funding draft, settlement and correction inputs; workflows stay in services."""

from decimal import Decimal

from django import forms


class FundingLoanCancellationForm(forms.Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"})
    )


class FundingLoanClosureForm(forms.Form):
    confirmation = forms.CharField(
        max_length=16,
        help_text="Enter CLOSE to confirm permanent closure.",
        widget=forms.TextInput(attrs={"class": "form-control", "autocomplete": "off"}),
    )

    def clean_confirmation(self):
        confirmation = self.cleaned_data["confirmation"].strip()
        if confirmation != "CLOSE":
            raise forms.ValidationError("Enter CLOSE exactly to confirm closure.")
        return confirmation


class FundingCorrectionForm(forms.Form):
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
    )
    request_key = forms.UUIDField(widget=forms.HiddenInput())


class FundingLoanRepaymentForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    request_key = forms.UUIDField(widget=forms.HiddenInput())


class FundingCollateralReturnForm(forms.Form):
    collateral = forms.MultipleChoiceField(
        choices=(),
        widget=forms.CheckboxSelectMultiple(),
    )
    effective_date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    request_key = forms.UUIDField(widget=forms.HiddenInput())

    def __init__(self, *args, collateral_rows=(), include_inactive=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["collateral"].choices = tuple(
            (
                str(row.collateral_item_id),
                f"{row.source_loan_number} - {row.description}",
            )
            for row in collateral_rows
            if row.active or include_inactive
        )
