"""Signed-in account phone confirmation, independent of Workspace authority."""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import AccountPhoneChallenge, UserProfile
from apps.tenancy.context import current_workspace_id
from helpers.phone_verification import (
    CODE_LIFETIME,
    MAX_GUESSES,
    challenge_code,
    code_digest,
    matches_code,
    normalize_phone,
    sms_ready,
)


def _self(actor):
    if not actor or not actor.is_authenticated or not actor.is_active:
        raise PermissionDenied("An active signed-in account is required.")
    if current_workspace_id() is not None:
        raise PermissionDenied("Personal phone verification requires account context.")


@transaction.atomic
def request_account_sms(*, actor, phone, acknowledged):
    _self(actor)
    if not acknowledged:
        raise ValidationError("Confirm that you requested this phone check.")
    phone = normalize_phone(phone)
    if not phone:
        raise ValidationError("Enter your personal phone number.")
    if not phone.startswith("+91"):
        raise ValidationError("The first SMS pilot supports Indian numbers only.")
    if not sms_ready():
        raise ValidationError(
            "SMS verification is awaiting provider setup. You can continue using your account."
        )
    profile = UserProfile.objects.select_for_update().get(user=actor)
    now = timezone.now()
    recent = AccountPhoneChallenge.objects.filter(user=actor)
    latest = recent.first()
    if latest and latest.issued_at > now - timedelta(seconds=60):
        raise ValidationError("Wait one minute before requesting another code.")
    if recent.filter(issued_at__gte=now - timedelta(hours=1)).count() >= 5:
        raise ValidationError("Too many phone checks. Try again later.")
    if recent.filter(issued_at__gte=now - timedelta(days=1)).count() >= 10:
        raise ValidationError("The daily phone-check limit is reached.")
    if profile.phone_number != phone:
        profile.phone_number = phone
        profile.save(update_fields=["phone_number"])
        profile.refresh_from_db()
    challenge = AccountPhoneChallenge(
        user=actor,
        phone=phone,
        phone_revision=profile.phone_revision,
        expires_at=now + CODE_LIFETIME,
    )
    challenge.code_digest = code_digest(
        challenge_code(challenge, purpose="account-phone"), challenge.pk
    )
    challenge.save()
    return challenge


def confirm_account_sms(*, actor, challenge_id, code):
    _self(actor)
    # Failed guesses must commit too; report failure outside the atomic block.
    with transaction.atomic():
        profile = UserProfile.objects.select_for_update().get(user=actor)
        challenge = AccountPhoneChallenge.objects.select_for_update().get(
            pk=challenge_id, user=actor
        )
        now = timezone.now()
        valid = (
            not challenge.verified_at
            and challenge.expires_at > now
            and challenge.guesses < MAX_GUESSES
            and challenge.phone == profile.phone_number
            and challenge.phone_revision == profile.phone_revision
            and challenge.delivery_state in {"accepted", "claimed", "unknown"}
            and AccountPhoneChallenge.objects.filter(user=actor).first().pk
            == challenge.pk
        )
        if not valid:
            error = "This code is expired, already used, or belongs to a previous number/check."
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


def account_phone_state(user):
    profile = UserProfile.objects.get(user=user)
    proof = AccountPhoneChallenge.objects.filter(
        user=user,
        phone=profile.phone_number or "",
        phone_revision=profile.phone_revision,
        verified_at__isnull=False,
    ).first()
    return {
        "number": profile.phone_number or "",
        "sms_verified_at": proof.verified_at if proof else None,
    }
