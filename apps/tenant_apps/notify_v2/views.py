import io
import json
import hashlib
import hmac
import os
import re
import zipfile

from django.conf import settings
from django import forms
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.vary import vary_on_headers
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled

from .access import notify_v2_action_required, notify_v2_admin_required

from .models import (
    NotificationArtifact,
    NotificationBatch,
    NotificationEventType,
    NotificationPolicy,
    NotificationRecipient,
    NotificationTemplate,
    WhatsAppCloudWebhookReceipt,
)
from .services.delivery_service import (
    DIGITAL_CHANNELS,
    dispatch_batch_jobs,
    process_whatsapp_cloud_webhook,
)
from .services.whatsapp_readiness import assess_whatsapp_cloud_readiness
from .services.whatsapp_integration import (
    WhatsAppIntegrationError,
    get_whatsapp_cloud_credentials,
    get_whatsapp_cloud_integration,
    set_whatsapp_cloud_integration,
)


class WhatsAppCloudIntegrationForm(forms.Form):
    api_version = forms.RegexField(r"^v[0-9]+\.[0-9]+$", max_length=16, initial="v20.0")
    phone_number_id = forms.RegexField(r"^[0-9]+$", max_length=64)
    business_account_id = forms.RegexField(r"^[0-9]+$", max_length=64)
    access_token = forms.CharField(
        required=False, widget=forms.PasswordInput(render_value=False)
    )
    webhook_verify_token = forms.CharField(
        required=False, widget=forms.PasswordInput(render_value=False)
    )
    app_secret = forms.CharField(
        required=False, widget=forms.PasswordInput(render_value=False)
    )
    is_enabled = forms.BooleanField(required=False)

    def __init__(self, *args, integration=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.integration = integration
        labels = {
            "api_version": _("API version"),
            "phone_number_id": _("Phone-number ID"),
            "business_account_id": _("WhatsApp business account ID"),
            "access_token": _("Access token"),
            "webhook_verify_token": _("Webhook verify token"),
            "app_secret": _("Meta app secret"),
            "is_enabled": _("Enable authenticated callbacks for this workspace"),
        }
        for name, field in self.fields.items():
            field.label = labels[name]
            field.widget.attrs["class"] = (
                "form-check-input"
                if isinstance(field.widget, forms.CheckboxInput)
                else "form-control"
            )
            if isinstance(field.widget, forms.PasswordInput):
                field.widget.attrs["autocomplete"] = "new-password"
        if integration:
            for name in ("access_token", "webhook_verify_token", "app_secret"):
                self.fields[name].help_text = _(
                    "Leave blank to keep the stored secret."
                )
        else:
            for name in ("access_token", "webhook_verify_token", "app_secret"):
                self.fields[name].required = True

    def clean(self):
        cleaned = super().clean()
        if self.integration is None and not all(
            cleaned.get(name)
            for name in ("access_token", "webhook_verify_token", "app_secret")
        ):
            raise forms.ValidationError(
                _("All three secrets are required for initial setup.")
            )
        return cleaned


class BatchListForm(forms.Form):
    q = forms.CharField(
        required=False,
        max_length=100,
        label=_("Search batch name or event"),
        widget=forms.TextInput(attrs={"class": "form-control", "type": "search"}),
    )
    status = forms.ChoiceField(
        required=False,
        label=_("Batch status"),
        choices=[
            ("", _("All statuses")),
            *((value, _(label)) for value, label in NotificationBatch.Status.choices),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )


def _flash(request, level, message):
    try:
        messages.add_message(request, level, message)
    except Exception:
        pass


def _collect_artifacts(jobs):
    artifacts = []
    for job in jobs:
        related = getattr(job, "artifacts", None)
        if related is None:
            continue
        try:
            job_artifacts = list(related.all())
        except Exception:
            try:
                job_artifacts = list(related)
            except Exception:
                job_artifacts = []
        for artifact in job_artifacts:
            if getattr(artifact, "job", None) is None:
                artifact.job = job
        artifacts.extend(job_artifacts)
    return artifacts


def _safe_filename(value, fallback="artifact"):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or "")).strip("._")
    return cleaned or fallback


def _read_artifact_bytes(artifact):
    file_obj = getattr(artifact, "file", None)
    if not file_obj:
        return None

    should_close = False
    try:
        if hasattr(file_obj, "open"):
            file_obj.open("rb")
            should_close = hasattr(file_obj, "close")
        if hasattr(file_obj, "read"):
            data = file_obj.read()
            if isinstance(data, (bytes, bytearray)):
                return bytes(data)
    except Exception:
        return None
    finally:
        if should_close:
            try:
                file_obj.close()
            except Exception:
                pass
    return None


