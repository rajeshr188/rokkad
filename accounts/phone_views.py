from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters

from accounts.models import AccountPhoneChallenge
from accounts.phone_verification import (
    account_phone_state,
    confirm_account_sms,
    request_account_sms,
)
from helpers.phone_verification import sms_ready


class PersonalPhoneForm(forms.Form):
    phone = forms.CharField(
        label="Your personal number",
        max_length=32,
        widget=forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "tel"}),
    )
    acknowledged = forms.BooleanField(
        label="I requested an SMS to confirm control of this personal number."
    )


class PersonalCodeForm(forms.Form):
    challenge_id = forms.UUIDField(widget=forms.HiddenInput)
    code = forms.RegexField(
        r"^[0-9]{6}$",
        max_length=6,
        widget=forms.TextInput(
            attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}
        ),
    )


@login_required
@sensitive_post_parameters("code")
@never_cache
@require_http_methods(["GET", "POST"])
def personal_phone(request):
    state = account_phone_state(request.user)
    phone_form = PersonalPhoneForm(initial={"phone": state["number"]})
    code_form = PersonalCodeForm()
    if request.method == "POST":
        action = request.POST.get("action")
        form = (
            PersonalCodeForm(request.POST)
            if action == "confirm"
            else PersonalPhoneForm(request.POST)
        )
        if form.is_valid():
            try:
                if action == "confirm":
                    confirm_account_sms(actor=request.user, **form.cleaned_data)
                    result = "Personal SMS phone control confirmed."
                elif action == "request":
                    request_account_sms(actor=request.user, **form.cleaned_data)
                    result = (
                        "SMS phone check requested. Enter the code when it arrives."
                    )
                else:
                    raise ValidationError("Choose a supported action.")
            except (ValidationError, AccountPhoneChallenge.DoesNotExist) as exc:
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
                return redirect("personal_phone_verification")
        if action == "confirm":
            code_form = form
        else:
            phone_form = form
    challenge = AccountPhoneChallenge.objects.filter(user=request.user).first()
    if challenge and not code_form.is_bound:
        code_form = PersonalCodeForm(initial={"challenge_id": challenge.pk})
    return render(
        request,
        "account/phone_verification.html",
        {
            "phone_state": state,
            "phone_form": phone_form,
            "code_form": code_form,
            "challenge": challenge,
            "sms_ready": sms_ready(),
        },
    )
