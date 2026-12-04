"""Expand-only shadow balance used to prove current-state parity before cutover."""

import hashlib
import json
from datetime import date

from django.db import transaction

from apps.tenant_apps.loans.models import PawnLoan, PawnLoanCurrentBalance
from apps.tenant_apps.loans.selectors.balances import get_pawn_loan_balance
from apps.tenant_apps.loans.selectors.financial_inputs import (
    PawnLoanFinancialInputs,
)


class CurrentBalanceShadowError(ValueError):
    pass


def shadow_fingerprint(loan, balance, as_of_date):
    """Hash the original review payload used by stored legacy shadows."""
    values = {
        "principal": format(balance.principal_outstanding, "f"),
        "interest": format(balance.interest_outstanding, "f"),
        "fees": format(balance.fees_outstanding, "f"),
        "position_date": as_of_date.isoformat(),
        "state": loan.state,
    }
    return hashlib.sha256(
        json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


@transaction.atomic
def sync_current_balance_shadow(
    loan_id: int,
    *,
    as_of_date: date,
    actor=None,
    financial_inputs: PawnLoanFinancialInputs | None = None,
) -> PawnLoanCurrentBalance:
    """Copy recorded debt, optionally from this operation's locked review."""
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    if financial_inputs is None:
        balance = get_pawn_loan_balance(loan, as_of_date=as_of_date)
    else:
        financial_inputs.require(loan.pk, as_of_date)
        balance = financial_inputs.balance
    fingerprint = shadow_fingerprint(loan, balance, as_of_date)
    existing = (
        PawnLoanCurrentBalance.objects.select_for_update().filter(loan=loan).first()
    )
    if existing and existing.source == PawnLoanCurrentBalance.Source.CURRENT_STATE:
        raise CurrentBalanceShadowError(
            "A current-state balance cannot be overwritten from legacy history."
        )
    if existing and existing.source_fingerprint == fingerprint:
        return existing

    defaults = {
        "workspace_id": loan.workspace_id,
        "principal_outstanding": balance.principal_outstanding,
        "interest_outstanding": balance.interest_outstanding,
        "fees_outstanding": balance.fees_outstanding,
        "position_date": as_of_date,
        "source": PawnLoanCurrentBalance.Source.LEGACY_SHADOW,
        "source_fingerprint": fingerprint,
        "revision": (existing.revision + 1) if existing else 1,
        "updated_by": actor,
    }
    shadow, _ = PawnLoanCurrentBalance.objects.update_or_create(
        loan=loan,
        defaults=defaults,
    )
    return shadow
