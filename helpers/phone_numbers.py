"""Phone formatting only; it confers no identity, consent or access."""

import re

from django.core.exceptions import ValidationError
from phonenumber_field.formfields import PhoneNumberField


def normalize_phone(value):
    value = str(value or "").strip()
    if not value:
        return ""
    if not re.fullmatch(r"[\d\s+().-]+", value):
        raise ValidationError("Enter one phone number with its country or area code.")
    phone = PhoneNumberField(region="IN").clean(value)
    if phone.extension:
        raise ValidationError("Put extensions in a label, not the phone number.")
    return phone.as_e164
