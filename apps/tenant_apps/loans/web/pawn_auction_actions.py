"""Ordinary Django adapters for PawnLoan auction actions."""

import uuid

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.forms import (
    CurrentPawnAuctionSaleForm,
    PawnAuctionCompletionForm,
    PawnAuctionInitiateForm,
    PawnAuctionRemittanceForm,
    PawnAuctionSurplusForm,
    PawnReversalForm,
    PawnTransitionReasonForm,
)
from apps.tenant_apps.loans.models import PawnLoanAuction, PawnLoanCurrentBalance
from apps.tenant_apps.loans.services import (
    PawnAuctionError,
    cancel_pawn_loan_auction,
    complete_pawn_loan_auction,
    initiate_pawn_loan_auction,
    reverse_pawn_loan_auction,
    start_pawn_loan_auction,
)
from apps.tenant_apps.loans.services.auction_surplus import (
    SURPLUS_ACTIONS,
    allowed_surplus_actions,
    auction_surplus_position,
    record_auction_surplus,
)
from apps.tenant_apps.loans.services.pawn_auctions import record_auction_remittance


def _pawn_auction_for_workspace(request, pk):
    return get_object_or_404(
        PawnLoanAuction.objects.select_related(
            "loan", "loan__workspace", "loan__current_balance", "loan_event"
        ).prefetch_related("items__collateral_item"),
        pk=pk,
        workspace=request.loans_workspace,
    )


def _pawn_loan_for_workspace(request, pk):
    from apps.tenant_apps.loans.models import PawnLoan

    return get_object_or_404(PawnLoan, pk=pk, workspace=request.loans_workspace)


def _render_action(request, loan, form, title, description, extra_context=None):
    context = {
        "loan": loan,
        "form": form,
        "action_label": title,
        "description": description,
    }
    context.update(extra_context or {})
    return render(request, "loans/pawn/action_form.html", context)


@loans_setup_required
def pawn_loan_auction_initiate(request, pk):
    loan = _pawn_loan_for_workspace(request, pk)
    form = PawnAuctionInitiateForm(
        request.POST or None,
        initial={"request_key": uuid.uuid4().hex},
    )
    if current_state_lending_enabled(request.loans_workspace):
        form.fields.pop("channel")
    if request.method == "POST" and form.is_valid():
        try:
            auction = initiate_pawn_loan_auction(
                loan.pk,
                scheduled_date=form.cleaned_data["scheduled_date"],
                channel=form.cleaned_data.get("channel"),
                request_key=form.cleaned_data["request_key"],
                actor=request.user,
            )
        except (PawnAuctionError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f"Auction {auction.auction_number} prepared. Complete its statutory postal notice before starting.",
            )
            return redirect(
                "workspace_loans:statutory_auction_notice",
                auction_pk=auction.pk,
                workspace_slug=request.workspace.slug,
            )
    return _render_action(
        request,
        loan,
        form,
        "Initiate auction recovery",
        "Administrator-only. The loan must be overdue and all collateral must remain in the vault.",
    )


