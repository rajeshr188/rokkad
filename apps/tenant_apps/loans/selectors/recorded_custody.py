"""Retain original custody rows while projecting explicit paper fact revisions."""


def current_custody_history(item):
    rows = tuple(item.custody_history.all())
    superseded = {getattr(row, "restatement_of_id", None) for row in rows} - {None}
    corrected_releases = set()
    for row in rows:
        if row.release_reversal_id:
            if not row.release_reversal.loan_event_id:
                corrected_releases.add(row.release_id)
                continue
            detail = row.release_reversal.loan_event.payload.get("mistaken_closure", {})
            if detail.get("profile") == "mistaken-closure-correction/1":
                superseded.update(detail["custody_event_ids"])
    superseded.update(
        row.pk
        for row in rows
        if row.release_id in corrected_releases and not row.release_reversal_id
    )
    if not superseded:
        return rows
    return tuple(
        sorted(
            (row for row in rows if row.pk not in superseded),
            key=lambda row: (row.effective_date, row.pk),
        )
    )
