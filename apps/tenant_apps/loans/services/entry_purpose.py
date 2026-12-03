"""Current entry preference; never changes authorization or saved loan terms."""

from django.db.models import Q
from django.utils import timezone
from apps.tenant_apps.loans.models import (
    PawnLoanEconomicPolicy,
    LoanEntryPreference,
)


class WorkspaceEntryPathConflict(ValueError):
    """Legacy scoped settings disagree; an owner must choose one Workspace path."""


def new_loan_entry_purpose(*, workspace):
    """Return one Workspace route, retaining consistent legacy setup as fallback."""
    from apps.tenant_apps.loans.models import current_tenant_workspace_id

    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Select the matching Workspace.")
    preference = LoanEntryPreference.objects.filter(
        workspace=workspace, license__isnull=True, series__isnull=True
    ).first()
    if preference and preference.purpose in {"DIRECT", "PAPER"}:
        return preference.purpose

    # Old scoped configuration remains stored for portability and history. Until
    # an owner saves a Workspace default, allow it to supply that one default only
    # if every currently available register resolves to the same route.
    from apps.tenant_apps.loans.selectors.series import running_series

    day = timezone.localdate()
    registers = list(
        running_series(workspace, as_of_date=day).values_list(
            "pk", "license_id", "license__workspace_id"
        )
    )
    if any(owner_id != workspace.pk for _, _, owner_id in registers):
        raise ValueError("Select a license in this Workspace.")
    contexts = [(series_id, license_id) for series_id, license_id, _ in registers]
    purposes = {
        _retained_entry_purpose(
            workspace=workspace,
            series_id=series_id,
            license_id=license_id,
            day=day,
        )
        for series_id, license_id in contexts or [(None, None)]
    }
    if len(purposes) > 1:
        raise WorkspaceEntryPathConflict(
            "This Workspace has different legacy entry paths across its active "
            "registers. Ask the Workspace owner to choose one New loan path in "
            "lending setup before creating another loan."
        )
    return purposes.pop()


def _retained_entry_purpose(*, workspace, series_id, license_id, day):
    rows = PawnLoanEconomicPolicy.objects.filter(
        workspace=workspace, is_active=True, effective_from__lte=day
    ).filter(Q(effective_until__isnull=True) | Q(effective_until__gte=day))
    for scope in (
        Q(series_id=series_id) if series_id else None,
        Q(series__isnull=True, license_id=license_id) if license_id else None,
        Q(series__isnull=True, license__isnull=True),
    ):
        if scope is None:
            continue
        explicit = (
            LoanEntryPreference.objects.filter(workspace=workspace)
            .filter(scope)
            .first()
        )
        if explicit:
            if explicit.purpose != "INHERIT":
                return explicit.purpose
            continue
        policy = (
            rows.filter(scope).order_by("-effective_from", "-revision", "-pk").first()
        )
        if policy and policy.default_entry_purpose != "INHERIT":
            return policy.default_entry_purpose
    return "DIRECT"
