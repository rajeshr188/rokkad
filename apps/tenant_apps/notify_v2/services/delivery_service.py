from __future__ import annotations

import logging
import hashlib
import json
from dataclasses import dataclass, field

import requests
from django.conf import settings
from django.core.mail import send_mail
from django.template import Context, Template
from django.utils import timezone
from django.db import transaction
from django.db.models import F

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.notify_v2.models import (
    NotificationArtifact,
    NotificationAttemptLog,
    NotificationJob,
    WhatsAppCloudWebhookReceipt,
)
from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
    get_whatsapp_cloud_credentials,
)

logger = logging.getLogger(__name__)

DIGITAL_CHANNELS = {
    NotificationJob.Channel.EMAIL,
    NotificationJob.Channel.SMS,
    NotificationJob.Channel.WHATSAPP,
}


def _normalize_phone(value: str) -> str:
    phone = (value or "").strip()
    if not phone:
        return ""
    if phone.startswith("+"):
        return "+" + "".join(ch for ch in phone[1:] if ch.isdigit())
    digits = "".join(ch for ch in phone if ch.isdigit())
    return f"+{digits}" if digits else ""


def _whatsapp_cloud_settings() -> dict:
    workspace_id = current_workspace_id()
    credentials = get_whatsapp_cloud_credentials(workspace_id) if workspace_id else None
    return {
        "api_version": credentials.api_version if credentials else "",
        "phone_number_id": credentials.phone_number_id if credentials else "",
        "access_token": credentials.access_token if credentials else "",
    }


def _render_structured_value(value, context: dict):
    if isinstance(value, str):
        return _render_template(value, context, fallback=value)
    if isinstance(value, list):
        return [_render_structured_value(item, context) for item in value]
    if isinstance(value, dict):
        return {
            key: _render_structured_value(val, context) for key, val in value.items()
        }
    return value


def build_whatsapp_cloud_payload(
    *, job: NotificationJob, recipient_phone: str, body: str
) -> tuple[dict, str]:
    normalized_to = _normalize_phone(recipient_phone)
    if not normalized_to:
        raise RuntimeError("Recipient phone is invalid.")

    context = _build_context(job)
    template = getattr(job, "template", None)
    event_payload = getattr(getattr(job, "event", None), "payload", {}) or {}
    template_config = {}
    if isinstance(getattr(template, "sample_payload", None), dict):
        template_config = template.sample_payload.get("whatsapp_template") or {}
    if isinstance(event_payload, dict) and event_payload.get("whatsapp_template"):
        template_config = event_payload.get("whatsapp_template") or template_config

    rendered_template_config = (
        _render_structured_value(template_config, context)
        if isinstance(template_config, dict) and template_config
        else {}
    )
    template_name = ""
    if isinstance(rendered_template_config, dict):
        template_name = (rendered_template_config.get("name") or "").strip()
    if not template_name:
        template_name = (getattr(template, "layout_key", "") or "").strip()
    if not template_name:
        raise RuntimeError(
            "WhatsApp Cloud delivery requires an approved provider template name."
        )

    payload = {
        "messaging_product": "whatsapp",
        "to": normalized_to,
    }
    if template_name:
        language = (
            rendered_template_config.get("language")
            if isinstance(rendered_template_config, dict)
            else {}
        )
        if not isinstance(language, dict):
            language = {}
        template_payload = {
            "name": template_name,
            "language": {
                "code": (
                    language.get("code") or getattr(template, "locale", "en") or "en"
                ).strip()
            },
        }
        components = (
            rendered_template_config.get("components")
            if isinstance(rendered_template_config, dict)
            else None
        )
        if components:
            template_payload["components"] = components
        payload.update(
            {
                "type": "template",
                "template": template_payload,
            }
        )
        return payload, "template"

    raise RuntimeError("WhatsApp Cloud delivery requires template-mode dispatch.")


