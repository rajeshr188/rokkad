def representative_handover_evidence(
    *, name="", court_order_reference="", declaration_reference="", bond_reference=""
):
    """Validate the two evidence paths for release after the borrower's death."""
    fields = {
        "name": name,
        "court_order_reference": court_order_reference,
        "declaration_reference": declaration_reference,
        "bond_reference": bond_reference,
    }
    evidence = {
        field: value
        for field, raw in fields.items()
        if (value := str(raw or "").strip())
    }
    if not evidence:
        return {}
    if not evidence.get("name") or any(len(value) > 255 for value in evidence.values()):
        raise ValueError(
            "Enter the representative’s name and references up to 255 characters."
        )
    references = evidence.keys() - {"name"}
    if references not in (
        {"court_order_reference"},
        {"declaration_reference", "bond_reference"},
    ):
        raise ValueError(
            "Record either the civil court order or both the declaration and the indemnity bond."
        )
    return evidence
