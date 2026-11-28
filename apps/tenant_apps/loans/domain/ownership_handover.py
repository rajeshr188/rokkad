from .redemption_notices import completed_redemption_notice


def ownership_handover_evidence(
    *,
    loan_date,
    effective_date,
    name,
    declaration_reference,
    borrower_notice,
    claimant_notices,
):
    name = str(name or "").strip()
    declaration_reference = str(declaration_reference or "").strip()
    if (
        not name
        or not declaration_reference
        or max(len(name), len(declaration_reference)) > 255
    ):
        raise ValueError(
            "Enter the ownership claimant’s name and declaration reference."
        )
    try:
        borrower = completed_redemption_notice(
            effective_date=effective_date, **borrower_notice
        )
    except ValueError as exc:
        raise ValueError(f"Borrower’s notice: {exc}") from exc
    claimants = []
    for notice in claimant_notices:
        recipient = str(notice["recipient"] or "").strip()
        if not recipient or len(recipient) > 255:
            raise ValueError("Enter each claimant’s name.")
        try:
            postal = completed_redemption_notice(
                effective_date=effective_date,
                registered_post_reference=notice["registered_post_reference"],
                posted_on=notice["posted_on"],
                expected_delivery_on=notice["expected_delivery_on"],
            )
        except ValueError as exc:
            raise ValueError(f"Notice to {recipient}: {exc}") from exc
        claimants.append({"recipient": recipient, **postal})
    references = [
        notice["registered_post_reference"] for notice in (borrower, *claimants)
    ]
    if len(set(references)) != len(references):
        raise ValueError(
            "Enter a separate registered-post reference for each recipient."
        )
    if loan_date and any(
        notice["posted_on"] < loan_date.isoformat() for notice in (borrower, *claimants)
    ):
        raise ValueError("A notice cannot have been posted before the loan was issued.")
    return {
        "name": name,
        "declaration_reference": declaration_reference,
        "borrower_notice": borrower,
        "claimant_notices": claimants,
    }
