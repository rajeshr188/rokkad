from .counter_navigation import preserve_counter_return

"""Ordinary Django adapters for PawnLoan collateral release."""

import uuid

from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import HttpResponseGone
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.cache import never_cache

from apps.tenant_apps.loans.access import LOANS_ADMIN_ACTION, loans_action_required
from apps.tenant_apps.loans.forms import PawnFullReleaseForm
from apps.tenant_apps.loans.services.pawn_release import (
    preview_pawn_loan_full_release,
    release_pawn_loan_in_full,
)

from .pawn_read_helpers import loan_for_servicing_action


def _full_release_quote(loan):
    try:
        return preview_pawn_loan_full_release(loan.pk)
    except (ObjectDoesNotExist, ValidationError, ValueError) as exc:
        return {"error": str(exc), "minimum_settlement": None}


@loans_action_required("loan.release")
@never_cache
@preserve_counter_return
def pawn_loan_release_full(request, pk, *, closing_context=None):
    loan = loan_for_servicing_action(request, pk)
    quote = _full_release_quote(loan)
    initial = {"request_key": uuid.uuid4().hex}
    minimum_settlement = (
        quote.get("minimum_settlement")
        if isinstance(quote, dict)
        else quote.minimum_settlement
    )
    if minimum_settlement is not None:
        # Event arithmetic can retain trailing scale beyond the form's cents.
        initial["settlement_amount"] = format(minimum_settlement, ".2f")
    form = PawnFullReleaseForm(
        request.POST if request.method == "POST" else None, initial=initial
    )
    if request.method == "POST" and form.is_valid():
        try:
            concession = {}
            if form.cleaned_data.get("interest_concession") or form.cleaned_data.get(
                "concession_reason"
            ):
                concession = {
                    "interest_concession": form.cleaned_data["interest_concession"],
                    "concession_reason": form.cleaned_data["concession_reason"],
                }
            result = release_pawn_loan_in_full(
                loan.pk,
                settlement_amount=form.cleaned_data["settlement_amount"],
                request_key=form.cleaned_data["request_key"],
                actor=request.user,
                **concession,
            )
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f"Release {result.release.release_number} completed: "
                f"{result.release.settlement_amount} collected, "
                f"{result.release.items.count()} collateral item(s) returned, "
                "loan closed.",
            )
            return redirect(
                "workspace_loans:pawn_loan_detail",
                pk=loan.pk,
                workspace_slug=request.workspace.slug,
            )
    return render(
        request,
        "loans/pawn/full_release.html",
        {
            **(closing_context or {}),
            "loan": loan,
            "closure_purpose": "CURRENT",
            "form": form,
            "action_label": _("Full release"),
            "quote": quote,
            "quote_date": timezone.localdate(),
            "can_concede_interest": request.loans_workspace_access.can(
                LOANS_ADMIN_ACTION
            ),
            "release_available": minimum_settlement is not None
            and not isinstance(quote, dict)
            and not quote.blockers,
        },
    )


@loans_action_required("loan.release")
@preserve_counter_return
def pawn_loan_release_partial(request, pk):
    loan_for_servicing_action(request, pk)
    return HttpResponseGone(
        "Partial collateral release is no longer supported. "
        "Use full release or release and renew into a newly numbered PawnLoan."
    )
