"""Pawn read helpers; existing services own business rules."""

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from apps.tenant_apps.loans.access import (
    LOANS_ADMIN_ACTION,
    LOANS_OWNER_ACTION,
)
from apps.tenant_apps.loans.models import PawnLoan
from apps.tenant_apps.loans.selectors import get_pawn_loan_balance


def render_pawn_action(request, loan, form, title, description, extra_context=None):
    context = {
        "loan": loan,
        "form": form,
        "action_label": title,
        "description": description,
    }
    context.update(extra_context or {})
    return render(request, "loans/pawn/action_form.html", context)


def balance_for_display(loan):
    try:
        return get_pawn_loan_balance(loan.pk, as_of_date=timezone.localdate())
    except ObjectDoesNotExist, ValidationError, ValueError:
        return None


def loan_for_servicing_action(request, pk):
    return get_object_or_404(
        PawnLoan.objects.select_related(
            "borrower", "license", "series"
        ).prefetch_related("collateral_items", "loan_events"),
        pk=pk,
        workspace=request.loans_workspace,
    )


def _pawn_loan_for_workspace(request, pk):
    return get_object_or_404(
        PawnLoan.objects.select_related(
            "borrower",
            "license",
            "series",
            "workspace",
            "current_balance",
            "created_by",
            "policy_snapshot",
        ).prefetch_related(
            "series__number_sequences",
            "collateral_items",
            "collateral_items__photos",
            "collateral_items__storage_movements__from_location",
            "collateral_items__storage_movements__to_location",
            "collateral_items__storage_movements__moved_by",
            "interest_accruals__lines__collateral_item",
            "change_log__actor",
            "loan_events",
            "loan_events__reversed_by_event",
            "loan_events__repayment_allocation_lines__collateral_item",
            "releases__items__collateral_item",
            "approval_snapshots__approved_by",
            "transaction_reviews",
        ),
        pk=pk,
        workspace=request.loans_workspace,
    )


def _can_administer(request):
    return request.loans_workspace_access.can(LOANS_ADMIN_ACTION)


def _can_manage_storage(request):
    return request.loans_workspace_access.can(LOANS_OWNER_ACTION)
