"""Expiring prepared summaries; never an authority for loan balances."""

import uuid

from django.conf import settings
from django.db import models

from apps.tenancy.models import WorkspaceOwnedModel


class LoanReportJob(WorkspaceOwnedModel):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_key = models.UUIDField()
    section = models.CharField(max_length=30)
    parameters = models.JSONField()
    status = models.CharField(max_length=10, default="QUEUED")
    result = models.TextField(blank=True)
    result_sha256 = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    generated_at = models.DateTimeField(null=True)
    expires_at = models.DateTimeField()
    cleaned_at = models.DateTimeField(null=True)
    message = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "requested_by", "request_key"),
                name="loans_report_request_uniq",
            ),
            models.UniqueConstraint(
                fields=("workspace",),
                condition=models.Q(status__in=("QUEUED", "RUNNING")),
                name="loans_report_one_pending",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=("QUEUED", "RUNNING", "READY", "FAILED", "EXPIRED")
                ),
                name="loans_report_job_status",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    section__in=("monthly_business", "summary", "collateral_exposure")
                ),
                name="loans_report_job_section",
            ),
        ]
