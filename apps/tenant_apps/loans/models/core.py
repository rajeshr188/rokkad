from decimal import Decimal
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.db.models.fields.json import KeyTextTransform, KeyTransform
from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenancy.models import WorkspaceOwnedModel
from apps.tenant_apps.loans.domain.agreed_interest import (
    normalize_agreed_interest_terms,
    validate_payout_deductions,
)
from apps.tenant_apps.loans.domain import (
    CollateralCustodyState,
    CollateralMetal,
    DisbursalPolicySnapshot,
    FeeCalculationType,
    InterestMethod,
    LoanDocumentKind,
    LoanRepaymentStructure,
    PartialMonthMethod,
    PawnLoanNoticeChannel,
    PawnLoanNoticeKind,
    PawnLoanAuctionState,
    PawnLoanRenewalMode,
    PawnLoanEventKind,
    PawnLoanState,
    RoundingMethod,
    TransactionKind,
    ValuationMethod,
)


def enum_choices(enum_class):
    return tuple(
        (member.value, member.name.replace("_", " ").title()) for member in enum_class
    )


def current_tenant_workspace_id():
    return current_workspace_id()


class LoanLicense(models.Model):
    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="loan_licenses",
    )
    name = models.CharField(max_length=255)
    business_name = models.CharField(max_length=255, blank=True, default="")
    proprietor_name = models.CharField(max_length=255, blank=True, default="")
    business_address = models.TextField(max_length=1000, blank=True, default="")
    license_number = models.CharField(max_length=100)
    issuing_authority = models.CharField(max_length=255, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    is_legacy_reference = models.BooleanField(default=False, editable=False)
    is_active = models.BooleanField(default=True, db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="loan_licenses_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="loan_licenses_updated",
    )

    class Meta:
        ordering = ("workspace_id", "license_number")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "license_number"),
                name="loans_license_workspace_number_uniq",
            ),
            models.CheckConstraint(
                condition=Q(expires_on__gte=F("issued_on")),
                name="loans_license_dates_valid",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        is_legacy_reference=True,
                        is_active=False,
                        issued_on__isnull=True,
                        expires_on__isnull=True,
                    )
                    | Q(
                        is_legacy_reference=False,
                        issued_on__isnull=False,
                        expires_on__isnull=False,
                    )
                ),
                name="loans_license_validity_evidence",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "is_active", "expires_on"),
                name="loans_license_ready_idx",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.license_number})"

    def clean(self):
        super().clean()
        tenant_workspace_id = current_tenant_workspace_id()
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            raise ValidationError(
                {"workspace": "License workspace must match the active tenant."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def is_expired(self, as_of_date=None):
        return self.expires_on is not None and self.expires_on < (
            as_of_date or timezone.localdate()
        )

    @property
    def document_pending(self):
        latest = self.revisions.order_by("-revision_number").first()
        return bool(
            latest
            and not latest.has_document
            and self.revisions.filter(kind="ATTESTATION").exists()
        )


class LoanSeries(WorkspaceOwnedModel):
    license = models.ForeignKey(
        LoanLicense,
        on_delete=models.PROTECT,
        related_name="series",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=32)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("license_id", "code")
        constraints = [
            models.UniqueConstraint(
                fields=("license", "code"),
                name="loans_series_license_code_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=("license", "is_active"),
                name="loans_series_active_idx",
            ),
        ]

    def __str__(self):
        return f"{self.license.license_number}/{self.code}"

    @property
    def pawn_ticket_sequence(self):
        return next(
            (
                row
                for row in self.number_sequences.all()
                if row.document_kind == LoanDocumentKind.PAWN_LOAN.value
            ),
            None,
        )

    @property
    def pawn_display_name(self):
        from django.utils.translation import gettext

        sequence = self.pawn_ticket_sequence
        if sequence and sequence.chronological:
            return f"{self.name} ({self.code})"
        return (sequence.prefix or gettext("No prefix")) if sequence else self.name


class PawnLoanEconomicPolicy(models.Model):
    series = models.ForeignKey(
        LoanSeries,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="economic_policies",
    )
    # False preserves existing policies; new operator configurations explicitly set True.
    minimum_first_month = models.BooleanField(default=False)
    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_loan_economic_policies",
    )
    license = models.ForeignKey(
        LoanLicense,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="economic_policies",
    )
    valuation_method = models.CharField(
        max_length=40,
        choices=enum_choices(ValuationMethod),
        default=ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL.value,
    )
    maximum_ltv_ratio = models.DecimalField(
        max_digits=7,
        decimal_places=6,
        default=Decimal("0.800000"),
    )
    advance_interest_periods = models.PositiveSmallIntegerField(default=1)
    default_tenure_months = models.PositiveSmallIntegerField(null=True, blank=True)
    default_entry_purpose = models.CharField(
        max_length=12,
        default="INHERIT",
        choices=(
            ("INHERIT", "Inherit broader default"),
            ("DIRECT", "Create and pay now"),
            ("PAPER", "Record from paper"),
        ),
    )
    interest_method = models.CharField(
        max_length=16,
        choices=enum_choices(InterestMethod),
        default=InterestMethod.SIMPLE.value,
    )
    partial_month_method = models.CharField(
        max_length=16,
        choices=enum_choices(PartialMonthMethod),
        default=PartialMonthMethod.FULL_MONTH.value,
    )
    partial_month_cutoff_days = models.PositiveSmallIntegerField(default=15)
    partial_month_lower_fraction = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0.5"),
    )
    capitalization_interval_periods = models.PositiveSmallIntegerField(default=12)
    rounding_method = models.CharField(
        max_length=32,
        choices=enum_choices(RoundingMethod),
        default=RoundingMethod.PER_ACCRUAL_PERIOD.value,
    )
    currency_quantum = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        default=Decimal("0.01"),
    )
    revision = models.PositiveIntegerField(default=1)
    effective_from = models.DateField(default=timezone.localdate, db_index=True)
    effective_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_economic_policies_created",
    )

    class Meta:
        ordering = ("workspace_id", "license_id", "-effective_from", "-revision", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "effective_from", "revision"),
                condition=Q(license__isnull=True, series__isnull=True),
                name="loans_econ_ws_date_rev_uniq",
            ),
            models.UniqueConstraint(
                fields=("license", "effective_from", "revision"),
                condition=Q(license__isnull=False, series__isnull=True),
                name="loans_econ_lic_date_rev_uniq",
            ),
            models.UniqueConstraint(
                fields=("series", "effective_from", "revision"),
                condition=Q(series__isnull=False),
                name="loans_econ_ser_date_rev_uniq",
            ),
            models.CheckConstraint(
                condition=Q(series__isnull=True) | Q(license__isnull=False),
                name="loans_econ_series_license",
            ),
            models.CheckConstraint(
                condition=Q(maximum_ltv_ratio__gt=0) & Q(maximum_ltv_ratio__lte=1),
                name="loans_econ_ltv_range",
            ),
            models.CheckConstraint(
                condition=Q(advance_interest_periods__lte=12),
                name="loans_econ_advance_range",
            ),
            models.CheckConstraint(
                condition=Q(default_tenure_months__isnull=True)
                | Q(default_tenure_months__gte=1, default_tenure_months__lte=600),
                name="loans_econ_default_tenure_range",
            ),
            models.CheckConstraint(
                condition=Q(default_entry_purpose__in=("INHERIT", "DIRECT", "PAPER")),
                name="loans_econ_entry_purpose_valid",
            ),
            models.CheckConstraint(
                condition=Q(partial_month_cutoff_days__gte=1)
                & Q(partial_month_cutoff_days__lte=30),
                name="loans_econ_partial_cutoff_range",
            ),
            models.CheckConstraint(
                condition=Q(partial_month_lower_fraction__gt=0)
                & Q(partial_month_lower_fraction__lte=1),
                name="loans_econ_partial_fraction_range",
            ),
            models.CheckConstraint(
                condition=Q(capitalization_interval_periods__gte=1),
                name="loans_econ_cap_interval_positive",
            ),
            models.CheckConstraint(
                condition=Q(currency_quantum__gt=0),
                name="loans_econ_currency_quantum_positive",
            ),
            models.CheckConstraint(
                condition=Q(effective_until__isnull=True)
                | Q(effective_until__gte=F("effective_from")),
                name="loans_econ_dates_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "license", "is_active", "effective_from"),
                name="loans_econ_resolve_idx",
            ),
        ]

    def clean(self):
        super().clean()
        _validate_policy_scope(self, label="Economic policy")
        if self.series_id and (
            self.series.workspace_id != self.workspace_id
            or self.series.license_id != self.license_id
        ):
            raise ValidationError(
                {"series": "Series must belong to the policy workspace and license."}
            )
        try:
            DisbursalPolicySnapshot(
                policy_version=1,
                minimum_first_month=self.minimum_first_month,
                interest_method=InterestMethod(self.interest_method),
                partial_month_method=PartialMonthMethod(self.partial_month_method),
                partial_month_cutoff_days=self.partial_month_cutoff_days,
                partial_month_lower_fraction=self.partial_month_lower_fraction,
                capitalization_interval_periods=self.capitalization_interval_periods,
                valuation_method=ValuationMethod(self.valuation_method),
                maximum_ltv_ratio=self.maximum_ltv_ratio,
                rounding_method=RoundingMethod(self.rounding_method),
                currency_quantum=self.currency_quantum,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class PawnMetalInterestRatePolicy(models.Model):
    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_metal_interest_rate_policies",
    )
    license = models.ForeignKey(
        LoanLicense,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="metal_interest_rate_policies",
    )
    series = models.ForeignKey(
        LoanSeries,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="metal_interest_rate_policies",
    )
    metal = models.CharField(max_length=16, choices=enum_choices(CollateralMetal))
    monthly_interest_rate = models.DecimalField(max_digits=9, decimal_places=6)
    revision = models.PositiveIntegerField(default=1)
    effective_from = models.DateField(default=timezone.localdate, db_index=True)
    effective_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_metal_interest_rate_policies_created",
    )

    class Meta:
        ordering = (
            "workspace_id",
            "license_id",
            "metal",
            "-effective_from",
            "-revision",
            "-id",
        )
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "metal", "effective_from", "revision"),
                condition=Q(license__isnull=True, series__isnull=True),
                name="loans_rate_ws_date_rev_uniq",
            ),
            models.UniqueConstraint(
                fields=("license", "metal", "effective_from", "revision"),
                condition=Q(license__isnull=False, series__isnull=True),
                name="loans_rate_lic_date_rev_uniq",
            ),
            models.UniqueConstraint(
                fields=("series", "metal", "effective_from", "revision"),
                condition=Q(series__isnull=False),
                name="loans_rate_ser_date_rev_uniq",
            ),
            models.CheckConstraint(
                condition=Q(series__isnull=True) | Q(license__isnull=False),
                name="loans_rate_series_license",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest_rate__gte=0)
                & Q(monthly_interest_rate__lte=100),
                name="loans_rate_percent_range",
            ),
            models.CheckConstraint(
                condition=Q(effective_until__isnull=True)
                | Q(effective_until__gte=F("effective_from")),
                name="loans_rate_dates_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "license", "metal", "is_active", "effective_from"),
                name="loans_rate_resolve_idx",
            ),
        ]

    def clean(self):
        super().clean()
        _validate_policy_scope(self, label="Metal interest-rate policy")
        if self.series_id and (
            self.series.workspace_id != self.workspace_id
            or self.series.license_id != self.license_id
        ):
            raise ValidationError(
                {"series": "Series must belong to the policy workspace and license."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class PawnLoanFeePolicy(models.Model):
    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_loan_fee_policies",
    )
    license = models.ForeignKey(
        LoanLicense,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="fee_policies",
    )
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=100)
    calculation_type = models.CharField(
        max_length=16,
        choices=enum_choices(FeeCalculationType),
    )
    value = models.DecimalField(max_digits=18, decimal_places=6)
    deducted_at_disbursal = models.BooleanField(default=True)
    effective_from = models.DateField(default=timezone.localdate, db_index=True)
    effective_until = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_fee_policies_created",
    )

    class Meta:
        ordering = ("workspace_id", "license_id", "code", "-effective_from", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "code", "effective_from"),
                condition=Q(license__isnull=True),
                name="loans_fee_ws_code_date_uniq",
            ),
            models.UniqueConstraint(
                fields=("license", "code", "effective_from"),
                condition=Q(license__isnull=False),
                name="loans_fee_license_date_uniq",
            ),
            models.CheckConstraint(
                condition=Q(value__gte=0),
                name="loans_fee_value_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(effective_until__isnull=True)
                | Q(effective_until__gte=F("effective_from")),
                name="loans_fee_dates_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "license", "code", "is_active", "effective_from"),
                name="loans_fee_resolve_idx",
            ),
        ]

    def clean(self):
        super().clean()
        _validate_policy_scope(self, label="Fee policy")
        if (
            self.calculation_type == FeeCalculationType.PERCENTAGE.value
            and self.value is not None
            and self.value > Decimal("100")
        ):
            raise ValidationError({"value": "Percentage fees cannot exceed 100%."})

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


