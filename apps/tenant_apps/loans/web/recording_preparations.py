"""Form state for the existing editor's saved completed-payout preparations."""

from django.contrib import messages
from django.http import QueryDict
from django.shortcuts import redirect
from django.urls import reverse

from apps.tenant_apps.loans.services.draft_preparation import recording_data


def preparation_initial(loan):
    data = recording_data(loan)
    initial = {
        key: value
        for key, value in data.items()
        if key
        not in {"events", "collateral", "entry_note", "recording_mode", "entry_photos"}
    }
    initial.update(
        routine_entry=True,
        exceptions=True,
        exception_reason=(data.get("entry_note") or "Saved actual agreement")[:160],
        include_old_series=True,
        source_license_from_setup=False,
    )
    items = list(loan.collateral_items.prefetch_related("photos").order_by("pk"))
    collateral = [
        dict(
            description=item.description,
            quantity=item.quantity,
            metal=item.metal,
            gross_weight=item.gross_weight,
            net_weight=item.net_weight,
            purity_percentage=item.purity_percentage,
            allocated_principal=item.allocated_principal,
            interest_rate_override=item.monthly_interest_rate,
            collateral_item_id=item.pk,
        )
        for item in items
    ]
    return initial, collateral, list(data["events"]), items


def preparation_review_post(initial, collateral, events):
    """A GET can preview saved facts; it cannot save or confirm a payout."""
    post = QueryDict(mutable=True)

    def put(key, value):
        if value is not None:
            post[key] = (
                ("on" if value else "") if isinstance(value, bool) else str(value)
            )

    for key, value in initial.items():
        put(key, value)
    for prefix, rows in (("collateral", collateral), ("events", events)):
        post[prefix + "-TOTAL_FORMS"] = str(len(rows))
        post[prefix + "-INITIAL_FORMS"] = str(len(rows))
        for index, row in enumerate(rows):
            for key, value in row.items():
                if key == "item_principal_split":
                    for item, amount in value.items():
                        put(f"{prefix}-{index}-item_principal_{item}", amount)
                else:
                    put(f"{prefix}-{index}-{key}", value)
    post["action"] = "review_saved"
    return post


def save_preparation_from_entry(
    request,
    *,
    workspace,
    actor,
    draft,
    prepared,
    collateral,
    data,
    intent_token,
):
    """Persist the routine editor's unconfirmed completed-payout draft."""
    post = request.POST
    if post.get("action") == "preview":
        request.loans_workspace_access.require("data.edit")
    from apps.tenant_apps.loans.services.recording_preparations import (
        save_recording_preparation,
    )

    actual = [
        row
        for row in collateral
        if row.cleaned_data and not row.cleaned_data.get("DELETE")
    ]
    saved = save_recording_preparation(
        workspace=workspace,
        actor=actor,
        data=data,
        intent_token=intent_token,
        draft_id=draft.pk if prepared else None,
        expected_revision=post.get("preparation_revision"),
        item_ids=tuple(row.cleaned_data.get("collateral_item_id") for row in actual),
        photos=tuple(
            (index, row.cleaned_data["photograph"])
            for index, row in enumerate(actual, 1)
            if row.cleaned_data.get("photograph")
        ),
    )
    messages.success(
        request,
        "Draft saved. The completed payout has not been recorded or paid again.",
    )
    if not request.loans_workspace_access.can("data.edit"):
        messages.info(
            request,
            "An editor can continue this draft. Your role can create loans but cannot edit saved loans.",
        )
    target = reverse(
        (
            "workspace_loans:pawn_loan_update"
            if request.loans_workspace_access.can("data.edit")
            else "workspace_loans:pawn_loan_detail"
        ),
        kwargs={"workspace_slug": workspace.slug, "pk": saved.pk},
    )
    return redirect(
        target
        + (
            "?review=1"
            if post.get("action") == "preview"
            and request.loans_workspace_access.can("data.edit")
            else ""
        )
    )


def routine_recording_commands(collateral):
    """Select routine completed-entry writers and bind current photos to review."""
    from apps.tenant_apps.loans.services.recorded_entry_photos import (
        preview_recorded_entry,
        admit_recorded_entry,
    )

    actual = [
        row
        for row in collateral
        if row.cleaned_data and not row.cleaned_data.get("DELETE")
    ]
    photos = tuple(
        (index, row.cleaned_data["photograph"])
        for index, row in enumerate(actual, start=1)
        if row.cleaned_data.get("photograph")
    )
    return preview_recorded_entry, admit_recorded_entry, {"photos": photos}
