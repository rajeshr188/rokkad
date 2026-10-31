"""Explicit single-message transport tests. Ordinary customer dispatch stays closed."""

import hashlib
import re
import uuid
from contextvars import ContextVar
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.platform_whatsapp.configuration import configuration_fingerprint
from apps.platform_whatsapp.models import Contact, Suppression
from apps.subscriptions.access_policy import require_business_write
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.notify_v2.models import (
    NotificationEvent,
    NotificationEventType,
    NotificationJob,
    NotificationRecipient,
    NotificationTemplate,
    WhatsAppAcceptanceRun,
    WhatsAppAcceptanceResult,
    WhatsAppCloudIntegration,
    WhatsAppCloudWebhookReceipt,
)
from .whatsapp_integration import get_whatsapp_cloud_credentials
from .whatsapp_onboarding import (
    check_workspace_sender,
    meta_get,
    verified_workspace_sender,
)

_test_permit = ContextVar("notify_whatsapp_test_permit", default=None)
SALT = "workspace-whatsapp-test-v1"


def _authority(workspace_id, actor):
    if (
        current_workspace_id() != workspace_id
        or not actor
        or not actor.is_active
        or not get_user_model().objects.filter(pk=actor.pk, is_active=True).exists()
    ):
        raise PermissionDenied("An active actor in the matching Workspace is required.")
    workspace = Company.objects.get(pk=workspace_id)
    resolve_workspace_access(actor=actor, workspace=workspace).require(
        "workspace.settings.manage"
    )
    require_business_write(workspace)
    return workspace


def _personal_contact(actor):
    contact = Contact.objects.filter(user=actor).first()
    if (
        not contact
        or contact.state != Contact.State.VERIFIED
        or not contact.phone
        or contact.sender_fingerprint != configuration_fingerprint()
        or Suppression.objects.filter(
            phone_hash=hashlib.sha256(contact.phone.encode()).hexdigest()
        ).exists()
    ):
        raise ValidationError(
            "Pair your own personal WhatsApp number in account settings first."
        )
    return contact


def _approved_template(integration, template):
    if (
        not template.is_active
        or template.channel != "WHATSAPP"
        or template.event_type.domain != "GENERAL"
        or not template.event_type.is_active
    ):
        raise ValidationError(
            "Choose an active general-purpose WhatsApp connection-test template."
        )
    name = template.layout_key.strip()
    if not re.fullmatch(r"[a-z0-9_]{1,512}", name):
        raise ValidationError(
            "The template needs its exact Meta name in the provider template field."
        )
    credentials = get_whatsapp_cloud_credentials(integration.workspace_id)
    data = meta_get(
        credentials,
        f"{integration.business_account_id}/message_templates",
        {
            "name": name,
            "fields": "id,name,status,language,components,category",
            "limit": 100,
        },
    )
    if not isinstance(data.get("data"), list):
        raise ValidationError("Meta returned no valid template list.")
    matches = [
        row
        for row in data["data"]
        if isinstance(row, dict)
        and row.get("name") == name
        and row.get("language") == template.locale
    ]
    if len(matches) != 1 or matches[0].get("status") != "APPROVED":
        raise ValidationError(
            "Meta has not confirmed this exact template and language as approved."
        )
    row = matches[0]
    components = row.get("components")
    if (
        row.get("category") != "UTILITY"
        or not isinstance(components, list)
        or len(components) != 1
        or not isinstance(components[0], dict)
        or components[0].get("type") != "BODY"
    ):
        raise ValidationError(
            "Use a utility test template with one plain text body only."
        )
    body = components[0].get("text", "")
    if (
        not isinstance(body, str)
        or not body
        or "{{" in body
        or body != template.body_template
        or not str(row.get("id", "")).isdigit()
    ):
        raise ValidationError(
            "The test template must have a matching static body with no variables."
        )
    return str(row["id"]), body, {"name": name, "language": {"code": template.locale}}


