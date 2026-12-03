import hashlib
import json
import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.tenancy.models import WorkspaceOwnedModel


class PawnLoanCurrentBalance(WorkspaceOwnedModel):
    """Mutable accepted balance introduced in shadow mode during transition."""

    class Source(models.TextChoices):
        LEGACY_SHADOW = "LEGACY_SHADOW", "Legacy-derived shadow"
        CURRENT_STATE = "CURRENT_STATE", "Current-state writer"

    @classmethod
    def accepted_for(cls, loan):
        """Use the loaded loan relation when selecting an ordinary servicing path."""
        balance = getattr(loan, "current_balance", None)
        if balance is not None and balance.source == cls.Source.CURRENT_STATE:
            return balance
        return None

    loan = models.OneToOneField(
        "loans.PawnLoan",
        on_delete=models.PROTECT,
        related_name="current_balance",
    )
    principal_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    interest_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    fees_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    position_date = models.DateField(db_index=True)
    interest_position = models.JSONField(null=True, blank=True, editable=False)
    interest_review_required = models.BooleanField(default=False, editable=False)
    release_hold_reference = models.CharField(
        max_length=255, blank=True, default="", editable=False
    )
    release_hold_reason = models.CharField(
        max_length=500, blank=True, default="", editable=False
    )
    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.LEGACY_SHADOW,
    )
    source_fingerprint = models.CharField(max_length=64)
    revision = models.PositiveIntegerField(default=1)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_current_balances_updated",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(principal_outstanding__gte=0),
                name="loans_current_principal_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(interest_outstanding__gte=0),
                name="loans_current_interest_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(fees_outstanding__gte=0),
                name="loans_current_fees_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(revision__gte=1),
                name="loans_current_revision_positive",
            ),
            models.CheckConstraint(
                condition=Q(source__in=("LEGACY_SHADOW", "CURRENT_STATE")),
                name="loans_current_source_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "position_date"),
                name="loans_current_ws_date_idx",
            )
        ]

    @property
    def total_due(self):
        return (
            self.principal_outstanding
            + self.interest_outstanding
            + self.fees_outstanding
        )

    def recorded_amounts(self):
        return {
            "principal": format(self.principal_outstanding, "f"),
            "interest": format(self.interest_outstanding, "f"),
            "fees": format(self.fees_outstanding, "f"),
        }

    def revise_accepted(self, loan_state, *, actor):
        """Refresh revision metadata before the service saves an accepted update."""
        self.revision += 1
        self.updated_by = actor
        self.source_fingerprint = self.accepted_fingerprint(loan_state)

    def accepted_fingerprint(self, loan_state):
        payload = {
            **self.recorded_amounts(),
            "position_date": self.position_date.isoformat(),
            "revision": self.revision,
            "state": loan_state,
        }
        if self.interest_position is not None:
            payload["interest_position"] = self.interest_position
        if self.interest_review_required:
            payload["interest_review_required"] = True
        if self.release_hold_reference:
            payload["release_hold"] = (
                self.release_hold_reference,
                self.release_hold_reason,
            )
        return hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    def clean(self):
        super().clean()
        if self.loan_id and self.workspace_id != self.loan.workspace_id:
            from django.core.exceptions import ValidationError

            raise ValidationError("Current balance must match the loan Workspace.")

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class PawnLoanPayment(WorkspaceOwnedModel):
    """Explicit payment record for the simple current-state writer."""

    class Status(models.TextChoices):
        RECORDED = "RECORDED", "Recorded"
        VOID = "VOID", "Void"

    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    loan = models.ForeignKey(
        "loans.PawnLoan",
        on_delete=models.PROTECT,
        related_name="current_state_payments",
    )
    payment_date = models.DateField(db_index=True)
    principal_paid = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    interest_paid = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    fees_paid = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    principal_allocation = models.JSONField(null=True, blank=True, editable=False)
    paid_by = models.CharField(max_length=255, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.RECORDED,
        db_index=True,
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_current_payments_recorded",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)
    void_reason = models.CharField(max_length=500, blank=True, default="")
    voided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_current_payments_voided",
    )
    voided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("loan_id", "payment_date", "id")
        constraints = [
            models.CheckConstraint(
                condition=Q(principal_paid__gte=0),
                name="loans_current_payment_principal_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(interest_paid__gte=0),
                name="loans_current_payment_interest_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(fees_paid__gte=0),
                name="loans_current_payment_fees_nonnegative",
            ),
            models.CheckConstraint(
                condition=(
                    Q(principal_paid__gt=0)
                    | Q(interest_paid__gt=0)
                    | Q(fees_paid__gt=0)
                ),
                name="loans_current_payment_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        status="RECORDED",
                        void_reason="",
                        voided_by__isnull=True,
                        voided_at__isnull=True,
                    )
                    | (Q(status="VOID", voided_at__isnull=False) & ~Q(void_reason=""))
                ),
                name="loans_current_payment_void_state",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "loan", "status", "payment_date"),
                name="loans_current_payment_idx",
            )
        ]

    @property
    def total_paid(self):
        return self.principal_paid + self.interest_paid + self.fees_paid
