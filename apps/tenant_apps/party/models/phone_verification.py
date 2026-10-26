import uuid

from django.conf import settings
from django.db import models

from apps.tenancy.models import WorkspaceOwnedModel


class PartyPhoneChallenge(WorkspaceOwnedModel):
    """One exact contact/revision, method and requested possession check."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contact = models.ForeignKey("party.PartyContactMethod", on_delete=models.PROTECT)
    party = models.ForeignKey("party.Party", on_delete=models.PROTECT)
    phone = models.CharField(max_length=16)
    phone_revision = models.PositiveBigIntegerField()
    channel = models.CharField(
        max_length=8, choices=[("SMS", "SMS"), ("WHATSAPP", "WhatsApp")]
    )
    relationship = models.CharField(
        max_length=16,
        choices=[("self", "Customer"), ("representative", "Authorised representative")],
    )
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    code_digest = models.CharField(max_length=64)
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    guesses = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    delivery_state = models.CharField(max_length=12, default="not_needed")
    claimed_at = models.DateTimeField(null=True, blank=True)
    provider_id = models.CharField(max_length=100, blank=True)
    sender_phone_id = models.CharField(max_length=64, blank=True)
    sender_revision = models.PositiveBigIntegerField(default=0)
    sender_business_revision = models.PositiveBigIntegerField(default=0)

    class Meta:
        default_permissions = ()
        ordering = ["-issued_at"]
        indexes = [models.Index(fields=["workspace", "contact", "issued_at"])]


class PartyContactConsent(WorkspaceOwnedModel):
    """Append-only attended customer choice, independent of phone proof."""

    contact = models.ForeignKey("party.PartyContactMethod", on_delete=models.PROTECT)
    party = models.ForeignKey("party.Party", on_delete=models.PROTECT)
    phone = models.CharField(max_length=16)
    phone_revision = models.PositiveBigIntegerField()
    channel = models.CharField(
        max_length=8, choices=[("SMS", "SMS"), ("WHATSAPP", "WhatsApp")]
    )
    purpose = models.CharField(max_length=32, default="requested_documents")
    granted = models.BooleanField()
    text_version = models.CharField(max_length=40, default="requested-documents-v1")
    relationship = models.CharField(
        max_length=16,
        choices=[("self", "Customer"), ("representative", "Authorised representative")],
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )
    source = models.CharField(max_length=24, default="attended")
    provider_event_id = models.CharField(max_length=150, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        default_permissions = ()
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["workspace", "contact", "provider_event_id"],
                condition=~models.Q(provider_event_id=""),
                name="party_phone_consent_event_unique",
            )
        ]
