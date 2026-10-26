"""Attended customer phone checks; ordinary customer setup never waits for them."""

from django import forms
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters

from apps.tenant_apps.party.access import party_action_required
from apps.tenant_apps.party.models import PartyContactMethod, PartyPhoneChallenge
from apps.tenant_apps.party.services.phone_verification import (
    confirm_customer_sms,
    contact_channel_state,
    record_contact_consent,
    request_phone_check,
    whatsapp_instructions,
)
from helpers.phone_verification import sms_ready


class CustomerCheckForm(forms.Form):
    channel = forms.ChoiceField(choices=[("SMS", "SMS"), ("WHATSAPP", "WhatsApp")])
    relationship = forms.ChoiceField(
        choices=[
            ("self", "Customer's own contact"),
            ("representative", "Authorised family member / representative"),
        ]
    )
    acknowledged = forms.BooleanField(
        label="The customer or authorised representative requested this check for the displayed number."
    )
    phone_revision = forms.IntegerField(widget=forms.HiddenInput)


class CustomerConsentForm(CustomerCheckForm):
    choice = forms.ChoiceField(
        choices=[
            ("grant", "Allow requested documents"),
            ("withdraw", "Withdraw / do not allow messages"),
        ]
    )
    acknowledged = forms.BooleanField(
        label="The customer or authorised representative explicitly made this messaging choice for this business, number and channel."
    )


class CodeForm(forms.Form):
    challenge_id = forms.UUIDField(widget=forms.HiddenInput)
    code = forms.RegexField(
        r"^[0-9]{6}$",
        max_length=6,
        label="Six-digit SMS code",
        widget=forms.TextInput(
            attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}
        ),
    )


@party_action_required("edit")
@sensitive_post_parameters("code")
@never_cache
@require_http_methods(["GET", "POST"])
def customer_phone(request, pk, contact_pk):
    contact = get_object_or_404(
        PartyContactMethod.objects.select_related("party"),
        pk=contact_pk,
        party_id=pk,
        workspace=request.workspace,
    )
    initial = {"phone_revision": contact.phone_revision}
    check_form = CustomerCheckForm(initial=initial)
    consent_form = CustomerConsentForm(initial=initial)
    code_form = CodeForm()
    if request.method == "POST":
        action = request.POST.get("action")
        form = (
            CodeForm(request.POST)
            if action == "confirm"
            else (
                CustomerConsentForm(request.POST)
                if action == "consent"
                else CustomerCheckForm(request.POST)
            )
        )
        if form.is_valid():
            try:
                args = {
                    "workspace_id": request.workspace.pk,
                    "party_id": pk,
                    "contact_id": contact.pk,
                    "actor": request.user,
                }
                data = dict(form.cleaned_data)
                if action == "confirm":
                    confirm_customer_sms(**args, **data)
                    result = (
                        "SMS phone control confirmed. Messaging choices are unchanged."
                    )
                else:
                    if data.pop("phone_revision") != contact.phone_revision:
                        raise ValidationError(
                            "The contact changed. Review its current number and choose again."
                        )
                    if action == "consent":
                        data["granted"] = data.pop("choice") == "grant"
                        record_contact_consent(
                            **args, **data, expected_revision=contact.phone_revision
                        )
                        result = "Messaging choice recorded separately from phone verification."
                    elif action == "request":
                        request_phone_check(
                            **args, **data, expected_revision=contact.phone_revision
                        )
                        result = "Phone check prepared. Follow the instructions below."
                    else:
                        raise ValidationError("Choose a supported action.")
            except (ValidationError, PartyPhoneChallenge.DoesNotExist) as exc:
                form.add_error(
                    None,
                    (
                        exc
                        if isinstance(exc, ValidationError)
                        else "The phone check is unavailable."
                    ),
                )
            else:
                messages.success(request, result)
                return redirect(
                    "workspace_party:party_customer_phone",
                    workspace_slug=request.workspace.slug,
                    pk=pk,
                    contact_pk=contact.pk,
                )
        if action == "confirm":
            code_form = form
        elif action == "consent":
            consent_form = form
        else:
            check_form = form
    sms = PartyPhoneChallenge.objects.filter(
        contact=contact, channel="SMS", phone_revision=contact.phone_revision
    ).first()
    whatsapp = PartyPhoneChallenge.objects.filter(
        contact=contact, channel="WHATSAPP", phone_revision=contact.phone_revision
    ).first()
    from django.utils import timezone
    from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
        verified_workspace_sender,
    )

    sender = verified_workspace_sender(request.workspace.pk)
    wa_instructions = None
    if (
        whatsapp
        and not whatsapp.verified_at
        and whatsapp.expires_at > timezone.now()
        and sender
        and whatsapp.sender_revision == sender.configuration_revision
        and whatsapp.sender_business_revision == sender.verified_business_revision
    ):
        wa_instructions = whatsapp_instructions(whatsapp, sender)
    if sms and not code_form.is_bound:
        code_form = CodeForm(initial={"challenge_id": sms.pk})
    response = render(
        request,
        "party/phone_verification.html",
        {
            "contact": contact,
            "party": contact.party,
            "check_form": check_form,
            "consent_form": consent_form,
            "code_form": code_form,
            "sms_challenge": sms,
            "sms_state": contact_channel_state(contact, "SMS"),
            "wa_state": contact_channel_state(contact, "WHATSAPP"),
            "sms_ready": sms_ready(),
            "wa_ready": bool(
                sender
                and getattr(
                    settings, "WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED", False
                )
            ),
            "wa_instructions": wa_instructions,
            "wa_challenge": whatsapp,
        },
    )
    response["Referrer-Policy"] = "same-origin"
    return response
