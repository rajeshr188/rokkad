"""Temporary current reports, separate from immutable physical-book evidence."""

import uuid

from django.conf import settings
from django.db import models
from django_cleanup import cleanup

from apps.tenancy.models import WorkspaceOwnedModel


@cleanup.ignore
class PledgeBookReportJob(WorkspaceOwnedModel):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_key = models.UUIDField()
    parameters = models.JSONField()
    status = models.CharField(max_length=10, default="QUEUED")
    storage_key = models.CharField(max_length=200)
    artifact = models.FileField(max_length=200, blank=True)
    artifact_sha256 = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    generated_at = models.DateTimeField(null=True)
    expires_at = models.DateTimeField()
    cleaned_at = models.DateTimeField(null=True)
    message = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "requested_by", "request_key"),
                name="loans_form_e_request_uniq",
            ),
            models.UniqueConstraint(
                fields=("workspace",),
                condition=models.Q(status__in=("QUEUED", "RUNNING")),
                name="loans_form_e_one_pending",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=("QUEUED", "RUNNING", "READY", "FAILED", "EXPIRED")
                ),
                name="loans_form_e_job_status",
            ),
        ]