def _validate_policy_scope(policy, *, label):
    errors = {}
    tenant_workspace_id = current_tenant_workspace_id()
    if tenant_workspace_id and policy.workspace_id != tenant_workspace_id:
        errors["workspace"] = f"{label} workspace must match the active tenant."
    if policy.license_id and policy.workspace_id:
        if policy.license.workspace_id != policy.workspace_id:
            errors["license"] = f"{label} license must belong to its workspace."
    if (
        policy.effective_until
        and policy.effective_from
        and policy.effective_until < policy.effective_from
    ):
        errors["effective_until"] = "Effective-until cannot precede effective-from."
    if errors:
        raise ValidationError(errors)


class LoanNumberSequence(WorkspaceOwnedModel):
    series = models.ForeignKey(
        LoanSeries,
        on_delete=models.PROTECT,
        related_name="number_sequences",
    )
    document_kind = models.CharField(
        max_length=32,
        choices=enum_choices(LoanDocumentKind),
    )
    prefix = models.CharField(max_length=24, blank=True)
    width = models.PositiveSmallIntegerField(default=5)
    minimum_number = models.PositiveBigIntegerField(default=1)
    chronological = models.BooleanField(default=False, editable=False)
    chronological_cutoff = models.DateField(null=True, blank=True, editable=False)
    next_number = models.PositiveBigIntegerField(default=1)
    starting_number = models.PositiveBigIntegerField(null=True, blank=True)
    live_start_date = models.DateField(null=True, blank=True)
    skipped_earlier_numbers = models.JSONField(default=list, blank=True)
    maximum_number = models.PositiveBigIntegerField(default=10000)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="loan_number_sequences_updated",
    )

    class Meta:
        ordering = ("series_id", "document_kind")
        constraints = [
            models.UniqueConstraint(
                fields=("series", "document_kind"),
                name="loans_sequence_series_kind_uniq",
            ),
            models.CheckConstraint(
                condition=Q(width__gt=0),
                name="loans_sequence_width_positive",
            ),
            models.CheckConstraint(
                condition=Q(next_number__gt=0),
                name="loans_sequence_next_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(starting_number__isnull=True, live_start_date__isnull=True)
                    | Q(
                        document_kind="PAWN_LOAN",
                        starting_number__isnull=False,
                        live_start_date__isnull=False,
                        starting_number__gt=0,
                        starting_number__lte=models.F("next_number"),
                    )
                    & (
                        Q(chronological=True)
                        | Q(maximum_number__gte=models.F("starting_number"))
                    )
                ),
                name="loans_sequence_live_boundary_valid",
            ),
            models.CheckConstraint(
                condition=Q(maximum_number__gt=0),
                name="loans_sequence_max_positive",
            ),
            models.CheckConstraint(
                condition=Q(
                    minimum_number__gt=0, maximum_number__gte=models.F("minimum_number")
                ),
                name="loans_sequence_minimum_range",
            ),
            models.CheckConstraint(
                condition=Q(chronological=False) | Q(document_kind="PAWN_LOAN"),
                name="loans_chronological_ticket_only",
            ),
            models.CheckConstraint(
                condition=Q(chronological_cutoff__isnull=True)
                | Q(chronological=True, document_kind="PAWN_LOAN"),
                name="loans_chronological_cutoff_mode",
            ),
        ]
        indexes = [
            models.Index(
                fields=("document_kind", "is_active"),
                name="loans_sequence_kind_idx",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.chronological and self.next_number > self.maximum_number + 1:
            raise ValidationError(
                {
                    "next_number": (
                        "Next number cannot exceed the exhausted marker immediately "
                        "after the sequence maximum."
                    )
                }
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)


class PawnLoan(models.Model):
    is_imported_closed_position = models.BooleanField(default=False, editable=False)
    creation_submission_id = models.UUIDField(null=True, blank=True, editable=False)
    # Unconfirmed entry facts only. Confirmation moves them into immutable events.
    recording_preparation = models.JSONField(default=dict, db_default={}, blank=True)
    # Current operational evidence; earlier attempts remain on the history FKs.
    policy_snapshot = models.ForeignKey(
        "loans.LoanPolicySnapshot",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    disbursal_snapshot = models.ForeignKey(
        "loans.PawnLoanDisbursalSnapshot",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )
    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    license = models.ForeignKey(
        LoanLicense,
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    license_revision = models.ForeignKey(
        "loans.LoanLicenseRevision",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    series = models.ForeignKey(
        LoanSeries,
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    borrower = models.ForeignKey(
        "party.Party",
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    product_version = models.ForeignKey(
        "loans.LegacyRepaymentTerms",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="pawn_loans",
    )
    loan_number = models.CharField(max_length=64, null=True, blank=True, default=None)
    # Populated only when a register's existing identities have been reconciled.
    sequence_number = models.PositiveBigIntegerField(
        null=True, blank=True, editable=False
    )
    state = models.CharField(
        max_length=16,
        choices=enum_choices(PawnLoanState),
        default=PawnLoanState.DRAFT.value,
        db_index=True,
    )
    principal_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True)
    monthly_interest_rate = models.DecimalField(
        max_digits=9, decimal_places=6, null=True
    )
    loan_date = models.DateField(default=timezone.localdate, db_index=True, null=True)
    tenure_months = models.PositiveIntegerField(default=3, null=True)
    # Only for earlier agreements admitted without the original calculation rules.
    unknown_rules_recorded_on = models.DateField(null=True, blank=True, editable=False)
    agreed_interest_terms = models.JSONField(null=True, blank=True, editable=False)
    # PostgreSQL freezes the six schedule inputs at admission. db_default
    # includes the trigger result in RETURNING, also for bulk inserts.
    # Use SQL NULL for an unbound loan. A JSON null is a stored value.
    agreed_repayment_terms = models.JSONField(
        null=True,
        blank=True,
        editable=False,
        default=None,
        db_default=models.Value(None, output_field=models.TextField()),
    )
    advance_interest_deducted = models.DecimalField(
        max_digits=20, decimal_places=4, null=True, blank=True, editable=False
    )
    fees_deducted_at_payout = models.DecimalField(
        max_digits=20, decimal_places=4, null=True, blank=True, editable=False
    )
    ltv_override_ratio = models.DecimalField(
        max_digits=7, decimal_places=6, null=True, blank=True
    )
    ltv_override_reason = models.CharField(
        max_length=500, blank=True, default="", db_default=""
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loans_created",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loans_updated",
    )

    class Meta:
        ordering = ("loan_date", "loan_number")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "id"), name="loans_pawn_workspace_id_uniq"
            ),
            models.UniqueConstraint(
                fields=("workspace", "creation_submission_id"),
                condition=Q(creation_submission_id__isnull=False),
                name="loans_draft_submission_uniq",
            ),
            models.UniqueConstraint(
                fields=("workspace", "loan_number"),
                condition=Q(sequence_number__isnull=True),
                name="loans_pawn_legacy_number_uniq",
            ),
            models.UniqueConstraint(
                fields=("series", "loan_number"),
                name="loans_pawn_series_printed_uniq",
            ),
            models.UniqueConstraint(
                fields=("series", "sequence_number"),
                condition=Q(sequence_number__isnull=False),
                name="loans_pawn_series_sequence_uniq",
            ),
            models.CheckConstraint(
                condition=Q(sequence_number__isnull=True)
                | (
                    Q(
                        sequence_number__gt=0,
                        loan_date__isnull=False,
                        loan_number__isnull=False,
                    )
                    & ~Q(loan_number="")
                ),
                name="loans_pawn_sequence_has_issue",
            ),
            models.CheckConstraint(
                condition=Q(loan_number__isnull=True, state__in=("DRAFT", "CANCELLED"))
                | (Q(loan_number__isnull=False) & ~Q(loan_number="")),
                name="loans_pawn_number_stage",
            ),
            models.CheckConstraint(
                condition=Q(principal_amount__gt=0),
                name="loans_pawn_principal_positive",
            ),
            models.CheckConstraint(
                condition=Q(ltv_override_ratio__isnull=True, ltv_override_reason="")
                | (
                    Q(ltv_override_ratio__gt=0, ltv_override_ratio__lte=1)
                    & ~Q(ltv_override_reason="")
                ),
                name="loans_pawn_ltv_exception_pair",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest_rate__gte=0),
                name="loans_pawn_rate_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(tenure_months__gt=0),
                name="loans_pawn_tenure_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        is_imported_closed_position=True,
                        state="CLOSED",
                        product_version__isnull=True,
                        policy_snapshot__isnull=True,
                        disbursal_snapshot__isnull=True,
                        license_revision__isnull=True,
                    )
                    | Q(
                        is_imported_closed_position=False,
                        principal_amount__isnull=False,
                        monthly_interest_rate__isnull=False,
                        tenure_months__isnull=False,
                        loan_date__isnull=False,
                    )
                    & (
                        Q(product_version__isnull=False)
                        | Q(
                            policy_snapshot__isnull=True,
                            disbursal_snapshot__isnull=True,
                            state__in=("DRAFT", "ACTIVE", "CLOSED", "CANCELLED"),
                        )
                        & (
                            Q(unknown_rules_recorded_on__isnull=False)
                            | Q(
                                agreed_interest_terms__isnull=False,
                                agreed_interest_terms__has_keys=[
                                    "interest_method",
                                    "minimum_first_month",
                                    "partial_month_method",
                                    "rounding_method",
                                    "currency_quantum",
                                    "advance_interest_periods",
                                ],
                            )
                        )
                    )
                ),
                name="loans_pawn_position_or_complete",
            ),
            models.CheckConstraint(
                condition=Q(unknown_rules_recorded_on__isnull=True)
                | Q(
                    unknown_rules_recorded_on__gt=models.F("loan_date"),
                    agreed_interest_terms__isnull=True,
                    is_imported_closed_position=False,
                    product_version__isnull=True,
                ),
                name="loans_earlier_unknown_rules_only",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "state", "loan_date"),
                name="loans_pawn_state_date_idx",
            ),
            models.Index(
                fields=("borrower", "state"),
                name="loans_pawn_party_state_idx",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        tenant_workspace_id = current_tenant_workspace_id()
        try:
            self.agreed_interest_terms = normalize_agreed_interest_terms(
                self.agreed_interest_terms
            )
        except ValueError as exc:
            errors["agreed_interest_terms"] = str(exc)
        if "agreed_interest_terms" not in errors:
            try:
                validate_payout_deductions(
                    self.principal_amount,
                    self.agreed_interest_terms,
                    self.advance_interest_deducted,
                    self.fees_deducted_at_payout,
                )
            except ValueError as exc:
                errors["advance_interest_deducted"] = str(exc)
        for name in ("policy_snapshot", "disbursal_snapshot"):
            if getattr(self, name + "_id", None):
                snapshot = getattr(self, name)
                if (
                    snapshot.loan_id != self.pk
                    or snapshot.workspace_id != self.workspace_id
                ):
                    errors[name] = (
                        "Current snapshot must belong to this loan and workspace."
                    )
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            errors["workspace"] = "Loan workspace must match the active tenant."
        if self.license_id and self.workspace_id:
            license_workspace_id = self.license.workspace_id
            if license_workspace_id != self.workspace_id:
                errors["license"] = "License must belong to the loan workspace."
        if self.series_id and self.license_id:
            series_license_id = self.series.license_id
            if series_license_id != self.license_id:
                errors["series"] = "Series must belong to the selected license."
        if self.license_revision_id and self.license_id:
            if self.license_revision.license_id != self.license_id:
                errors["license_revision"] = (
                    "License revision must belong to the selected license."
                )
        if (
            self.product_version_id
            and self.workspace_id
            and (self._state.adding or "product_version" in self._state.fields_cache)
        ):
            if self.product_version.workspace_id != self.workspace_id:
                errors["product_version"] = (
                    "The repayment schedule must belong to the loan workspace."
                )
        if self.unknown_rules_recorded_on is not None and (
            self.is_imported_closed_position
            or self.product_version_id is not None
            or self.agreed_interest_terms is not None
            or not self.loan_date
            or not self.loan_date
            < self.unknown_rules_recorded_on
            <= timezone.localdate()
        ):
            errors["unknown_rules_recorded_on"] = (
                "Only an earlier agreement can record unavailable calculation rules."
            )
        if self.is_imported_closed_position:
            if self.state != "CLOSED" or any(
                getattr(self, key) is not None
                for key in (
                    "product_version_id",
                    "policy_snapshot_id",
                    "disbursal_snapshot_id",
                    "license_revision_id",
                    "agreed_interest_terms",
                    "advance_interest_deducted",
                    "fees_deducted_at_payout",
                )
            ):
                errors["state"] = (
                    "Accepted closed positions cannot acquire a new operational agreement."
                )
        else:
            if self.product_version_id is None and (
                (not self.agreed_interest_terms and not self.unknown_rules_recorded_on)
                or self.policy_snapshot_id
                or self.disbursal_snapshot_id
            ):
                errors["product_version"] = (
                    "A pawn loan without a version needs saved current terms."
                )
            for key in (
                "principal_amount",
                "monthly_interest_rate",
                "loan_date",
                "tenure_months",
            ):
                if getattr(self, key) is None:
                    errors[key.removesuffix("_id")] = (
                        "Ordinary origination requires complete loan terms."
                    )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        original = None
        if self.pk:
            original = (
                type(self)
                .objects.filter(pk=self.pk)
                .values("product_version_id", "loan_number", "state")
                .first()
            )
            if (
                original
                and self.product_version_id != original["product_version_id"]
                and not (
                    original["loan_number"] is None
                    and original["state"] == self.state == "DRAFT"
                )
            ):
                raise ValidationError(
                    {"product_version": "A loan's repayment schedule is immutable."}
                )
        self.clean()
        changed = original and self.product_version_id != original["product_version_id"]
        result = super().save(*args, **kwargs)
        if changed:
            self.refresh_from_db(fields=["agreed_repayment_terms"])
        return result

    @property
    def repayment_description(self):
        if not self.agreed_repayment_terms:
            return ""
        structure = self.agreed_repayment_terms["repayment_structure"]
        return dict(enum_choices(LoanRepaymentStructure)).get(structure, structure)

    @property
    def display_reference(self):
        return self.loan_number or (f"Draft #{self.pk}" if self.pk else "Unsaved draft")

    def __str__(self):
        return self.display_reference


class PawnCollateralItem(WorkspaceOwnedModel):
    # Operational grouping within this ticket. No statement about inspected contents.
    packet_number = models.PositiveSmallIntegerField(default=1, db_default=1)
    # Historical records without a piece count remain unknown.
    quantity = models.PositiveIntegerField(null=True, blank=True)
    interest_rate_override = models.DecimalField(
        max_digits=9, decimal_places=6, null=True, blank=True
    )
    interest_override_reason = models.CharField(max_length=255, blank=True, default="")
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="collateral_items",
    )
    description = models.CharField(max_length=255)
    metal = models.CharField(max_length=16, choices=enum_choices(CollateralMetal))
    # Null preserves missing migration evidence. Keep blank=False: native draft
    # forms and approval full_clean still require a measured gross weight.
    gross_weight = models.DecimalField(max_digits=14, decimal_places=4, null=True)
    # Workbook admission can preserve unknown historical measurements.
    # blank=False keeps native forms and full_clean strict.
    net_weight = models.DecimalField(max_digits=14, decimal_places=4, null=True)
    purity_percentage = models.DecimalField(max_digits=7, decimal_places=4, null=True)
    latest_appraised_value = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
    )
    allocated_principal = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
    )
    monthly_interest_rate = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    interest_rate_policy = models.ForeignKey(
        PawnMetalInterestRatePolicy,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="collateral_items",
    )
    custody_state = models.CharField(
        max_length=32,
        choices=enum_choices(CollateralCustodyState),
        default=CollateralCustodyState.IN_VAULT.value,
        db_index=True,
    )
    current_storage_location = models.ForeignKey(
        "loans.PawnStorageLocation",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="current_collateral_items",
    )
    renewed_from = models.OneToOneField(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="renewed_as",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("loan_id", "id")
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__isnull=True)
                | Q(quantity__gte=1, quantity__lte=10000),
                name="loans_item_quantity_range",
            ),
            models.CheckConstraint(
                condition=(
                    Q(interest_rate_override__isnull=True, interest_override_reason="")
                    | (
                        Q(
                            interest_rate_override__isnull=False,
                            interest_rate_override__gte=0,
                            interest_rate_override__lte=100,
                        )
                        & ~Q(interest_override_reason="")
                    )
                ),
                name="loans_item_override_reason",
            ),
            models.CheckConstraint(
                condition=Q(gross_weight__gt=0),
                name="loans_item_gross_positive",
            ),
            models.CheckConstraint(
                condition=Q(net_weight__gt=0),
                name="loans_item_net_positive",
            ),
            models.CheckConstraint(
                condition=Q(gross_weight__gte=F("net_weight")),
                name="loans_item_gross_gte_net",
            ),
            models.CheckConstraint(
                condition=Q(purity_percentage__gt=0) & Q(purity_percentage__lte=100),
                name="loans_item_purity_range",
            ),
            models.CheckConstraint(
                condition=Q(latest_appraised_value__isnull=True)
                | Q(latest_appraised_value__gt=0),
                name="loans_item_appraisal_positive",
            ),
            models.CheckConstraint(
                condition=Q(allocated_principal__isnull=True)
                | Q(allocated_principal__gte=0),
                name="loans_item_allocation_nonnegative",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest_rate__isnull=True)
                | (Q(monthly_interest_rate__gte=0) & Q(monthly_interest_rate__lte=100)),
                name="loans_item_rate_range",
            ),
        ]
        indexes = [
            models.Index(
                fields=("loan", "custody_state"),
                name="loans_item_custody_idx",
            ),
        ]

    def clean(self):
        super().clean()
        if self.interest_rate_policy_id and self.loan_id:
            policy = self.interest_rate_policy
            if policy.workspace_id != self.loan.workspace_id:
                raise ValidationError(
                    {
                        "interest_rate_policy": "Rate policy must belong to the loan workspace."
                    }
                )
            if policy.metal != self.metal:
                # The original rate remains agreed after a reviewed metal
                # transcription correction. Current custody saves must not
                # silently select a different interest policy.
                from apps.tenant_apps.loans.services.collateral_corrections import (
                    validate_correction_chain,
                )

                chain = (
                    validate_correction_chain(self.loan).get(self.pk, [])
                    if self.pk
                    else []
                )
                if not chain or chain[0]["before"]["metal"] != policy.metal:
                    raise ValidationError(
                        {
                            "interest_rate_policy": "Rate policy metal must match the collateral metal."
                        }
                    )
            if policy.license_id and policy.license_id != self.loan.license_id:
                raise ValidationError(
                    {
                        "interest_rate_policy": (
                            "A license-specific rate policy must match the loan license."
                        )
                    }
                )
        if self.current_storage_location_id and self.loan_id:
            if self.current_storage_location.workspace_id != self.loan.workspace_id:
                raise ValidationError(
                    {
                        "current_storage_location": "Storage location must belong to the loan workspace."
                    }
                )

    def save(self, *args, historical_admission=False, **kwargs):
        from . import PawnLoanCurrentBalance

        if self.net_weight is None or self.purity_percentage is None:
            if self._state.adding:
                if (
                    not historical_admission
                    or not PawnLoanCurrentBalance.objects.filter(
                        workspace_id=self.workspace_id,
                        loan_id=self.loan_id,
                        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                    ).exists()
                ):
                    raise ValidationError(
                        "New collateral requires net weight and purity."
                    )
            else:
                # Existing missing evidence must not block custody updates or
                # allow a known measurement to be silently erased.
                missing = {
                    name + "__isnull": True
                    for name in ("net_weight", "purity_percentage")
                    if getattr(self, name) is None
                }
                if (
                    not type(self)
                    .objects.filter(
                        pk=self.pk,
                        workspace_id=self.workspace_id,
                        loan_id=self.loan_id,
                        **missing,
                    )
                    .exists()
                ):
                    raise ValidationError("Preserve recorded measurements.")
        self.clean()
        return super().save(*args, **kwargs)