@loans_setup_required
@require_POST
def pawn_loan_auction_start(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    try:
        start_pawn_loan_auction(auction.pk, actor=request.user)
    except (PawnAuctionError, ValidationError, ValueError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Auction {auction.auction_number} started.")
    return redirect(
        "workspace_loans:pawn_loan_detail",
        pk=auction.loan_id,
        workspace_slug=request.workspace.slug,
    )


@loans_setup_required
def pawn_loan_auction_cancel(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    form = PawnTransitionReasonForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            cancel_pawn_loan_auction(
                auction.pk,
                reason=form.cleaned_data["reason"],
                actor=request.user,
            )
        except (PawnAuctionError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Auction {auction.auction_number} cancelled.")
            return redirect(
                "workspace_loans:pawn_loan_detail",
                pk=auction.loan_id,
                workspace_slug=request.workspace.slug,
            )
    return _render_action(
        request,
        auction.loan,
        form,
        "Cancel auction",
        "An initiated or in-progress auction can be cancelled. A reason is required.",
        {"auction": auction},
    )


@loans_setup_required
def pawn_loan_auction_complete(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    balance = getattr(auction.loan, "current_balance", None)
    current = auction.current_state_sale or (
        balance
        and balance.source == PawnLoanCurrentBalance.Source.CURRENT_STATE
        and not auction.loan_event_id
    )
    if current:
        form = CurrentPawnAuctionSaleForm(
            request.POST or None,
            initial={
                "expected_revision": balance.revision,
                "effective_date": auction.scheduled_date,
            },
        )
    else:
        form = PawnAuctionCompletionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data.copy()
        buyer = {key: data.pop(key) for key in ("buyer_name", "buyer_reference")}
        sale = None
        if current:
            data.pop("confirmed")
            sale = data
        try:
            complete_pawn_loan_auction(
                auction.pk,
                recovery_amount=data.get("recovery_amount"),
                current_sale=sale,
                actor=request.user,
                **buyer,
            )
        except (PawnAuctionError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f"Auction {auction.auction_number} completed.",
            )
            return redirect(
                "workspace_loans:pawn_loan_detail",
                pk=auction.loan_id,
                workspace_slug=request.workspace.slug,
            )
    return _render_action(
        request,
        auction.loan,
        form,
        "Record auction sale" if current else "Complete auction recovery",
        (
            f"Recorded debt: ₹{balance.total_due:,.2f}. Check interest through the sale date before posting. "
            "Enter the receipt details only if the net proceeds have arrived. Record the sale now and add the remittance when received."
            if current
            else "Recovery must exactly clear the canonical debt."
        ),
        {"auction": auction},
    )


@loans_setup_required
def pawn_loan_auction_remittance(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    sale = auction.current_state_sale or {}
    if (
        auction.state != "COMPLETED"
        or not sale
        or sale.get("payment_id")
        or not auction.net_sale_proceeds
    ):
        raise Http404
    if auction.current_state_remittance and request.method == "GET":
        return redirect(
            "workspace_loans:pawn_loan_detail", request.workspace.slug, auction.loan_id
        )
    form = PawnAuctionRemittanceForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data.copy()
        data.pop("confirmed")
        try:
            record_auction_remittance(auction.pk, actor=request.user, **data)
        except (PawnAuctionError, ValidationError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Auction remittance recorded.")
            return redirect(
                "workspace_loans:pawn_loan_detail",
                request.workspace.slug,
                auction.loan_id,
            )
    return _render_action(
        request,
        auction.loan,
        form,
        "Record auction remittance",
        f"Expected net proceeds: ₹{auction.net_sale_proceeds:,.2f}. Use the actual date and amount from the remittance evidence.",
        {"auction": auction},
    )


@loans_setup_required
def pawn_loan_auction_surplus(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    position = auction_surplus_position(auction)
    if position is None:
        raise Http404
    available = allowed_surplus_actions(position, as_of_date=timezone.localdate())
    choices = SURPLUS_ACTIONS if request.method == "POST" else available
    form = PawnAuctionSurplusForm(
        request.POST if request.method == "POST" else None,
        choices=[(key, SURPLUS_ACTIONS[key]) for key in choices],
    )
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data.copy()
        data.pop("confirmed")
        try:
            record_auction_surplus(auction.pk, actor=request.user, **data)
        except (PawnAuctionError, ValidationError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Surplus evidence recorded.")
            return redirect(
                "workspace_loans:pawn_loan_auction_surplus",
                request.workspace.slug,
                auction.pk,
            )
    return render(
        request,
        "loans/pawn/auction_surplus.html",
        {
            "auction": auction,
            "position": position,
            "form": form,
            "can_record": available or form.is_bound,
        },
    )


@loans_setup_required
def pawn_loan_auction_reverse(request, auction_pk):
    auction = _pawn_auction_for_workspace(request, auction_pk)
    form = PawnReversalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            reverse_pawn_loan_auction(
                auction.pk,
                reason=form.cleaned_data["reason"],
                actor=request.user,
            )
        except (PawnAuctionError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Auction {auction.auction_number} reversed.")
            return redirect(
                "workspace_loans:pawn_loan_detail",
                pk=auction.loan_id,
                workspace_slug=request.workspace.slug,
            )
    return _render_action(
        request,
        auction.loan,
        form,
        "Reverse auction recovery",
        "Administrator-only. Loan balances and custody are restored through compensating evidence.",
        {"auction": auction},
    )
