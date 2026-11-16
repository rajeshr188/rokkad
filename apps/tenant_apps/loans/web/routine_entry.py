"""Bound fields for the shared routine editor; financial adapters stay separate."""

from django.core.exceptions import ValidationError
from django import forms

from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.models import LoanNumberSequence
from apps.tenant_apps.loans.services.number_allocation import preview_number


class OriginalLoanDetailsForm(forms.Form):
    existing_paper_loan = forms.BooleanField(
        required=False,
        label="Record an existing paper loan",
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input", "data-existing-loan-intent": ""}
        ),
    )
    number = forms.CharField(
        required=False,
        max_length=64,
        label="Original paper loan number",
        widget=forms.TextInput(
            attrs={"class": "form-control", "data-original-loan-number": ""}
        ),
    )


def routine_entry_context(request, form, *, purpose):
    from .entry_presentation import common_entry_fields

    return dict(
        entry_fields=common_entry_fields(form, purpose),
        routine_editor=True,
        paper_number_required=request.POST.get("existing_paper_loan")
        in ("on", "true", "True", "1"),
        **(_paper_number_context(form) if purpose == "paper" else {}),
        **(_paper_agreement_context(form) if purpose == "paper" else {}),
        entry_photo_reselect=bool(request.FILES),
        original_details=(
            OriginalLoanDetailsForm(request.POST if request.method == "POST" else None)
            if purpose == "direct"
            else None
        ),
        can_add_customer=any(
            request.loans_workspace_access.can(action)
            for action in ("contact.create", "data.create")
        ),
        can_manage_loan_setup=request.loans_workspace_access.can(
            "workspace.settings.manage"
        ),
    )


def _paper_number_context(form):
    """Describe the selected series without reserving or replacing a paper number."""
    form.fields["number"].widget.attrs["aria-describedby"] = "paper-number-guidance"
    try:
        series = form.fields["series_id"].to_python(form["series_id"].value())
    except ValidationError:
        series = None
    sequence = (
        LoanNumberSequence.objects.filter(
            workspace_id=series.workspace_id,
            series=series,
            document_kind=LoanDocumentKind.PAWN_LOAN.value,
        ).first()
        if series
        else None
    )
    hint = None
    if series:
        hint = {"prefix": sequence.prefix, "width": sequence.width} if sequence else {}
        try:
            hint["value"] = preview_number(
                series=series, document_kind=LoanDocumentKind.PAWN_LOAN
            ).value
        except ValueError as exc:
            hint["error"] = str(exc)
    return {
        "paper_number_hint": hint,
        "paper_number_suggestion": getattr(
            form,
            "paper_number_suggestion",
            form.data.get("paper_number_suggestion", "") if form.is_bound else "",
        ),
    }


def prepare_paper_number_defaults(form):
    """Prefill routine presentation only; submitted financial facts are never replaced."""
    if form.is_bound and form.data.get("existing_paper_loan") in (
        "on",
        "true",
        "True",
        "1",
    ):
        # Explicit original-record intent must supply its real number.
        return
    context = _paper_number_context(form)
    suggested = (context["paper_number_hint"] or {}).get("value")
    if not suggested or (
        form.is_bound
        and (
            form.data.get("review_token")
            or form.data.get("action") not in {"entry_change", "layout_change", "terms"}
        )
    ):
        return
    previous = form.data.get("paper_number_suggestion", "") if form.is_bound else ""
    values = form.data.copy() if form.is_bound else form.initial
    for name in ("number", "source_reference"):
        value = values.get(name, "")
        if not str(value or "").strip() or (previous and value == previous):
            values[name] = suggested
    if form.is_bound:
        values["paper_number_suggestion"] = suggested
        form.data = values
    form.paper_number_suggestion = suggested


def entry_monitoring_context(form):
    from apps.tenant_apps.loans.selectors.monitoring_policy import (
        current_monitoring_context,
    )

    try:
        series = form.fields["series_id"].to_python(form["series_id"].value())
    except ValidationError:
        series = None
    return current_monitoring_context(series)


def _paper_agreement_context(form):
    products = list(form.fields["product_version_id"].queryset[:2])
    product = products[0] if len(products) == 1 else None
    defaults = (form.terms or {}).get("values", {})
    monitoring_names = ("monitoring_method", "monitoring_ltv", "monitoring_reason")
    # No selected/valid series means setup has not been resolved yet, rather
    # than a missing policy. Only ask for setup after checking that scope.
    missing_monitoring = any(name in form.errors for name in monitoring_names) or (
        form.terms is not None
        and any(defaults.get(name) is None for name in monitoring_names)
    )
    # A retained actual rounding exception must remain visible on redisplay;
    # ordinary entry only carries the standing value as a hidden form field.
    rounding = form["currency_quantum"].value()
    rounding_needed = form.terms is not None and (
        defaults.get("currency_quantum") is None
        or (
            bool(form["exceptions"].value())
            and str(rounding) != str(defaults["currency_quantum"])
        )
    )
    term_names = ("rate", "advance_months", "document_charge", "exception_reason")
    missing_tenure = form.terms is not None and defaults.get("tenure") is None
    # A percentage fee awaits the entered principal; that is not missing setup.
    # Item-specific rate issues are included by PaperHistoryForm.
    missing_agreement = form.terms is not None and (
        any(defaults.get(name) is None for name in ("rate", "tenure", "advance_months"))
        or bool(form.terms.get("agreement_issues"))
    )
    terms_open = (
        missing_agreement
        or bool(form["exceptions"].value())
        or any(name in form.errors for name in (*term_names, "tenure"))
    )
    payout_open = (
        bool(form["cash_paid"].value())
        or form["payout_basis"].value() == "CASH"
        or any(name in form.errors for name in ("cash_paid", "payout_basis"))
    )
    return {
        "paper_product": product,
        "paper_product_compact": bool(
            product and str(form["product_version_id"].value()) == str(product.pk)
        ),
        "paper_term_fields": [form[name] for name in term_names],
        "paper_monitoring_fields": [form[name] for name in monitoring_names],
        "paper_monitoring_missing": missing_monitoring,
        "paper_rounding_needed": rounding_needed,
        "paper_tenure_missing": missing_tenure,
        "paper_agreement_missing": missing_agreement,
        "paper_terms_open": terms_open
        and not (
            hasattr(form, "preparation_note")
            and not form.errors
            and not missing_agreement
        ),
        "paper_license_open": bool(form["license_revision_id"].errors)
        or bool(form["source_license_from_setup"].errors)
        or (
            form.is_bound
            and not hasattr(form, "preparation_note")
            and "source_license_from_setup" in form.data
            and not form["source_license_from_setup"].value()
        ),
        "paper_payout_open": payout_open
        and (
            not hasattr(form, "preparation_note")
            or any(name in form.errors for name in ("cash_paid", "payout_basis"))
        ),
        "paper_additional_open": terms_open
        or payout_open
        or missing_monitoring
        or rounding_needed
        or bool(form["license_revision_id"].errors)
        or (
            form.is_bound
            and "source_license_from_setup" in form.data
            and not form["source_license_from_setup"].value()
        )
        or bool(
            form["license_revision_id"].value()
            and not form["source_license_from_setup"].value()
        ),
    }
