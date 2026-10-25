"""Consented account-holder self-test, separate from customer KYC evidence."""

from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from ..models import Party, PartySandboxKYCSession, PartySandboxKYCUsage
from .action_access import require_party_service_permission
from .surepass_sandbox import SurepassSandboxClient, SurepassSandboxError

SELF_TEST_CONSENT_VERSION = "self-test-2026-10-25"
UNCERTAIN_STATES = ("uncertain", "cancelled_uncertain")


def sandbox_available(workspace_id, actor_id=None):
    return bool(
        settings.SUREPASS_SANDBOX_ENABLED
        and settings.SUREPASS_SANDBOX_SELF_TEST_ENABLED
        and not settings.DEBUG
        and str(actor_id) in settings.SUREPASS_SANDBOX_TESTER_IDS
        and str(workspace_id) in settings.SUREPASS_SANDBOX_WORKSPACE_IDS
        and settings.SUREPASS_SANDBOX_TOKEN
    )


def _authorize(workspace_id, actor):
    require_party_service_permission(workspace_id, actor, "contact.edit", "data.edit")
    if not sandbox_available(workspace_id, actor.pk):
        raise PermissionDenied("DigiLocker sandbox is not enabled for this workspace.")


def current_session(*, party, actor):
    return (
        PartySandboxKYCSession.objects.filter(
            workspace_id=party.workspace_id,
            party=party,
            created_by=actor,
        )
        .filter(Q(expires_at__gt=timezone.now()) | Q(state__in=UNCERTAIN_STATES))
        .first()
    )


@transaction.atomic
def start_session(*, workspace_id, party_id, actor, acknowledged):
    _authorize(workspace_id, actor)
    if acknowledged is not True:
        raise SurepassSandboxError(
            "Consent to testing with your own DigiLocker account is required."
        )
    party = Party.objects.select_for_update().get(
        pk=party_id, workspace_id=workspace_id
    )
    if party.status == Party.PartyStatus.ARCHIVED:
        raise SurepassSandboxError("Archived customers cannot start sandbox sessions.")
    # Serialize ordinary duplicate submissions from every staff member. Never
    # automatically retry an ambiguous remote initialization.
    if party.sandbox_kyc_sessions.filter(state__in=UNCERTAIN_STATES).exists():
        raise SurepassSandboxError(
            "A previous provider result is uncertain. Reconcile it before starting another test; expiry does not authorize a retry."
        )
    if party.sandbox_kyc_sessions.filter(expires_at__gt=timezone.now()).exists():
        raise SurepassSandboxError(
            "A recent sandbox session exists. Wait for its expiry before starting again."
        )
    attempt = PartySandboxKYCSession.objects.create(
        workspace_id=workspace_id,
        party=party,
        created_by=actor,
        consent_version=SELF_TEST_CONSENT_VERSION,
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    try:
        session = SurepassSandboxClient(settings.SUREPASS_SANDBOX_TOKEN).initialize()
    except SurepassSandboxError:
        return (
            attempt,
            None,
            "Initialization was not confirmed. Reconciliation is required before another test; expiry does not authorize a retry.",
        )
    attempt.client_id = session.client_id
    attempt.state = "pending"
    attempt.expires_at = timezone.now() + timedelta(seconds=session.expires_in)
    attempt.save(update_fields=["client_id", "state", "expires_at"])
    return (
        attempt,
        session.url,
        "Open DigiLocker in a new tab, then return here to check the result.",
    )


@transaction.atomic
@sensitive_variables()
def check_session(*, workspace_id, party_id, session_id, actor):
    _authorize(workspace_id, actor)
    party = Party.objects.select_for_update().get(
        pk=party_id, workspace_id=workspace_id
    )
    if party.status == Party.PartyStatus.ARCHIVED:
        raise SurepassSandboxError("Archived customers cannot check sandbox sessions.")
    try:
        attempt = PartySandboxKYCSession.objects.select_for_update().get(
            pk=session_id, workspace_id=workspace_id, party=party, created_by=actor
        )
    except PartySandboxKYCSession.DoesNotExist:
        raise PermissionDenied("Sandbox session is unavailable.") from None
    if attempt.consent_version != SELF_TEST_CONSENT_VERSION:
        raise SurepassSandboxError(
            "This session has no current self-test consent. Start a new session after expiry."
        )
    if attempt.expires_at <= timezone.now() or attempt.state != "pending":
        raise SurepassSandboxError(
            "This session has expired or has already been checked to completion."
        )
    client = SurepassSandboxClient(settings.SUREPASS_SANDBOX_TOKEN)
    preview = None
    try:
        status = client.status(attempt.client_id)
        if status == "pending":
            return (
                attempt,
                None,
                "DigiLocker is still pending. Complete the test journey before checking again.",
            )
        if status == "completed_aadhaar_linked":
            preview = client.address_preview(attempt.client_id)
            attempt.state = "previewed"
            message = "Sandbox preview only. No customer information or verification flag has been changed."
        else:
            attempt.state = (
                "no_aadhaar" if status == "completed_without_aadhaar" else "failed"
            )
            message = "No Aadhaar address is available from this session."
    except SurepassSandboxError:
        attempt.state = "uncertain"
        message = "The result could not be confirmed. This session will not be automatically retried."
    attempt.save(update_fields=["state"])
    # Revocation/lifecycle changes during the remote request must also deny display.
    _authorize(workspace_id, actor)
    if preview is not None:
        # Shadow measurement only: delivery and durable dispatch are separate
        # production prerequisites. Neither save nor cancel changes this record.
        PartySandboxKYCUsage.objects.create(workspace_id=workspace_id, session=attempt)
    return attempt, preview, message


@transaction.atomic
def cancel_session(*, workspace_id, party_id, session_id, actor):
    """Withdraw local test permission; never claim remote cancellation/deletion."""
    from apps.orgs.audit import AuditLog

    _authorize(workspace_id, actor)
    party = Party.objects.select_for_update().get(
        pk=party_id, workspace_id=workspace_id
    )
    try:
        attempt = PartySandboxKYCSession.objects.select_for_update().get(
            pk=session_id, workspace_id=workspace_id, party=party, created_by=actor
        )
    except PartySandboxKYCSession.DoesNotExist:
        raise PermissionDenied("Sandbox session is unavailable.") from None
    if attempt.state in ("cancelled", "cancelled_uncertain"):
        return attempt
    if attempt.state not in ("pending", "previewed", "uncertain"):
        raise SurepassSandboxError(
            "This test has already finished. Manage any saved address in Addresses."
        )
    previous = attempt.state
    attempt.state = "cancelled_uncertain" if previous == "uncertain" else "cancelled"
    attempt.save(update_fields=["state"])
    AuditLog.log(
        "DATA_UPDATE",
        user=actor,
        company=party.workspace,
        content_object=attempt,
        description="Stopped local DigiLocker test retrieval and address saving.",
        data={
            "operation": "PARTY_SANDBOX_KYC_CANCEL",
            "party_id": party.pk,
            "session_id": attempt.pk,
            "previous_state": previous,
            "consent_version": attempt.consent_version,
            "remote_cancellation_confirmed": False,
        },
    )
    return attempt
