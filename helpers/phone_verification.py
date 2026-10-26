"""Small shared phone/code primitives; account and Party authority stay separate."""

import re
from datetime import timedelta

import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.debug import sensitive_variables
from phonenumber_field.formfields import PhoneNumberField

CODE_LIFETIME = timedelta(minutes=5)
MAX_GUESSES = 5
PHONE_INPUT = re.compile(r"[\d\s+().-]+")


def normalize_phone(value):
    value = str(value or "").strip()
    if not value:
        return ""
    if not PHONE_INPUT.fullmatch(value):
        raise ValidationError("Enter one phone number with its country or area code.")
    phone = PhoneNumberField(region="IN").clean(value)
    if phone.extension:
        raise ValidationError("Put extensions in a label, not the phone number.")
    return phone.as_e164


def challenge_code(challenge, *, purpose):
    # Random UUID identity plus a server secret prevents offline guessing from
    # database contents. No plaintext/encrypted SMS code needs to be queued.
    value = f"{purpose}:{challenge.pk}:{challenge.phone}:{challenge.phone_revision}"
    digest = salted_hmac("phone-code-v1", value, algorithm="sha256").hexdigest()
    if challenge.channel == "WHATSAPP":
        return digest[:32]
    return f"{int(digest[:16], 16) % 1000000:06d}"


def code_digest(code, challenge_id):
    return salted_hmac(
        "phone-proof-v1", f"{challenge_id}:{code}", algorithm="sha256"
    ).hexdigest()


def matches_code(challenge, code):
    return constant_time_compare(challenge.code_digest, code_digest(code, challenge.pk))


def sms_ready():
    return bool(
        getattr(settings, "PHONE_SMS_ENABLED", False)
        and getattr(settings, "PHONE_SMS_REGISTRATION_REFERENCE", "")
        and getattr(settings, "PHONE_SMS_MSG91_AUTH_KEY", "")
        and getattr(settings, "PHONE_SMS_MSG91_TEMPLATE_ID", "")
        and getattr(settings, "PHONE_SMS_WORKER_DAILY_LIMIT", 0) > 0
    )


@sensitive_variables("code")
def send_sms_code(phone, code):
    """One documented Flow request; accepted means queued, never phone verified."""
    if not sms_ready():
        return "failed", ""
    try:
        response = requests.post(
            "https://control.msg91.com/api/v5/flow",
            headers={
                "authkey": settings.PHONE_SMS_MSG91_AUTH_KEY,
                "accept": "application/json",
            },
            json={
                "template_id": settings.PHONE_SMS_MSG91_TEMPLATE_ID,
                "short_url": "0",
                "recipients": [{"mobiles": phone.removeprefix("+"), "OTP": code}],
            },
            timeout=(5, 15),
            allow_redirects=False,
        )
    except requests.RequestException:
        # Never log exception URLs, headers, recipient, response body or OTP.
        return "unknown", ""
    try:
        data = response.json()
    except ValueError, TypeError:
        return "unknown", ""
    if not isinstance(data, dict):
        return "unknown", ""
    if 200 <= response.status_code < 300 and data.get("type") == "success":
        provider_id = str(data.get("request_id") or data.get("message") or "")
        # Only retain a bounded opaque identifier, never arbitrary provider text.
        provider_id = (
            provider_id if re.fullmatch(r"[A-Za-z0-9_-]{1,100}", provider_id) else ""
        )
        return "accepted", provider_id
    if data.get("type") == "error" or 400 <= response.status_code < 500:
        return "failed", ""
    return "unknown", ""
