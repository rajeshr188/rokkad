"""Read-only changes to the New loan presentation; never save a loan here."""

from django.forms.utils import ErrorDict

ENTRY_FIELD_NAMES = {
    "customer": {"direct": "borrower", "paper": "borrower_id"},
    "series": {"direct": "series", "paper": "series_id"},
    "product": {"direct": "product_version", "paper": "product_version_id"},
    "loan_date": {"direct": "loan_date", "paper": "date"},
    # The label is shared, while its default and actual agreement stay purpose-specific.
    "tenure": {"direct": "tenure_months", "paper": "tenure"},
}


def entry_presentation(request):
    """Original record facts select their validation, never a Workspace mode."""
    posted = request.method == "POST"
    changing = posted and request.POST.get("action") in (
        "entry_change",
        "layout_change",
    )
    values = request.POST if posted else request.GET
    old_series = values.get("include_old_series") in ("on", "true", "True", "1")
    archive = values.get("archive_evidence_id" if posted else "archive")
    original = bool(str(values.get("number", "")).strip())
    existing_paper = values.get("existing_paper_loan") in ("on", "true", "True", "1")
    # Preserve issued completed-entry forms, even if their original number is
    # cleared in error. Missing historical facts must not become new lending.
    retained = posted and bool(values.get("routine_entry"))
    purpose = (
        "paper"
        if archive
        or old_series
        or original
        or existing_paper
        or retained
        or (not posted and values.get("entry") == "paper")
        else "direct"
    )
    series_entry = getattr(request, "loan_series_entry", {})
    if series_entry:
        purpose = (
            "paper" if series_entry["series_entry_purpose"] == "PAPER" else "direct"
        )
    # Only expansion from the native editor needs translated fields/defaults.
    # Already-issued original-record forms retain their explicit source shape.
    native_editor = "borrower" in request.POST or (
        "loan_date" in request.POST and "borrower_id" not in request.POST
    )
    # An empty Select2 customer has no submitted option. The native date field
    # still identifies this editor; retained source forms use borrower_id/date.
    if purpose == "paper" and posted and native_editor:
        data = request.POST.copy()
        for names in ENTRY_FIELD_NAMES.values():
            if names["direct"] in data and names["paper"] not in data:
                data[names["paper"]] = data[names["direct"]]
        for name, value in {
            "routine_entry": "on",
            "source_license_from_setup": "on",
            "events-TOTAL_FORMS": "1",
            "events-INITIAL_FORMS": "0",
            "final_state": "ACTIVE",
            "source_reference": data.get("number", ""),
        }.items():
            data.setdefault(name, value)
        request.POST = data
    if changing:
        # Keep just the submitted facts and files; no opposite-form cache.
        data = request.POST.copy()
        for name in ("entry_values", "review_token", "confirm_review", "direct_layout"):
            data.pop(name, None)
        try:
            count = max(0, min(100, int(data.get("collateral-TOTAL_FORMS", "0"))))
        except ValueError:
            count = 0
        for name, value in {
            "collateral-TOTAL_FORMS": str(count),
            "collateral-INITIAL_FORMS": "0",
            "collateral-MIN_NUM_FORMS": "1",
            "collateral-MAX_NUM_FORMS": "100",
            "action": "entry_change",
        }.items():
            data[name] = value
        request.POST = data
    return purpose, {
        **series_entry,
        "direct_new_entry": purpose == "direct",
        "entry_changing": changing,
        "entry_change_error": "",
        "entry_file_warning": changing and bool(request.FILES),
    }


def presentation_errors(form, formset=None):
    """An entry-choice response displays values without asserting financial validity."""
    form._errors = ErrorDict()
    if formset is not None:
        for row in formset:
            row._errors = ErrorDict()
        formset._errors = [ErrorDict() for row in formset]
        formset._non_form_errors = formset.error_class()


def common_entry_fields(form, purpose):
    """Expose shared routine-editor concepts over purpose-specific form fields."""
    return {
        semantic_name: form[ENTRY_FIELD_NAMES[semantic_name][purpose]]
        for semantic_name in ENTRY_FIELD_NAMES
    }
