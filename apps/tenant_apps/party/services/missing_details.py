"""Add missing display defaults through the existing Party forms and writers."""

from django.db import transaction
from django.forms import HiddenInput

from apps.tenant_apps.party.access import PARTY_ACTION_PERMISSIONS
from apps.tenant_apps.party.forms import (
    PartyAddressForm,
    PartyContactMethodForm,
    PartyProfilePhotoForm,
)
from apps.tenant_apps.party.models import Party, PartyAddress, PartyContactMethod
from apps.tenant_apps.party.selectors import party_identification
from .action_access import require_party_service_permission
from .contact_details import save_address_form, save_contact_form
from .photos import remember_profile_photo


def missing_detail_forms(party, identity):
    forms = {}
    if not identity["phone"]:
        forms["phone"] = _detail_form("phone")
    if not identity["address"]:
        forms["address"] = _detail_form("address")
    if not party.profile_photo:
        forms["photo"] = _detail_form("photo")
    return forms


def _detail_form(kind, data=None, files=None, party=None):
    if kind == "photo":
        form = PartyProfilePhotoForm(data, files, instance=party, prefix=kind)
        form.fields["profile_photo"].required = True
        form.fields["profile_photo"].widget.attrs["accept"] = "image/*"
        return form
    if kind == "phone":
        form_class = PartyContactMethodForm
        defaults = {
            "contact_type": PartyContactMethod.ContactType.PHONE,
            "is_primary": True,
            "label": "",
        }
    else:
        form_class = PartyAddressForm
        defaults = {
            "address_type": PartyAddress.AddressType.HOME,
            "is_default": True,
            "country": "IN",
        }
    if data is not None:
        data = data.copy()
        for field, value in defaults.items():
            data[f"{kind}-{field}"] = value
    form = form_class(data, initial=defaults, prefix=kind)
    for field in defaults:
        form.fields[field].widget = HiddenInput()
    return form


@transaction.atomic
def save_missing_detail(*, party, kind, data, files, actor):
    """Return the bound form on validation failure, otherwise save the sole default."""
    require_party_service_permission(
        party.workspace_id, actor, *PARTY_ACTION_PERMISSIONS["edit"]
    )
    if kind not in {"phone", "address", "photo"}:
        raise ValueError("Choose a borrower detail to add.")
    party = Party.objects.select_for_update().get(
        workspace_id=party.workspace_id, pk=party.pk
    )
    identity = party_identification(party)
    if party.profile_photo if kind == "photo" else identity[kind]:
        raise ValueError(
            "This borrower detail is already saved. Open the borrower to edit it."
        )
    form = _detail_form(kind, data, files, party=party)
    if not form.is_valid():
        return form
    if kind == "phone":
        save_contact_form(form, party, actor=actor)
    elif kind == "address":
        save_address_form(form, party, actor=actor)
    else:
        form.instance.updated_by = actor
        remember_profile_photo(form.save(), actor=actor)
    return None
