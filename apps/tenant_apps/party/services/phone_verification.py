"""Party-scoped phone possession and separately recorded messaging choices."""

from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.party.access import PARTY_ACTION_PERMISSIONS
from apps.tenant_apps.party.models import (
    Party,
    PartyContactMethod,
    PartyContactConsent,
    PartyPhoneChallenge,
)
from apps.tenant_apps.party.services.action_access import (
    require_party_service_permission,
)
from helpers.phone_numbers import normalize_phone
from django.utils.crypto import constant_time_compare, salted_hmac

MAX_GUESSES = 5


def challenge_code(challenge):
    value = (
        f"party-whatsapp:{challenge.pk}:{challenge.phone}:{challenge.phone_revision}"
    )
    return salted_hmac("party-whatsapp-code-v1", value, algorithm="sha256").hexdigest()[
        :32
    ]


def code_digest(code, challenge_id):
    return salted_hmac(
        "party-whatsapp-proof-v1", f"{challenge_id}:{code}", algorithm="sha256"
    ).hexdigest()


def matches_code(challenge, code):
    return constant_time_compare(challenge.code_digest, code_digest(code, challenge.pk))


def _lock_sender(workspace_id):
    from apps.orgs.models import Company
    from apps.tenancy.context import current_workspace_id
    from apps.tenant_apps.notify_v2.models import WhatsAppCloudIntegration
    from django.core.exceptions import PermissionDenied

    if current_workspace_id() != workspace_id:
        raise PermissionDenied("The matching Workspace context is required.")
    Company.objects.select_for_update().get(pk=workspace_id)
    return (
        WhatsAppCloudIntegration.objects.select_for_update()
        .filter(workspace_id=workspace_id, is_enabled=True)
        .first()
    )


def challenge_sender(workspace_id):
    from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
        verified_workspace_sender,
    )
    from apps.tenant_apps.notify_v2.services.whatsapp_acceptance import (
        current_acceptance,
    )

    if workspace_id not in getattr(
        settings, "WORKSPACE_WHATSAPP_PHONE_CHALLENGE_WORKSPACE_IDS", ()
    ):
        return None
    sender = verified_workspace_sender(workspace_id)
    if (
        not sender
        or not sender.callback_verified_at
        or sender.callback_verified_revision != sender.configuration_revision
        or current_acceptance(workspace_id) is None
    ):
        return None
    return sender


def _contact(*, workspace_id, party_id, contact_id, allow_archived=False):
    party = Party.objects.select_for_update().get(
        pk=party_id, workspace_id=workspace_id
    )
    if party.status == "ARCHIVED" and not allow_archived:
        raise ValidationError("Choose an active customer record.")
    contact = PartyContactMethod.objects.select_for_update().get(
        pk=contact_id,
        party_id=party_id,
        workspace_id=workspace_id,
    )
    if contact.contact_type not in {"PHONE", "MOBILE", "WHATSAPP"}:
        raise ValidationError("Choose a phone contact.")
    return contact


@transaction.atomic
def request_phone_check(
    *,
    workspace_id,
    party_id,
    contact_id,
    actor,
    channel,
    relationship,
    acknowledged,
    expected_revision,
):
    require_party_service_permission(
        workspace_id, actor, *PARTY_ACTION_PERMISSIONS["edit"]
    )
    if channel != "WHATSAPP" or relationship not in {
        "self",
        "representative",
    }:
        raise ValidationError("Choose a supported channel and contact relationship.")
    if not acknowledged:
        raise ValidationError(
            "The customer or authorised representative must request this check."
        )
    _lock_sender(workspace_id)
    contact = _contact(
        workspace_id=workspace_id, party_id=party_id, contact_id=contact_id
    )
    if expected_revision != contact.phone_revision:
        raise ValidationError("The contact changed. Review the current number first.")
    phone = normalize_phone(contact.value)
    if not phone:
        raise ValidationError("Save a valid phone number first.")
    sender = challenge_sender(workspace_id)
    if sender is None:
        raise ValidationError(
            "Customer WhatsApp checks are pending this business's accepted sender connection and activation."
        )
    now = timezone.now()
    recent = PartyPhoneChallenge.objects.filter(
        workspace_id=workspace_id, contact=contact
    )
    latest = recent.first()
    if latest and latest.issued_at > now - timedelta(seconds=60):
        raise ValidationError("Wait one minute before requesting another check.")
    if recent.filter(issued_at__gte=now - timedelta(hours=1)).count() >= 5:
        raise ValidationError("Too many checks for this contact. Try again later.")
    if (
        PartyPhoneChallenge.objects.filter(
            workspace_id=workspace_id,
            requested_by=actor,
            issued_at__gte=now - timedelta(hours=1),
        ).count()
        >= 20
    ):
        raise ValidationError("Your hourly customer-check limit is reached.")
    challenge = PartyPhoneChallenge(
        workspace_id=workspace_id,
        party_id=party_id,
        contact=contact,
        phone=phone,
        phone_revision=contact.phone_revision,
        channel=channel,
        relationship=relationship,
        requested_by=actor,
        expires_at=now + timedelta(minutes=15),
        sender_phone_id=sender.phone_number_id if sender else "",
        sender_revision=sender.configuration_revision if sender else 0,
        sender_business_revision=sender.verified_business_revision if sender else 0,
    )
    challenge.code_digest = code_digest(challenge_code(challenge), challenge.pk)
    challenge.save()
    return challenge


