"""Address-only review for the isolated account-holder self-test."""

from django import forms

from .forms import PartyAddressForm
from .services.sandbox_address_review import ADDRESS_FIELDS


class SandboxAddressReviewForm(PartyAddressForm):
    retain_address_consent = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        label=(
            "I have reviewed this address and agree to retain it in this test workspace "
            "as a separate KYC address until I delete it. It is not proof of my current residence. "
            "A minimal audit record remains after deletion."
        ),
    )

    class Meta(PartyAddressForm.Meta):
        fields = list(ADDRESS_FIELDS)
        labels = {
            "line1": "Address line 1",
            "line2": "Address line 2",
            "country": "Country code",
        }

    def clean_country(self):
        value = self.cleaned_data["country"].upper()
        if len(value) != 2 or not value.isascii() or not value.isalpha():
            raise forms.ValidationError("Enter a two-letter country code, such as IN.")
        return value