def _review_facts(workspace_id, actor, template_id):
    workspace = _authority(workspace_id, actor)
    integration = check_workspace_sender(workspace_id=workspace_id, actor=actor)
    if (
        not integration.is_enabled
        or integration.callback_verified_revision != integration.configuration_revision
        or not integration.callback_verified_at
    ):
        raise ValidationError(
            "Verify this configuration's Workspace callback in Meta first."
        )
    contact = _personal_contact(actor)
    if contact.phone == integration.verified_phone:
        raise ValidationError(
            "Your personal test recipient must differ from the business sender."
        )
    template = NotificationTemplate.objects.select_related("event_type").get(
        pk=template_id, workspace_id=workspace_id
    )
    provider_id, body, provider_template = _approved_template(integration, template)
    return {
        "workspace": workspace_id,
        "actor": actor.pk,
        "integration": integration.pk,
        "configuration_revision": integration.configuration_revision,
        "business_revision": workspace.phone_revision,
        "phone_number_id": integration.phone_number_id,
        "sender_phone": integration.verified_phone,
        "contact": contact.pk,
        "contact_revision": contact.revision,
        "recipient_phone": contact.phone,
        "template": template.pk,
        "template_version": template.version,
        "provider_template_id": provider_id,
        "message_body": body,
        "provider_payload": {
            "messaging_product": "whatsapp",
            "to": contact.phone,
            "type": "template",
            "template": provider_template,
        },
    }


def preview_acceptance(*, workspace_id, actor, template_id):
    """Explicit POST only: bounded Meta GETs; no event, job, consent or message."""
    facts = _review_facts(workspace_id, actor, template_id)
    facts["nonce"] = str(uuid.uuid4())
    return facts, signing.dumps(facts, salt=SALT, compress=True)


@transaction.atomic
def confirm_acceptance(*, workspace_id, actor, token, consent):
    _authority(workspace_id, actor)
    if consent is not True:
        raise ValidationError(
            "Confirm this one test to your own number separately from other choices."
        )
    try:
        frozen = signing.loads(token, salt=SALT, max_age=900)
    except signing.BadSignature:
        raise ValidationError(
            "The test review expired or is invalid. Review it again."
        ) from None
    if frozen.get("workspace") != workspace_id or frozen.get("actor") != actor.pk:
        raise PermissionDenied("This review belongs to another actor or Workspace.")
    # Company lock serializes double confirmation and business/config edits.
    Company.objects.select_for_update().get(pk=workspace_id)
    existing = WhatsAppAcceptanceRun.objects.filter(pk=frozen["nonce"]).first()
    if existing:
        return existing
    current = _review_facts(workspace_id, actor, frozen["template"])
    if current != {key: value for key, value in frozen.items() if key != "nonce"}:
        raise ValidationError(
            "The connection, recipient or template changed. Review again."
        )
    event_type, _ = NotificationEventType.objects.get_or_create(
        key="notify.whatsapp.connection_test",
        defaults={"name": "Requested WhatsApp connection test", "domain": "GENERAL"},
    )
    recipient = NotificationRecipient.objects.create(
        name_snapshot="Initiating administrator", phone=current["recipient_phone"]
    )
    event = NotificationEvent.objects.create(
        event_type=event_type,
        recipient=recipient,
        source_app="notify_v2",
        source_model="WhatsAppAcceptanceRun",
        source_pk=frozen["nonce"],
        dedupe_key=f"whatsapp-test:{frozen['nonce']}",
    )
    job = NotificationJob.objects.create(
        event=event, channel="WHATSAPP", template_id=current["template"]
    )
    return WhatsAppAcceptanceRun.objects.create(
        id=uuid.UUID(frozen["nonce"]),
        workspace_id=workspace_id,
        actor=actor,
        job=job,
        integration_id=current["integration"],
        configuration_revision=current["configuration_revision"],
        business_revision=current["business_revision"],
        phone_number_id=current["phone_number_id"],
        sender_phone=current["sender_phone"],
        contact_id=current["contact"],
        contact_revision=current["contact_revision"],
        recipient_phone=current["recipient_phone"],
        template_id=current["template"],
        template_version=current["template_version"],
        provider_template_id=current["provider_template_id"],
        provider_payload=current["provider_payload"],
        message_body=current["message_body"],
        expires_at=timezone.now() + timedelta(hours=24),
    )


