from django import forms
from apps.onboarding.navigation import setup_saved_redirect

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.http import Http404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from django.utils import timezone
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.access import loans_setup_required, loans_workspace_required
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.selectors.borrower_position import borrower_position_summary
from apps.tenant_apps.loans.services.origination_settings import (
    collateral_photos_required,
    set_collateral_photo_requirement,
    maximum_quote_age_days,
    set_maximum_quote_age,
)


class PhotoPolicyForm(forms.Form):
    require_collateral_photos = forms.BooleanField(
        required=False,
        label="Require a photograph for every collateral item before approval",
        help_text="Drafts can always be saved without photos. Existing approvals and issued tickets are unchanged.",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class QuoteAgeForm(forms.Form):
    maximum_quote_age_days = forms.IntegerField(
        min_value=0,
        max_value=32767,
        label="Maximum buying-quote age in calendar days",
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


@loans_setup_required
@never_cache
@require_http_methods(["GET", "POST"])
def origination_settings(request):
    workspace = request.loans_workspace
    current_state = current_state_lending_enabled(workspace)
    quote_action = (
        request.method == "POST" and request.POST.get("action") == "quote_age"
    )
    can_set_quote_age = request.loans_workspace_access.can("workspace.transfer")
    if quote_action:
        request.loans_workspace_access.require("workspace.transfer")
    limit = maximum_quote_age_days(workspace.pk)
    quote_form = QuoteAgeForm(
        request.POST if quote_action else None,
        initial={"maximum_quote_age_days": limit},
    )
    form = PhotoPolicyForm(
        request.POST if request.method == "POST" and not quote_action else None,
        initial={"require_collateral_photos": collateral_photos_required(workspace.pk)},
    )
    if current_state:
        photo_field = form.fields["require_collateral_photos"]
        photo_field.label = (
            "Require a photograph for every collateral item when recording a new loan"
        )
        photo_field.help_text = (
            "Existing loans and issued tickets keep their recorded photos."
        )
    if quote_action and quote_form.is_valid():
        set_maximum_quote_age(
            workspace=workspace,
            actor=request.user,
            days=quote_form.cleaned_data["maximum_quote_age_days"],
        )
        messages.success(
            request,
            (
                "Maximum buying-quote age saved."
                if current_state
                else "Maximum buying-quote age saved. Pending approvals need a fresh review if the rule changed."
            ),
        )
        return setup_saved_redirect(request, step="terms") or redirect(
            "workspace_loans:origination_settings", workspace_slug=workspace.slug
        )
    if request.method == "POST" and not quote_action and form.is_valid():
        set_collateral_photo_requirement(
            workspace=workspace,
            actor=request.user,
            required=form.cleaned_data["require_collateral_photos"],
        )
        messages.success(request, "Collateral photo rule saved.")
        return setup_saved_redirect(request, step="terms") or redirect(
            "workspace_loans:origination_settings", workspace_slug=workspace.slug
        )
    return render(
        request,
        "loans/setup/origination.html",
        {
            "form": form,
            "quote_form": quote_form,
            "maximum_quote_age_days": limit,
            "can_set_quote_age": can_set_quote_age,
            "current_state": current_state,
        },
    )


@loans_workspace_required
@never_cache
@require_GET
def borrower_outstanding(request):
    if not request.loans_workspace_access.can("data.edit"):
        request.loans_workspace_access.require("data.create")
    try:
        borrower_id = int(request.GET.get("borrower", ""))
        if borrower_id < 1:
            raise ValueError
    except ValueError, TypeError:
        raise Http404("Choose a borrower.")
    party = get_object_or_404(Party, workspace=request.loans_workspace, pk=borrower_id)
    summary = borrower_position_summary(
        workspace=request.loans_workspace, party=party, as_of_date=timezone.localdate()
    )
    return render(
        request, "loans/pawn/_borrower_outstanding.html", {"party": party, **summary}
    )
