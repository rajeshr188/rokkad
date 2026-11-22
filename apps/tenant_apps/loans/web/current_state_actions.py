from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from apps.tenant_apps.loans.access import (
    loans_action_required,
    loans_workspace_required,
)
from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.services.current_state_closure import (
    close_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_corrections import (
    correct_current_state_collateral,
    correct_current_state_position,
)
from apps.tenant_apps.loans.services.current_state_origination import (
    originate_current_state_loan,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    record_current_state_payment,
    void_current_state_payment,
)
from apps.tenant_apps.loans.services.pawn_drafts import (
    CollateralDraftInput,
    CreatePawnDraftCommand,
)

from .current_state_forms import (
    CurrentStateClosureForm,
    CurrentStateCollateralCorrectionForm,
    CurrentStateCollateralFormSet,
    CurrentStateOriginationForm,
    CurrentStatePaymentForm,
    CurrentStatePositionCorrectionForm,
    CurrentStateVoidPaymentForm,
)


def _require_enabled():
    if not settings.CURRENT_STATE_LENDING_ENABLED:
        raise Http404("Current-state lending is not enabled.")


def _loan(request, pk):
    loan = get_object_or_404(
        PawnLoan.objects.select_related("borrower", "series", "license"),
        pk=pk,
        workspace=request.loans_workspace,
    )
    try:
        balance = PawnLoanCurrentBalance.objects.get(
            loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        )
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise Http404("This loan is not a current-state loan.") from exc
    return loan, balance


def _detail_url(request, loan):
    return redirect(
        "workspace_loans:current_state_detail",
        workspace_slug=request.loans_workspace.slug,
        pk=loan.pk,
    )


@loans_action_required("loan.disburse")
@never_cache
@require_http_methods(["GET", "POST"])
def create(request):
    _require_enabled()
    form = CurrentStateOriginationForm(
        request.POST if request.method == "POST" else None,
        workspace=request.loans_workspace,
    )
    collateral = CurrentStateCollateralFormSet(
        request.POST if request.method == "POST" else None,
        prefix="collateral",
    )
    if request.method == "POST" and form.is_valid() and collateral.is_valid():
        rows = tuple(
            CollateralDraftInput(
                description=row["description"],
                quantity=row["quantity"],
                metal=row["metal"],
                gross_weight=row["gross_weight"],
                net_weight=row["net_weight"],
                purity_percentage=row["purity_percentage"],
                latest_appraised_value=row["appraised_value"],
            )
            for row in (item.cleaned_data for item in collateral.forms)
            if row
        )
        command = CreatePawnDraftCommand(
            workspace_id=request.loans_workspace.pk,
            borrower_id=form.cleaned_data["borrower"].pk,
            license_id=form.cleaned_data["license"].pk,
            series_id=form.cleaned_data["series"].pk,
            product_version_id=form.cleaned_data["product_version"].pk,
            principal_amount=form.cleaned_data["principal_amount"],
            monthly_interest_rate=form.cleaned_data["monthly_interest_rate"],
            loan_date=form.cleaned_data["loan_date"],
            tenure_months=form.cleaned_data["tenure_months"],
            collateral=rows,
        )
        try:
            loan = originate_current_state_loan(
                command,
                actor=request.user,
                initial_interest=form.cleaned_data["initial_interest"],
                initial_fees=form.cleaned_data["initial_fees"],
            )
        except (ValueError, ValidationError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, f"Loan {loan.loan_number} recorded and paid out.")
            return _detail_url(request, loan)
    return render(
        request,
        "loans/current_state/create.html",
        {"form": form, "collateral": collateral},
    )


@loans_workspace_required
@never_cache
@require_http_methods(["GET", "POST"])
def detail(request, pk):
    _require_enabled()
    loan, balance = _loan(request, pk)
    forms = _forms(loan, balance)
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "payment":
                form = CurrentStatePaymentForm(request.POST, prefix="payment")
                forms["payment_form"] = form
                if form.is_valid():
                    record_current_state_payment(
                        loan.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(request, "Payment recorded.")
                    return _detail_url(request, loan)
            elif action == "position-correction":
                form = CurrentStatePositionCorrectionForm(
                    request.POST, prefix="position"
                )
                forms["position_form"] = form
                if form.is_valid():
                    correct_current_state_position(
                        loan.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(request, "Current loan position corrected.")
                    return _detail_url(request, loan)
            elif action == "collateral-correction":
                item = get_object_or_404(
                    loan.collateral_items, pk=request.POST.get("item_id")
                )
                form = CurrentStateCollateralCorrectionForm(
                    request.POST, prefix=f"item-{item.pk}"
                )
                forms["collateral_forms"][item.pk] = form
                if form.is_valid():
                    correct_current_state_collateral(
                        item.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(request, "Collateral details corrected.")
                    return _detail_url(request, loan)
            elif action == "close":
                form = CurrentStateClosureForm(request.POST, prefix="close")
                forms["closure_form"] = form
                if form.is_valid():
                    close_current_state_loan(
                        loan.pk,
                        actor=request.user,
                        effective_date=form.cleaned_data["effective_date"],
                        expected_revision=form.cleaned_data["expected_revision"],
                        request_key=f"current-state-close:{loan.pk}",
                    )
                    messages.success(request, "Loan closed and collateral returned.")
                    return _detail_url(request, loan)
            else:
                raise ValueError("Choose a supported current-state action.")
        except (ValueError, ValidationError) as exc:
            forms["action_error"] = str(exc)
    forms["collateral_rows"] = [
        (item, forms["collateral_forms"][item.pk]) for item in forms["items"]
    ]
    return render(
        request,
        "loans/current_state/detail.html",
        {"loan": loan, "balance": balance, **forms},
    )


@loans_action_required("workspace.settings.manage")
@require_POST
def void_payment(request, pk, payment_pk):
    _require_enabled()
    loan, balance = _loan(request, pk)
    payment = get_object_or_404(PawnLoanPayment, pk=payment_pk, loan=loan)
    form = CurrentStateVoidPaymentForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Enter a reason before voiding the payment.")
        return _detail_url(request, loan)
    try:
        void_current_state_payment(payment.pk, actor=request.user, **form.cleaned_data)
    except (ValueError, ValidationError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Payment voided and accepted balance restored.")
    return _detail_url(request, loan)


def _forms(loan, balance):
    position_initial = {
        "loan_date": loan.loan_date,
        "principal_amount": loan.principal_amount,
        "monthly_interest_rate": loan.monthly_interest_rate,
        "tenure_months": loan.tenure_months,
        "principal_outstanding": balance.principal_outstanding,
        "interest_outstanding": balance.interest_outstanding,
        "fees_outstanding": balance.fees_outstanding,
        "position_date": balance.position_date,
        "expected_revision": balance.revision,
    }
    items = list(loan.collateral_items.order_by("pk"))
    collateral_forms = {
        item.pk: CurrentStateCollateralCorrectionForm(
            prefix=f"item-{item.pk}",
            initial={
                "description": item.description,
                "quantity": item.quantity,
                "metal": item.metal,
                "gross_weight": item.gross_weight,
                "net_weight": item.net_weight,
                "purity_percentage": item.purity_percentage,
                "appraised_value": item.latest_appraised_value,
                "expected_revision": balance.revision,
            },
        )
        for item in items
    }
    return {
        "items": items,
        "payments": loan.current_state_payments.order_by("-payment_date", "-pk"),
        "payment_form": CurrentStatePaymentForm(
            prefix="payment", initial={"expected_revision": balance.revision}
        ),
        "position_form": CurrentStatePositionCorrectionForm(
            prefix="position", initial=position_initial
        ),
        "collateral_forms": collateral_forms,
        "closure_form": CurrentStateClosureForm(
            prefix="close", initial={"expected_revision": balance.revision}
        ),
        "action_error": "",
    }
