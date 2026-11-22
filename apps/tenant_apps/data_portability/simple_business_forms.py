from django import forms

from apps.tenant_apps.loans.models import LoanLicense, LoanProductVersion, LoanSeries


class SimpleBusinessImportForm(forms.Form):
    file = forms.FileField(
        label="Rokkad business workbook",
        help_text="Use the exact five-sheet .xlsx export. Maximum 16 MB.",
    )
    license = forms.ModelChoiceField(queryset=LoanLicense.objects.none())
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    product_version = forms.ModelChoiceField(
        queryset=LoanProductVersion.objects.none(), label="Loan product"
    )
    confirmed_empty = forms.BooleanField(
        label=(
            "I understand this works only in an empty prepared Workspace and that "
            "any invalid row cancels the whole import."
        )
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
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
        data = super().clean()
        license_ = data.get("license")
        series = data.get("series")
        if license_ and series and series.license_id != license_.pk:
            self.add_error(
                "series", "Choose a series belonging to the selected licence."
            )
        return data
