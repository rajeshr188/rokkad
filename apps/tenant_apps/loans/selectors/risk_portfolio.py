"""Live directory and settlement filters."""

from apps.tenant_apps.loans.models import current_tenant_workspace_id


def filter_non_performing_loans(queryset, *, as_of_date):
    """Use on-demand positions for every supported valuation method."""
    from .rate_impact import projected_positions

    readings, _ = projected_positions(queryset, today=as_of_date)
    live = [pk for pk, row in readings.items() if row.non_performing]
    active = queryset.filter(workspace_id=current_tenant_workspace_id(), state="ACTIVE")
    return active.filter(pk__in=live)


def recorded_balances(workspace_id, today):
    from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

    return PawnLoanCurrentBalance.objects.filter(
        workspace_id=workspace_id, source="CURRENT_STATE", position_date__lte=today
    ).order_by()


def settled_loan_ids(workspace_id, today):
    return (
        recorded_balances(workspace_id, today)
        .filter(
            principal_outstanding=0,
            interest_outstanding=0,
            fees_outstanding=0,
            interest_review_required=False,
        )
        .values("loan_id")
    )