def _current(challenge, contact, now):
    latest = PartyPhoneChallenge.objects.filter(
        contact=contact, channel=challenge.channel
    ).first()
    return bool(
        not challenge.verified_at
        and challenge.expires_at > now
        and challenge.guesses < MAX_GUESSES
        and challenge.phone_revision == contact.phone_revision
        and challenge.party_id == contact.party_id
        and challenge.phone == normalize_phone(contact.value)
        and latest
        and latest.pk == challenge.pk
    )


def whatsapp_instructions(challenge, sender):
    code = challenge_code(challenge)
    line = f"ROKKAD-CONTACT {challenge.pk.hex} {code}"
    return {
        "line": line,
        "url": "https://wa.me/"
        + sender.verified_phone.removeprefix("+")
        + "?"
        + urlencode({"text": line}),
    }


@transaction.atomic
def receive_whatsapp_check(*, workspace_id, phone_number_id, sender_phone, body):
    """Only the HMAC/phone-ID authenticated Workspace webhook calls this."""
    import re
    import uuid

    match = re.fullmatch(
        r"ROKKAD-CONTACT ([a-f0-9]{32}) ([a-f0-9]{32})", str(body).strip()
    )
    if not match:
        return False
    # Read routing keys first, then use the same Party/contact/challenge lock order
    # as issue/confirm/edit. Never infer Workspace identity from a phone number.
    candidate = PartyPhoneChallenge.objects.filter(
        pk=uuid.UUID(match[1]), workspace_id=workspace_id, channel="WHATSAPP"
    ).first()
    if candidate is None:
        return False
    _lock_sender(workspace_id)
    contact = _contact(
        workspace_id=workspace_id,
        party_id=candidate.party_id,
        contact_id=candidate.contact_id,
    )
    challenge = PartyPhoneChallenge.objects.select_for_update().get(pk=candidate.pk)
    sender = challenge_sender(workspace_id)
    now = timezone.now()
    if (
        not sender
        or sender.phone_number_id != phone_number_id
        or challenge.sender_phone_id != phone_number_id
        or challenge.sender_revision != sender.configuration_revision
        or challenge.sender_business_revision != sender.verified_business_revision
    ):
        return False
    if (
        not _current(challenge, contact, now)
        or normalize_phone(sender_phone) != challenge.phone
    ):
        return False
    challenge.guesses += 1
    matched = matches_code(challenge, match[2])
    if matched:
        challenge.verified_at = now
    challenge.save(update_fields=["guesses", "verified_at"])
    return matched


@transaction.atomic
def record_contact_consent(
    *,
    workspace_id,
    party_id,
    contact_id,
    actor,
    channel,
    granted,
    relationship,
    acknowledged,
    expected_revision,
):
    require_party_service_permission(
        workspace_id, actor, *PARTY_ACTION_PERMISSIONS["edit"]
    )
    _lock_sender(workspace_id)
    contact = _contact(
        workspace_id=workspace_id, party_id=party_id, contact_id=contact_id
    )
    if expected_revision != contact.phone_revision or not normalize_phone(
        contact.value
    ):
        raise ValidationError(
            "Review the current phone number before recording a choice."
        )
    if channel != "WHATSAPP" or relationship not in {
        "self",
        "representative",
    }:
        raise ValidationError("Choose a supported channel and contact relationship.")
    if not acknowledged or not isinstance(granted, bool):
        raise ValidationError(
            "Record the customer's explicit choice separately from verification."
        )
    return PartyContactConsent.objects.create(
        workspace_id=workspace_id,
        party_id=party_id,
        contact=contact,
        phone=normalize_phone(contact.value),
        phone_revision=contact.phone_revision,
        channel=channel,
        granted=granted,
        relationship=relationship,
        recorded_by=actor,
    )