def _send_via_whatsapp_cloud(
    *, job: NotificationJob, recipient_phone: str, body: str
) -> tuple[str, str]:
    config = _whatsapp_cloud_settings()
    if not config["phone_number_id"] or not config["access_token"]:
        raise RuntimeError("WhatsApp Cloud API is not enabled for this workspace.")

    from .whatsapp_acceptance import authorized_test_payload

    request_payload = authorized_test_payload(job)
    message_mode = "template"
    url = f"https://graph.facebook.com/{config['api_version']}/{config['phone_number_id']}/messages"
    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {config['access_token']}",
                "Content-Type": "application/json",
            },
            json=request_payload,
            timeout=(5, 15),
            allow_redirects=False,
        )
    except requests.RequestException:
        raise RuntimeError(
            "Meta acceptance is unknown. No automatic retry is allowed."
        ) from None
    try:
        payload = response.json()
    except ValueError:
        payload = {}

    status_code = response.status_code
    if not isinstance(payload, dict) or not 200 <= status_code < 300:
        raise RuntimeError(
            "Meta did not confirm acceptance of this test. No automatic retry is allowed."
        )
    messages = payload.get("messages") or []
    message_id = (
        messages[0].get("id") if messages and isinstance(messages[0], dict) else ""
    )
    if not isinstance(message_id, str) or not message_id or len(message_id) > 150:
        raise RuntimeError(
            "Meta returned no valid message ID. Acceptance is unknown; do not retry."
        )
    return message_id, message_mode


@dataclass(slots=True)
class BatchDispatchResult:
    sent_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    jobs: list[NotificationJob] = field(default_factory=list)


def _build_context(job: NotificationJob) -> dict:
    payload = getattr(getattr(job, "event", None), "payload", {}) or {}
    recipient = getattr(getattr(job, "event", None), "recipient", None)
    customer_payload = payload.get("customer") or {}
    if not isinstance(customer_payload, dict):
        customer_payload = {"name": str(customer_payload)}

    customer = {
        "name": customer_payload.get("name")
        or getattr(recipient, "name_snapshot", "Customer"),
        "email": customer_payload.get("email") or getattr(recipient, "email", ""),
        "phone": customer_payload.get("phone") or getattr(recipient, "phone", ""),
    }

    return {
        "payload": payload,
        "customer": customer,
        "recipient": recipient,
        "event": getattr(job, "event", None),
        "batch": getattr(job, "batch", None),
        "loans": payload.get("loans") or [],
        "loan_count": payload.get("loan_count") or len(payload.get("loans") or []),
        "total_amount": payload.get("total_amount") or "0",
        "generated_at": payload.get("generated_at") or timezone.now().isoformat(),
    }


def _render_template(template_text: str, context: dict, *, fallback: str = "") -> str:
    text = (template_text or "").strip()
    if not text:
        return fallback
    try:
        rendered = Template(text).render(Context(context)).strip()
    except Exception:
        logger.exception("notify_v2 template rendering failed")
        return fallback or text
    return rendered or fallback or text


def render_job_message(job: NotificationJob) -> tuple[str, str]:
    context = _build_context(job)
    template = getattr(job, "template", None)
    event_name = getattr(getattr(job, "event", None), "event_type", None)
    default_subject = getattr(event_name, "name", None) or "Notification"
    subject = _render_template(
        getattr(template, "subject_template", ""),
        context,
        fallback=default_subject,
    )
    body = _render_template(
        getattr(template, "body_template", ""),
        context,
        fallback=(
            "Dear {{ customer.name }}, this is an update regarding your account."
            if template is not None
            else f"Dear {context['customer']['name']}, this is a notification from us."
        ),
    )
    return subject, body


def _persist_digital_artifact(job: NotificationJob, *, subject: str, body: str):
    if not getattr(job, "pk", None):
        return None
    artifact_type = (
        NotificationArtifact.ArtifactType.HTML
        if job.channel == NotificationJob.Channel.EMAIL
        else NotificationArtifact.ArtifactType.TEXT
    )
    return NotificationArtifact.objects.create(
        job=job,
        artifact_type=artifact_type,
        rendered_text=f"Subject: {subject}\n\n{body}".strip(),
        metadata={
            "channel": job.channel,
            "delivery": "digital",
        },
    )