def _notify_settings_summary():
    workspace_id = current_workspace_id()
    integration = get_whatsapp_cloud_integration(workspace_id) if workspace_id else None
    return {
        "whatsapp_provider": "cloud",
        "integration": integration,
        "has_whatsapp_cloud_phone_id": bool(
            integration and integration.phone_number_id
        ),
        "has_whatsapp_cloud_access_token": bool(
            integration and integration.access_token_ciphertext
        ),
        "has_whatsapp_cloud_verify_token": bool(
            integration and integration.webhook_verify_token_ciphertext
        ),
        "has_whatsapp_cloud_app_secret": bool(
            integration and integration.app_secret_ciphertext
        ),
        "webhook_receipt_count": WhatsAppCloudWebhookReceipt.objects.count(),
        "webhook_unknown_count": WhatsAppCloudWebhookReceipt.objects.filter(
            processing_status=WhatsAppCloudWebhookReceipt.ProcessingStatus.UNKNOWN_JOB
        ).count(),
        "webhook_url": reverse("notify_v2_whatsapp_cloud_webhook"),
    }


@notify_v2_action_required("view")
def index(request):
    return redirect(
        "workspace_notify:notify_v2_batch_list", workspace_slug=request.workspace.slug
    )


def _notify_admin_urls(request):
    if not request.user.is_staff or not request.notify_v2_workspace_access.can(
        "workspace.settings.manage"
    ):
        return {}
    from apps.orgs.models import Domain

    domain = (
        Domain.objects.filter(tenant=request.workspace)
        .order_by("-is_primary", "pk")
        .first()
    )
    if domain is None:
        return {}
    return {
        key: f"{request.scheme}://{domain.domain}"
        + reverse(f"admin:notify_v2_{model}_changelist")
        for key, model in {
            "templates": "notificationtemplate",
            "policies": "notificationpolicy",
            "event_types": "notificationeventtype",
            "recipients": "notificationrecipient",
        }.items()
    }


@notify_v2_action_required("view")
@never_cache
def settings_overview(request):
    settings_summary = _notify_settings_summary()
    settings_summary["webhook_url"] = reverse(
        "workspace_notify:notify_v2_whatsapp_cloud_webhook",
        args=[request.workspace.slug],
    )
    whatsapp_readiness = assess_whatsapp_cloud_readiness()
    workspace = getattr(request, "workspace", None)
    admin_urls = _notify_admin_urls(request)
    can_manage_admin_models = bool(admin_urls)
    context = {
        "notify_settings": settings_summary,
        "whatsapp_readiness": whatsapp_readiness,
        "can_manage_admin_models": can_manage_admin_models,
        "can_manage_whatsapp": bool(
            workspace
            and request.notify_v2_workspace_access.can("workspace.settings.manage")
        ),
        "counts": {
            "event_types": NotificationEventType.objects.filter(is_active=True).count(),
            "policies": NotificationPolicy.objects.filter(is_active=True).count(),
            "templates": NotificationTemplate.objects.filter(is_active=True).count(),
            "recipients": NotificationRecipient.objects.filter(is_active=True).count(),
        },
        "admin_urls": admin_urls,
    }
    return render(request, "notify_v2/settings.html", context)


