"""Sandbox session tracking only; these rows are never verification evidence."""

from django.conf import settings
from django.db import models

from apps.tenancy.models import WorkspaceOwnedModel


class PartySandboxKYCSession(WorkspaceOwnedModel):
    party = models.ForeignKey(
        "party.Party", on_delete=models.CASCADE, related_name="sandbox_kyc_sessions"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    client_id = models.CharField(max_length=111, blank=True)
    state = models.CharField(max_length=24, default="uncertain")
    consent_version = models.CharField(max_length=32, blank=True, default="")

    class Meta:
        ordering = ("-pk",)


class PartySandboxKYCUsage(WorkspaceOwnedModel):
    """Uncharged retrieval observations, never invoice or delivery evidence."""

    session = models.OneToOneField(
        PartySandboxKYCSession, on_delete=models.PROTECT, related_name="usage"
    )
    retrieved_at = models.DateTimeField(auto_now_add=True)
    policy_version = models.CharField(max_length=40, default="completed-retrieval-v1")

    class Meta:
        ordering = ("-pk",)