def _record_webhook_status(
    job: NotificationJob,
    *,
    provider: str,
    external_status: str,
    raw_payload: dict,
    error_message: str = "",
):
    normalized_status = (external_status or "unknown").strip().lower()
    provider_payload = {
        "provider": provider,
        "status": normalized_status,
        "raw": raw_payload or {},
    }
    if error_message:
        provider_payload["error_message"] = error_message

    previous_status = job.status
    now = timezone.now()
    if normalized_status == "failed":
        job.status = NotificationJob.Status.FAILED
        job.failure_reason = error_message or f"{provider} delivery failed."
    elif (
        normalized_status in {"sent", "delivered", "read"}
        and job.status != NotificationJob.Status.CANCELLED
    ):
        job.status = NotificationJob.Status.SENT
        job.failure_reason = ""
        if not job.sent_at:
            job.sent_at = now

    job.attempt_count += 1
    job.last_attempt_at = now
    if getattr(job, "pk", None):
        job.save(
            update_fields=[
                "status",
                "attempt_count",
                "last_attempt_at",
                "sent_at",
                "failure_reason",
                "modified",
            ]
        )
        NotificationAttemptLog.objects.create(
            job=job,
            attempt_number=job.attempt_count,
            status_before=previous_status,
            status_after=job.status,
            message=f"{provider} webhook reported '{normalized_status}'.",
            provider_payload=provider_payload,
        )
    return job


@transaction.atomic
def process_whatsapp_cloud_webhook(
    payload: dict,
    *,
    phone_number_id: str,
    signature_digest: str,
    configuration_revision: int = 0,
) -> dict:
    summary = {
        "received_statuses": 0,
        "matched_jobs": 0,
        "failed_jobs": 0,
        "unknown_message_ids": [],
        "duplicate_statuses": 0,
    }
    if not isinstance(payload, dict):
        return summary

    for entry in payload.get("entry") or []:
        for change in (entry or {}).get("changes") or []:
            value = (change or {}).get("value") or {}
            for status_event in value.get("statuses") or []:
                summary["received_statuses"] += 1
                message_id = ((status_event or {}).get("id") or "").strip()
                if not message_id:
                    continue
                canonical = json.dumps(
                    {"phone_number_id": phone_number_id, "status": status_event},
                    sort_keys=True,
                    separators=(",", ":"),
                    default=str,
                ).encode()
                payload_hash = hashlib.sha256(canonical).hexdigest()
                workspace_id = current_workspace_id()
                if workspace_id is None:
                    raise RuntimeError(
                        "WhatsApp webhook processing requires Workspace context."
                    )
                receipt, created = WhatsAppCloudWebhookReceipt.objects.get_or_create(
                    workspace_id=workspace_id,
                    event_key=payload_hash,
                    defaults={
                        "configuration_revision": configuration_revision,
                        "payload_hash": payload_hash,
                        "phone_number_id": phone_number_id,
                        "provider_message_id": message_id,
                        "external_status": (status_event.get("status") or "unknown")
                        .strip()
                        .lower(),
                        "provider_timestamp": str(status_event.get("timestamp") or ""),
                        "signature_digest": signature_digest,
                        "payload": status_event,
                        "processing_status": WhatsAppCloudWebhookReceipt.ProcessingStatus.UNKNOWN_JOB,
                    },
                )
                if not created:
                    WhatsAppCloudWebhookReceipt.objects.filter(pk=receipt.pk).update(
                        duplicate_count=F("duplicate_count") + 1,
                        last_received_at=timezone.now(),
                    )
                    summary["duplicate_statuses"] += 1
                    continue
                job = (
                    NotificationJob.objects.select_for_update()
                    .filter(
                        provider_message_id=message_id,
                        channel=NotificationJob.Channel.WHATSAPP,
                    )
                    .first()
                )
                if job is None:
                    summary["unknown_message_ids"].append(message_id)
                    continue

                from .whatsapp_acceptance import receipt_matches_acceptance

                if not receipt_matches_acceptance(job, receipt):
                    summary["unknown_message_ids"].append(message_id)
                    continue
                error_messages = []
                for error in status_event.get("errors") or []:
                    if isinstance(error, dict) and error.get("message"):
                        error_messages.append(str(error["message"]))
                error_text = "; ".join(error_messages)
                _record_webhook_status(
                    job,
                    provider="whatsapp_cloud",
                    external_status=status_event.get("status", "unknown"),
                    raw_payload=status_event,
                    error_message=error_text,
                )
                receipt.job = job
                receipt.processing_status = (
                    WhatsAppCloudWebhookReceipt.ProcessingStatus.PROCESSED
                )
                receipt.save(
                    update_fields=["job", "processing_status", "last_received_at"]
                )
                summary["matched_jobs"] += 1
                if (status_event.get("status") or "").strip().lower() == "failed":
                    summary["failed_jobs"] += 1

    return summary