class LoanPolicySnapshot(WorkspaceOwnedModel):
    class Basis(models.TextChoices):
        ORIGINATION = "ORIGINATION", "Origination policy"
        RECORDED_CONTRACT = (
            "RECORDED_CONTRACT",
            "Recorded contract and monitoring selection",
        )

    basis = models.CharField(
        max_length=24, choices=Basis.choices, default=Basis.ORIGINATION
    )
    minimum_first_month = models.BooleanField(default=False)
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="policy_snapshots",
    )
    policy_version = models.PositiveSmallIntegerField(default=1)
    interest_method = models.CharField(
        max_length=16,
        choices=enum_choices(InterestMethod),
    )
    partial_month_method = models.CharField(
        max_length=16,
        choices=enum_choices(PartialMonthMethod),
    )
    partial_month_cutoff_days = models.PositiveSmallIntegerField(default=15)
    partial_month_lower_fraction = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0.5"),
    )
    capitalization_interval_periods = models.PositiveSmallIntegerField(default=12)
    valuation_method = models.CharField(
        max_length=48,
        choices=enum_choices(ValuationMethod),
    )
    maximum_ltv_ratio = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0.80"),
    )
    rounding_method = models.CharField(
        max_length=32,
        choices=enum_choices(RoundingMethod),
    )
    currency_quantum = models.DecimalField(
        max_digits=8,
        decimal_places=4,
        default=Decimal("0.01"),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(basis__in=("ORIGINATION", "RECORDED_CONTRACT")),
                name="loans_policy_basis_valid",
            ),
            models.CheckConstraint(
                condition=Q(policy_version__gt=0),
                name="loans_policy_version_positive",
            ),
            models.CheckConstraint(
                condition=Q(maximum_ltv_ratio__gt=0) & Q(maximum_ltv_ratio__lte=1),
                name="loans_policy_ltv_range",
            ),
        ]

    def clean(self):
        super().clean()
        try:
            DisbursalPolicySnapshot(
                policy_version=self.policy_version,
                minimum_first_month=self.minimum_first_month,
                interest_method=InterestMethod(self.interest_method),
                partial_month_method=PartialMonthMethod(self.partial_month_method),
                partial_month_cutoff_days=self.partial_month_cutoff_days,
                partial_month_lower_fraction=self.partial_month_lower_fraction,
                capitalization_interval_periods=self.capitalization_interval_periods,
                valuation_method=ValuationMethod(self.valuation_method),
                maximum_ltv_ratio=self.maximum_ltv_ratio,
                rounding_method=RoundingMethod(self.rounding_method),
                currency_quantum=self.currency_quantum,
            )
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc

    @transaction.atomic
    def save(self, *args, **kwargs):
        self.clean()
        result = super().save(*args, **kwargs)
        # Also used by migration opening/renewal importers which create a policy
        # without a native disbursal. Subsequent attempts switch in the service.
        if PawnLoan.objects.filter(
            pk=self.loan_id, policy_snapshot__isnull=True
        ).update(policy_snapshot=self):
            self.loan.policy_snapshot = self
        return result


