"""Storage and physical-verification inputs; custody rules stay in services."""

from decimal import Decimal

from django import forms

from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnCollateralItem,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationResolution,
    PawnStorageLocation,
)


class PawnStorageLocationForm(forms.Form):
    parent = forms.ModelChoiceField(
        queryset=PawnStorageLocation.objects.none(), required=False
    )
    level = forms.ChoiceField(
        choices=PawnStorageLocation.Level.choices,
        initial="BOX",
        help_text="Choose Box for any standalone tray, locker or shelf. Leave parent blank.",
    )
    code = forms.CharField(max_length=32)
    name = forms.CharField(max_length=100)
    capacity = forms.IntegerField(required=False, min_value=1)

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parent"].queryset = (
            PawnStorageLocation.objects.filter(workspace=workspace, is_active=True)
            .select_related("parent")
            .order_by("level", "code")
        )
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, (forms.ModelChoiceField, forms.ChoiceField))
                else "form-control"
            )


class PawnStorageTransferForm(forms.Form):
    destination = forms.ModelChoiceField(
        queryset=PawnStorageLocation.objects.none(),
        help_text="Scan the destination QR or select its Box/Slot code.",
    )
    reason = forms.CharField(
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Required when moving an already placed item.",
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["destination"].queryset = (
            PawnStorageLocation.objects.filter(
                workspace=workspace,
                is_active=True,
                level__in=(
                    PawnStorageLocation.Level.BOX,
                    PawnStorageLocation.Level.SLOT,
                ),
            )
            .select_related("parent")
            .order_by("code")
        )
        self.fields["destination"].widget.attrs["class"] = "form-select"
        self.fields["reason"].widget.attrs["class"] = "form-control"


class PawnPhysicalVerificationStartForm(forms.Form):
    license = forms.ModelChoiceField(
        queryset=LoanLicense.objects.none(),
        label="Licence",
        required=False,
        empty_label="All licences",
    )
    series = forms.ModelChoiceField(
        queryset=LoanSeries.objects.none(),
        label="Register",
        required=False,
        empty_label="All registers",
    )
    scope_location = forms.ModelChoiceField(
        required=False,
        empty_label="All locations, including unassigned",
        queryset=PawnStorageLocation.objects.none(),
        help_text="The expected item list and locations are frozen when the session starts.",
    )

    blind = forms.BooleanField(
        required=False,
        label="Blind packet count",
        help_text="Hide the expected list and totals from teammates until the owner ends blind counting.",
    )
    counters = forms.TypedMultipleChoiceField(
        label="Count with teammates (optional)",
        coerce=int,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Only selected workspace editors can join this open count. Leave blank for owner only. The team is fixed at start.",
    )

    def __init__(self, *args, workspace, **kwargs):
        from ..services.physical_verification import eligible_counters

        super().__init__(*args, **kwargs)
        self.fields["counters"].choices = [
            (member.pk, member.user.get_username())
            for member in eligible_counters(workspace)
        ]
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        self.fields["series"].queryset = LoanSeries.objects.filter(
            workspace=workspace
        ).select_related("license")
        self.fields["series"].label_from_instance = lambda obj: (
            f"{obj.license.license_number} / {obj.code}"
        )
        self.fields["scope_location"].queryset = PawnStorageLocation.objects.filter(
            workspace=workspace,
            is_active=True,
            level__in=(
                PawnStorageLocation.Level.VAULT,
                PawnStorageLocation.Level.CABINET,
                PawnStorageLocation.Level.BOX,
                PawnStorageLocation.Level.SLOT,
            ),
        ).order_by("level", "code")
        self.fields["scope_location"].widget.attrs["class"] = "form-select"
        areas = [("", "Shared scope")] + [
            (loc.pk, loc.path_label)
            for loc in self.fields["scope_location"].queryset.select_related(
                "parent__parent__parent__parent"
            )
        ]
        for member_id, username in self.fields["counters"].choices:
            self.fields[f"zone_{member_id}"] = forms.TypedChoiceField(
                required=False,
                coerce=int,
                choices=areas,
                label=f"Area for {username}",
                widget=forms.Select(attrs={"class": "form-select"}),
            )

    def selected_zones(self):
        return {
            member: self.cleaned_data[f"zone_{member}"]
            for member in self.cleaned_data["counters"]
            if self.cleaned_data[f"zone_{member}"]
        }


class PawnPhysicalVerificationObservationForm(forms.Form):
    collateral_item = forms.ModelChoiceField(queryset=PawnCollateralItem.objects.none())
    classification = forms.ChoiceField(
        choices=PawnPhysicalVerificationObservation.Classification.choices
    )
    observed_location = forms.ModelChoiceField(
        queryset=PawnStorageLocation.objects.none(), required=False
    )
    notes = forms.CharField(
        required=False, max_length=500, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, workspace, ticket="", counter_rows=None, **kwargs):
        super().__init__(*args, **kwargs)
        items = PawnCollateralItem.objects.filter(
            loan__workspace=workspace
        ).select_related("loan")
        if counter_rows is not None:
            items = items.filter(pk__in=counter_rows.values("collateral_item_id"))
            self.fields["classification"].choices = [
                pair
                for pair in self.fields["classification"].choices
                if pair[0] != "UNEXPECTED"
            ]
        selected = (
            self.data.get("collateral_item")
            if self.is_bound
            else self.initial.get("collateral_item")
        )
        if selected:
            value = str(selected)
            items = (
                items.filter(pk=int(value))
                if value.isascii() and value.isdigit() and len(value) <= 18
                else items.none()
            )
        elif ticket:
            items = items.filter(loan__loan_number__iexact=ticket)
        else:
            items = items.none()
        field = self.fields["collateral_item"]
        field.queryset = items.order_by("pk")
        field.label_from_instance = lambda item: (
            f"{item.loan.license.license_number} / {item.loan.series.code} / {item.loan.loan_number or 'No ticket'} / #{item.pk} / packet {item.packet_number} - {item.description}"
        )
        self.fields["observed_location"].queryset = PawnStorageLocation.objects.filter(
            workspace=workspace,
            is_active=True,
            level__in=(PawnStorageLocation.Level.BOX, PawnStorageLocation.Level.SLOT),
        ).order_by("code")
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, (forms.ModelChoiceField, forms.ChoiceField))
                else "form-control"
            )


class PawnPhysicalVerificationResolutionForm(forms.Form):
    outcome = forms.ChoiceField(
        choices=[
            ("", "Choose an outcome"),
            *PawnPhysicalVerificationResolution.Outcome.choices,
        ]
    )
    reason = forms.CharField(max_length=500, widget=forms.Textarea(attrs={"rows": 3}))
    current_market_value = forms.DecimalField(
        required=False, max_digits=18, decimal_places=2, min_value=Decimal("0.01")
    )
    agreed_compensation = forms.DecimalField(
        required=False, max_digits=18, decimal_places=2, min_value=Decimal("0.01")
    )
    compensation_reference = forms.CharField(required=False, max_length=120)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ChoiceField)
                else "form-control"
            )
