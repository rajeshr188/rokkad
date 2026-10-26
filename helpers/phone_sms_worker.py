"""Explicit bounded worker; no scheduler, retry, or request-time dispatch."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction
from django.utils import timezone

from accounts.models import AccountPhoneChallenge, UserProfile
from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from helpers.phone_verification import challenge_code, send_sms_code, sms_ready


def _assert_operator(operator_id):
    if (
        not get_user_model()
        .objects.filter(pk=operator_id, is_active=True, is_superuser=True)
        .exists()
    ):
        raise PermissionDenied("An active platform operator is required.")
    if connection.in_atomic_block:
        raise RuntimeError("SMS worker must run outside caller transactions.")


def _claim_account(user_id):
    with transaction.atomic():
        # Serialize the global account partition's cap across worker processes.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(713905261)")
        profile = UserProfile.objects.select_for_update().get(user_id=user_id)
        now = timezone.now()
        if (
            AccountPhoneChallenge.objects.filter(
                claimed_at__date=timezone.localdate()
            ).count()
            >= settings.PHONE_SMS_WORKER_DAILY_LIMIT
        ):
            return None
        challenge = (
            AccountPhoneChallenge.objects.select_for_update()
            .filter(
                user_id=user_id,
                delivery_state="queued",
                expires_at__gt=now,
            )
            .first()
        )
        if not challenge:
            return None
        latest = AccountPhoneChallenge.objects.filter(user_id=user_id).first()
        valid = (
            challenge.pk == latest.pk
            and challenge.phone_revision == profile.phone_revision
            and challenge.phone == profile.phone_number
            and profile.user.is_active
        )
        challenge.delivery_state = "claimed" if valid else "cancelled"
        challenge.claimed_at = now if valid else None
        challenge.save(update_fields=["delivery_state", "claimed_at"])
        return challenge if valid else None


def _claim_customer(workspace_id):
    from apps.tenant_apps.party.models import (
        Party,
        PartyContactMethod,
        PartyPhoneChallenge,
    )
    from apps.tenant_apps.party.access import PARTY_ACTION_PERMISSIONS
    from apps.tenant_apps.party.services.action_access import (
        require_party_service_permission,
    )

    with workspace_context(workspace_id):
        Company.objects.select_for_update().get(pk=workspace_id)
        now = timezone.now()
        if (
            PartyPhoneChallenge.objects.filter(
                workspace_id=workspace_id, claimed_at__date=timezone.localdate()
            ).count()
            >= settings.PHONE_SMS_WORKER_DAILY_LIMIT
        ):
            return None
        candidate = PartyPhoneChallenge.objects.filter(
            workspace_id=workspace_id,
            channel="SMS",
            delivery_state="queued",
            expires_at__gt=now,
        ).first()
        if not candidate:
            return None
        party = Party.objects.select_for_update().get(
            pk=candidate.party_id, workspace_id=workspace_id
        )
        contact = PartyContactMethod.objects.select_for_update().get(
            pk=candidate.contact_id, workspace_id=workspace_id
        )
        challenge = PartyPhoneChallenge.objects.select_for_update().get(pk=candidate.pk)
        latest = PartyPhoneChallenge.objects.filter(
            contact=contact, channel="SMS"
        ).first()
        valid = (
            challenge.pk == latest.pk
            and challenge.phone_revision == contact.phone_revision
            and challenge.delivery_state == "queued"
            and party.status != "ARCHIVED"
        )
        try:
            require_party_service_permission(
                workspace_id, challenge.requested_by, *PARTY_ACTION_PERMISSIONS["edit"]
            )
        except PermissionDenied:
            valid = False
        challenge.delivery_state = "claimed" if valid else "cancelled"
        challenge.claimed_at = now if valid else None
        challenge.save(update_fields=["delivery_state", "claimed_at"])
        return challenge if valid else None


def run_phone_sms(*, operator_id, account_id=None, workspace_id=None, limit=1):
    _assert_operator(operator_id)
    if bool(account_id) == bool(workspace_id) or not 1 <= limit <= 10:
        raise ValueError(
            "Choose one explicit account or Workspace, with a limit of 1 to 10."
        )
    if not sms_ready():
        return {
            "claimed": 0,
            "accepted": 0,
            "failed": 0,
            "unknown": 0,
            "disabled": True,
        }
    summary = {
        "claimed": 0,
        "accepted": 0,
        "failed": 0,
        "unknown": 0,
        "disabled": False,
    }
    for _ in range(limit):
        challenge = (
            _claim_account(account_id) if account_id else _claim_customer(workspace_id)
        )
        if challenge is None:
            break
        summary["claimed"] += 1
        code = challenge_code(
            challenge, purpose="account-phone" if account_id else "party-phone"
        )
        outcome, provider_id = send_sms_code(challenge.phone, code)
        # A process interruption leaves claimed: unknown, never a retry candidate.
        if account_id:
            AccountPhoneChallenge.objects.filter(
                pk=challenge.pk, delivery_state="claimed"
            ).update(
                delivery_state=outcome,
                provider_id=provider_id,
            )
        else:
            from apps.tenant_apps.party.models import PartyPhoneChallenge

            with workspace_context(workspace_id):
                PartyPhoneChallenge.objects.filter(
                    pk=challenge.pk, delivery_state="claimed"
                ).update(
                    delivery_state=outcome,
                    provider_id=provider_id,
                )
        summary[outcome] += 1
    return summary