class LoanChangeLog(WorkspaceOwnedModel):
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="change_log",
    )
    event_kind = models.CharField(
        max_length=40,
        choices=enum_choices(PawnLoanEventKind),
    )
    from_state = models.CharField(
        max_length=16,
        choices=enum_choices(PawnLoanState),
        blank=True,
    )
    to_state = models.CharField(
        max_length=16,
        choices=enum_choices(PawnLoanState),
        blank=True,
    )
    reason = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ("loan_id", "created_at", "id")
        indexes = [
            models.Index(
                fields=("loan", "event_kind", "created_at"),
                name="loans_change_event_idx",
            ),
        ]


class PawnLoanApprovalSnapshot(WorkspaceOwnedModel):
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="approval_snapshots",
    )
    version = models.PositiveIntegerField()
    payload = models.JSONField()
    fingerprint = models.CharField(max_length=64)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_approvals",
    )
    approved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("loan_id", "version")
        constraints = [
            models.UniqueConstraint(
                fields=("loan", "version"),
                name="loans_approval_loan_version_uniq",
            ),
            models.CheckConstraint(
                condition=Q(version__gt=0),
                name="loans_approval_version_positive",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Approval snapshots are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Approval snapshots cannot be deleted.")


class PawnLoanEvent(WorkspaceOwnedModel):
    """Immutable Loans-owned evidence for a financial lifecycle event."""

    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="loan_events",
    )
    event_kind = models.CharField(
        max_length=32,
        choices=enum_choices(TransactionKind),
    )
    effective_date = models.DateField(db_index=True)
    payload = models.JSONField()
    payload_fingerprint = models.CharField(max_length=64)
    idempotency_key = models.CharField(max_length=180, unique=True)
    reversal_of = models.OneToOneField(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reversed_by_event",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("loan_id", "created_at", "id")
        indexes = [
            models.Index(
                fields=("loan", "event_kind", "effective_date"),
                name="loans_acct_event_lookup_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        event_kind=TransactionKind.REVERSAL.value,
                        reversal_of__isnull=False,
                    )
                    | (
                        ~Q(event_kind=TransactionKind.REVERSAL.value)
                        & Q(reversal_of__isnull=True)
                    )
                ),
                name="loans_event_reversal_link_valid",
            ),
            models.UniqueConstraint(
                fields=("loan",),
                condition=Q(event_kind="MIGRATION_OPENING"),
                name="loans_one_migration_opening",
            ),
        ]


class PawnLoanDisbursalSnapshot(WorkspaceOwnedModel):
    """Immutable gross-to-net evidence for one PawnLoan disbursal."""

    class Basis(models.TextChoices):
        APPROVED = "APPROVED", "Approved lending decision"
        RECORDED = "RECORDED", "Previously paid on paper"
        CORRECTED = "CORRECTED", "Reviewed correction of original lending facts"

    basis = models.CharField(
        max_length=16, choices=Basis.choices, default=Basis.APPROVED
    )
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="disbursal_snapshots",
    )
    approval_snapshot = models.ForeignKey(
        PawnLoanApprovalSnapshot,
        on_delete=models.PROTECT,
        related_name="disbursal_snapshots",
        null=True,
        blank=True,
    )
    policy_snapshot = models.OneToOneField(
        LoanPolicySnapshot,
        on_delete=models.PROTECT,
        related_name="disbursal_snapshot",
    )
    loan_event = models.OneToOneField(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="disbursal_snapshot",
    )
    gross_principal = models.DecimalField(max_digits=18, decimal_places=4)
    monthly_interest = models.DecimalField(max_digits=18, decimal_places=4)
    advance_interest_periods = models.PositiveSmallIntegerField(default=0)
    advance_interest = models.DecimalField(max_digits=18, decimal_places=4)
    deducted_fees = models.DecimalField(max_digits=18, decimal_places=4)
    net_disbursed = models.DecimalField(max_digits=18, decimal_places=4)
    evidence = models.JSONField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_disbursal_snapshots",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("loan_id",)
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    basis__in=("APPROVED", "CORRECTED"), approval_snapshot__isnull=False
                )
                | Q(basis="RECORDED", approval_snapshot__isnull=True),
                name="loans_disbursal_approval_basis",
            ),
            models.CheckConstraint(
                condition=Q(gross_principal__gt=0),
                name="loans_disbursal_gross_positive",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest__gte=0)
                & Q(advance_interest__gte=0)
                & Q(deducted_fees__gte=0)
                & Q(net_disbursed__gt=0),
                name="loans_disbursal_amounts_valid",
            ),
        ]

    def clean(self):
        super().clean()
        if self.basis == self.Basis.CORRECTED:
            from apps.tenant_apps.loans.services.agreement_corrections import (
                validate_corrected_snapshot,
            )

            validate_corrected_snapshot(self)
        if self.basis == self.Basis.RECORDED:
            from apps.tenant_apps.loans.services.recorded_origination_evidence import (
                validate_recorded_origination,
            )

            validate_recorded_origination(self)
        elif (
            self.policy_snapshot_id
            and self.policy_snapshot.basis != LoanPolicySnapshot.Basis.ORIGINATION
        ):
            raise ValidationError(
                "Approved disbursal requires an origination policy basis."
            )
        if self.loan_id and self.approval_snapshot_id:
            if self.approval_snapshot.loan_id != self.loan_id:
                raise ValidationError("Approval snapshot must belong to this PawnLoan.")
        if self.loan_id and self.policy_snapshot_id:
            if self.policy_snapshot.loan_id != self.loan_id:
                raise ValidationError("Policy snapshot must belong to this PawnLoan.")
        if self.loan_id and self.loan_event_id:
            if self.loan_event.loan_id != self.loan_id:
                raise ValidationError("Loan event must belong to this PawnLoan.")
            if self.loan_event.event_kind != TransactionKind.DISBURSAL.value:
                raise ValidationError("Disbursal snapshot requires a disbursal event.")
        if self.gross_principal is not None and (
            self.net_disbursed is not None
            and self.advance_interest is not None
            and self.deducted_fees is not None
            and self.gross_principal
            != self.net_disbursed + self.advance_interest + self.deducted_fees
        ):
            raise ValidationError(
                "Net cash plus advance interest and deducted fees must equal gross principal."
            )

    @transaction.atomic
    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Disbursal snapshots are immutable.")
        self.full_clean()
        result = super().save(*args, **kwargs)
        if PawnLoan.objects.filter(
            pk=self.loan_id, disbursal_snapshot__isnull=True
        ).update(disbursal_snapshot=self):
            self.loan.disbursal_snapshot = self
        return result

    def delete(self, *args, **kwargs):
        raise ValidationError("Disbursal snapshots cannot be deleted.")


