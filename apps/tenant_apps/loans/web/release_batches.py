import uuid
from datetime import date

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from apps.tenant_apps.loans.access import (
    LOANS_ADMIN_ACTION,
    loans_action_required,
    loans_workspace_required,
)
from apps.tenant_apps.loans.models import PawnCollateralItem, PawnLoan, PawnReleaseBatch
from apps.tenant_apps.loans.documents.display import display_money
from apps.tenant_apps.loans.services.release_batches import (
    MAX_BATCH_LOANS,
    complete_release_batch,
    decode_quote,
    preview_release_batch,
)


class SelectionForm(forms.Form):
    loans = forms.MultipleChoiceField(choices=(), label="Search loan numbers")


class ConfirmationForm(forms.Form):
    request_key = forms.UUIDField(widget=forms.HiddenInput)
    quote_token = forms.CharField(widget=forms.HiddenInput)
    paid_by = forms.CharField(max_length=255, required=False, label="Paid by")
    payment_reference = forms.CharField(
        max_length=100, required=False, label="Payment reference (optional)"
    )
    payment_confirmed = forms.BooleanField(
        label="I confirm the combined payment was received."
    )
    payment_and_handover_confirmed = forms.BooleanField(
        label=(
            "I verified the listed collectors and confirm that any payment due "
            "was received and all selected collateral was handed over."
        )
    )

    def __init__(self, *args, combined=False, **kwargs):
        super().__init__(*args, **kwargs)
        if combined:
            del self.fields["payment_confirmed"]
        else:
            del self.fields["payment_and_handover_confirmed"]

    def clean(self):
        data = super().clean()
        if "payment_and_handover_confirmed" in data:
            data["payment_confirmed"] = data.pop("payment_and_handover_confirmed")
        return data


