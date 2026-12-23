from django import forms
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from apps.tenant_apps.loans.models import PawnCollateralItem, PawnLoan
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.party.widgets import PartyAutocompleteWidget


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

    def __init__(self, *args, opening_items=(), show_advance=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.opening_items = tuple(opening_items)
        self.opening_fields = {}
        for item in self.opening_items:
            entries = (
                ("principal", "Remaining principal", 2),
                (
                    "period_principal",
                    "Principal at the start of this interest month",
                    2,
                ),
                ("advance_remaining", "Unused advance interest", 4),
            )
            names = []
            for key, label, places in entries if show_advance else entries[:2]:
                name = f"{key}_{item.pk}"
                self.fields[name] = forms.DecimalField(
                    label=label,
                    min_value=0,
                    max_digits=18,
                    decimal_places=places,
                    required=False,
                )
                names.append(name)
            self.opening_fields[item.pk] = tuple(names)
        _style(self)

    def confirmation_fields(self):
        return [self[name] for name in self.base_fields if name != "expected_revision"]

    def opening_groups(self):
        return [
            (item, [self[name] for name in self.opening_fields[item.pk]])
            for item in self.opening_items
        ]

    def clean(self):
        data = super().clean()
        amounts = {
            pk: [data.pop(name, None) for name in names]
            for pk, names in self.opening_fields.items()
        }
        if not any(
            value is not None for values in amounts.values() for value in values
        ):
            return data
        for pk, values in amounts.items():
            for name, value in zip(self.opening_fields[pk], values, strict=True):
                if value is None and name not in self.errors:
                    self.add_error(name, "Enter the known amount, including zero.")
            if len(values) == 2:
                values.append(0)
        data["opening_items"] = amounts
        return data


class CurrentStatePaymentForm(forms.Form):
    payment_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    paid_by = forms.CharField(label="Paid by", max_length=255, required=False)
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
    reason = forms.CharField(
        label="Edit note (optional)",
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class CurrentStateLoanEditForm(CurrentStatePositionCorrectionForm):
    borrower = forms.ModelChoiceField(
        queryset=Party.objects.none(), widget=PartyAutocompleteWidget()
    )
    loan_number = forms.CharField(max_length=64)
    use_suggested_principal = forms.BooleanField(
        label="Use suggested principal outstanding", required=False, initial=True
    )
    field_order = [
        "borrower",
        "loan_number",
        "loan_date",
        "principal_amount",
        "tenure_months",
    ]

    def __init__(self, *args, loan, **kwargs):
        self.loan = loan
        super().__init__(*args, **kwargs)
        self.fields.pop("monthly_interest_rate")
        self.fields["principal_amount"].disabled = True
        if loan.sequence_number is not None:
            self.fields["loan_number"].disabled = True
            self.fields["loan_number"].help_text = (
                "The issued ticket number is retained."
            )
        self.fields["loan_date"].widget.format = "%Y-%m-%d"
        self.fields["position_date"].widget.format = "%Y-%m-%d"
        self.fields["use_suggested_principal"].widget.attrs[
            "class"
        ] = "form-check-input"
        self.order_fields([*self.field_order, "use_suggested_principal"])
        borrower = self.fields["borrower"]
        borrower.queryset = Party.objects.filter(workspace_id=loan.workspace_id).filter(
            Q(status=Party.PartyStatus.ACTIVE) | Q(pk=loan.borrower_id)
        )
        borrower.widget.data_url = reverse(
            "workspace_party:party_autocomplete", args=[loan.workspace.slug]
        )

    def clean_loan_number(self):
        number = self.cleaned_data["loan_number"]
        if (
            number != self.loan.loan_number
            and PawnLoan.objects.filter(
                workspace_id=self.loan.workspace_id, loan_number=number
            )
            .exclude(pk=self.loan.pk)
            .exists()
        ):
            raise forms.ValidationError("Another loan already uses this number.")
        return number


class CurrentStateCollateralEditForm(CurrentStateCollateralForm):
    item_id = forms.IntegerField(widget=forms.HiddenInput)
    allocated_principal = forms.DecimalField(
        min_value=0, max_digits=18, decimal_places=2, required=False
    )
    monthly_interest_rate = forms.DecimalField(
        min_value=0, max_value=100, max_digits=9, decimal_places=6, required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.initial.get("item_id"):
            self.fields["item_id"].required = False
            self.fields["allocated_principal"].required = True
            self.fields["allocated_principal"].widget.attrs["min"] = "0.01"
            self.fields["monthly_interest_rate"].required = True
            self.fields["appraised_value"].required = False
            self.empty_permitted = False
            return
        if self.initial.get("purity_percentage") is None:
            self.fields["purity_percentage"].required = False
        for name in ("quantity", "gross_weight", "net_weight", "appraised_value"):
            self.fields[name].required = False


CurrentStateCollateralEditFormSet = forms.formset_factory(
    CurrentStateCollateralEditForm, extra=0
)


class CurrentStateCollateralCorrectionForm(CurrentStateCollateralForm):
    reason = forms.CharField(
        label="Edit note (optional)",
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


class CurrentStateClosureForm(forms.Form):
    effective_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    paid_by = forms.CharField(label="Paid by", max_length=255, required=False)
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
    expected_borrower_id = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    expected_auction_id = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    auction_clearance_reference = forms.CharField(
        label="Auction clearance reference",
        help_text="Check that the pledge is unsold and has been removed from sale. Record who confirmed this and the reference.",
        max_length=255,
    )
    borrower_handover_confirmed = forms.BooleanField(
        label="I checked the borrower's identity and pawn ticket, confirmed the displayed settlement, and handed all collateral to the borrower."
    )

    def __init__(self, *args, auction=None, **kwargs):
        kwargs.setdefault("initial", {})
        kwargs["initial"].setdefault("effective_date", timezone.localdate())
        if auction:
            kwargs["initial"]["expected_auction_id"] = auction.pk
        super().__init__(*args, **kwargs)
        if not auction:
            del (
                self.fields["expected_auction_id"],
                self.fields["auction_clearance_reference"],
            )
        _style(self)


class CurrentStateAgentClosureForm(CurrentStateClosureForm):
    borrower_handover_confirmed = None
    agent_name = forms.CharField(label="Agent's name", max_length=255)
    agent_declaration_reference = forms.CharField(
        label="Signed declaration reference", max_length=255
    )
    agent_handover_confirmed = forms.BooleanField(
        label="I checked the pawn ticket, the agent's identity and authority, and their signed declaration. I confirmed the settlement and handed all collateral to this agent."
    )


class CurrentStateLostTicketClosureForm(CurrentStateClosureForm):
    borrower_handover_confirmed = None
    lost_ticket_declaration_reference = forms.CharField(
        label="Borrower’s signed loss or destruction declaration reference",
        max_length=255,
    )
    lost_ticket_security_reference = forms.CharField(
        label="Security reference, if required", max_length=255, required=False
    )
    lost_ticket_handover_confirmed = forms.BooleanField(
        label=(
            "I verified the borrower’s identity and signed declaration. "
            "I received no claim from another person holding the ticket and claiming the right to redeem. "
            "I obtained any security I required, confirmed the settlement and returned all collateral to the borrower."
        )
    )


class CurrentStateRepresentativeClosureForm(CurrentStateClosureForm):
    borrower_handover_confirmed = None
    representative_name = forms.CharField(
        label="Legal representative’s name", max_length=255
    )
    court_order_reference = forms.CharField(
        label="Civil court order authorizing redemption", max_length=255, required=False
    )
    declaration_reference = forms.CharField(
        label="Prescribed declaration made before a magistrate or judge",
        max_length=255,
        required=False,
    )
    bond_reference = forms.CharField(
        label="Executed indemnity bond with surety reference",
        max_length=255,
        required=False,
    )
    representative_handover_confirmed = forms.BooleanField(
        label=(
            "I verified the borrower’s death, the pawn ticket, the collector’s identity and authority "
            "under the documents recorded here. I confirmed the settlement and handed all "
            "collateral to the legal representative."
        )
    )


class CurrentStateAssignmentClosureForm(CurrentStateClosureForm):
    borrower_handover_confirmed = None
    name = forms.CharField(label="Assignee’s name", max_length=255)
    assignment_notice_reference = forms.CharField(
        label="Assignee’s prescribed notice of assignment", max_length=255
    )
    borrower_confirmation_reference = forms.CharField(
        label="Borrower’s confirmation reference", max_length=255, required=False
    )
    registered_post_reference = forms.CharField(
        label="Registered-post reference for the notice to the borrower",
        max_length=255,
        required=False,
    )
    posted_on = forms.DateField(
        label="Date posted",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    expected_delivery_on = forms.DateField(
        label="Expected delivery in the ordinary course of post",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    assignment_handover_confirmed = forms.BooleanField(
        label=(
            "I checked the pawn ticket, the assignee’s identity and the assignment notice. "
            "I verified the borrower’s confirmation if using it. "
            "If relying on registered post, I checked the notice was sent to the borrower’s "
            "recorded address and received no objection. "
            "I confirmed the settlement and handed all collateral to the assignee."
        )
    )


class OwnershipNoticeForm(forms.Form):
    registered_post_reference = forms.CharField(
        label="Registered-post reference", max_length=255
    )
    posted_on = forms.DateField(
        label="Date posted", widget=forms.DateInput(attrs={"type": "date"})
    )
    expected_delivery_on = forms.DateField(
        label="Expected delivery in the ordinary course of post",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


class OtherClaimantNoticeForm(OwnershipNoticeForm):
    recipient = forms.CharField(label="Other claimant’s name", max_length=255)
    field_order = (
        "recipient",
        "registered_post_reference",
        "posted_on",
        "expected_delivery_on",
    )


OtherClaimantNotices = forms.formset_factory(OtherClaimantNoticeForm, extra=0)


class CurrentStateOwnershipClosureForm(CurrentStateClosureForm):
    borrower_handover_confirmed = None
    name = forms.CharField(label="Ownership claimant’s name", max_length=255)
    declaration_reference = forms.CharField(
        label="Claimant’s signed prescribed declaration", max_length=255
    )
    ownership_handover_confirmed = forms.BooleanField(
        label=(
            "I verified the claimant’s identity and declaration for all collateral in this pledge. "
            "I sent the prescribed notices by registered post to the borrower’s recorded address "
            "and to every other claimant, and received no written objection. "
            "I confirmed the settlement and handed all collateral to the claimant."
        )
    )


class CurrentStateVoidPaymentForm(forms.Form):
    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


class CurrentStateCancellationForm(forms.Form):
    no_cash_paid = forms.BooleanField(
        label="No money was paid to the borrower",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    no_pledge_received = forms.BooleanField(
        label="I checked each item and confirmed it was never taken into custody",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )
    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    expected_custody_revision = forms.CharField(max_length=64, widget=forms.HiddenInput)


class CurrentStateReleaseHoldForm(forms.Form):
    reference = forms.CharField(
        label="Order, claim or resolution reference", max_length=255
    )
    reason = forms.CharField(max_length=500)
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self)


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
