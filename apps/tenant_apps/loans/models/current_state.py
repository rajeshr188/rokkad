from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.tenancy.models import WorkspaceOwnedModel


class PawnLoanCurrentBalance(WorkspaceOwnedModel):
    """Mutable accepted balance introduced in shadow mode during transition."""

    class Source(models.TextChoices):
        LEGACY_SHADOW = "LEGACY_SHADOW", "Legacy-derived shadow"
        CURRENT_STATE = "CURRENT_STATE", "Current-state writer"

    loan = models.OneToOneField(
        "loans.PawnLoan",
        on_delete=models.PROTECT,
        related_name="current_balance",
    )
    principal_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    interest_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    fees_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    position_date = models.DateField(db_index=True)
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

    def clean(self):
        super().clean()
        if self.loan_id and self.workspace_id != self.loan.workspace_id:
            from django.core.exceptions import ValidationError

            raise ValidationError("Current balance must match the loan Workspace.")

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)
