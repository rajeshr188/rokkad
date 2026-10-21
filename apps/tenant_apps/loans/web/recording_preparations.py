"""Form state for the existing editor's saved completed-payout preparations."""

from django.http import QueryDict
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
