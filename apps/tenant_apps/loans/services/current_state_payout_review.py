"""Bind the prospective payout shown at the counter to the exact write."""

from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
import json

from django.core import signing
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.crypto import constant_time_compare

from apps.tenant_apps.loans.domain.agreed_interest import INTEREST_TERM_FIELDS

SALT = "loans.current-pawn-payout.v1"


class PayoutReviewRequired(ValueError):
    def __init__(self, preview, review_token):
        super().__init__("Review the current loan amounts and confirm the payout.")
        self.preview = preview
        self.review_token = review_token


class _QuoteEncoder(DjangoJSONEncoder):
    def default(self, value):
        if isinstance(value, Decimal):
            return format(value.normalize(), "f")
        return super().default(value)


def payout_review_token(
    resolved, *, workspace_id, series_id, loan_date, actor_id, submission_id
):
    payload = {
        "workspace": workspace_id,
        "register": series_id,
        "date": loan_date,
        "actor": actor_id,
        "submission": submission_id,
        "amounts": asdict(resolved.economics),
        "policy": {name: resolved.policy_terms[name] for name in INTEREST_TERM_FIELDS},
        "interest_basis": resolved.policy_terms.get("interest_basis"),
        "valuation": resolved.policy_terms["valuation_method"],
        "standard_ltv": resolved.policy_terms["maximum_ltv_ratio"],
        "applied_ltv": resolved.effective_ltv_ratio,
        "exception": resolved.confirmed_ltv_exception,
        "metal_quotes": resolved.valuation_quotes,
        "quote_maximum_age_days": resolved.maximum_quote_age_days,
    }
    fingerprint = sha256(
        json.dumps(payload, cls=_QuoteEncoder, sort_keys=True).encode()
    ).hexdigest()
    return signing.Signer(salt=SALT).sign(fingerprint)


def require_payout_review(review, resolved, **scope):
    if resolved is None:
        raise ValueError("Enter an allocated principal for every collateral item.")
    expected = payout_review_token(resolved, **scope)
    if not constant_time_compare(review, expected):
        raise PayoutReviewRequired(resolved, expected)
