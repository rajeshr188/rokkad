"""Bounded owner rankings from canonical active-loan read models."""

from collections import defaultdict
from decimal import Decimal, InvalidOperation

from django.db.models import Prefetch

from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanEvent,
    current_tenant_workspace_id,
)
from .assessment_evidence import snapshot_coverage_usable
from .balances import (
    PawnLoanBalanceSelectorError,
    _optional_policy_snapshot,
    calculate_pawn_loan_balance,
)
from .risk_portfolio import snapshot_is_current

ZERO = Decimal("0")
LIMIT = 10


def _rank(rows, key, *, reverse=True):
    return tuple(
        sorted(
            rows,
            key=lambda row: (
                -row[key] if reverse else row[key],
                row["label"].casefold(),
                row["id"],
            ),
        )[:LIMIT]
    )


def get_owner_rankings(*, workspace, as_of_date):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Owner rankings require the matching Workspace context.")
    events = PawnLoanEvent.objects.filter(workspace_id=workspace.pk).only(
        "pk", "workspace_id", "loan_id", "event_kind", "effective_date", "payload",
        "created_by_id", "reversal_of_id",
    )
    loans = (
        PawnLoan.objects.filter(workspace_id=workspace.pk, state="ACTIVE")
        .select_related("borrower", "policy_snapshot", "risk_snapshot")
        .prefetch_related(Prefetch("loan_events", queryset=events))
        .order_by("pk")
    )
    borrower_groups = defaultdict(
        lambda: dict(loan_count=0, principal=ZERO, principal_complete=True)
    )
    loan_rows = []
    for loan in loans.iterator(chunk_size=250):
        dated_events = tuple(
            event for event in loan.loan_events.all() if event.effective_date <= as_of_date
        )
        principal = None
        try:
            balance = calculate_pawn_loan_balance(
                loan,
                events=dated_events,
                collateral_items=(),
                policy_snapshot=_optional_policy_snapshot(loan),
                as_of_date=as_of_date,
                pending_delivery_blocks=False,
            )
            principal = balance.principal_outstanding
            if not principal.is_finite():
                raise PawnLoanBalanceSelectorError("Non-finite principal.")
        except (PawnLoanBalanceSelectorError, ValueError, InvalidOperation, TypeError):
            principal = None

        snapshot = getattr(loan, "risk_snapshot", None)
        usable_coverage = bool(
            snapshot
            and snapshot_is_current(snapshot, as_of_date)
            and snapshot_coverage_usable(snapshot)
        )
        loan_rows.append(
            dict(
                id=loan.pk,
                label=loan.display_reference,
                borrower=loan.borrower.display_name,
                original_principal=loan.principal_amount,
                principal=principal,
                collateral_value=(snapshot.collateral_value if usable_coverage else None),
                exposure=(snapshot.exposure if usable_coverage else None),
                ltv=(snapshot.ltv_ratio if usable_coverage else None),
            )
        )
        group = borrower_groups[(loan.borrower_id, loan.borrower.display_name)]
        group["loan_count"] += 1
        if principal is None:
            group["principal_complete"] = False
        else:
            group["principal"] += principal

    borrowers = []
    for (party_id, name), group in borrower_groups.items():
        borrowers.append(
            dict(
                id=party_id,
                label=name,
                loan_count=group["loan_count"],
                principal=(group["principal"] if group["principal_complete"] else None),
            )
        )
    known_borrower_balances = [row for row in borrowers if row["principal"] is not None]
    known_current = [row for row in loan_rows if row["principal"] is not None]
    known_collateral = [row for row in loan_rows if row["collateral_value"] is not None]
    return {
        "as_of_date": as_of_date,
        "most_loans": _rank(borrowers, "loan_count"),
        "least_loans": _rank(borrowers, "loan_count", reverse=False),
        "highest_owed": _rank(known_borrower_balances, "principal"),
        "lowest_owed": _rank(known_borrower_balances, "principal", reverse=False),
        "largest_original": _rank(loan_rows, "original_principal"),
        "largest_current": _rank(known_current, "principal"),
        "largest_collateral": _rank(known_collateral, "collateral_value"),
        "highest_exposure": _rank(known_collateral, "exposure"),
        "highest_ltv": _rank(known_collateral, "ltv"),
        "unavailable_balance_count": len(loan_rows) - len(known_current),
        "unavailable_coverage_count": len(loan_rows) - len(known_collateral),
        "active_loan_count": len(loan_rows),
    }
