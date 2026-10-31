"""Business-number status and read-only Meta sender identity acceptance."""

import re

import requests
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.notify_v2.models import WhatsAppCloudIntegration
from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
    get_whatsapp_cloud_credentials,
)
from helpers.phone_numbers import normalize_phone


def verified_workspace_sender(workspace_id):
    if current_workspace_id() != workspace_id:
        raise PermissionDenied("The matching Workspace context is required.")
    workspace = Company.objects.get(pk=workspace_id)
    integration = WhatsAppCloudIntegration.objects.filter(
        workspace_id=workspace_id, is_enabled=True
    ).first()
    intended = workspace.whatsapp_phone or workspace.business_phone
    if not integration or not intended:
        return None
    if (
        integration.verified_phone != intended
        or not integration.identity_checked_at
        or integration.verified_business_revision != workspace.phone_revision
        or integration.verified_configuration_revision
        != integration.configuration_revision
    ):
        return None
    return integration


def business_phone_state(workspace):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("The matching Workspace context is required.")
    integration = WhatsAppCloudIntegration.objects.filter(
        workspace_id=workspace.pk
    ).first()
    intended = workspace.whatsapp_phone or workspace.business_phone
    verified = bool(verified_workspace_sender(workspace.pk))
    if not intended:
        label = "Business number needed"
    elif verified:
        label = "Business number verified with Meta"
    elif integration and integration.identity_checked_at:
        label = "Fresh verification required"
    else:
        label = "WhatsApp connection pending"
    return {
        "business_number": workspace.business_phone,
        "sender_number": intended,
        "label": label,
        "verified": verified,
        "checked_at": integration.identity_checked_at if verified else None,
    }


def check_workspace_sender(*, workspace_id, actor):
    """Reads Meta identity only. Does not send, register a phone, or grant consent."""
    if current_workspace_id() != workspace_id:
        raise PermissionDenied("The matching Workspace context is required.")
    # All writers/checks use Company -> integration order, including confirmation
    # and the durable worker, to avoid opposing row-lock order under concurrency.
    workspace = Company.objects.select_for_update().get(pk=workspace_id)
    access = resolve_workspace_access(actor=actor, workspace=workspace)
    if not access.can("workspace.settings.manage"):
        raise PermissionDenied("Workspace settings authority is required.")
    from apps.subscriptions.access_policy import require_business_write

    require_business_write(workspace)
    intended = workspace.whatsapp_phone or workspace.business_phone
    if not intended:
        raise ValidationError(
            "Save the intended business sender number in the business profile first."
        )
    integration = WhatsAppCloudIntegration.objects.filter(
        workspace_id=workspace_id
    ).first()
    if integration is None:
        raise ValidationError("Save this Workspace's connection first.")
    revision = integration.configuration_revision
    business_revision = workspace.phone_revision
    # A failed explicit recheck must not leave old identity proof current.
    WhatsAppCloudIntegration.objects.filter(
        pk=integration.pk, configuration_revision=revision
    ).update(
        verified_phone="",
        verified_business_revision=0,
        verified_configuration_revision=0,
        identity_checked_at=None,
    )
    credentials = get_whatsapp_cloud_credentials(workspace_id, require_enabled=False)
    if not re.fullmatch(
        r"v[0-9]+\.[0-9]+", credentials.api_version
    ) or not re.fullmatch(r"[0-9]+", credentials.phone_number_id):
        raise ValidationError("Save a valid Meta API version and phone-number ID.")
    try:
        response = requests.get(
            f"https://graph.facebook.com/{credentials.api_version}/{credentials.phone_number_id}",
            params={"fields": "id,display_phone_number,code_verification_status"},
            headers={"Authorization": f"Bearer {credentials.access_token}"},
            timeout=(5, 15),
            allow_redirects=False,
        )
        data = response.json()
    except requests.RequestException, ValueError:
        raise ValidationError(
            "Meta's number check is unavailable. The connection remains pending."
        ) from None
    if response.status_code != 200 or not isinstance(data, dict):
        raise ValidationError(
            "Meta could not confirm this sender. Check the account's access and connection."
        )
    try:
        actual = normalize_phone(data.get("display_phone_number"))
    except ValidationError:
        actual = ""
    if (
        str(data.get("id")) != credentials.phone_number_id
        or actual != intended
        or data.get("code_verification_status") != "VERIFIED"
    ):
        raise ValidationError(
            "Meta has not verified the exact business number saved for this Workspace."
        )
    if not re.fullmatch(r"[0-9]+", credentials.business_account_id):
        raise ValidationError("Save this business's WhatsApp account ID first.")
    owned = meta_get(
        credentials,
        f"{credentials.business_account_id}/phone_numbers",
        {"fields": "id", "limit": 100},
    )
    if not isinstance(owned.get("data"), list) or not any(
        isinstance(row, dict) and str(row.get("id")) == credentials.phone_number_id
        for row in owned["data"]
    ):
        raise ValidationError(
            "This phone is not confirmed in the saved WhatsApp business account."
        )
    with transaction.atomic():
        workspace = Company.objects.select_for_update().get(pk=workspace_id)
        integration = WhatsAppCloudIntegration.objects.select_for_update().get(
            workspace_id=workspace_id
        )
        if (
            workspace.phone_revision != business_revision
            or integration.configuration_revision != revision
        ):
            raise ValidationError(
                "The number or connection changed during the check. Check it again."
            )
        integration.verified_phone = actual
        integration.verified_business_revision = business_revision
        integration.verified_configuration_revision = revision
        integration.identity_checked_at = timezone.now()
        integration.save(
            update_fields=[
                "verified_phone",
                "verified_business_revision",
                "verified_configuration_revision",
                "identity_checked_at",
                "modified",
            ]
        )
    return integration


def meta_get(credentials, path, params):
    """Bounded GET with sanitized errors and no redirect, retry or logging."""
    if not re.fullmatch(r"v[0-9]+\.[0-9]+", credentials.api_version):
        raise ValidationError("Save a valid Meta API version.")
    if not re.fullmatch(r"[0-9]+/(phone_numbers|message_templates)", path):
        raise ValidationError("Invalid business account query.")
    try:
        response = requests.get(
            f"https://graph.facebook.com/{credentials.api_version}/{path}",
            headers={"Authorization": f"Bearer {credentials.access_token}"},
            params=params,
            timeout=(5, 15),
            allow_redirects=False,
        )
        data = response.json()
    except requests.RequestException, ValueError:
        raise ValidationError(
            "Meta's check is unavailable. No message was sent."
        ) from None
    if response.status_code != 200 or not isinstance(data, dict):
        raise ValidationError(
            "Meta could not confirm the business account or template."
        )
    return data