def contact_channel_state(contact, channel="WHATSAPP"):
    if channel != "WHATSAPP":
        raise ValidationError("Only WhatsApp choices are available in this workflow.")
    contact.refresh_from_db()
    proof = PartyPhoneChallenge.objects.filter(
        workspace_id=contact.workspace_id,
        party_id=contact.party_id,
        contact=contact,
        phone_revision=contact.phone_revision,
        channel=channel,
        verified_at__isnull=False,
        phone=normalize_phone(contact.value),
    ).first()
    if proof:
        sender = challenge_sender(contact.workspace_id)
        if (
            not sender
            or proof.sender_phone_id != sender.phone_number_id
            or proof.sender_revision != sender.configuration_revision
            or proof.sender_business_revision != sender.verified_business_revision
        ):
            proof = None
    consent = PartyContactConsent.objects.filter(
        workspace_id=contact.workspace_id,
        party_id=contact.party_id,
        contact=contact,
        phone_revision=contact.phone_revision,
        channel=channel,
        purpose="requested_documents",
    ).first()
    if consent and consent.granted:
        # An authenticated STOP for this business/number also covers other Party
        # rows with that shared number until a later explicit customer choice.
        stopped = PartyContactConsent.objects.filter(
            workspace_id=contact.workspace_id,
            phone=consent.phone,
            channel=channel,
            source="customer_whatsapp",
            granted=False,
            recorded_at__gte=consent.recorded_at,
        ).exists()
        if stopped:
            consent.granted = False
    return {
        "verified_at": proof.verified_at if proof else None,
        "consent": (
            "Granted"
            if consent and consent.granted
            else "Withdrawn" if consent else "Not recorded"
        ),
    }


@transaction.atomic
def receive_customer_stop(*, workspace_id, sender_phone, message_id):
    _lock_sender(workspace_id)
    phone = normalize_phone(sender_phone)
    if not phone or not message_id or len(message_id) > 150:
        return 0
    contacts = PartyContactMethod.objects.filter(
        workspace_id=workspace_id, contact_type__in=("PHONE", "MOBILE", "WHATSAPP")
    ).order_by("party_id", "pk")
    count = 0
    for candidate in contacts:
        try:
            if normalize_phone(candidate.value) != phone:
                continue
        except ValidationError:
            continue
        contact = _contact(
            workspace_id=workspace_id,
            party_id=candidate.party_id,
            contact_id=candidate.pk,
            allow_archived=True,
        )
        if normalize_phone(contact.value) != phone:
            continue
        _, created = PartyContactConsent.objects.get_or_create(
            workspace_id=workspace_id,
            contact=contact,
            provider_event_id=message_id,
            defaults={
                "party_id": contact.party_id,
                "phone": phone,
                "phone_revision": contact.phone_revision,
                "channel": "WHATSAPP",
                "granted": False,
                "relationship": "self",
                "source": "customer_whatsapp",
            },
        )
        count += int(created)
    return count


@transaction.atomic
def process_customer_phone_messages(
    payload, *, workspace_id, phone_number_id, configuration_revision
):
    """Called after Meta HMAC and exact Workspace phone-ID validation only."""
    if not any(
        (change.get("value") or {}).get("messages")
        for entry in payload.get("entry") or []
        for change in entry.get("changes") or []
    ):
        return {"phone_checks_confirmed": 0, "phone_choices_withdrawn": 0}
    integration = _lock_sender(workspace_id)
    if (
        not integration
        or integration.phone_number_id != phone_number_id
        or integration.configuration_revision != configuration_revision
    ):
        return {"phone_checks_confirmed": 0, "phone_choices_withdrawn": 0}
    confirmed = stopped = 0
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            if (
                str((value.get("metadata") or {}).get("phone_number_id") or "")
                != phone_number_id
            ):
                continue
            for message in value.get("messages") or []:
                if not isinstance(message, dict) or message.get("type") != "text":
                    continue
                body = (message.get("text") or {}).get("body") or ""
                if not isinstance(body, str):
                    continue
                try:
                    phone = normalize_phone(
                        "+" + str(message.get("from") or "").removeprefix("+")
                    )
                    if body.strip().upper() == "STOP":
                        stopped += receive_customer_stop(
                            workspace_id=workspace_id,
                            sender_phone=phone,
                            message_id=str(message.get("id") or ""),
                        )
                    elif body.startswith("ROKKAD-CONTACT "):
                        confirmed += int(
                            receive_whatsapp_check(
                                workspace_id=workspace_id,
                                phone_number_id=phone_number_id,
                                sender_phone=phone,
                                body=body,
                            )
                        )
                except ValidationError:
                    continue
    return {"phone_checks_confirmed": confirmed, "phone_choices_withdrawn": stopped}
