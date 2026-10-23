"""Identify independent completed settlements from retained writer evidence."""


def has_independent_settlements(batch):
    if batch.mode != "PAPER":
        return False
    from .recorded_batches import batch_correction_event

    if batch_correction_event(batch):
        # A previously reviewed shared receipt retains its published meaning.
        return False
    lines = list(batch.lines.select_related("release__loan_event"))
    if not 1 <= len(lines) <= 50:
        return False
    for line in lines:
        release = line.release
        evidence = release.loan_event.payload.get("release", {}).get(
            "paper_closure", {}
        )
        if (
            line.workspace_id != batch.workspace_id
            or release.workspace_id != batch.workspace_id
            or release.effective_date != batch.effective_date
            or evidence.get("profile")
            not in {"paper-closure/1", "recorded-history-closure/1"}
            or evidence.get("batch_id") != batch.pk
        ):
            return False
    return sum(line.release.settlement_amount for line in lines) == batch.total_amount
