from datetime import date


def completed_redemption_notice(
    *, effective_date, registered_post_reference, posted_on, expected_delivery_on
):
    reference = str(registered_post_reference or "").strip()
    if not reference or len(reference) > 255:
        raise ValueError("Enter a registered-post reference up to 255 characters.")
    if type(posted_on) is not date or type(expected_delivery_on) is not date:
        raise ValueError("Enter the posting and expected delivery dates.")
    if expected_delivery_on < posted_on:
        raise ValueError("The expected delivery date must be on or after posting.")
    # The two weeks after ordinary delivery must have fully elapsed.
    if (
        type(effective_date) is not date
        or (effective_date - expected_delivery_on).days <= 14
    ):
        raise ValueError(
            "Release can take place after two full weeks from expected delivery."
        )
    return {
        "registered_post_reference": reference,
        "posted_on": posted_on.isoformat(),
        "expected_delivery_on": expected_delivery_on.isoformat(),
    }