class CollectorForm(forms.Form):
    loan_id = forms.IntegerField(widget=forms.HiddenInput)
    collector_type = forms.ChoiceField(
        choices=(("borrower", "The borrower"), ("other", "Another person")),
        label="Who collects these items?",
    )
    collector_name = forms.CharField(
        max_length=255, required=False, label="Other collector's name"
    )
    relationship = forms.CharField(
        max_length=100, required=False, label="Relationship to borrower"
    )
    authorization_note = forms.CharField(
        max_length=500,
        required=False,
        label="How was their authority to collect confirmed?",
    )
    handover_confirmed = forms.BooleanField(
        label="I verified the collector and confirm the collateral was handed over."
    )

    def __init__(self, *args, require_handover=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["handover_confirmed"].required = require_handover

    def clean(self):
        data = super().clean()
        if data.get("collector_type") == "other":
            for name in ("collector_name", "relationship", "authorization_note"):
                if not data.get(name):
                    self.add_error(
                        name, "Required when someone other than the borrower collects."
                    )
        data["collector_is_borrower"] = data.get("collector_type") == "borrower"
        return data


def _style(form):
    for field in form.fields.values():
        field.widget.attrs.setdefault(
            "class",
            (
                "form-check-input"
                if isinstance(field.widget, forms.CheckboxInput)
                else (
                    "form-select"
                    if isinstance(field.widget, forms.Select)
                    else "form-control"
                )
            ),
        )
    return form


def _loan_choice_label(loan):
    amount = (
        "₹" + display_money(loan.principal_amount, grouping=True)
        if loan.principal_amount is not None
        else "not recorded"
    )
    return f"{loan.loan_number} — {loan.borrower.display_name} — Loan amount {amount}"


def active_release_loans(workspace):
    outstanding = PawnCollateralItem.objects.filter(
        loan_id=OuterRef("pk"), workspace=workspace
    ).exclude(custody_state="WITH_CUSTOMER")
    return (
        PawnLoan.objects.filter(workspace=workspace, state="ACTIVE")
        .filter(
            Exists(outstanding),
        )
        .select_related("borrower", "license", "series")
        .prefetch_related("series__number_sequences")
        .order_by("loan_number", "pk")
    )


@loans_action_required("loan.release")
@require_GET
@never_cache
def search(request):
    query = request.GET.get("q", "").strip()[:100]
    loans = active_release_loans(request.loans_workspace)
    if query:
        criteria = Q(loan_number__icontains=query)
        if request.GET.get("purpose") == "independent":
            from ..access import LOANS_OWNER_ACTION

            request.loans_workspace_access.require(LOANS_OWNER_ACTION)
            criteria |= Q(borrower__display_name__icontains=query)
        loans = loans.filter(criteria)
    page = Paginator(loans, 50).get_page(request.GET.get("page", 1))
    return JsonResponse(
        {
            "results": [
                {
                    "id": loan.pk,
                    "text": _loan_choice_label(loan)
                    + f" — {loan.license.license_number} / {loan.series.pawn_display_name}",
                }
                for loan in page
            ],
            "pagination": {"more": page.has_next()},
        }
    )


@loans_action_required("loan.release")
@require_http_methods(["GET", "POST"])
@never_cache
def create(request, *, closing_context=None):
    if request.method == "GET" and closing_context is None:
        from .closing import legacy_entry

        return legacy_entry(request, purpose="CURRENT")
    workspace = request.loans_workspace
    context = {"max_loans": MAX_BATCH_LOANS, **(closing_context or {})}
    data = request.POST.copy() if request.method == "POST" else None
    confirming = data is not None and data.get("action") == "complete"
    ids = (
        data.getlist("loans")
        if data is not None
        else (
            [loan.pk for loan in closing_context["closing_selected_loans"]]
            if closing_context
            else []
        )
    )
    simple_review = context.get("closing_single_path", False)
    combined_confirmation = simple_review and (
        not confirming or "payment_and_handover_confirmed" in data
    )
    header = _style(
        ConfirmationForm(
            data if confirming else None,
            initial={"request_key": uuid.uuid4()},
            combined=combined_confirmation,
        )
    )
    collector_forms = []
    effective_date = context.get("closing_settlement_date")
    try:
        if confirming:
            evidence = decode_quote(data.get("quote_token", ""), workspace=workspace)
            ids = [row["loan_id"] for row in evidence["rows"]]
            effective_date = date.fromisoformat(evidence["date"])
            context["closing_settlement_date"] = effective_date
            header.fields["paid_by"].required = len(ids) == 1
            valid = header.is_valid()
            collector_forms = [
                _style(
                    CollectorForm(
                        data,
                        prefix=f"collector_{pk}",
                        require_handover=not combined_confirmation,
                    )
                )
                for pk in ids
            ]
            for pk, form in zip(ids, collector_forms):
                valid = form.is_valid() and valid
                if form.cleaned_data.get("loan_id") != pk:
                    form.add_error(
                        None, "Collector confirmation does not match the selected loan."
                    )
                    valid = False
            if valid:
                batch = complete_release_batch(
                    workspace=workspace,
                    actor=request.user,
                    collectors=[
                        (
                            form.cleaned_data | {"handover_confirmed": True}
                            if combined_confirmation
                            else form.cleaned_data
                        )
                        for form in collector_forms
                    ],
                    **header.cleaned_data,
                )
                messages.success(request, f"Release batch {batch.pk} completed.")
                return redirect(
                    "workspace_loans:release_batch_detail",
                    workspace_slug=workspace.slug,
                    batch_pk=batch.pk,
                )
        if ids:
            context["preview"] = preview_release_batch(
                workspace=workspace,
                actor=request.user,
                loan_ids=ids,
                effective_date=effective_date,
            )
    except (ValueError, ValidationError) as exc:
        context["error"] = str(exc)
        if confirming:
            try:
                context["preview"] = preview_release_batch(
                    workspace=workspace,
                    actor=request.user,
                    loan_ids=ids,
                    effective_date=effective_date,
                )
            except ValueError, ValidationError:
                pass
    preview = context.get("preview")
    if confirming:
        context["form_errors"] = header.errors
    if preview:
        # Every changed selection / failed completion requires fresh payment confirmation.
        header_data = data.copy() if data is not None else {}
        header_data.update(
            {
                "request_key": (
                    data.get("request_key") or str(uuid.uuid4())
                    if data is not None
                    else str(uuid.uuid4())
                ),
                "quote_token": preview["quote_token"],
            }
        )
        header_data.pop("payment_confirmed", None)
        header_data.pop("payment_and_handover_confirmed", None)
        header = _style(ConfirmationForm(initial=header_data, combined=simple_review))
        header.fields["paid_by"].required = len(preview["rows"]) == 1
        if confirming:
            context["confirmation_errors"] = (
                "Review the loan details and confirm payment again."
            )
        for row in preview["rows"]:
            pk = row["loan"].pk
            prefix = f"collector_{pk}"
            bound = data if data is not None and data.get(f"{prefix}-loan_id") else None
            row["collector_form"] = _style(
                CollectorForm(
                    bound,
                    prefix=prefix,
                    require_handover=not simple_review,
                    initial={"loan_id": pk, "collector_type": "borrower"},
                )
            )
        context["confirmation_form"] = header
    selected = preview["rows"] if preview else []
    selection = SelectionForm(initial={"loans": [row["loan"].pk for row in selected]})
    selection.fields["loans"].choices = [
        (
            row["loan"].pk,
            _loan_choice_label(row["loan"]),
        )
        for row in selected
    ]
    selection.fields["loans"].widget.attrs.update(
        {
            "id": "batch-loans",
            "class": "form-select",
            "data-search-url": reverse(
                "workspace_loans:release_batch_search",
                kwargs={"workspace_slug": workspace.slug},
            ),
        }
    )
    context["selection_form"] = selection
    fragment = (
        request.headers.get("HX-Request") == "true"
        and request.headers.get("HX-History-Restore-Request") != "true"
    )
    template = "loans/batches/_review.html" if fragment else "loans/batches/create.html"
    return render(request, template, context)


@loans_workspace_required
@require_GET
@never_cache
def detail(request, batch_pk):
    batch = get_object_or_404(
        PawnReleaseBatch.objects.select_related("created_by").prefetch_related(
            "lines__release__loan", "lines__release__reversal"
        ),
        workspace=request.loans_workspace,
        pk=batch_pk,
    )
    from apps.tenant_apps.loans.selectors.loan_cash import current_release_payments
    from apps.tenant_apps.loans.selectors.recorded_batches import (
        batch_financial_review,
        supports_batch_receipt_correction,
    )

    financial = batch_financial_review(batch)
    receipts = current_release_payments(
        line.release
        for line in financial["lines"]
        if not getattr(line.release, "reversal", None)
    )
    for line in financial["lines"]:
        line.settlement_payment = receipts.get(line.release_id)
    access = request.loans_workspace_access
    return render(
        request,
        "loans/batches/detail.html",
        {
            "batch": batch,
            "financial": financial,
            "can_start_batch": access.can("loan.release"),
            "can_correct": access.can(LOANS_ADMIN_ACTION)
            and any(
                supports_batch_receipt_correction(line.release)
                for line in financial["lines"]
            ),
        },
    )


@loans_workspace_required
@require_GET
@never_cache
def history(request):
    rows = PawnReleaseBatch.objects.filter(workspace=request.loans_workspace).order_by(
        "-pk"
    )
    from apps.tenant_apps.loans.selectors.recorded_batches import batch_correction_event

    page = Paginator(rows, 25).get_page(request.GET.get("page"))
    for batch in page:
        event = batch_correction_event(batch)
        if event:
            batch.reviewed_total = event.payload["history_correction"][
                "batch_correction"
            ]["total_received"]
    return render(request, "loans/batches/history.html", {"page": page})
