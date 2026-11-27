"""Read original payout facts from retained evidence."""

from apps.tenant_apps.loans.domain.agreed_interest import (
    INTEREST_TERM_FIELDS,
    normalize_agreed_interest_terms,
    validate_payout_deductions,
)


def retained_payout(loan):
    if loan.state not in ("ACTIVE", "CLOSED") or not loan.disbursal_snapshot_id:
        return None
    payout = loan.disbursal_snapshot
    event = payout.loan_event
    if (
        payout.loan_id != loan.pk
        or payout.workspace_id != loan.workspace_id
        or payout.gross_principal != loan.principal_amount
        or payout.gross_principal
        != payout.net_disbursed + payout.advance_interest + payout.deducted_fees
        or event.loan_id != loan.pk
        or event.workspace_id != loan.workspace_id
        or event.event_kind != "DISBURSAL"
        or getattr(event, "reversed_by_event", None) is not None
    ):
        return None
    return payout


def retained_agreed_interest(loan, payout):
    """Carry forward compatible, frozen native v2 rules only."""
    if (
        payout is None
        or payout.policy_snapshot_id != loan.policy_snapshot_id
        or payout.basis not in ("APPROVED", "CORRECTED")
    ):
        return None
    policy = loan.policy_snapshot
    if (
        policy.basis != "ORIGINATION"
        or policy.policy_version != 2
        or policy.loan_id != loan.pk
        or policy.workspace_id != loan.workspace_id
    ):
        return None
    try:
        terms = normalize_agreed_interest_terms(
            {
                name: (
                    payout.advance_interest_periods
                    if name == "advance_interest_periods"
                    else getattr(policy, name)
                )
                for name in INTEREST_TERM_FIELDS
            }
        )
        validate_payout_deductions(
            loan.principal_amount, terms, payout.advance_interest, payout.deducted_fees
        )
        return terms
    except ValueError:
        return None


def original_payout_deductions(loan, payout):
    advance, fees = loan.advance_interest_deducted, loan.fees_deducted_at_payout
    if payout is not None:
        if advance is None:
            advance = payout.advance_interest
        if fees is None:
            fees = payout.deducted_fees
    return advance, fees
