"""Read-only changes to the New loan presentation; never save a loan here."""

import json

from django.forms.utils import ErrorDict
from django.http import QueryDict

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
CROSS_MODE_FIELDS = ("customer", "series", "product", "loan_date")
ITEM_FACTS = (
    "description",
    "quantity",
    "metal",
    "gross_weight",
    "net_weight",
    "purity_percentage",
    "allocated_principal",
    "DELETE",
)
EXCLUDED = {
    "csrfmiddlewaretoken",
    "action",
    "entry_values",
    "review_token",
    "confirm_review",
    "direct_layout",
    "entry_mode",
    "entry_selection",
    "retain_entered_tenure",
}


def entry_presentation(request):
    """Return the Workspace-selected entry path and retain posted form values."""
    posted = request.method == "POST"
    # The selected route is a Workspace setting. Old query/form values are
    # ignored so a stale browser URL cannot override that setting.
    source = "direct"
    action = request.POST.get("action") if posted else None
    changing = action in ("entry_change", "layout_change")
    retain_entered_tenure = (
        action == "layout_change" or request.POST.get("retain_entered_tenure") == "1"
    )
    old_series = (
        request.POST.get("include_old_series")
        if posted
        else request.GET.get("include_old_series")
    ) in ("on", "true", "True", "1")
    archive = (
        request.POST.get("archive_evidence_id")
        if posted
        else request.GET.get("archive")
    )
    purpose, error = source, ""
    series = (
        request.POST.get("series") or request.POST.get("series_id")
        if posted
        else request.GET.get("series")
    )
    if not posted and not series:
        from apps.tenant_apps.loans.selectors.series import running_series

        choices = list(
            running_series(request.loans_workspace).values_list("pk", flat=True)[:2]
        )
        series = choices[0] if len(choices) == 1 else None
    if archive or old_series:
        purpose = "paper"
        changing = False
        workspace_default = False
        entry_path_blocked = False
    else:
        try:
            purpose = default_entry_purpose(workspace=request.loans_workspace).lower()
            workspace_default = True
            entry_path_blocked = False
        except WorkspaceEntryPathConflict as exc:
            purpose = "direct"
            error = str(exc)
            workspace_default = False
            entry_path_blocked = True
    # Form-field names differ between the two factual entry paths. Use the
    # configured route when retaining values after a register change.
    source = purpose

    state = {}
    try:
        raw = request.POST.get("entry_values", "") if posted else ""
        candidate = json.loads(raw) if raw and len(raw) <= 150000 else {}
        if isinstance(candidate, dict):
            for mode in ("paper", "direct"):
                values = candidate.get(mode, {})
                if isinstance(values, dict):
                    state[mode] = {
                        key: value
                        for key, value in values.items()
                        if isinstance(key, str)
                        and isinstance(value, str)
                        and key not in EXCLUDED
                    }
    except ValueError, TypeError:
        pass
    if changing:
        values = {
            key: request.POST.get(key, "")
            for key in request.POST
            if key not in EXCLUDED
        }
        state[source] = values
        target = dict(state.get(purpose, {})) if purpose != source else dict(values)
        for semantic_name in CROSS_MODE_FIELDS:
            source_name = ENTRY_FIELD_NAMES[semantic_name][source]
            target_name = ENTRY_FIELD_NAMES[semantic_name][purpose]
            target[target_name] = values.get(source_name, "")
        # Current physical item facts win; mode-specific rates/appraisals stay retained.
        try:
            count = max(0, min(100, int(values.get("collateral-TOTAL_FORMS", "0"))))
        except ValueError:
            count = 0
        for key in list(target):
            if (
                key.startswith("collateral-")
                and not key.split("-", 2)[-1] in ITEM_FACTS
            ):
                continue
            if key.startswith("collateral-"):
                target.pop(key)
        for index in range(count):
            for name in ITEM_FACTS:
                key = f"collateral-{index}-{name}"
                target[key] = values.get(key, "")
        target.update(
            {
                "collateral-TOTAL_FORMS": str(count),
                "collateral-INITIAL_FORMS": "0",
                "collateral-MIN_NUM_FORMS": "1",
                "collateral-MAX_NUM_FORMS": "100",
                "entry_mode": purpose,
                "entry_selection": "auto",
                "action": "entry_change",
            }
        )
        if purpose == "paper":
            target.setdefault("routine_entry", "on")
            target.setdefault("source_license_from_setup", "on")
            target.setdefault("events-TOTAL_FORMS", "1")
            target.setdefault("events-INITIAL_FORMS", "0")
        data = QueryDict("", mutable=True)
        data.update(target)
        request.POST = data
    return purpose, {
        "entry_selection": "auto",
        "entry_purpose_is_workspace_default": workspace_default,
        "entry_path_blocked": entry_path_blocked,
        "entry_values": json.dumps(state),
        "direct_new_entry": purpose == "direct",
        "entry_changing": changing,
        "retain_entered_tenure": changing and retain_entered_tenure,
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
