"""Read-only changes to the New loan presentation; never save a loan here."""

from django.forms.utils import ErrorDict

from apps.tenant_apps.loans.services.entry_purpose import (
    WorkspaceEntryPathConflict,
    new_loan_entry_purpose as default_entry_purpose,
)

ENTRY_FIELD_NAMES = {
    "customer": {"direct": "borrower", "paper": "borrower_id"},
    "series": {"direct": "series", "paper": "series_id"},
    "product": {"direct": "product_version", "paper": "product_version_id"},
    "loan_date": {"direct": "loan_date", "paper": "date"},
    # The label is shared, while its default and actual agreement stay purpose-specific.
    "tenure": {"direct": "tenure_months", "paper": "tenure"},
}


def entry_presentation(request):
    """Use the Workspace path; presentation refreshes retain the posted form."""
    posted = request.method == "POST"
    changing = posted and request.POST.get("action") in (
        "entry_change",
        "layout_change",
    )
    values = request.POST if posted else request.GET
    old_series = values.get("include_old_series") in ("on", "true", "True", "1")
    archive = values.get("archive_evidence_id" if posted else "archive")
    error = ""
    if archive or old_series:
        purpose, changing = "paper", False
        workspace_default, entry_path_blocked = False, False
    else:
        try:
            purpose = default_entry_purpose(workspace=request.loans_workspace).lower()
            workspace_default, entry_path_blocked = True, False
        except WorkspaceEntryPathConflict as exc:
            purpose, error = "direct", str(exc)
            workspace_default, entry_path_blocked = False, True
    if changing:
        # The mode cannot change here. Bound values and selected files belong to
        # this form, so no opposite-mode cache or field translation is needed.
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
            "entry_mode": purpose,
            "entry_selection": "auto",
            "action": "entry_change",
        }.items():
            data[name] = value
        if purpose == "paper":
            for name, value in {
                "routine_entry": "on",
                "source_license_from_setup": "on",
                "events-TOTAL_FORMS": "1",
                "events-INITIAL_FORMS": "0",
            }.items():
                data.setdefault(name, value)
        request.POST = data
    return purpose, {
        "entry_selection": "auto",  # Legacy response metadata, never a choice.
        "entry_purpose_is_workspace_default": workspace_default,
        "entry_path_blocked": entry_path_blocked,
        "direct_new_entry": purpose == "direct",
        "entry_changing": changing,
        "entry_change_error": error,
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