class PawnLoanInterestAccrual(WorkspaceOwnedModel):
    """Immutable interest recognition, including release collection catch-up."""

    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="interest_accruals",
    )
    agreement_revision = models.PositiveIntegerField(default=1)
    period_number = models.PositiveIntegerField()
    period_start = models.DateField()
    period_end = models.DateField(db_index=True)
    period_fraction = models.DecimalField(max_digits=8, decimal_places=4)
    calculation_base = models.DecimalField(max_digits=30, decimal_places=12)
    unrounded_interest = models.DecimalField(max_digits=30, decimal_places=12)
    recognized_interest = models.DecimalField(max_digits=18, decimal_places=4)
    loan_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="interest_accrual",
    )
    finalized_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_interest_accruals",
    )
    finalized_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("loan_id", "period_number")
        constraints = [
            models.UniqueConstraint(
                fields=("loan", "period_number", "agreement_revision"),
                name="loans_accrual_loan_period_revision_uniq",
            ),
            models.CheckConstraint(
                condition=Q(period_number__gt=0),
                name="loans_accrual_period_positive",
            ),
            models.CheckConstraint(
                condition=Q(period_end__gte=F("period_start")),
                name="loans_accrual_dates_ordered",
            ),
            models.CheckConstraint(
                condition=Q(period_fraction__gt=0) & Q(period_fraction__lte=1),
                name="loans_accrual_fraction_range",
            ),
            models.CheckConstraint(
                condition=Q(calculation_base__gte=0)
                & Q(unrounded_interest__gte=0)
                & Q(recognized_interest__gte=0),
                name="loans_accrual_amounts_nonnegative",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Finalized PawnLoan interest accruals are immutable.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Finalized PawnLoan interest accruals cannot be deleted.")


class PawnLoanInterestAccrualLine(WorkspaceOwnedModel):
    """Immutable collateral-tranche calculation behind one accrual header."""

    accrual = models.ForeignKey(
        PawnLoanInterestAccrual,
        on_delete=models.PROTECT,
        related_name="lines",
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="interest_accrual_lines",
    )
    principal_base = models.DecimalField(max_digits=30, decimal_places=12)
    monthly_interest_rate = models.DecimalField(max_digits=12, decimal_places=6)
    period_fraction = models.DecimalField(max_digits=8, decimal_places=4)
    unrounded_interest = models.DecimalField(max_digits=30, decimal_places=12)
    calculated_interest = models.DecimalField(max_digits=18, decimal_places=4)
    advance_interest_applied = models.DecimalField(max_digits=18, decimal_places=4)
    recognized_interest = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        ordering = ("accrual_id", "collateral_item_id")
        constraints = [
            models.UniqueConstraint(
                fields=("accrual", "collateral_item"),
                name="loans_accrual_item_uniq",
            ),
            models.CheckConstraint(
                condition=Q(principal_base__gte=0)
                & Q(monthly_interest_rate__gte=0)
                & Q(unrounded_interest__gte=0)
                & Q(calculated_interest__gte=0)
                & Q(advance_interest_applied__gte=0)
                & Q(recognized_interest__gte=0),
                name="loans_accrual_line_amounts_valid",
            ),
            models.CheckConstraint(
                condition=Q(period_fraction__gt=0) & Q(period_fraction__lte=1),
                name="loans_accrual_line_fraction_valid",
            ),
        ]

    def clean(self):
        super().clean()
        if self.accrual_id and self.collateral_item_id:
            if self.accrual.loan_id != self.collateral_item.loan_id:
                raise ValidationError(
                    "Accrual line collateral must belong to the accrual PawnLoan."
                )
        if (
            self.calculated_interest is not None
            and self.advance_interest_applied is not None
            and self.recognized_interest is not None
            and self.calculated_interest
            != self.advance_interest_applied + self.recognized_interest
        ):
            raise ValidationError(
                "Calculated interest must equal advance interest applied plus recognized interest."
            )

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan accrual lines are immutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan accrual lines cannot be deleted.")


class PawnLoanRepaymentAllocationLine(WorkspaceOwnedModel):
    """Immutable principal movement against one collateral tranche."""

    loan_event = models.ForeignKey(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="repayment_allocation_lines",
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="repayment_allocation_lines",
    )
    allocation_order = models.PositiveSmallIntegerField()
    monthly_interest_rate = models.DecimalField(max_digits=12, decimal_places=6)
    balance_before = models.DecimalField(max_digits=18, decimal_places=4)
    principal_applied = models.DecimalField(max_digits=18, decimal_places=4)
    balance_after = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        ordering = ("loan_event_id", "allocation_order")
        constraints = [
            models.UniqueConstraint(
                fields=("loan_event", "collateral_item"),
                name="loans_repayment_event_item_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan_event", "allocation_order"),
                name="loans_repayment_event_order_uniq",
            ),
            models.CheckConstraint(
                condition=Q(allocation_order__gt=0),
                name="loans_repayment_order_positive",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest_rate__gte=0)
                & Q(balance_before__gte=0)
                & Q(principal_applied__gte=0)
                & Q(balance_after__gte=0),
                name="loans_repayment_line_amounts_valid",
            ),
        ]

    def clean(self):
        super().clean()
        if self.loan_event_id and self.collateral_item_id:
            if self.loan_event.loan_id != self.collateral_item.loan_id:
                raise ValidationError(
                    "Repayment allocation collateral must belong to the event PawnLoan."
                )
            if self.loan_event.event_kind != TransactionKind.REPAYMENT.value:
                raise ValidationError(
                    "Repayment allocation requires a repayment loan event."
                )
        if (
            self.balance_before is not None
            and self.principal_applied is not None
            and self.balance_after is not None
            and self.balance_before - self.principal_applied != self.balance_after
        ):
            raise ValidationError(
                "Repayment allocation balance after must equal balance before minus principal applied."
            )

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan repayment allocation lines are immutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan repayment allocation lines cannot be deleted.")


class PawnLoanPrincipalClosingLine(WorkspaceOwnedModel):
    """Immutable item-principal settlement for release or renewal closure."""

    loan_event = models.ForeignKey(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="principal_closing_lines",
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="principal_closing_lines",
    )
    allocation_order = models.PositiveSmallIntegerField()
    monthly_interest_rate = models.DecimalField(max_digits=12, decimal_places=6)
    balance_before = models.DecimalField(max_digits=18, decimal_places=4)
    principal_settled = models.DecimalField(max_digits=18, decimal_places=4)
    balance_after = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        ordering = ("loan_event_id", "allocation_order")
        constraints = [
            models.UniqueConstraint(
                fields=("loan_event", "collateral_item"),
                name="loans_close_event_item_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan_event", "allocation_order"),
                name="loans_close_event_order_uniq",
            ),
            models.CheckConstraint(
                condition=Q(allocation_order__gt=0),
                name="loans_close_order_positive",
            ),
            models.CheckConstraint(
                condition=(
                    Q(monthly_interest_rate__gte=0)
                    & Q(balance_before__gte=0)
                    & Q(principal_settled__gte=0)
                    & Q(balance_after__gte=0)
                ),
                name="loans_close_line_amounts_valid",
            ),
        ]

    def clean(self):
        super().clean()
        if self.loan_event_id and self.collateral_item_id:
            if self.loan_event.loan_id != self.collateral_item.loan_id:
                raise ValidationError(
                    "Closing-line collateral must belong to the event PawnLoan."
                )
            if self.loan_event.event_kind not in {
                TransactionKind.RELEASE_RECEIPT.value,
                TransactionKind.RENEWAL_SETTLEMENT.value,
            }:
                raise ValidationError(
                    "Closing lines require a release or renewal-settlement event."
                )
        if (
            self.balance_before is not None
            and self.principal_settled is not None
            and self.balance_after is not None
            and self.balance_before - self.principal_settled != self.balance_after
        ):
            raise ValidationError("Closing-line balances do not reconcile.")

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan principal closing lines are immutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan principal closing lines cannot be deleted.")