@notify_v2_admin_required
@never_cache
@sensitive_post_parameters("access_token", "webhook_verify_token", "app_secret")
def whatsapp_cloud_integration_setup(request):
    workspace = request.notify_v2_workspace
    integration = get_whatsapp_cloud_integration(workspace.pk)
    from .services.whatsapp_onboarding import (
        business_phone_state,
        check_workspace_sender,
    )

    if request.method == "POST" and request.POST.get("action") == "check_sender":
        try:
            check_workspace_sender(workspace_id=workspace.pk, actor=request.user)
        except (ValidationError, WhatsAppIntegrationError, ImproperlyConfigured) as exc:
            messages.error(request, "; ".join(getattr(exc, "messages", [str(exc)])))
        else:
            messages.success(
                request,
                "Meta confirmed the saved business sender. Delivery acceptance is still separate.",
            )
        return redirect(
            "workspace_notify:notify_v2_whatsapp_cloud_integration",
            workspace_slug=workspace.slug,
        )
    initial = {
        "business_account_id": getattr(integration, "business_account_id", ""),
        "api_version": getattr(integration, "api_version", "v20.0"),
        "phone_number_id": getattr(integration, "phone_number_id", ""),
        "is_enabled": getattr(integration, "is_enabled", False),
    }
    form = WhatsAppCloudIntegrationForm(
        request.POST if request.method == "POST" else None,
        initial=initial,
        integration=integration,
    )
    if request.method == "POST" and form.is_valid():
        try:
            set_whatsapp_cloud_integration(
                workspace_id=workspace.pk, actor=request.user, **form.cleaned_data
            )
        except (WhatsAppIntegrationError, ImproperlyConfigured) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Workspace WhatsApp Cloud integration updated.")
            return redirect(
                "workspace_notify:notify_v2_settings",
                workspace_slug=request.workspace.slug,
            )
    return render(
        request,
        "notify_v2/whatsapp_cloud_integration.html",
        {
            "form": form,
            "integration": integration,
            "business_phone_state": business_phone_state(workspace),
            "webhook_url": request.build_absolute_uri(
                reverse(
                    "workspace_notify:notify_v2_whatsapp_cloud_webhook",
                    args=[request.workspace.slug],
                )
            ),
        },
    )


@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_cloud_webhook(request):
    workspace_id = getattr(getattr(request, "workspace", None), "pk", None)
    if not workspace_id:
        return JsonResponse({"ok": False, "error": "tenant_route_required"}, status=403)
    try:
        credentials = get_whatsapp_cloud_credentials(workspace_id, require_enabled=True)
    except WhatsAppIntegrationError, ImproperlyConfigured:
        credentials = None
    if request.method == "GET":
        verify_token = credentials.webhook_verify_token if credentials else ""
        if (
            (request.GET.get("hub.mode") or "").strip() == "subscribe"
            and verify_token
            and (request.GET.get("hub.verify_token") or "").strip() == verify_token
        ):
            from .models import WhatsAppCloudIntegration
            from django.utils import timezone

            updated = WhatsAppCloudIntegration.objects.filter(
                workspace_id=workspace_id,
                is_enabled=True,
                configuration_revision=credentials.configuration_revision,
            ).update(
                callback_verified_revision=credentials.configuration_revision,
                callback_verified_at=timezone.now(),
            )
            if not updated:
                return JsonResponse(
                    {"ok": False, "error": "configuration_changed"}, status=409
                )
            return HttpResponse(request.GET.get("hub.challenge", ""))
        return HttpResponse("Webhook verification failed.", status=403)

    app_secret = credentials.app_secret if credentials else ""
    supplied_signature = (request.headers.get("X-Hub-Signature-256") or "").strip()
    if not app_secret:
        return JsonResponse(
            {"ok": False, "error": "webhook_app_secret_missing"}, status=503
        )
    expected_signature = (
        "sha256="
        + hmac.new(app_secret.encode(), request.body, hashlib.sha256).hexdigest()
    )
    if not supplied_signature or not hmac.compare_digest(
        supplied_signature, expected_signature
    ):
        return JsonResponse({"ok": False, "error": "invalid_signature"}, status=403)
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "invalid_json"}, status=400)

    if (
        not isinstance(payload, dict)
        or payload.get("object") != "whatsapp_business_account"
    ):
        return JsonResponse({"ok": False, "error": "invalid_object"}, status=400)
    configured_phone_id = credentials.phone_number_id if credentials else ""
    callback_phone_ids = set()
    try:
        entries = payload.get("entry")
        if not isinstance(entries, list) or not entries:
            raise ValueError
        for entry in entries:
            changes = entry.get("changes")
            if not isinstance(changes, list) or not changes:
                raise ValueError
            for change in changes:
                value = change.get("value")
                callback_phone_ids.add(
                    str(value.get("metadata", {}).get("phone_number_id") or "").strip()
                )
                for collection in ("messages", "statuses"):
                    rows = value.get(collection, [])
                    if not isinstance(rows, list) or any(
                        not isinstance(row, dict) for row in rows
                    ):
                        raise ValueError
                for message in value.get("messages", []):
                    if message.get("type") == "text" and not isinstance(
                        message.get("text"), dict
                    ):
                        raise ValueError
    except AttributeError, TypeError, ValueError:
        return JsonResponse({"ok": False, "error": "invalid_payload"}, status=400)
    if not configured_phone_id or callback_phone_ids != {configured_phone_id}:
        return JsonResponse(
            {"ok": False, "error": "phone_number_id_mismatch"}, status=403
        )
    has_customer_messages = any(
        change["value"].get("messages")
        for entry in entries
        for change in entry["changes"]
    )
    if has_customer_messages:
        # The request already has atomic Workspace context. Match the sender's
        # Company -> integration -> child lock order before receipt/job locks.
        from apps.tenant_apps.party.services.phone_verification import _lock_sender

        current = _lock_sender(workspace_id)
        if (
            not current
            or current.phone_number_id != configured_phone_id
            or current.configuration_revision != credentials.configuration_revision
        ):
            return JsonResponse(
                {"ok": False, "error": "configuration_changed"}, status=409
            )
    summary = process_whatsapp_cloud_webhook(
        payload,
        phone_number_id=configured_phone_id,
        signature_digest=supplied_signature.removeprefix("sha256="),
        configuration_revision=credentials.configuration_revision,
    )
    from apps.tenant_apps.party.services.phone_verification import (
        process_customer_phone_messages,
    )

    if has_customer_messages:
        summary.update(
            process_customer_phone_messages(
                payload,
                workspace_id=workspace_id,
                phone_number_id=configured_phone_id,
                configuration_revision=credentials.configuration_revision,
            )
        )
    return JsonResponse({"ok": True, **summary})


