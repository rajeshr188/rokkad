"""Attended WhatsApp channel checks and separately recorded customer choices."""

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.tenant_apps.party.access import party_action_required
from apps.tenant_apps.party.models import PartyContactMethod, PartyPhoneChallenge
from apps.tenant_apps.party.services.phone_verification import (
    challenge_sender,
    contact_channel_state,
    record_contact_consent,
    request_phone_check,
    whatsapp_instructions,
)


class CustomerCheckForm(forms.Form):
    relationship = forms.ChoiceField(
        choices=[
            ("self", "Customer's own contact"),
            ("representative", "Authorised family member / representative"),
        ]
    )
    acknowledged = forms.BooleanField(
        label="The customer or authorised representative requested this WhatsApp check for the displayed number."
    )
    phone_revision = forms.IntegerField(widget=forms.HiddenInput)


class CustomerConsentForm(CustomerCheckForm):
    choice = forms.ChoiceField(
        choices=[
            ("grant", "Allow documents the customer specifically requests"),
            ("withdraw", "Withdraw / do not allow these messages"),
        ]
    )
    acknowledged = forms.BooleanField(
        label="The customer or authorised representative explicitly made this choice for this business and WhatsApp number after hearing the statement below."
    )


@party_action_required("edit")
@never_cache
@require_http_methods(["GET", "POST"])
def customer_phone(request, pk, contact_pk):
    contact = get_object_or_404(
        PartyContactMethod.objects.select_related("party"),
        pk=contact_pk,
        party_id=pk,
        workspace=request.workspace,
        contact_type__in=("PHONE", "MOBILE", "WHATSAPP"),
    )
    initial = {"phone_revision": contact.phone_revision}
    check_form = CustomerCheckForm(initial=initial)
    consent_form = CustomerConsentForm(initial=initial)
    if request.method == "POST":
        action = request.POST.get("action")
        form = (CustomerConsentForm if action == "consent" else CustomerCheckForm)(
            request.POST
        )
        if form.is_valid():
            try:
                data = dict(form.cleaned_data)
                args = dict(
                    workspace_id=request.workspace.pk,
                    party_id=pk,
                    contact_id=contact.pk,
                    actor=request.user,
                    channel="WHATSAPP",
                    expected_revision=data.pop("phone_revision"),
                )
                if action == "consent":
                    data["granted"] = data.pop("choice") == "grant"
                    record_contact_consent(**args, **data)
                    result = "WhatsApp choice recorded. Phone verification is unchanged; nothing was sent."
                elif action == "request":
                    request_phone_check(**args, **data)
                    result = "WhatsApp check prepared. Ask the customer to follow the instructions below."
                else:
                    raise ValidationError("Choose a supported action.")
            except ValidationError as exc:
                form.add_error(None, exc)
            except PartyContactMethod.DoesNotExist:
                form.add_error(None, "The contact changed. Reopen its current record.")
            else:
                messages.success(request, result)
                return redirect(
                    "workspace_party:party_customer_phone",
                    workspace_slug=request.workspace.slug,
                    pk=pk,
                    contact_pk=contact.pk,
                )
        if action == "consent":
            consent_form = form
        else:
            check_form = form
    contact.refresh_from_db()
    challenge = PartyPhoneChallenge.objects.filter(
        workspace_id=request.workspace.pk,
        party_id=pk,
        contact=contact,
        phone_revision=contact.phone_revision,
    ).first()
    sender = challenge_sender(request.workspace.pk)
    instructions = None
    if (
        challenge
        and not challenge.verified_at
        and challenge.guesses < 5
        and challenge.expires_at > timezone.now()
        and sender
        and challenge.sender_phone_id == sender.phone_number_id
        and challenge.sender_revision == sender.configuration_revision
        and challenge.sender_business_revision == sender.verified_business_revision
    ):
        instructions = whatsapp_instructions(challenge, sender)
    try:
        state = contact_channel_state(contact)
    except ValidationError:
        state = {"verified_at": None, "consent": "Not recorded"}
    response = render(
        request,
        "party/phone_verification.html",
        {
            "contact": contact,
            "party": contact.party,
            "check_form": check_form,
            "consent_form": consent_form,
            "wa_state": state,
            "wa_ready": bool(sender),
            "wa_instructions": instructions,
            "wa_challenge": challenge,
            "sender_number": sender.verified_phone if sender else "",
        },
    )
    response["Referrer-Policy"] = "no-referrer"
    return response