class PawnLoanPrincipalOpeningLine(WorkspaceOwnedModel):
    """Immutable initial item-principal evidence for a renewal successor."""

    loan_event = models.ForeignKey(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="principal_opening_lines",
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="principal_opening_lines",
    )
    predecessor_collateral_item = models.ForeignKey(
        PawnCollateralItem,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="successor_principal_opening_lines",
    )
    allocation_order = models.PositiveSmallIntegerField()
    monthly_interest_rate = models.DecimalField(max_digits=12, decimal_places=6)
    principal_opened = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        ordering = ("loan_event_id", "allocation_order")
        constraints = [
            models.UniqueConstraint(
                fields=("loan_event", "allocation_order"),
                name="loans_open_event_order_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan_event", "collateral_item"),
                name="loans_open_event_item_uniq",
            ),
            models.CheckConstraint(
                condition=Q(allocation_order__gt=0),
                name="loans_open_order_positive",
            ),
            models.CheckConstraint(
                condition=Q(monthly_interest_rate__gte=0) & Q(principal_opened__gt=0),
                name="loans_open_line_amounts_valid",
            ),
        ]

    def clean(self):
        super().clean()
        if self.loan_event_id and self.collateral_item_id:
            if self.loan_event.loan_id != self.collateral_item.loan_id:
                raise ValidationError(
                    "Opening-line collateral must belong to the successor PawnLoan."
                )
            if self.loan_event.event_kind != TransactionKind.RENEWAL_OPENING.value:
                raise ValidationError("Opening lines require a renewal-opening event.")
            if (
                type(self)
                .objects.filter(
                    collateral_item_id=self.collateral_item_id,
                    loan_event__reversed_by_event__isnull=True,
                )
                .exclude(loan_event_id=self.loan_event_id)
                .exists()
            ):
                raise ValidationError(
                    "An item can have only one active renewal principal opening."
                )
        if self.predecessor_collateral_item_id and self.collateral_item_id:
            if self.predecessor_collateral_item_id == self.collateral_item_id:
                raise ValidationError(
                    "Renewal predecessor and successor collateral must differ."
                )
        if self.collateral_item_id:
            expected_predecessor_id = self.collateral_item.renewed_from_id
            if self.predecessor_collateral_item_id != expected_predecessor_id:
                raise ValidationError(
                    "Opening-line predecessor must match the collateral renewal lineage."
                )

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan principal opening lines are immutable.")
        self.full_clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan principal opening lines cannot be deleted.")


class PawnLoanRelease(models.Model):
    """Immutable settlement document authorizing a physical collateral return."""

    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_loan_releases",
    )
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="releases",
    )
    release_number = models.CharField(max_length=64)
    request_key = models.CharField(max_length=120)
    effective_date = models.DateField(db_index=True)
    is_full_release = models.BooleanField(default=True)
    settlement_amount = models.DecimalField(max_digits=18, decimal_places=4)
    principal_amount = models.DecimalField(max_digits=18, decimal_places=4)
    interest_amount = models.DecimalField(max_digits=18, decimal_places=4)
    fee_amount = models.DecimalField(max_digits=18, decimal_places=4)
    valuation_snapshot = models.JSONField(default=dict)
    loan_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="release",
    )
    catch_up_accrual = models.OneToOneField(
        PawnLoanInterestAccrual,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="release_catch_up",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_releases_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def can_print_form_h(self):
        return (
            self.is_full_release
            and not getattr(self, "reversal", None)
            and bool(self.loan.loan_number)
        )

    class Meta:
        ordering = ("loan_id", "effective_date", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "release_number"),
                name="loans_release_workspace_number_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan", "request_key"),
                name="loans_release_loan_request_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    Q(settlement_amount__gte=0)
                    & Q(principal_amount__gte=0)
                    & Q(interest_amount__gte=0)
                    & Q(fee_amount__gte=0)
                ),
                name="loans_release_amounts_nonnegative",
            ),
        ]

    @property
    def interest_concession_amount(self):
        if self.loan_event_id is None:
            return Decimal("0")
        return Decimal(
            str(
                self.loan_event.payload.get("values", {}).get(
                    "interest_concession", "0"
                )
            )
        )

    @property
    def interest_concession_reason(self):
        if self.loan_event_id is None:
            return ""
        return (self.loan_event.payload.get("release") or {}).get(
            "interest_concession_reason", ""
        )

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan releases are immutable.")
        self.clean()
        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        errors = {}
        tenant_workspace_id = current_tenant_workspace_id()
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            errors["workspace"] = "Release workspace must match the active tenant."
        if self.loan_id and self.workspace_id:
            if self.loan.workspace_id != self.workspace_id:
                errors["loan"] = "Release loan must belong to its workspace."
        if self.catch_up_accrual_id and self.loan_id:
            if self.catch_up_accrual.loan_id != self.loan_id:
                errors["catch_up_accrual"] = (
                    "Release catch-up accrual must belong to the same loan."
                )
        if self.settlement_amount != (
            self.principal_amount + self.interest_amount + self.fee_amount
        ):
            errors["settlement_amount"] = (
                "Settlement must equal principal, interest, and fees."
            )
        if errors:
            raise ValidationError(errors)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan releases cannot be deleted.")