@notify_v2_action_required("view")
@never_cache
@vary_on_headers("HX-Request", "HX-Target", "HX-History-Restore-Request", "HX-Boosted")
def batch_list(request):
    batches = NotificationBatch.objects.select_related(
        "event_type", "created_by"
    ).order_by("-created", "-pk")
    form = BatchListForm(request.GET)
    if form.is_valid():
        if form.cleaned_data["q"]:
            batches = batches.filter(
                Q(name__icontains=form.cleaned_data["q"])
                | Q(event_type__name__icontains=form.cleaned_data["q"])
            )
        if form.cleaned_data["status"]:
            batches = batches.filter(status=form.cleaned_data["status"])
    else:
        batches = batches.none()
    page = Paginator(batches, 25).get_page(request.GET.get("page"))
    fragment = (
        request.headers.get("HX-Request") == "true"
        and request.headers.get("HX-Target") == "reference-results"
        and request.headers.get("HX-History-Restore-Request") != "true"
        and request.headers.get("HX-Boosted") != "true"
    )
    response = render(
        request,
        (
            "notify_v2/batch_list.html#results"
            if fragment
            else "notify_v2/batch_list.html"
        ),
        {
            "objects": page.object_list,
            "page_obj": page,
            "form": form,
        },
    )
    if fragment:
        response["X-Rokkad-Fragment"] = "reference-results"
    return response


@notify_v2_action_required("view")
@never_cache
def batch_detail(request, pk):
    batch = get_object_or_404(
        NotificationBatch.objects.select_related(
            "event_type", "created_by"
        ).prefetch_related(
            "jobs__event__recipient",
            "jobs__template",
            "jobs__artifacts",
        ),
        pk=pk,
    )
    jobs = list(batch.jobs.select_related("event__recipient", "template").all())
    artifacts = _collect_artifacts(jobs)
    latest_artifact = next(
        (artifact for artifact in artifacts if getattr(artifact, "file", None)), None
    )
    digital_job_count = len(
        [
            job
            for job in jobs
            if getattr(job, "channel", None) in DIGITAL_CHANNELS
            and job.status not in {"SENT", "CANCELLED"}
        ]
    )
    selection_count = len(batch.selection_snapshot or [])
    recipient_count = len(
        {
            job.event.recipient_id
            for job in jobs
            if getattr(job.event, "recipient_id", None)
        }
    )
    return render(
        request,
        "notify_v2/batch_detail.html",
        {
            "object": batch,
            "jobs": jobs,
            "artifacts": artifacts,
            "artifact_count": len(artifacts),
            "can_export_artifacts": request.notify_v2_workspace_access.can(
                "data.export"
            ),
            "latest_artifact": latest_artifact,
            "digital_job_count": digital_job_count,
            "can_send_digital": digital_job_count > 0
            and not current_state_lending_enabled(request.workspace)
            and request.notify_v2_workspace_access.can("data.edit"),
            "can_record_handling": request.notify_v2_workspace_access.can("data.edit"),
            "selection_count": selection_count,
            "recipient_count": recipient_count or batch.job_count,
        },
    )


