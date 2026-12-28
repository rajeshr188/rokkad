"""Historical schedule fixtures. Production setup has no multi-product seed."""

from dataclasses import dataclass

from django.db import transaction

from ..services.legacy_repayment import _audit_schedule_status, LegacyTermsError


from apps.tenant_apps.loans.domain import (
    LoanAmortisationMethod,
    LoanExtraPaymentRule,
    LoanPaymentFrequency,
    LegacyScheduleStatus,
    LoanRepaymentStructure,
)
from apps.tenant_apps.loans.models import (
    LegacyRepaymentTerms,
    current_tenant_workspace_id,
)


@dataclass(frozen=True)
class DefaultProductDefinition:
    code: str
    name: str
    repayment_structure: LoanRepaymentStructure
    amortisation_method: LoanAmortisationMethod
    payment_frequency: LoanPaymentFrequency
    extra_payment_rule: LoanExtraPaymentRule


DEFAULT_PRODUCTS = (
    DefaultProductDefinition(
        "GOLD-BULLET",
        "Single-payment bullet",
        LoanRepaymentStructure.SINGLE_PAYMENT_BULLET,
        LoanAmortisationMethod.NONE,
        LoanPaymentFrequency.AT_MATURITY,
        LoanExtraPaymentRule.NOT_APPLICABLE,
    ),
    DefaultProductDefinition(
        "GOLD-INTEREST-BULLET",
        "Periodic-interest bullet",
        LoanRepaymentStructure.PERIODIC_INTEREST_BULLET,
        LoanAmortisationMethod.NONE,
        LoanPaymentFrequency.MONTHLY,
        LoanExtraPaymentRule.NOT_APPLICABLE,
    ),
    DefaultProductDefinition(
        "GOLD-FLEXIBLE",
        "Flexible partial-payment loan",
        LoanRepaymentStructure.FLEXIBLE_PARTIAL_PAYMENT,
        LoanAmortisationMethod.NONE,
        LoanPaymentFrequency.FLEXIBLE,
        LoanExtraPaymentRule.REDUCE_PRINCIPAL,
    ),
    DefaultProductDefinition(
        "GOLD-INSTALLMENT-EMI",
        "Installment loan (EMI)",
        LoanRepaymentStructure.INSTALLMENT,
        LoanAmortisationMethod.EMI,
        LoanPaymentFrequency.MONTHLY,
        LoanExtraPaymentRule.KEEP_PAYMENT_SHORTEN_TENURE,
    ),
)


@transaction.atomic
def historical_schedules(*, actor=None):
    """Create historical test agreements within an isolated Workspace."""
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise LegacyTermsError("Product seeding requires an active tenant schema.")
    versions = []
    for definition in DEFAULT_PRODUCTS:
        version, version_created = LegacyRepaymentTerms.objects.get_or_create(
            workspace_id=workspace_id,
            code=definition.code,
            name=definition.name,
            version=1,
            defaults={
                "status": LegacyScheduleStatus.DRAFT.value,
                "repayment_structure": definition.repayment_structure.value,
                "amortisation_method": definition.amortisation_method.value,
                "payment_frequency": definition.payment_frequency.value,
                "minimum_tenor_months": 1,
                "maximum_tenor_months": 12,
                "operational_grace_days": 3,
                "extra_payment_rule": definition.extra_payment_rule.value,
                "calculation_contract_version": "RBI-GOLD-V1",
                "created_by": actor,
            },
        )
        if version_created:
            _audit_schedule_status(version, actor=actor, request=None, action="SEEDED")
        versions.append(version)
    return tuple(versions)