class PawnLoanReleaseItem(WorkspaceOwnedModel):
    release = models.ForeignKey(
        PawnLoanRelease,
        on_delete=models.PROTECT,
        related_name="items",
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="release_items",
    )
    valuation_snapshot = models.JSONField(default=dict)
    returned_at = models.DateTimeField(default=timezone.now, null=True, blank=True)

    class Meta:
        ordering = ("release_id", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("release", "collateral_item"),
                name="loans_release_item_uniq",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan release items are immutable.")
        self.clean()
        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if (
            self.release_id
            and self.collateral_item_id
            and self.release.loan_id != self.collateral_item.loan_id
        ):
            raise ValidationError(
                {"collateral_item": "Released collateral must belong to the loan."}
            )

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan release items cannot be deleted.")


class PawnCollateralCustodyEvent(WorkspaceOwnedModel):
    collateral_item = models.ForeignKey(
        PawnCollateralItem,
        on_delete=models.PROTECT,
        related_name="custody_history",
    )
    release = models.ForeignKey(
        PawnLoanRelease,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    auction = models.ForeignKey(
        "PawnLoanAuction",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    renewal = models.ForeignKey(
        "PawnLoanRenewal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    funding_pledge = models.ForeignKey(
        "FundingPledge",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    funding_return = models.ForeignKey(
        "FundingReturn",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    funding_pledge_reversal = models.ForeignKey(
        "FundingPledgeReversal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    funding_return_reversal = models.ForeignKey(
        "FundingReturnReversal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    release_reversal = models.ForeignKey(
        "PawnLoanReleaseReversal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    auction_reversal = models.ForeignKey(
        "PawnLoanAuctionReversal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    renewal_reversal = models.ForeignKey(
        "PawnLoanRenewalReversal",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="custody_events",
    )
    from_state = models.CharField(
        max_length=32,
        choices=enum_choices(CollateralCustodyState),
    )
    to_state = models.CharField(
        max_length=32,
        choices=enum_choices(CollateralCustodyState),
    )
    restatement_of = models.OneToOneField(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="dated_restatement",
    )
    effective_date = models.DateField(db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_collateral_custody_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("collateral_item_id", "created_at", "id")
        constraints = [
            models.CheckConstraint(
                condition=~Q(from_state=F("to_state")),
                name="loans_custody_state_changes",
            ),
            models.UniqueConstraint(
                fields=("funding_pledge_reversal", "collateral_item"),
                name="loans_funding_pledge_custody_reversal_uniq",
            ),
            models.UniqueConstraint(
                fields=("funding_return_reversal", "collateral_item"),
                name="loans_funding_return_custody_reversal_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    (
                        Q(release__isnull=False)
                        & Q(auction__isnull=True)
                        & Q(renewal__isnull=True)
                        & Q(funding_pledge__isnull=True)
                        & Q(funding_return__isnull=True)
                    )
                    | (
                        Q(release__isnull=True)
                        & Q(auction__isnull=False)
                        & Q(renewal__isnull=True)
                        & Q(funding_pledge__isnull=True)
                        & Q(funding_return__isnull=True)
                    )
                    | (
                        Q(release__isnull=True)
                        & Q(auction__isnull=True)
                        & Q(renewal__isnull=False)
                        & Q(funding_pledge__isnull=True)
                        & Q(funding_return__isnull=True)
                    )
                    | (
                        Q(release__isnull=True)
                        & Q(auction__isnull=True)
                        & Q(renewal__isnull=True)
                        & Q(funding_pledge__isnull=False)
                        & Q(funding_return__isnull=True)
                    )
                    | (
                        Q(release__isnull=True)
                        & Q(auction__isnull=True)
                        & Q(renewal__isnull=True)
                        & Q(funding_pledge__isnull=True)
                        & Q(funding_return__isnull=False)
                    )
                ),
                name="loans_custody_one_source",
            ),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Collateral custody events are immutable.")
        self.clean()
        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if (
            self.release_id
            and self.collateral_item_id
            and self.release.loan_id != self.collateral_item.loan_id
        ):
            raise ValidationError(
                {"collateral_item": "Custody item must belong to the release loan."}
            )
        if self.auction_id and self.collateral_item_id:
            if self.auction.loan_id != self.collateral_item.loan_id:
                raise ValidationError(
                    {"collateral_item": "Custody item must belong to the auction loan."}
                )
        if self.renewal_id and self.collateral_item_id:
            if self.collateral_item.loan_id not in {
                self.renewal.source_loan_id,
                self.renewal.successor_loan_id,
            }:
                raise ValidationError(
                    {
                        "collateral_item": "Custody item must belong to the renewal chain."
                    }
                )
        if self.funding_pledge_id and self.collateral_item_id:
            pledge_item_exists = self.funding_pledge.items.filter(
                collateral_item_id=self.collateral_item_id
            ).exists()
            if not pledge_item_exists:
                raise ValidationError(
                    {
                        "collateral_item": "Custody item must belong to the funding pledge."
                    }
                )
        if self.funding_return_id and self.collateral_item_id:
            return_item_exists = self.funding_return.items.filter(
                pledge_item__collateral_item_id=self.collateral_item_id
            ).exists()
            if not return_item_exists:
                raise ValidationError(
                    {
                        "collateral_item": "Custody item must belong to the funding return."
                    }
                )
        if self.auction_reversal_id and self.auction_id:
            if self.auction_reversal.auction_id != self.auction_id:
                raise ValidationError(
                    {"auction_reversal": "Custody reversal must match the auction."}
                )
        elif self.auction_reversal_id:
            raise ValidationError(
                {"auction_reversal": "Auction reversal custody requires its auction."}
            )
        if self.renewal_reversal_id and self.renewal_id:
            if self.renewal_reversal.renewal_id != self.renewal_id:
                raise ValidationError(
                    {"renewal_reversal": "Custody reversal must match the renewal."}
                )
        elif self.renewal_reversal_id:
            raise ValidationError(
                {"renewal_reversal": "Renewal reversal custody requires its renewal."}
            )
        if self.release_reversal_id and self.release_id:
            if self.release_reversal.release_id != self.release_id:
                raise ValidationError(
                    {"release_reversal": "Custody reversal must match the release."}
                )
        elif self.release_reversal_id:
            raise ValidationError(
                {"release_reversal": "Release reversal custody requires its release."}
            )
        if self.funding_pledge_reversal_id and self.funding_pledge_id:
            if self.funding_pledge_reversal.funding_pledge_id != self.funding_pledge_id:
                raise ValidationError(
                    {
                        "funding_pledge_reversal": "Custody reversal must match the funding pledge."
                    }
                )
        elif self.funding_pledge_reversal_id:
            raise ValidationError(
                {
                    "funding_pledge_reversal": "Funding pledge reversal custody requires its pledge."
                }
            )
        if self.funding_return_reversal_id and self.funding_return_id:
            if self.funding_return_reversal.funding_return_id != self.funding_return_id:
                raise ValidationError(
                    {
                        "funding_return_reversal": "Custody reversal must match the funding return."
                    }
                )
        elif self.funding_return_reversal_id:
            raise ValidationError(
                {
                    "funding_return_reversal": "Funding return reversal custody requires its return."
                }
            )

    def delete(self, *args, **kwargs):
        raise ValidationError("Collateral custody events cannot be deleted.")


class PawnLoanReleaseReversal(WorkspaceOwnedModel):
    """Immutable compensation record; the original release is never edited."""

    release = models.OneToOneField(
        PawnLoanRelease,
        on_delete=models.PROTECT,
        related_name="reversal",
    )
    loan_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="release_reversal",
    )
    catch_up_reversal_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="release_catch_up_reversal",
    )
    reason = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_release_reversals_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan release reversals are immutable.")
        self.clean()
        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        errors = {}
        if not str(self.reason or "").strip():
            errors["reason"] = "A reversal reason is required."
        if self.release_id and self.release.workspace_id != self.workspace_id:
            errors["release"] = "Release reversal must match its Workspace."
        if (
            self.release_id
            and not self.loan_event_id
            and (
                not self.release.is_full_release
                or self.release.loan_event_id is not None
                or (self.release.valuation_snapshot or {}).get("profile")
                != "current-state-release/1"
                or self.catch_up_reversal_event_id
            )
        ):
            errors["loan_event"] = (
                "Only a current-state release can be corrected without a loan event."
            )
        if self.release_id and self.loan_event_id:
            if self.loan_event.reversal_of_id != self.release.loan_event_id:
                errors["loan_event"] = (
                    "Release reversal event must compensate the release event."
                )
        if self.catch_up_reversal_event_id and self.release_id:
            catch_up_event_id = (
                self.release.catch_up_accrual.loan_event_id
                if self.release.catch_up_accrual_id
                else None
            )
            if self.catch_up_reversal_event.reversal_of_id != catch_up_event_id:
                errors["catch_up_reversal_event"] = (
                    "Catch-up reversal must compensate the release catch-up accrual."
                )
        if errors:
            raise ValidationError(errors)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan release reversals cannot be deleted.")


class PawnLoanNotice(models.Model):
    """Loan-owned notice intent; provider delivery remains owned by Notify v2."""

    workspace = models.ForeignKey(
        "orgs.Company",
        on_delete=models.PROTECT,
        related_name="pawn_loan_notices",
    )
    loan = models.ForeignKey(
        PawnLoan,
        on_delete=models.PROTECT,
        related_name="notices",
    )
    notice_kind = models.CharField(
        max_length=32,
        choices=enum_choices(PawnLoanNoticeKind),
    )
    channel = models.CharField(
        max_length=16,
        choices=enum_choices(PawnLoanNoticeChannel),
    )
    request_key = models.CharField(max_length=120)
    scheduled_for = models.DateTimeField(db_index=True)
    recipient_name = models.CharField(max_length=255)
    recipient_email = models.EmailField(blank=True)
    recipient_phone = models.CharField(max_length=32, blank=True)
    payload_snapshot = models.JSONField(default=dict)
    notification_event_id = models.PositiveBigIntegerField(null=True, blank=True)
    notification_job_id = models.PositiveBigIntegerField(null=True, blank=True)
    source_auction = models.OneToOneField(
        "PawnLoanAuction",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="notice",
    )
    source_risk_alert = models.ForeignKey(
        "loans.LoanRiskAlert",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="borrower_notices",
    )
    source_risk_event = models.ForeignKey(
        "loans.LoanRiskEvent",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="borrower_notices",
    )
    notification_template_id = models.PositiveBigIntegerField(null=True, blank=True)
    notification_template_version = models.PositiveIntegerField(null=True, blank=True)
    notification_template_locale = models.CharField(max_length=10, blank=True)
    transaction_review = models.ForeignKey(
        "loans.LoanTransactionReview",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="notices",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_notices_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=("loan", "request_key"),
                name="loans_notice_loan_request_uniq",
            ),
            models.CheckConstraint(
                condition=(
                    Q(source_risk_alert__isnull=True, source_risk_event__isnull=True)
                    | Q(
                        source_risk_alert__isnull=False, source_risk_event__isnull=False
                    )
                ),
                name="loans_notice_risk_pair_complete",
            ),
            models.UniqueConstraint(
                F("source_risk_event"),
                F("notice_kind"),
                F("channel"),
                F("notification_template_version"),
                Coalesce(
                    KeyTextTransform(
                        "correction_id",
                        KeyTransform("borrower_identity", "payload_snapshot"),
                    ),
                    models.Value("0"),
                    output_field=models.CharField(),
                ),
                Coalesce(
                    KeyTextTransform(
                        "correction_id",
                        KeyTransform("agreement_identity", "payload_snapshot"),
                    ),
                    models.Value("0"),
                    output_field=models.CharField(),
                ),
                Coalesce(
                    KeyTextTransform(
                        "source_fingerprint",
                        KeyTransform("transaction_review", "payload_snapshot"),
                    ),
                    models.Value("0"),
                    output_field=models.CharField(),
                ),
                condition=Q(
                    source_risk_event__isnull=False, transaction_review__isnull=True
                ),
                name="loans_risk_notice_intent_uniq",
            ),
            models.UniqueConstraint(
                F("source_risk_event"),
                F("notice_kind"),
                F("channel"),
                F("notification_template_version"),
                F("transaction_review"),
                KeyTextTransform(
                    "source_fingerprint",
                    KeyTransform("transaction_review", "payload_snapshot"),
                ),
                condition=Q(
                    source_risk_event__isnull=False, transaction_review__isnull=False
                ),
                name="loans_review_notice_intent_uniq",
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "scheduled_for"),
                name="loans_notice_due_idx",
            ),
            models.Index(
                fields=("loan", "notice_kind", "created_at"),
                name="loans_notice_kind_idx",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        tenant_workspace_id = current_tenant_workspace_id()
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            errors["workspace"] = "Notice workspace must match the active tenant."
        if self.loan_id and self.workspace_id:
            if self.loan.workspace_id != self.workspace_id:
                errors["loan"] = "Notice loan must belong to its workspace."
        if (
            self.channel == PawnLoanNoticeChannel.EMAIL.value
            and not self.recipient_email
        ):
            errors["recipient_email"] = "Email delivery requires a recipient email."
        if (
            self.channel
            in {
                PawnLoanNoticeChannel.SMS.value,
                PawnLoanNoticeChannel.WHATSAPP.value,
            }
            and not self.recipient_phone
        ):
            errors["recipient_phone"] = (
                "SMS/WhatsApp delivery requires a recipient phone."
            )
        if self.source_auction_id:
            if self.notice_kind != PawnLoanNoticeKind.AUCTION_NOTICE.value:
                errors["source_auction"] = (
                    "Only an auction notice can reference an auction."
                )
            elif self.source_auction.loan_id != self.loan_id:
                errors["source_auction"] = (
                    "Auction notice must reference the same loan."
                )
        elif self.notice_kind == PawnLoanNoticeKind.AUCTION_NOTICE.value:
            errors["source_auction"] = "Auction notice requires its source auction."
        if self.source_risk_alert_id or self.source_risk_event_id:
            if not self.source_risk_alert_id or not self.source_risk_event_id:
                errors["source_risk_alert"] = (
                    "Risk communication requires both alert and event evidence."
                )
            elif self.source_risk_alert.loan_id != self.loan_id:
                errors["source_risk_alert"] = "Risk alert must reference the same loan."
            elif self.source_risk_alert.source_event_id != self.source_risk_event_id:
                errors["source_risk_event"] = (
                    "Risk event must be the alert source event."
                )
            elif (
                not self.notification_template_id
                or not self.notification_template_version
            ):
                errors["notification_template_id"] = (
                    "Risk communication requires template identity and version."
                )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan notices cannot be deleted.")


class PawnLoanAuction(models.Model):
    """Loan-owned recovery process backed by an immutable loan event."""

    workspace = models.ForeignKey(
        "orgs.Company", on_delete=models.PROTECT, related_name="pawn_loan_auctions"
    )
    loan = models.ForeignKey(
        PawnLoan, on_delete=models.PROTECT, related_name="auctions"
    )
    auction_number = models.CharField(max_length=96)
    attempt_number = models.PositiveIntegerField()
    request_key = models.CharField(max_length=120)
    state = models.CharField(
        max_length=20,
        choices=enum_choices(PawnLoanAuctionState),
        default=PawnLoanAuctionState.INITIATED.value,
        db_index=True,
    )
    notice_date = models.DateField()
    scheduled_date = models.DateField(db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    buyer_name = models.CharField(max_length=255, blank=True)
    buyer_reference = models.CharField(max_length=120, blank=True)
    current_state_sale = models.JSONField(null=True, blank=True, editable=False)
    current_state_remittance = models.JSONField(null=True, blank=True, editable=False)
    recovery_amount = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    principal_amount = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    interest_amount = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    fee_amount = models.DecimalField(
        max_digits=18, decimal_places=4, null=True, blank=True
    )
    loan_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="auction",
    )
    catch_up_accrual = models.OneToOneField(
        PawnLoanInterestAccrual,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="auction_catch_up",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_auctions_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def net_sale_proceeds(self):
        sale = self.current_state_sale or {}
        return Decimal(sale.get("gross_proceeds", "0")) - Decimal(
            sale.get("sale_costs", "0")
        )

    class Meta:
        ordering = ("loan_id", "attempt_number")
        constraints = [
            models.UniqueConstraint(
                fields=("workspace", "auction_number"),
                name="loans_auction_workspace_number_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan", "attempt_number"),
                name="loans_auction_loan_attempt_uniq",
            ),
            models.UniqueConstraint(
                fields=("loan", "request_key"), name="loans_auction_loan_request_uniq"
            ),
        ]
        indexes = [
            models.Index(
                fields=("workspace", "state", "scheduled_date"),
                name="loans_auction_state_date_idx",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}
        tenant_workspace_id = current_tenant_workspace_id()
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            errors["workspace"] = "Auction workspace must match the active tenant."
        if (
            self.loan_id
            and self.workspace_id
            and self.loan.workspace_id != self.workspace_id
        ):
            errors["loan"] = "Auction loan must belong to its workspace."
        if (
            self.scheduled_date
            and self.notice_date
            and self.scheduled_date <= self.notice_date
        ):
            errors["scheduled_date"] = (
                "Auction must be scheduled after its notice date."
            )
        if self.state == PawnLoanAuctionState.COMPLETED.value:
            required = {
                "recovery_amount": self.recovery_amount,
                "principal_amount": self.principal_amount,
                "interest_amount": self.interest_amount,
                "fee_amount": self.fee_amount,
                "completed_at": self.completed_at,
                "buyer_name": self.buyer_name,
            }
            if not self.current_state_sale:
                required["loan_event"] = self.loan_event_id
            for field, value in required.items():
                if value in (None, ""):
                    errors[field] = (
                        "Completed auction is missing required recovery evidence."
                    )
            if all(
                value is not None
                for value in (
                    self.recovery_amount,
                    self.principal_amount,
                    self.interest_amount,
                    self.fee_amount,
                )
            ):
                if (
                    self.recovery_amount
                    != self.principal_amount + self.interest_amount + self.fee_amount
                ):
                    errors["recovery_amount"] = (
                        "Recovery must equal principal, interest, and fees."
                    )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan auctions cannot be deleted.")


class PawnLoanAuctionItem(WorkspaceOwnedModel):
    auction = models.ForeignKey(
        PawnLoanAuction, on_delete=models.PROTECT, related_name="items"
    )
    collateral_item = models.ForeignKey(
        PawnCollateralItem, on_delete=models.PROTECT, related_name="auction_items"
    )
    snapshot = models.JSONField(default=dict)
    disposed_at = models.DateTimeField(default=timezone.now, null=True, blank=True)

    class Meta:
        ordering = ("auction_id", "id")
        constraints = [
            models.UniqueConstraint(
                fields=("auction", "collateral_item"), name="loans_auction_item_uniq"
            )
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan auction items are immutable.")
        if (
            self.auction_id
            and self.collateral_item_id
            and self.auction.loan_id != self.collateral_item.loan_id
        ):
            raise ValidationError(
                {"collateral_item": "Auction item must belong to the auction loan."}
            )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan auction items cannot be deleted.")


class PawnLoanAuctionReversal(WorkspaceOwnedModel):
    auction = models.OneToOneField(
        PawnLoanAuction, on_delete=models.PROTECT, related_name="reversal"
    )
    loan_event = models.OneToOneField(
        PawnLoanEvent, on_delete=models.PROTECT, related_name="auction_reversal"
    )
    catch_up_reversal_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="auction_catch_up_reversal",
    )
    reason = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_auction_reversals_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan auction reversals are immutable.")
        if not str(self.reason or "").strip():
            raise ValidationError({"reason": "A reversal reason is required."})
        if (
            self.auction_id
            and self.loan_event_id
            and self.loan_event.reversal_of_id != self.auction.loan_event_id
        ):
            raise ValidationError(
                {"loan_event": "Auction reversal must compensate the recovery event."}
            )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan auction reversals cannot be deleted.")


class PawnLoanRenewal(models.Model):
    """Immutable completed renewal linking one source loan to its successor."""

    workspace = models.ForeignKey(
        "orgs.Company", on_delete=models.PROTECT, related_name="pawn_loan_renewals"
    )
    source_loan = models.OneToOneField(
        PawnLoan, on_delete=models.PROTECT, related_name="renewal_as_source"
    )
    successor_loan = models.OneToOneField(
        PawnLoan, on_delete=models.PROTECT, related_name="origin_renewal"
    )
    renewal_number = models.CharField(max_length=96)
    request_key = models.CharField(max_length=120)
    mode = models.CharField(max_length=20, choices=enum_choices(PawnLoanRenewalMode))
    renewal_date = models.DateField(db_index=True)
    source_principal_amount = models.DecimalField(max_digits=18, decimal_places=4)
    source_capitalized_principal_amount = models.DecimalField(
        max_digits=18, decimal_places=4
    )
    interest_settled = models.DecimalField(max_digits=18, decimal_places=4)
    fees_settled = models.DecimalField(max_digits=18, decimal_places=4)
    principal_paid = models.DecimalField(max_digits=18, decimal_places=4)
    top_up_amount = models.DecimalField(max_digits=18, decimal_places=4)
    successor_principal_amount = models.DecimalField(max_digits=18, decimal_places=4)
    successor_capitalized_principal_amount = models.DecimalField(
        max_digits=18, decimal_places=4
    )
    successor_advance_interest = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0"),
    )
    successor_deducted_fees = models.DecimalField(
        max_digits=18,
        decimal_places=4,
        default=Decimal("0"),
    )
    valuation_snapshot = models.JSONField(default=dict)
    is_current_state = models.BooleanField(default=False, db_default=False)
    settlement_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="renewal_settlement",
    )
    opening_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="renewal_opening",
    )
    catch_up_accrual = models.OneToOneField(
        PawnLoanInterestAccrual,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="renewal_catch_up",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_renewals_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-renewal_date", "-id")
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        is_current_state=True,
                        settlement_event__isnull=True,
                        opening_event__isnull=True,
                        catch_up_accrual__isnull=True,
                    )
                    | models.Q(
                        is_current_state=False,
                        settlement_event__isnull=False,
                        opening_event__isnull=False,
                    )
                ),
                name="loans_renewal_event_source_valid",
            ),
            models.UniqueConstraint(
                fields=("workspace", "renewal_number"),
                name="loans_renewal_workspace_number_uniq",
            ),
            models.UniqueConstraint(
                fields=("workspace", "request_key"),
                name="loans_renewal_workspace_request_uniq",
            ),
        ]

    @staticmethod
    def number_for(source_loan):
        if source_loan.sequence_number is not None:
            return f"PAWN-RENEWAL-{source_loan.pk}"
        return f"REN-{source_loan.loan_number}"

    def clean(self):
        super().clean()
        errors = {}
        tenant_workspace_id = current_tenant_workspace_id()
        if tenant_workspace_id and self.workspace_id != tenant_workspace_id:
            errors["workspace"] = "Renewal workspace must match the active tenant."
        if self.source_loan_id and self.successor_loan_id:
            if self.source_loan_id == self.successor_loan_id:
                errors["successor_loan"] = "Renewal successor must be a different loan."
            if (
                self.source_loan.workspace_id != self.workspace_id
                or self.successor_loan.workspace_id != self.workspace_id
            ):
                errors["workspace"] = "Both renewal loans must belong to the workspace."
            if self.source_loan.borrower_id != self.successor_loan.borrower_id:
                errors["successor_loan"] = "Renewal successor must retain the borrower."
        amounts = (
            self.source_principal_amount,
            self.source_capitalized_principal_amount,
            self.interest_settled,
            self.fees_settled,
            self.principal_paid,
            self.top_up_amount,
            self.successor_principal_amount,
            self.successor_capitalized_principal_amount,
            self.successor_advance_interest,
            self.successor_deducted_fees,
        )
        if any(value is None or value < 0 for value in amounts):
            errors["successor_principal_amount"] = (
                "Renewal amounts must be non-negative."
            )
        if (
            self.source_principal_amount is not None
            and self.principal_paid is not None
            and self.top_up_amount is not None
        ):
            if (
                self.successor_principal_amount
                != self.source_principal_amount
                - self.principal_paid
                + self.top_up_amount
            ):
                errors["successor_principal_amount"] = (
                    "Successor principal does not reconcile to the renewal."
                )
        if (
            self.successor_principal_amount is not None
            and self.successor_principal_amount <= 0
        ):
            errors["successor_principal_amount"] = (
                "Renewal successor principal must be positive."
            )
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan renewals are immutable.")
        self.clean()
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan renewals cannot be deleted.")