@notify_v2_action_required("send")
@require_http_methods(["POST"])
def batch_send_digital(request, pk):
    if current_state_lending_enabled(request.workspace):
        raise Http404("Digital batch sending is retired in this workspace.")
    batch = get_object_or_404(NotificationBatch, pk=pk)
    result = dispatch_batch_jobs(batch)
    if result.sent_count and result.failed_count:
        _flash(
            request,
            messages.WARNING,
            f"Dispatched {result.sent_count} digital job(s); {result.failed_count} failed.",
        )
    elif result.sent_count:
        _flash(
            request, messages.SUCCESS, f"Dispatched {result.sent_count} digital job(s)."
        )
    elif result.failed_count:
        _flash(
            request,
            messages.WARNING,
            f"No jobs were sent; {result.failed_count} failed.",
        )
    else:
        _flash(
            request, messages.INFO, "No eligible digital jobs were waiting to be sent."
        )
    return redirect(
        "workspace_notify:notify_v2_batch_detail",
        workspace_slug=request.workspace.slug,
        pk=batch.pk,
    )


@notify_v2_action_required("view")
@never_cache
def artifact_download(request, pk, artifact_pk):
    artifact = get_object_or_404(NotificationArtifact, pk=artifact_pk, job__batch_id=pk)
    if not artifact.file:
        raise Http404
    try:
        source = artifact.file.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(
        source, as_attachment=True, filename=os.path.basename(artifact.file.name)
    )


@notify_v2_action_required("view")
@notify_v2_action_required("export")
@never_cache
def batch_download_artifacts(request, pk):
    batch = get_object_or_404(
        NotificationBatch.objects.prefetch_related(
            "jobs__event__recipient", "jobs__artifacts"
        ),
        pk=pk,
    )
    jobs = list(batch.jobs.select_related("event__recipient").all())
    artifacts = [
        artifact
        for artifact in _collect_artifacts(jobs)
        if getattr(artifact, "file", None)
    ]
    if not artifacts:
        _flash(
            request,
            messages.WARNING,
            "No rendered artifact files are available for download yet.",
        )
        return redirect(
            "workspace_notify:notify_v2_batch_detail",
            workspace_slug=request.workspace.slug,
            pk=batch.pk,
        )

    zip_buffer = io.BytesIO()
    added_files = 0
    with zipfile.ZipFile(
        zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as archive:
        for index, artifact in enumerate(artifacts, start=1):
            payload = _read_artifact_bytes(artifact)
            if not payload:
                continue
            recipient = getattr(
                getattr(getattr(artifact, "job", None), "event", None),
                "recipient",
                None,
            )
            recipient_name = _safe_filename(
                getattr(recipient, "name_snapshot", "recipient"), fallback="recipient"
            )
            source_name = os.path.basename(
                getattr(getattr(artifact, "file", None), "name", "")
            )
            source_name = _safe_filename(
                source_name, fallback=f"artifact_{getattr(artifact, 'pk', index)}.pdf"
            )
            archive_name = f"{index:02d}_{recipient_name}_{source_name}"
            archive.writestr(archive_name, payload)
            added_files += 1

    if not added_files:
        _flash(
            request,
            messages.WARNING,
            "The batch artifacts could not be read for download.",
        )
        return redirect(
            "workspace_notify:notify_v2_batch_detail",
            workspace_slug=request.workspace.slug,
            pk=batch.pk,
        )

    response = HttpResponse(zip_buffer.getvalue(), content_type="application/zip")
    response["Content-Disposition"] = (
        f'attachment; filename="notify_v2_batch_{batch.pk}_artifacts.zip"'
    )
    return response


@notify_v2_action_required("edit")
@require_http_methods(["POST"])
def batch_mark_printed(request, pk):
    batch = get_object_or_404(NotificationBatch, pk=pk)
    batch.mark_printed()
    _flash(request, messages.SUCCESS, "Batch marked as printed.")
    return redirect(
        "workspace_notify:notify_v2_batch_detail",
        workspace_slug=request.workspace.slug,
        pk=batch.pk,
    )


@notify_v2_action_required("edit")
@require_http_methods(["POST"])
def batch_mark_posted(request, pk):
    batch = get_object_or_404(NotificationBatch, pk=pk)
    batch.mark_posted()
    _flash(request, messages.SUCCESS, "Batch marked as posted.")
    return redirect(
        "workspace_notify:notify_v2_batch_detail",
        workspace_slug=request.workspace.slug,
        pk=batch.pk,
    )
