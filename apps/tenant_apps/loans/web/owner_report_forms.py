"""Small, scoped filters shared by owner report screens and downloads."""

from django import forms
from django.utils import timezone

from apps.tenant_apps.loans.models import LoanLicense, LoanSeries


class OwnerReportForm(forms.Form):
    as_of = forms.DateField(
        label="Report date", widget=forms.DateInput(attrs={"type": "date"})
    )
    from_date = forms.DateField(
        required=False,
        label="From date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    license = forms.ModelChoiceField(
        queryset=LoanLicense.objects.none(),
        required=False,
        label="Licence",
        empty_label="All licences",
    )
    series = forms.ModelChoiceField(
        queryset=LoanSeries.objects.none(),
        required=False,
        label="Series",
        empty_label="All series",
    )
    q = forms.CharField(
        required=False,
        max_length=100,
        label="Loan or borrower",
        widget=forms.TextInput(
            attrs={"placeholder": "Loan number, borrower name or code"}
        ),
    )
    horizon = forms.TypedChoiceField(
        choices=((7, "Next 7 days"), (30, "Next 30 days"), (60, "Next 60 days")),
        coerce=int,
        required=False,
        empty_value=30,
    )

    def __init__(self, data, *, workspace):
        data = data.copy()
        if not data.get("as_of"):
            data["as_of"] = timezone.localdate().isoformat()
        super().__init__(data)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        ).order_by("license_number")
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(workspace=workspace)
            .select_related("license")
            .order_by("code", "pk")
        )
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
            )

    def clean(self):
        values = super().clean()
        on = values.get("as_of")
        start = values.get("from_date")
        if on and on > timezone.localdate():
            self.add_error("as_of", "Choose today or an earlier date.")
        if on and start and (start > on or (on - start).days > 365):
            self.add_error(
                "from_date",
                "Choose a range of at most 366 days ending on the report date.",
            )
        licence, series = values.get("license"), values.get("series")
        if licence and series and series.license_id != licence.pk:
            self.add_error(
                "series", "Choose a series belonging to the selected licence."
            )
        return values

    def report_arguments(self):
        values = self.cleaned_data
        return dict(
            as_of_date=values["as_of"],
            start_date=values.get("from_date"),
            license_id=values["license"].pk if values.get("license") else None,
            series_id=values["series"].pk if values.get("series") else None,
            query=values.get("q", ""),
            horizon=values.get("horizon") or 30,
        )