class PawnLoanRenewalReversal(WorkspaceOwnedModel):
    renewal = models.OneToOneField(
        PawnLoanRenewal, on_delete=models.PROTECT, related_name="reversal"
    )
    settlement_reversal_event = models.OneToOneField(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="renewal_settlement_reversal",
    )
    opening_reversal_event = models.OneToOneField(
        PawnLoanEvent,
        on_delete=models.PROTECT,
        related_name="renewal_opening_reversal",
    )
    catch_up_reversal_event = models.OneToOneField(
        PawnLoanEvent,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="renewal_catch_up_reversal",
    )
    reason = models.TextField()
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pawn_loan_renewal_reversals_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("PawnLoan renewal reversals are immutable.")
        if not str(self.reason or "").strip():
            raise ValidationError({"reason": "A renewal reversal reason is required."})
        if self.renewal_id and self.settlement_reversal_event_id:
            if (
                self.settlement_reversal_event.reversal_of_id
                != self.renewal.settlement_event_id
            ):
                raise ValidationError(
                    {
                        "settlement_reversal_event": "Reversal must compensate the settlement event."
                    }
                )
        if self.renewal_id and self.opening_reversal_event_id:
            if (
                self.opening_reversal_event.reversal_of_id
                != self.renewal.opening_event_id
            ):
                raise ValidationError(
                    {
                        "opening_reversal_event": "Reversal must compensate the opening event."
                    }
                )
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("PawnLoan renewal reversals cannot be deleted.")
