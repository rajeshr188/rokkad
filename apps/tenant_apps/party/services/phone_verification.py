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
from helpers.phone_verification import (
    CODE_LIFETIME,
    MAX_GUESSES,
    challenge_code,
    code_digest,
    matches_code,
    normalize_phone,
    sms_ready,
)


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
    if channel not in {"SMS", "WHATSAPP"} or relationship not in {
        "self",
        "representative",
    }:
        raise ValidationError("Choose a supported channel and contact relationship.")
    if not acknowledged:
        raise ValidationError(
            "The customer or authorised representative must request this check."
        )
    contact = _contact(
        workspace_id=workspace_id, party_id=party_id, contact_id=contact_id
    )
    if expected_revision != contact.phone_revision:
        raise ValidationError("The contact changed. Review the current number first.")
    phone = normalize_phone(contact.value)
    if not phone:
        raise ValidationError("Save a valid phone number first.")
    sender = None
    if channel == "SMS":
        if not phone.startswith("+91"):
            raise ValidationError("The first SMS pilot supports Indian numbers only.")
        if not sms_ready():
            raise ValidationError(
                "SMS verification is awaiting provider setup. Ordinary customer records remain available."
            )
    else:
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            verified_workspace_sender,
        )

        if not getattr(settings, "WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED", False):
            raise ValidationError(
                "Customer WhatsApp verification is awaiting channel acceptance."
            )
        sender = verified_workspace_sender(workspace_id)
        if sender is None:
            raise ValidationError(
                "Connect and check this Workspace's business sender first."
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
        expires_at=now + (CODE_LIFETIME if channel == "SMS" else timedelta(minutes=15)),
        delivery_state="queued" if channel == "SMS" else "not_needed",
        sender_phone_id=sender.phone_number_id if sender else "",
        sender_revision=sender.configuration_revision if sender else 0,
        sender_business_revision=sender.verified_business_revision if sender else 0,
    )
    challenge.code_digest = code_digest(
        challenge_code(challenge, purpose="party-phone"), challenge.pk
    )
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


def confirm_customer_sms(
    *, workspace_id, party_id, contact_id, actor, challenge_id, code
):
    require_party_service_permission(
        workspace_id, actor, *PARTY_ACTION_PERMISSIONS["edit"]
    )
    with transaction.atomic():
        contact = _contact(
            workspace_id=workspace_id, party_id=party_id, contact_id=contact_id
        )
        challenge = PartyPhoneChallenge.objects.select_for_update().get(
            pk=challenge_id,
            workspace_id=workspace_id,
            party_id=party_id,
            contact=contact,
            channel="SMS",
        )
        now = timezone.now()
        if not _current(challenge, contact, now) or challenge.delivery_state not in {
            "accepted",
            "claimed",
            "unknown",
        }:
            error = "This code is expired, used, or belongs to a previous number/check."
        else:
            challenge.guesses += 1
            if matches_code(challenge, str(code).strip()):
                challenge.verified_at = now
                error = ""
            else:
                error = "The code does not match."
            challenge.save(update_fields=["guesses", "verified_at"])
    if error:
        raise ValidationError(error)
    return challenge


def whatsapp_instructions(challenge, sender):
    code = challenge_code(challenge, purpose="party-phone")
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
    from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
        verified_workspace_sender,
    )

    if not getattr(settings, "WORKSPACE_WHATSAPP_PHONE_CHALLENGES_ENABLED", False):
        return False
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
    contact = _contact(
        workspace_id=workspace_id,
        party_id=candidate.party_id,
        contact_id=candidate.contact_id,
    )
    challenge = PartyPhoneChallenge.objects.select_for_update().get(pk=candidate.pk)
    sender = verified_workspace_sender(workspace_id)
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
    contact = _contact(
        workspace_id=workspace_id, party_id=party_id, contact_id=contact_id
    )
    if expected_revision != contact.phone_revision or not normalize_phone(
        contact.value
    ):
        raise ValidationError(
            "Review the current phone number before recording a choice."
        )
    if channel not in {"SMS", "WHATSAPP"} or relationship not in {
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


def contact_channel_state(contact, channel):
    proof = PartyPhoneChallenge.objects.filter(
        workspace_id=contact.workspace_id,
        party_id=contact.party_id,
        contact=contact,
        phone_revision=contact.phone_revision,
        channel=channel,
        verified_at__isnull=False,
    ).first()
    if proof and channel == "WHATSAPP":
        from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
            verified_workspace_sender,
        )

        sender = verified_workspace_sender(contact.workspace_id)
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
    from django.db.models import Q

    phone = normalize_phone(sender_phone)
    if not phone or not message_id or len(message_id) > 150:
        return 0
    known = PartyContactConsent.objects.filter(
        workspace_id=workspace_id, phone=phone
    ).values("contact_id")
    checked = PartyPhoneChallenge.objects.filter(
        workspace_id=workspace_id, phone=phone
    ).values("contact_id")
    contacts = (
        PartyContactMethod.objects.filter(workspace_id=workspace_id)
        .filter(Q(value=phone) | Q(pk__in=known) | Q(pk__in=checked))
        .order_by("party_id", "pk")
    )
    count = 0
    for candidate in contacts:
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


def process_customer_phone_messages(payload, *, workspace_id, phone_number_id):
    """Called after Meta HMAC and exact Workspace phone-ID validation only."""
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


def require_customer_whatsapp(*, job, recipient_phone):
    """Customer traffic never falls back to the platform sender or old booleans."""
    from apps.tenancy.context import current_workspace_id
    from apps.tenant_apps.notify_v2.services.whatsapp_onboarding import (
        verified_workspace_sender,
    )

    if not getattr(settings, "WORKSPACE_WHATSAPP_CUSTOMER_MESSAGING_ENABLED", False):
        raise ValidationError(
            "Customer WhatsApp messaging is awaiting channel acceptance."
        )
    workspace_id = current_workspace_id()
    if (
        not workspace_id
        or job.workspace_id != workspace_id
        or verified_workspace_sender(workspace_id) is None
    ):
        raise ValidationError("A verified Workspace business sender is required.")
    recipient = job.event.recipient
    payload = job.event.payload or {}
    # New customer sends must explicitly name the Party contact and supported
    # purpose. A number match or legacy consent_flags cannot choose the subject.
    contact_id = payload.get("phone_contact_id") if isinstance(payload, dict) else None
    if (
        not recipient
        or not recipient.party_id
        or type(contact_id) is not int
        or payload.get("phone_consent_purpose") != "requested_documents"
    ):
        raise ValidationError(
            "The requested document must identify its customer contact and messaging purpose."
        )
    contact = PartyContactMethod.objects.filter(
        pk=contact_id, workspace_id=workspace_id, party_id=recipient.party_id
    ).first()
    if not contact or normalize_phone(contact.value) != normalize_phone(
        recipient_phone
    ):
        raise ValidationError(
            "The current customer contact does not match this recipient."
        )
    if contact.party.status == "ARCHIVED":
        raise ValidationError("Customer messages cannot use an archived Party.")
    state = contact_channel_state(contact, "WHATSAPP")
    if not state["verified_at"] or state["consent"] != "Granted":
        raise ValidationError(
            "Current WhatsApp phone control and separate customer consent are required."
        )
