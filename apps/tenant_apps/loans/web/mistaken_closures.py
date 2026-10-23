"""Review a false whole closure; financial/custody work stays in its command."""

from uuid import uuid4

from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from apps.tenant_apps.loans.access import LOANS_ADMIN_ACTION, loans_action_required
from apps.tenant_apps.loans.models import PawnLoan
from apps.tenant_apps.loans.services.mistaken_closures import (
    correct_mistaken_closure,
    preview_mistaken_closure,
)


class MistakenClosureForm(forms.Form):
    cash_received = forms.ChoiceField(
        label="Was settlement money actually received?",
        choices=[
            ("", "Choose from the checked records"),
            ("no", "No money received"),
            ("yes", "Some money was received"),
        ],
    )
    collateral_never_left = forms.ChoiceField(
        label="Did the collateral ever leave your custody?",
        choices=[
            ("", "Choose after checking the identified items"),
            ("never", "The items never left custody"),
            ("left", "Items left custody or the history is uncertain"),
        ],
    )
    item_ids = forms.MultipleChoiceField(
        label="Items physically checked", widget=forms.CheckboxSelectMultiple
    )
    reference = forms.CharField(label="Supporting reference", max_length=160)
    reason = forms.CharField(
        label="Why were the closure and any handover entries mistaken?",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    request_key = forms.CharField(max_length=120, widget=forms.HiddenInput)
    review_token = forms.CharField(required=False, widget=forms.HiddenInput)
    confirmed = forms.BooleanField(
        required=False,
        label="I checked the debt, unchanged agreement and continuous custody shown in this review.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("cash_received", "collateral_never_left"):
            self.fields[name].widget.attrs["class"] = "form-select"
        for name in ("reference", "reason"):
            self.fields[name].widget.attrs["class"] = "form-control"
        self.fields["confirmed"].widget.attrs["class"] = "form-check-input"

    def facts(self):
        data = self.cleaned_data
        return dict(
            cash_received=data["cash_received"] != "no",
            collateral_never_left=data["collateral_never_left"] == "never",
            item_ids=[int(pk) for pk in data["item_ids"]],
            reason=data["reason"],
            reference=data["reference"],
            request_key=data["request_key"],
        )


@loans_action_required(LOANS_ADMIN_ACTION)
@never_cache
def correction(request, pk):
    loan = get_object_or_404(
        PawnLoan.objects.select_related("borrower"),
        pk=pk,
        workspace=request.loans_workspace,
    )
    for action in ("loan.release", "loan.repay", "loan.accrue"):
        request.loans_workspace_access.require(action)
    form = MistakenClosureForm(
        request.POST if request.method == "POST" else None,
        initial={"request_key": uuid4().hex},
    )
    form.fields["item_ids"].choices = [
        (str(item.pk), f"{item.description} · CI-{item.public_id}")
        for item in loan.collateral_items.order_by("pk")
    ]
    review = None
    if request.method == "POST" and form.is_valid():
        try:
            if request.POST.get("action") == "confirm":
                correct_mistaken_closure(
                    loan.pk,
                    actor=request.user,
                    data=form.facts(),
                    review_token=form.cleaned_data["review_token"],
                    confirmed=form.cleaned_data["confirmed"],
                )
                messages.success(
                    request,
                    "Mistaken closure corrected. Original entries retained; no new money or physical return recorded.",
                )
                return redirect(
                    "workspace_loans:pawn_loan_detail",
                    workspace_slug=request.workspace.slug,
                    pk=loan.pk,
                )
            review, token = preview_mistaken_closure(
                loan.pk, actor=request.user, data=form.facts()
            )
            form.data = form.data.copy()
            form.data["review_token"] = token
        except ValueError as exc:
            form.add_error(None, str(exc))
    return render(
        request,
        "loans/pawn/mistaken_closure.html",
        dict(loan=loan, form=form, review=review),
    )
