from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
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

from ..current_state_rollout import current_state_lending_enabled
from .action_access import require_setup_administration


class LegacyTermsError(ValueError):
    pass


LEGACY_FLEXIBLE_CODE = "GOLD-FLEXIBLE"


def available_legacy_terms(workspace_id, *, on=None):
    versions = LegacyRepaymentTerms.objects.filter(
        workspace_id=workspace_id,
        is_active=True,
        status=LegacyScheduleStatus.ACTIVE.value,
    )
    if on is not None:
        versions = versions.filter(
            Q(available_from__isnull=True) | Q(available_from__lte=on),
            Q(available_until__isnull=True) | Q(available_until__gte=on),
        )
    return versions


def allows_legacy_tenor(version, months):
    return version.minimum_tenor_months <= int(months) <= version.maximum_tenor_months


@transaction.atomic
def enable_legacy_repayment(*, workspace, actor, request, reviewed_id):
    """Enable only the reviewed legacy default, never select terms for current lending."""
    if workspace.pk != current_tenant_workspace_id():
        raise LegacyTermsError("Legacy repayment setup is unavailable.")
    require_setup_administration(workspace.pk, actor)
    if current_state_lending_enabled(workspace):
        raise LegacyTermsError("Legacy repayment setup is unavailable.")
    Company.objects.select_for_update().get(pk=workspace.pk)
    today = timezone.localdate()
    if available_legacy_terms(workspace.pk, on=today).exists():
        raise LegacyTermsError("Repayment terms are already available.")
    if not reviewed_id:
        history = LegacyRepaymentTerms.objects.filter(
            workspace=workspace, code=LEGACY_FLEXIBLE_CODE
        )
        if legacy_repayment_draft(workspace.pk):
            return False
        if history.filter(status="ACTIVE").exists():
            raise LegacyTermsError(
                "Existing repayment terms are outside their availability dates."
            )
        draft = LegacyRepaymentTerms.objects.create(
            workspace=workspace,
            code=LEGACY_FLEXIBLE_CODE,
            name="Flexible partial-payment loan",
            version=(history.aggregate(latest=Max("version"))["latest"] or 0) + 1,
            created_by=actor,
            repayment_structure=LoanRepaymentStructure.FLEXIBLE_PARTIAL_PAYMENT.value,
            amortisation_method=LoanAmortisationMethod.NONE.value,
            payment_frequency=LoanPaymentFrequency.FLEXIBLE.value,
            minimum_tenor_months=1,
            maximum_tenor_months=12,
            operational_grace_days=3,
            extra_payment_rule=LoanExtraPaymentRule.REDUCE_PRINCIPAL.value,
            calculation_contract_version="RBI-GOLD-V1",
        )
        _audit_schedule_status(draft, actor=actor, request=request, action="CREATED")
        return False
    draft = legacy_repayment_draft(workspace.pk)
    if not draft or str(draft.pk) != reviewed_id:
        raise LegacyTermsError("The repayment terms changed. Review them again.")
    if (
        not draft.is_active
        or (draft.available_from and draft.available_from > today)
        or (draft.available_until and draft.available_until < today)
        or LegacyRepaymentTerms.objects.filter(
            workspace=workspace, code=draft.code, status="ACTIVE"
        ).exists()
    ):
        raise LegacyTermsError("The original schedule is unavailable for new entry.")
    draft.status = LegacyScheduleStatus.ACTIVE.value
    draft.save(update_fields=("status",))
    _audit_schedule_status(draft, actor=actor, request=request, action="ACTIVATED")
    return True


def legacy_repayment_draft(workspace_id):
    return (
        LegacyRepaymentTerms.objects.filter(
            workspace_id=workspace_id,
            code=LEGACY_FLEXIBLE_CODE,
            status="DRAFT",
            repayment_structure=LoanRepaymentStructure.FLEXIBLE_PARTIAL_PAYMENT.value,
        )
        .order_by("-version")
        .first()
    )


def _audit_schedule_status(version, *, actor, request, action):
    workspace = version.workspace
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=workspace,
        description=f"{action.title()} legacy repayment schedule {version.code} v{version.version}.",
        data={
            "entity": "legacy_repayment_terms",
            "version_id": version.pk,
            "version": version.version,
            "status": version.status,
            "action": action,
        },
        request=request,
        success=True,
    )