def receipt_matches_acceptance(job, receipt):
    run = WhatsAppAcceptanceRun.objects.filter(job=job).first()
    if not run:
        return True
    return (
        receipt.phone_number_id == run.phone_number_id
        and receipt.configuration_revision == run.configuration_revision
        and str(receipt.payload.get("recipient_id", ""))
        == run.recipient_phone.removeprefix("+")
    )


def acceptance_status(run):
    """Read-only status. Never sends, calls Meta, or alters historical evidence."""
    if not run.claimed_at:
        return (
            "expired"
            if timezone.now() >= run.expires_at
            else "awaiting operator activation"
        )
    result = WhatsAppAcceptanceResult.objects.filter(run=run).first()
    if not result or result.outcome != "accepted":
        return "unknown — do not resend"
    receipts = WhatsAppCloudWebhookReceipt.objects.filter(
        workspace_id=run.workspace_id,
        job_id=run.job_id,
        phone_number_id=run.phone_number_id,
        configuration_revision=run.configuration_revision,
        provider_message_id=result.provider_message_id,
        processing_status="PROCESSED",
        received_at__lte=run.expires_at,
    )
    matching = [r for r in receipts if receipt_matches_acceptance(run.job, r)]
    if any(r.external_status == "failed" for r in matching):
        return "failed — do not resend"
    if any(r.external_status in {"delivered", "read"} for r in matching):
        return "delivered"
    return (
        "expired without delivery"
        if timezone.now() >= run.expires_at
        else "accepted by Meta; awaiting delivery"
    )


def current_acceptance(workspace_id):
    integration = verified_workspace_sender(workspace_id)
    if (
        not integration
        or integration.callback_verified_revision != integration.configuration_revision
    ):
        return None
    workspace = Company.objects.get(pk=workspace_id)
    run = (
        WhatsAppAcceptanceRun.objects.filter(
            integration=integration,
            configuration_revision=integration.configuration_revision,
            business_revision=workspace.phone_revision,
            claimed_at__isnull=False,
        )
        .select_related("job", "actor")
        .order_by("-claimed_at", "-created_at")
        .first()
    )
    # A newer claimed failure/unknown must not inherit an older successful test.
    if run and acceptance_status(run) == "delivered":
        try:
            contact = _personal_contact(run.actor)
            if (
                run.actor.is_active
                and resolve_workspace_access(actor=run.actor, workspace=workspace).can(
                    "workspace.settings.manage"
                )
                and contact.pk == run.contact_id
                and contact.revision == run.contact_revision
            ):
                return run
        except ValidationError:
            pass
    return None


def authorized_test_payload(job):
    permit = _test_permit.get()
    if not permit or permit[0] != job.pk:
        raise RuntimeError(
            "Workspace customer sending is pending channel proof, consent and permitted-use acceptance."
        )
    return permit[1]


def _policy(run):
    policy = getattr(settings, "WORKSPACE_WHATSAPP_ACCEPTANCE_POLICY", {})
    now = timezone.now()
    try:
        start, end = parse_datetime(policy["starts_at"]), parse_datetime(
            policy["ends_at"]
        )
        reserve, budget = Decimal(str(policy["reserve_inr"])), Decimal(
            str(policy["budget_inr"])
        )
        valid = (
            start
            and end
            and timezone.is_aware(start)
            and timezone.is_aware(end)
            and start <= now < end <= run.expires_at
            and reserve.is_finite()
            and budget.is_finite()
            and 0 < reserve <= budget
            and str(policy["run_id"]) == str(run.pk)
            and policy["workspace_id"] == run.workspace_id
            and policy["actor_id"] == run.actor_id
            and policy["phone_number_id"] == run.phone_number_id
            and policy["recipient_phone"] == run.recipient_phone
            and policy["provider_template_id"] == run.provider_template_id
        )
    except KeyError, TypeError, ValueError, InvalidOperation:
        valid = False
    if not valid:
        raise ValidationError(
            "No current operator-approved one-run window and fee reservation authorizes this test."
        )
    return reserve


