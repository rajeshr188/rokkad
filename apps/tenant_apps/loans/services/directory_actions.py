"""Bounded list selections reuse ordinary closing and audited label workflows."""

from collections import defaultdict
from textwrap import wrap

import fitz
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Exists, OuterRef, Prefetch

from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    current_tenant_workspace_id,
)
from .action_access import require_workspace_action
from .collateral_media import PawnCollateralMediaError
from .loan_collateral_label import render_loan_collateral_label
from .release_batches import MAX_BATCH_LOANS

MAX_SELECTED_LOANS = MAX_BATCH_LOANS


def loan_selection_actions(
    loan, *, has_items, has_outstanding_items, pledge_sold=False
):
    """Shared coarse eligibility, never a replacement for command validation."""
    actions = set()
    if loan.state == "ACTIVE" and has_outstanding_items and not pledge_sold:
        actions.add("close")
    if loan.state == "ACTIVE" and loan.loan_number and has_items and not pledge_sold:
        actions.add("reminders")
    if (
        loan.state in {"APPROVED", "ACTIVE", "CLOSED"}
        and loan.loan_number
        and has_items
    ):
        actions.add("labels")
    return actions


def selected_loans(*, workspace, actor, loan_ids, action, lock=False):
    """Never trust browser state, displayed eligibility, or a saved selection."""
    if current_tenant_workspace_id() != workspace.pk:
        raise PermissionDenied("Select the matching workspace.")
    if action not in {"close", "labels", "reminders"}:
        raise ValueError("Choose a supported loan selection action.")
    require_workspace_action(
        workspace, actor, "loan.release" if action == "close" else "data.view"
    )
    try:
        ids = [int(value) for value in loan_ids]
        if (
            not 1 <= len(ids) <= MAX_SELECTED_LOANS
            or len(ids) != len(set(ids))
            or min(ids) < 1
        ):
            raise ValueError
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Select 1–{MAX_SELECTED_LOANS} different loans.") from exc
    items = PawnCollateralItem.objects.filter(
        workspace=workspace, loan_id=OuterRef("pk")
    )
    query = (
        PawnLoan.objects.filter(workspace=workspace, pk__in=ids)
        .annotate(
            has_label_items=Exists(items),
            has_outstanding_items=Exists(items.exclude(custody_state="WITH_CUSTOMER")),
            pledge_sold=Exists(items.filter(custody_state="AUCTION_DISPOSED")),
        )
        .order_by("pk")
    )
    if lock:
        query = query.select_for_update()
    if action == "reminders":
        query = query.select_related("borrower", "license").prefetch_related(
            Prefetch(
                "collateral_items",
                queryset=PawnCollateralItem.objects.only(
                    "loan_id", "description"
                ).order_by("pk"),
                to_attr="reminder_collateral",
            )
        )
    loans = list(query)
    if len(loans) != len(ids):
        raise ValueError(
            "Some selected loans are unavailable in this workspace. Select again."
        )
    blockers = []
    for loan in loans:
        available = loan_selection_actions(
            loan,
            has_items=loan.has_label_items,
            has_outstanding_items=loan.has_outstanding_items,
            pledge_sold=loan.pledge_sold,
        )
        if action == "close" and action not in available:
            blockers.append(
                f"{loan.display_reference}: needs an active loan with outstanding collateral."
            )
        if action == "labels" and action not in available:
            blockers.append(
                f"{loan.display_reference}: needs an issued loan number and recorded collateral; drafts and cancelled loans cannot print labels here."
            )
        if action == "reminders" and action not in available:
            blockers.append(
                f"{loan.display_reference}: needs an active numbered loan and recorded collateral."
            )
    if blockers:
        raise ValueError("Remove these loans from the selection: " + " ".join(blockers))
    return loans


def reminder_pages(loans):
    groups = defaultdict(list)
    for loan in loans:
        groups[loan.borrower_id, loan.license_id].append(loan)
    pages = []
    for group in groups.values():
        rows = []
        for loan in group:
            description = "; ".join(
                item.description for item in loan.reminder_collateral
            )
            for index, line in enumerate(wrap(description, width=32) or [""]):
                rows.append((loan, line, index == 0))
        for offset in range(0, len(rows), 8):
            pages.append(
                {
                    "borrower": group[0].borrower.display_name,
                    "license": group[0].license,
                    "rows": rows[offset : offset + 8],
                }
            )
    return pages


@transaction.atomic
def render_selected_labels(*, workspace, actor, loan_ids, qr_target):
    """All pages and their ordinary audit records succeed or roll back together."""
    loans = selected_loans(
        workspace=workspace, actor=actor, loan_ids=loan_ids, action="labels", lock=True
    )
    with fitz.open() as combined:
        for loan in loans:
            try:
                content = render_loan_collateral_label(
                    loan.pk, qr_target=qr_target(loan), action="PRINT", actor=actor
                )
            except PawnCollateralMediaError as exc:
                raise PawnCollateralMediaError(
                    f"{loan.display_reference}: {exc}"
                ) from exc
            with fitz.open(stream=content, filetype="pdf") as page:
                combined.insert_pdf(page)
        return combined.tobytes(garbage=4, deflate=True)
