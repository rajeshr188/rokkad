"""Retain original custody rows while projecting explicit paper fact revisions."""


def current_custody_history(item):
    rows = tuple(item.custody_history.all())
    superseded = {getattr(row, "restatement_of_id", None) for row in rows} - {None}
    for row in rows:
        if row.release_reversal_id:
            detail = row.release_reversal.loan_event.payload.get("mistaken_closure", {})
            if detail.get("profile") == "mistaken-closure-correction/1":
                superseded.update(detail["custody_event_ids"])
    if not superseded:
        return rows
    return tuple(
        sorted(
            (row for row in rows if row.pk not in superseded),
            key=lambda row: (row.effective_date, row.pk),
        )
    )
