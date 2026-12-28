from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from apps.tenancy.models import WorkspaceOwnedModel

from apps.tenant_apps.loans.domain import (
    LoanAmortisationMethod,
    LoanExtraPaymentRule,
    LoanPaymentFrequency,
    LegacyScheduleStatus,
    LoanRepaymentStructure,
)
from apps.tenant_apps.loans.models.core import current_tenant_workspace_id, enum_choices


class LegacyRepaymentTerms(WorkspaceOwnedModel):
    """Frozen schedules referenced by older agreements and exchange formats."""

    code = models.CharField(max_length=40)
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    source_catalogue_id = models.BigIntegerField(null=True, blank=True, editable=False)
    source_created_at = models.DateTimeField(null=True, blank=True, editable=False)
    source_updated_at = models.DateTimeField(null=True, blank=True, editable=False)
    source_created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
    )
    source_updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
    )
    version = models.PositiveIntegerField()
    status = models.CharField(
        max_length=12,
        choices=enum_choices(LegacyScheduleStatus),
        default=LegacyScheduleStatus.DRAFT.value,
        db_index=True,
    )
    available_from = models.DateField(null=True, blank=True)
    available_until = models.DateField(null=True, blank=True)
    repayment_structure = models.CharField(
        max_length=32, choices=enum_choices(LoanRepaymentStructure)
    )
    amortisation_method = models.CharField(
        max_length=24,
        choices=enum_choices(LoanAmortisationMethod),
        default=LoanAmortisationMethod.NONE.value,
    )
    payment_frequency = models.CharField(
        max_length=16, choices=enum_choices(LoanPaymentFrequency)
    )
    minimum_tenor_months = models.PositiveIntegerField(default=1)
    maximum_tenor_months = models.PositiveIntegerField()
    operational_grace_days = models.PositiveSmallIntegerField(default=3)
    extra_payment_rule = models.CharField(
        max_length=32, choices=enum_choices(LoanExtraPaymentRule)
    )
    calculation_contract_version = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        ordering = ("workspace_id", "code", "version")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "code", "version"), name="loans_legacy_terms_uniq"
            ),
            models.UniqueConstraint(
                fields=("workspace", "code"),
                condition=Q(status=LegacyScheduleStatus.ACTIVE.value),
                name="loans_legacy_one_active_uniq",
            ),
            models.CheckConstraint(
                condition=Q(maximum_tenor_months__gte=F("minimum_tenor_months")),
                name="loans_legacy_tenor_range",
            ),
            models.CheckConstraint(
                condition=Q(operational_grace_days__lte=30),
                name="loans_legacy_grace_days",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "status", "available_from"),
                name="loans_legacy_terms_idx",
            )
        ]

    def clean(self):
        super().clean()
        errors = {}
        workspace_id = current_tenant_workspace_id()
        if workspace_id and self.workspace_id and self.workspace_id != workspace_id:
            errors["workspace"] = "Repayment terms must belong to the active workspace."
        if self.available_from and self.available_until:
            if self.available_until < self.available_from:
                errors["available_until"] = "Availability end cannot precede its start."
        if self.repayment_structure == LoanRepaymentStructure.INSTALLMENT.value:
            if self.amortisation_method == LoanAmortisationMethod.NONE.value:
                errors["amortisation_method"] = (
                    "Installment agreements require amortisation."
                )
        elif self.amortisation_method != LoanAmortisationMethod.NONE.value:
            errors["amortisation_method"] = (
                "Only installment agreements use amortisation."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk and type(self).objects.filter(pk=self.pk).exists():
            original = type(self).objects.get(pk=self.pk)
            immutable_fields = (
                "workspace_id",
                "code",
                "name",
                "is_active",
                "source_catalogue_id",
                "source_created_at",
                "source_updated_at",
                "source_created_by_id",
                "source_updated_by_id",
                "version",
                "available_from",
                "available_until",
                "repayment_structure",
                "amortisation_method",
                "payment_frequency",
                "minimum_tenor_months",
                "maximum_tenor_months",
                "operational_grace_days",
                "extra_payment_rule",
                "calculation_contract_version",
                "created_by_id",
            )
            if any(
                getattr(self, field) != getattr(original, field)
                for field in immutable_fields
            ):
                raise ValidationError("Saved repayment terms are immutable.")
            allowed = {
                LegacyScheduleStatus.DRAFT.value: LegacyScheduleStatus.ACTIVE.value,
                LegacyScheduleStatus.ACTIVE.value: LegacyScheduleStatus.RETIRED.value,
            }
            if (
                self.status != original.status
                and allowed.get(original.status) != self.status
            ):
                raise ValidationError(
                    "Schedule status must transition DRAFT to ACTIVE to RETIRED."
                )
        if not self.workspace_id:
            self.workspace_id = current_tenant_workspace_id()
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError(
            "Saved repayment terms are immutable and cannot be deleted."
        )

    def __str__(self):
        return f"{self.code} v{self.version}"
