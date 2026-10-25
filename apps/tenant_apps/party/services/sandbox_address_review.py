"""Explicit address-save rehearsal; never production identity evidence."""

import json

from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.debug import sensitive_variables

from apps.orgs.audit import AuditLog

from ..forms import PartyAddressForm
from ..models import Party, PartySandboxKYCSession
from .contact_details import save_address_form
from .sandbox_kyc import SELF_TEST_CONSENT_VERSION, _authorize
from .surepass_sandbox import SurepassSandboxError

REVIEW_SALT = "party.sandbox-address-review.v1"
SAVE_CONSENT_VERSION = "self-test-address-save-2026-10-25"
ADDRESS_FIELDS = ("line1", "line2", "area", "city", "state", "postal_code", "country")


def _digest(values):
    return salted_hmac(
        REVIEW_SALT,
        json.dumps(values, sort_keys=True, ensure_ascii=True),
        algorithm="sha256",
    ).hexdigest()


@sensitive_variables()
def prepare_review(*, attempt, preview):
    """Return browser-held proposal; no additional provider call or server storage."""
    # Keep overlength values visible for explicit editing, never silently truncate.
    address = preview.full_address
    values = dict(
        line1=address[:255] if len(address) <= 510 else address,
        line2=address[255:] if len(address) <= 510 else "",
        area="",
        city=preview.city,
        state=preview.state,
        postal_code=preview.postal_code,
        country="IN" if preview.country.strip().upper() in {"INDIA", "IN"} else "",
    )
    token = signing.dumps(
        {
            "workspace": attempt.workspace_id,
            "party": attempt.party_id,
            "actor": attempt.created_by_id,
            "session": attempt.pk,
            "values": values,
        },
        salt=REVIEW_SALT,
    )
    return token, values


@sensitive_variables()
def read_review(*, token, workspace_id, party_id, actor):
    _authorize(workspace_id, actor)
    try:
        if not isinstance(token, str) or len(token) > 16000:
            raise signing.BadSignature()
        payload = signing.loads(token, salt=REVIEW_SALT, max_age=600)
    except signing.BadSignature, ValueError, TypeError:
        raise SurepassSandboxError(
            "This address review has expired or is invalid."
        ) from None
    if (payload["workspace"], payload["party"], payload["actor"]) != (
        workspace_id,
        party_id,
        actor.pk,
    ):
        raise PermissionDenied("Address review is unavailable.")
    return payload


@transaction.atomic
@sensitive_variables()
def save_review(*, workspace_id, party_id, actor, token, values, acknowledged):
    payload = read_review(
        token=token, workspace_id=workspace_id, party_id=party_id, actor=actor
    )
    if acknowledged is not True:
        raise SurepassSandboxError(
            "Separate consent to retain this test address is required."
        )
    party = Party.objects.select_for_update().get(
        pk=party_id, workspace_id=workspace_id
    )
    if party.status == Party.PartyStatus.ARCHIVED:
        raise SurepassSandboxError("Archived customers cannot save a test address.")
    try:
        attempt = PartySandboxKYCSession.objects.select_for_update().get(
            pk=payload["session"],
            party=party,
            workspace_id=workspace_id,
            created_by=actor,
        )
    except PartySandboxKYCSession.DoesNotExist:
        raise PermissionDenied("Address review is unavailable.") from None
    if (
        attempt.state != "previewed"
        or attempt.expires_at <= timezone.now()
        or attempt.consent_version != SELF_TEST_CONSENT_VERSION
    ):
        raise SurepassSandboxError("This review has expired or has already been saved.")
    # Ignore browser-supplied type/default/verification fields at the service boundary.
    data = {key: values.get(key, "") for key in ADDRESS_FIELDS}
    country = str(data["country"]).upper()
    if len(country) != 2 or not country.isascii() or not country.isalpha():
        raise SurepassSandboxError("Enter a two-letter country code, such as IN.")
    data["country"] = country
    data.update(address_type="KYC", is_default=False)
    form = PartyAddressForm(data)
    if not form.is_valid():
        raise SurepassSandboxError("Review the address fields before saving.")
    address = save_address_form(form, party, actor=actor)
    accepted = {key: getattr(address, key) for key in ADDRESS_FIELDS}
    AuditLog.log(
        "DATA_CREATE",
        user=actor,
        company=party.workspace,
        content_object=address,
        description="Saved an explicitly reviewed sandbox document address; not verified.",
        data={
            "operation": "PARTY_SANDBOX_ADDRESS_SAVE",
            "party_id": party.pk,
            "session_id": attempt.pk,
            "address_id": address.pk,
            "consent_version": SAVE_CONSENT_VERSION,
            "provider": "surepass_sandbox",
            "source_digest": _digest(payload["values"]),
            "saved_digest": _digest(accepted),
            "edited": accepted != payload["values"],
        },
    )
    attempt.state = "address_saved"
    attempt.save(update_fields=["state"])
    return address
