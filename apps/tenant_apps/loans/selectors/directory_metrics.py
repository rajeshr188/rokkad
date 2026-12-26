"""Read-only ranking for loan values that cannot be sorted by entry fields."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from itertools import batched

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db.models import Case, F, Prefetch, Q, Value, When, prefetch_related_objects

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.services.current_state_payoff import (
    suggest_current_state_interest,
)
from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_verifications,
)
from .accrual_evidence import load_pawn_accrual_evidence
from .assessment_evidence import usable_coverage_assessment, with_assessment_amounts
from .risk_portfolio import current_snapshot_filter
from .rate_impact import live_directory_ratios
from .servicing_contract import get_servicing_position

METRICS = {
    "outstanding": "Principal left",
    "interest": "Interest to date",
    "ltv": "LTV",
}
UNAVAILABLE = (ObjectDoesNotExist, ValidationError, ValueError, InvalidOperation)


def sql_metric(loans, key, today, workspace_id):
    """Keep direct balance ordering in PostgreSQL."""
    if key in ("outstanding", "total", "recorded_interest"):
        accepted = Q(
            current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            current_balance__workspace_id=workspace_id,
        )
        if not loans.filter(state="ACTIVE").exclude(accepted).exists():
            amount = F("current_balance__principal_outstanding")
            if key == "recorded_interest":
                accepted &= Q(current_balance__interest_review_required=False)
                amount = F("current_balance__interest_outstanding")
            if key == "total":
                accepted &= Q(current_balance__interest_review_required=False)
                amount = (
                    amount
                    + F("current_balance__interest_outstanding")
                    + F("current_balance__fees_outstanding")
                )
            return loans, Case(
                When(
                    accepted,
                    state="ACTIVE",
                    current_balance__position_date__lte=today,
                    then=amount,
                )
            )
    return loans, None


def directory_ltvs(loans, *, today, workspace_id):
    """One ranking precision for live metal, compatibility evidence and export."""
    ratios, compatibility = live_directory_ratios(
        loans, workspace_id=workspace_id, today=today
    )
    if compatibility:
        held = (
            unresolved_verifications()
            .filter(workspace_id=workspace_id, collateral_item__loan_id__isnull=False)
            .values("collateral_item__loan_id")
        )
        saved = PawnLoan.objects.filter(
            workspace_id=workspace_id,
            pk__in=compatibility,
            state="ACTIVE",
            risk_snapshot__workspace_id=workspace_id,
        ).alias(assessment_status=Value("CURRENT"))
        valid = (
            with_assessment_amounts(saved)
            .filter(
                current_snapshot_filter(today, "risk_snapshot__"),
                usable_coverage_assessment(),
            )
            .exclude(pk__in=held)
        )
        for pk, borrower, ratio in valid.values_list(
            "pk", "borrower_id", "risk_snapshot__ltv_ratio"
        ):
            ratios[pk] = (borrower, ratio)
    return {
        pk: (
            borrower,
            (
                ratio.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
                if ratio is not None
                else None
            ),
        )
        for pk, (borrower, ratio) in ratios.items()
    }


def _amounts(loans, key, today, workspace_id):
    loans = list(loans.select_related("current_balance"))
    accepted = []
    legacy = []
    for loan in loans:
        balance = PawnLoanCurrentBalance.accepted_for(loan)
        if balance is None:
            legacy.append(loan)
        elif balance.workspace_id == workspace_id and balance.position_date <= today:
            if key == "outstanding":
                yield loan.pk, balance.principal_outstanding
            elif not balance.interest_review_required:
                if key == "total":
                    yield loan.pk, balance.total_due
                elif key == "recorded_interest":
                    yield loan.pk, balance.interest_outstanding
                else:
                    accepted.append(loan)

    if accepted:
        prefetch_related_objects(
            accepted,
            Prefetch(
                "collateral_items",
                queryset=PawnCollateralItem.objects.filter(workspace_id=workspace_id)
                .only("loan_id", "allocated_principal", "monthly_interest_rate")
                .order_by("pk"),
                to_attr="_directory_interest_items",
            ),
            Prefetch(
                "change_log",
                queryset=LoanChangeLog.objects.filter(
                    workspace_id=workspace_id,
                    event_kind__in=[
                        "CURRENT_STATE_ORIGINATED",
                        "CURRENT_STATE_CORRECTED",
                        "CURRENT_STATE_ACTIVATED",
                    ],
                ).only("loan_id", "event_kind", "metadata"),
                to_attr="_directory_balance_changes",
            ),
        )
        for loan in accepted:
            balance = loan.current_balance
            try:
                extra = suggest_current_state_interest(loan, balance, payoff_date=today)
            except UNAVAILABLE:
                continue
            yield loan.pk, balance.interest_outstanding + extra

    if not legacy:
        return
    if key in ("outstanding", "total", "recorded_interest"):
        from .portfolio_analysis import iter_recorded_portfolio_balances

        prefetch_related_objects(legacy, "loan_events", "policy_snapshot")
        for loan, value in iter_recorded_portfolio_balances(
            legacy, as_of_date=today, read_current=False
        ):
            if value is not None:
                yield loan.pk, {
                    "total": value.total,
                    "recorded_interest": value.interest,
                    "outstanding": value.principal,
                }[key]
        return
    try:
        evidence = load_pawn_accrual_evidence(legacy)
    except UNAVAILABLE:
        evidence = {}
    for loan in legacy:
        try:
            balance = get_servicing_position(
                loan, as_of_date=today, _accrual_evidence=evidence.get(loan.pk)
            ).balance
        except UNAVAILABLE:
            continue
        yield loan.pk, balance.interest_outstanding


BORROWER_ORDERS = {
    "total": "Total outstanding",
    "recorded_interest": "Interest outstanding",
    "outstanding": "Principal left",
    "interest": "Interest to date",
    "ltv": "Highest loan LTV",
    "active": "Active loans",
    "overdue": "Overdue loans",
    "longest": "Longest overdue",
    "earliest": "Oldest active loan",
}


def borrower_ranking(parties, *, workspace_id, key, maturities=None):
    """Return only the selected measure and active count, never partial debt totals."""
    from django.db.models import Count, Min, Sum
    from django.utils import timezone
    from apps.tenant_apps.loans.models import current_tenant_workspace_id

    if workspace_id is None or current_tenant_workspace_id() != workspace_id:
        raise ValueError("Borrower rankings require the active Workspace.")
    if key in ("overdue", "longest"):
        from .borrower_maturity import borrower_maturities

        if maturities is None:
            maturities = borrower_maturities(
                workspace_id, parties.order_by().values("pk")
            )
        return {
            pk: (summary.active, None if summary.unknown else getattr(summary, key))
            for pk, summary in maturities.items()
        }
    today = timezone.localdate()
    loans = PawnLoan.objects.filter(
        workspace_id=workspace_id,
        state="ACTIVE",
        borrower_id__in=parties.order_by().values("pk"),
    ).order_by()
    if key == "ltv":
        result = {}
        ratios = directory_ltvs(loans, today=today, workspace_id=workspace_id)
        for borrower, ratio in ratios.values():
            count, highest = result.get(borrower, (0, ratio))
            result[borrower] = (
                count + 1,
                (
                    max(highest, ratio)
                    if highest is not None and ratio is not None
                    else None
                ),
            )
        return result
    grouped = loans.values("borrower_id").annotate(n=Count("pk"))
    if key in ("active", "earliest"):
        rows = grouped.annotate(first=Min("loan_date"))
        return {
            r["borrower_id"]: (r["n"], r["n"] if key == "active" else r["first"])
            for r in rows
        }
    loans, metric = sql_metric(loans, key, today, workspace_id)
    if metric is not None:
        rows = loans.values("borrower_id").annotate(
            n=Count("pk"),
            known=Count(metric),
            amount=Sum(metric),
        )
        return {
            r["borrower_id"]: (r["n"], r["amount"] if r["known"] == r["n"] else None)
            for r in rows
        }

    result = {}
    for batch in batched(
        loans.values_list("pk", "borrower_id").iterator(chunk_size=250), 250
    ):
        subset = PawnLoan.objects.filter(
            workspace_id=workspace_id, state="ACTIVE", pk__in=[pk for pk, _ in batch]
        )
        values = dict(_amounts(subset, key, today, workspace_id))
        for pk, borrower in batch:
            n, total = result.get(borrower, (0, 0))
            value = values.get(pk)
            result[borrower] = (
                n + 1,
                total + value if value is not None and total is not None else None,
            )
    return result


def ranked_references(references, *, loans, workspace_id, key, descending, today):
    # Retain scalar keys only. Equal values keep the stable date/identity order.
    rows = list(references.iterator(chunk_size=500))
    active = (row for row in rows if row["directory_rank"] == 0)
    if key == "ltv":
        ratios = directory_ltvs(loans, today=today, workspace_id=workspace_id)
        for row in active:
            row["metric"] = ratios.get(row["directory_pk"], (None, None))[1]
    else:
        for batch in batched(active, 250):
            subset = PawnLoan.objects.filter(
                workspace_id=workspace_id,
                state="ACTIVE",
                pk__in=[row["directory_pk"] for row in batch],
            ).order_by()
            values = dict(_amounts(subset, key, today, workspace_id))
            for row in batch:
                row["metric"] = values.get(row["directory_pk"])
    rows.sort(
        key=lambda r: (
            r.get("metric") is None,
            (
                -r["metric"]
                if descending and r.get("metric") is not None
                else r.get("metric")
            ),
        )
    )
    return rows
