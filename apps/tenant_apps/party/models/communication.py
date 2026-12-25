from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.tenancy.models import WorkspaceOwnedModel


class Communication(WorkspaceOwnedModel):
    """Append-only owner actions. Handover and manual confirmation are distinct."""

    party = models.ForeignKey("party.Party", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    loan = models.ForeignKey("loans.PawnLoan", null=True, on_delete=models.PROTECT)
    contact = models.ForeignKey(
        "party.PartyContactMethod", null=True, on_delete=models.PROTECT
    )
    phone_revision = models.PositiveBigIntegerField(null=True)
    number_key = models.CharField(max_length=64, blank=True)
    channel = models.CharField(max_length=12)
    outcome = models.CharField(max_length=20)
    purpose = models.CharField(max_length=20, blank=True)
    language = models.CharField(max_length=2, blank=True)
    version = models.CharField(max_length=12, blank=True)
    note = models.CharField(max_length=300, blank=True)
    follow_up = models.DateField(null=True)
    resolves = models.OneToOneField(
        "self", null=True, related_name="resolution", on_delete=models.PROTECT
    )
    recorded_at = models.DateTimeField(default=timezone.now)
    request_id = models.UUIDField()

    class Meta:
        default_permissions = ()
        ordering = ["-id"]
        indexes = [
            models.Index(fields=["workspace", "party", "-id"]),
            models.Index(fields=["workspace", "number_key", "-id"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "request_id"], name="party_communication_request"
            ),
        ]
