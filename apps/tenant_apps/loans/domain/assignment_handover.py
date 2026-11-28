from datetime import date

from .redemption_notices import completed_redemption_notice

ASSIGNMENT_REFERENCE_FIELDS = (
    "name",
    "assignment_notice_reference",
    "borrower_confirmation_reference",
    "registered_post_reference",
)
ASSIGNMENT_DATE_FIELDS = ("posted_on", "expected_delivery_on")
ASSIGNMENT_HANDOVER_FIELDS = ASSIGNMENT_REFERENCE_FIELDS + ASSIGNMENT_DATE_FIELDS


def assignment_handover_evidence(
    *,
    effective_date,
    name="",
    assignment_notice_reference="",
    borrower_confirmation_reference="",
    registered_post_reference="",
    posted_on=None,
    expected_delivery_on=None,
):
    references = {
        "name": name,
        "assignment_notice_reference": assignment_notice_reference,
        "borrower_confirmation_reference": borrower_confirmation_reference,
        "registered_post_reference": registered_post_reference,
    }
    evidence = {
        field: value
        for field, raw in references.items()
        if (value := str(raw or "").strip())
    }
    if not evidence and posted_on is None and expected_delivery_on is None:
        return {}
    if (
        not evidence.get("name")
        or not evidence.get("assignment_notice_reference")
        or any(len(value) > 255 for value in evidence.values())
    ):
        raise ValueError(
            "Enter the assignee’s name and the prescribed assignment notice reference."
        )
    if evidence.get("borrower_confirmation_reference"):
        if (
            evidence.get("registered_post_reference")
            or posted_on
            or expected_delivery_on
        ):
            raise ValueError(
                "Choose the borrower’s confirmation or the registered-post evidence."
            )
        return evidence
    if (
        not evidence.get("registered_post_reference")
        or type(posted_on) is not date
        or type(expected_delivery_on) is not date
    ):
        raise ValueError(
            "Record the borrower’s confirmation or the registered-post reference and both dates."
        )
    return {
        **evidence,
        **completed_redemption_notice(
            effective_date=effective_date,
            registered_post_reference=registered_post_reference,
            posted_on=posted_on,
            expected_delivery_on=expected_delivery_on,
        ),
    }
