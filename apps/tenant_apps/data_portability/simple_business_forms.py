from django import forms

from apps.tenant_apps.loans.models import LoanLicense, LoanProductVersion, LoanSeries


class SimpleBusinessImportForm(forms.Form):
    import_mode = forms.ChoiceField(
        label="Import purpose",
        choices=[
            ("restore", "Import Excel into an empty Workspace"),
            ("historical", "Add historical loans to a series"),
        ],
        required=False,
        initial="restore",
    )
    file = forms.FileField(
        label="Rokkad business workbook",
        help_text="Upload .xlsx with named columns in any order. Omit unused sheets. Maximum 16 MB.",
    )
    license = forms.ModelChoiceField(
        queryset=LoanLicense.objects.none(), required=False
    )
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none(), required=False)
    product_version = forms.ModelChoiceField(
        queryset=LoanProductVersion.objects.none(),
        label="Legacy loan product (only for older mappings)",
        required=False,
    )
    confirmed_empty = forms.BooleanField(
        required=False,
        label=("For Excel import, I confirm this is an empty prepared Workspace."),
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace, is_active=True
        ).order_by("license_number")
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(workspace=workspace)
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
        if not self.is_bound or self.data.get("action") == "preview":
            self.fields.pop("confirmed_empty")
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
        if (
            self.data.get("action") != "preview"
            and data.get("import_mode") != "historical"
            and not data.get("confirmed_empty")
        ):
            self.add_error(
                "confirmed_empty", "Confirm the Workspace is empty to restore."
            )
        if data.get("import_mode") == "historical":
            for field in ("license", "series"):
                if not data.get(field) and field not in self.errors:
                    self.add_error(field, "Select a destination for historical entry.")
        license_ = data.get("license")
        series = data.get("series")
        if series and not series.is_active and data.get("import_mode") != "historical":
            self.add_error("series", "Choose an open series for a restore.")
        if license_ and series and series.license_id != license_.pk:
            self.add_error(
                "series", "Choose a series belonging to the selected licence."
            )
        return data
