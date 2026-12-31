"""Reject calls from older integrations without loading or sending an alert."""


class RiskBorrowerNoticeError(ValueError):
    pass


def preview_risk_borrower_notice(alert_id, *, channel="EMAIL", locale="en"):
    raise RiskBorrowerNoticeError("Risk alert notices have been retired.")


def create_risk_borrower_notice(
    alert_id, *, actor, expected_fingerprint, channel="EMAIL", locale="en"
):
    raise RiskBorrowerNoticeError("Risk alert notices have been retired.")