def dispatch_job(job: NotificationJob) -> bool:
    if job.channel == NotificationJob.Channel.WHATSAPP:
        from .whatsapp_acceptance import authorized_test_payload

        try:
            authorized_test_payload(job)
        except RuntimeError:
            return False
    from apps.orgs.models import Company
    from apps.subscriptions.access_policy import require_business_write

    require_business_write(Company.all_objects.get(pk=job.workspace_id))
    from apps.tenant_apps.loans.services.notice_delivery_readiness import (
        dispatch_with_transaction_review,
    )

    return dispatch_with_transaction_review(job, lambda: _dispatch_job(job))


def _dispatch_job(job: NotificationJob) -> bool:
    if job.channel not in DIGITAL_CHANNELS:
        return False

    subject, body = render_job_message(job)
    recipient = getattr(getattr(job, "event", None), "recipient", None)

    if job.channel == NotificationJob.Channel.EMAIL:
        email = (getattr(recipient, "email", None) or "").strip()
        if not email:
            job.mark_failed(reason="Recipient email is missing.")
            return False
        try:
            send_mail(
                subject,
                body,
                getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@example.com"),
                [email],
                fail_silently=False,
            )
        except Exception as exc:
            logger.exception(
                "notify_v2 email delivery failed for job=%s", getattr(job, "pk", None)
            )
            job.mark_failed(reason=f"Email delivery failed: {exc}")
            return False

        job.provider_message_id = (
            f"email:{getattr(job, 'pk', 'preview')}:{timezone.now():%Y%m%d%H%M%S}"
        )
        _persist_digital_artifact(job, subject=subject, body=body)
        job.mark_sent(
            message=f"Email sent to {email}.",
            provider_payload={
                "provider": "django_send_mail",
                "recipient": email,
                "channel": job.channel,
            },
        )
        return True

    phone = (getattr(recipient, "phone", None) or "").strip()
    if not phone:
        job.mark_failed(
            reason=f"Recipient phone is missing for {job.channel.lower()} delivery."
        )
        return False

    provider_name = "whatsapp_cloud"
    provider_payload = {
        "recipient": phone,
        "channel": job.channel,
        "preview": body[:160],
    }
    try:
        if job.channel == NotificationJob.Channel.WHATSAPP:
            sid, delivery_mode = _send_via_whatsapp_cloud(
                job=job, recipient_phone=phone, body=body
            )
            job.provider_message_id = (
                sid
                or f"whatsapp_cloud:{job.channel.lower()}:{getattr(job, 'pk', 'preview')}"
            )
            provider_payload["delivery_mode"] = delivery_mode
        else:
            raise RuntimeError("SMS delivery has no configured provider.")
        provider_payload["provider"] = provider_name
    except Exception as exc:
        job.mark_failed(reason=f"{job.get_channel_display()} delivery failed: {exc}")
        return False

    _persist_digital_artifact(job, subject=subject, body=body)
    job.mark_sent(
        message=f"{job.get_channel_display()} dispatched via {provider_name} to {phone}.",
        provider_payload=provider_payload,
    )
    return True


def dispatch_batch_jobs(batch, *, channels=None) -> BatchDispatchResult:
    selected_channels = set(channels or DIGITAL_CHANNELS)
    jobs = list(
        batch.jobs.select_related(
            "event__recipient", "event__event_type", "template"
        ).all()
    )
    result = BatchDispatchResult(jobs=[])

    for job in jobs:
        if job.channel not in selected_channels or job.status in {
            NotificationJob.Status.SENT,
            NotificationJob.Status.CANCELLED,
        }:
            result.skipped_count += 1
            continue

        ok = dispatch_job(job)
        result.jobs.append(job)
        if ok:
            result.sent_count += 1
        else:
            result.failed_count += 1

    if result.sent_count and not result.failed_count and hasattr(batch, "mark_posted"):
        try:
            batch.mark_posted()
        except Exception:
            logger.exception(
                "notify_v2 batch post-mark failed for batch=%s",
                getattr(batch, "pk", None),
            )

    return result