def send_acceptance(*, workspace_id, run_id):
    """One explicit operator run. Claim commits before IO; no claim can be retried."""
    if connection.in_atomic_block:
        raise ValidationError(
            "The test sender must run outside an existing transaction."
        )
    with workspace_context(workspace_id):
        run = WhatsAppAcceptanceRun.objects.select_related("actor").get(pk=run_id)
        if run.claimed_at:
            raise ValidationError(
                "This test has already consumed its one attempt. Do not resend."
            )
        reserve = _policy(run)
        current = _review_facts(workspace_id, run.actor, run.template_id)
        frozen = {
            key: getattr(
                run,
                (
                    key + "_id"
                    if key in {"actor", "integration", "contact", "template"}
                    else key
                ),
            )
            for key in current
            if key != "workspace"
        }
        if current != dict(frozen, workspace=workspace_id):
            raise ValidationError(
                "Test facts changed. Prepare a new review; no message was sent."
            )
        Company.objects.select_for_update().get(pk=workspace_id)
        run = WhatsAppAcceptanceRun.objects.select_for_update().get(pk=run_id)
        if run.claimed_at or timezone.now() >= run.expires_at:
            raise ValidationError("This test is claimed or expired.")
        run.claimed_at, run.reserved_inr = timezone.now(), reserve
        run.save(update_fields=["claimed_at", "reserved_inr"])
    # The durable claim above survives any subsequent transport/transaction failure.
    with workspace_context(workspace_id):
        Company.objects.select_for_update().get(pk=workspace_id)
        integration = WhatsAppCloudIntegration.objects.select_for_update().get(
            pk=run.integration_id
        )
        contact = Contact.objects.select_for_update().get(pk=run.contact_id)
        _authority(workspace_id, run.actor)
        if (
            integration.configuration_revision != run.configuration_revision
            or integration.verified_business_revision != run.business_revision
            or not verified_workspace_sender(workspace_id)
            or contact.revision != run.contact_revision
            or _personal_contact(run.actor).phone != run.recipient_phone
        ):
            raise ValidationError(
                "The claimed test changed before sending. Keep it held; do not retry."
            )
        _policy(run)
        job = (
            NotificationJob.objects.select_for_update(of=("self",))
            .select_related("event__recipient", "event__event_type", "template")
            .get(pk=run.job_id)
        )
        NotificationTemplate.objects.select_for_update().get(pk=run.template_id)
        NotificationEvent.objects.select_for_update().get(pk=job.event_id)
        NotificationRecipient.objects.select_for_update().get(pk=job.event.recipient_id)
        if (
            job.status != "QUEUED"
            or job.event.recipient.phone != run.recipient_phone
            or job.template_id != run.template_id
            or job.template.version != run.template_version
            or job.template.body_template != run.message_body
        ):
            raise ValidationError(
                "The claimed job changed. Keep it held; do not retry."
            )
        from .delivery_service import dispatch_job, _record_webhook_status

        permit = _test_permit.set((job.pk, run.provider_payload))
        try:
            ok = dispatch_job(job)
        finally:
            _test_permit.reset(permit)
        # A signed callback can beat the API response/transaction. Reconcile its
        # persisted facts after the exact provider ID is known; never resend.
        if ok:
            early = WhatsAppCloudWebhookReceipt.objects.select_for_update().filter(
                provider_message_id=job.provider_message_id,
                processing_status="UNKNOWN_JOB",
                phone_number_id=run.phone_number_id,
                configuration_revision=run.configuration_revision,
            )
            for receipt in early:
                if receipt_matches_acceptance(job, receipt):
                    _record_webhook_status(
                        job,
                        provider="whatsapp_cloud",
                        external_status=receipt.external_status,
                        raw_payload=receipt.payload,
                    )
                    receipt.job, receipt.processing_status = job, "PROCESSED"
                    receipt.save(
                        update_fields=["job", "processing_status", "last_received_at"]
                    )
        return WhatsAppAcceptanceResult.objects.create(
            run=run,
            outcome="accepted" if ok else "unknown",
            provider_message_id=job.provider_message_id if ok else "",
            diagnostic=(
                "Meta accepted the test; delivery is pending."
                if ok
                else "Acceptance not confirmed. Do not resend."
            ),
        )
