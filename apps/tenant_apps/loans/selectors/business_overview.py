"""Workspace business metrics from accepted balances and historical event evidence."""

from decimal import Decimal, InvalidOperation

from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from apps.tenant_apps.party.facade import party_detail_queryset
from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanEvent,
    current_tenant_workspace_id,
)
from .balances import (
    PawnLoanBalanceSelectorError,
    calculate_pawn_loan_balance,
    _optional_policy_snapshot,
)
from .dashboard_health import get_dashboard_health_summary
from .khata_summary import portfolio_summary
from .owner_reports import get_current_counter_cash
from apps.tenant_apps.loans.models import KhataAccount

ZERO = Decimal("0")
BALANCE_BATCH_SIZE = 250


def get_business_overview(*, workspace, activity_start=None, activity_end=None):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Business overview requires the matching Workspace context.")
    today = timezone.localdate()
    if activity_start is not None or activity_end is not None:
        if (
            not activity_start
            or not activity_end
            or not activity_start <= activity_end <= today
        ):
            raise ValueError("Invalid activity dates.")
        if (activity_end - activity_start).days >= 366:
            raise ValueError("Activity is limited to 366 days.")

    loans = PawnLoan.objects.filter(workspace_id=workspace.pk)
    active = loans.filter(state="ACTIVE")
    khata = portfolio_summary(workspace=workspace, include_rows=False)
    # Count customer-role profiles and actual borrowers, including archived history.
    # A supplier without a customer role or loan is not a customer.
    customers = (
        party_detail_queryset()
        .filter(workspace_id=workspace.pk)
        .filter(
            Q(roles__role_type__key="CUSTOMER", roles__status="ACTIVE")
            | Q(pk__in=loans.values("borrower_id"))
            | Q(
                pk__in=KhataAccount.objects.filter(workspace=workspace).values(
                    "borrower_id"
                )
            )
        )
        .values("pk")
        .distinct()
        .count()
    )
    counts = active.aggregate(
        active_loans=Count("pk"), active_borrowers=Count("borrower_id", distinct=True)
    )
    if khata["account_count"]:
        counts["active_borrowers"] = len(
            set(active.values_list("borrower_id", flat=True)) | khata["borrower_ids"]
        )
        counts["active_loans"] += khata["active_count"]

    principal = interest = ZERO
    unavailable = 0
    # Split cohorts and read accepted amounts in one statement. No policy,
    # event stream, custody objects or contractual payoff preview is required
    # to sum the two recorded fields of an accepted position.
    historical = []
    positions = active.order_by().values_list(
        "pk",
        "loan_date",
        "tenure_months",
        "current_balance__source",
        "current_balance__workspace_id",
        "current_balance__position_date",
        "current_balance__interest_review_required",
        "current_balance__principal_outstanding",
        "current_balance__interest_outstanding",
        named=True,
    )
    for row in positions.iterator(chunk_size=1000):
        if row.current_balance__source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
            historical.append(row.pk)
            continue
        if (
            row.current_balance__workspace_id != workspace.pk
            or row.current_balance__position_date > today
            or row.current_balance__interest_review_required
            or not row.loan_date
            or not row.tenure_months
            or not row.current_balance__principal_outstanding.is_finite()
            or not row.current_balance__interest_outstanding.is_finite()
        ):
            unavailable += 1
            continue
        principal += row.current_balance__principal_outstanding
        interest += row.current_balance__interest_outstanding

    events = PawnLoanEvent.objects.filter(workspace_id=workspace.pk)
    rows = (
        active.filter(pk__in=historical)
        .select_related("policy_snapshot")
        .prefetch_related(
            Prefetch(
                "loan_events",
                queryset=events.only(
                    "pk",
                    "workspace_id",
                    "loan_id",
                    "event_kind",
                    "effective_date",
                    "payload",
                    "created_by_id",
                ),
            )
        )
        .order_by("pk")
    )
    for loan in rows.iterator(chunk_size=BALANCE_BATCH_SIZE):
        try:
            # Opening corrections consult this same relation cache. Retain all
            # source events there, but fold/check only today's financial rows.
            # A separate to_attr caused one correction query per imported loan.
            dated_events = tuple(
                event
                for event in loan.loan_events.all()
                if event.effective_date <= today
            )
            for event in dated_events:
                if not isinstance(event.payload, dict) or not isinstance(
                    event.payload.get("values", {}), dict
                ):
                    raise PawnLoanBalanceSelectorError("Malformed event evidence.")
                if event.event_kind == "REVERSAL" and not isinstance(
                    event.payload.get("reversal"), dict
                ):
                    raise PawnLoanBalanceSelectorError("Malformed reversal evidence.")
            balance = calculate_pawn_loan_balance(
                loan,
                events=dated_events,
                collateral_items=(),
                policy_snapshot=_optional_policy_snapshot(loan),
                as_of_date=today,
                pending_delivery_blocks=False,
            )
            if (
                balance.principal_disbursed
                + balance.principal_capitalized
                + balance.opening_principal
                <= ZERO
            ):
                raise PawnLoanBalanceSelectorError(
                    "Active loan has no opening balance."
                )
            if (
                not balance.principal_outstanding.is_finite()
                or not balance.interest_outstanding.is_finite()
            ):
                raise PawnLoanBalanceSelectorError("Non-finite recorded balance.")
            principal += balance.principal_outstanding
            interest += balance.interest_outstanding
        except PawnLoanBalanceSelectorError, ValueError, InvalidOperation, TypeError:
            unavailable += 1

    result = dict(
        as_of_date=today,
        total_customers=customers,
        **counts,
        principal_outstanding=(
            principal + (khata["principal"] or ZERO)
            if not unavailable and not khata["unavailable"]
            else None
        ),
        interest_outstanding=interest if not unavailable else None,
        unavailable_balance_count=unavailable + khata["unavailable"],
        activity=None,
        khata=khata,
    )
    if activity_start is not None:
        result["activity"] = _period_activity(
            loans, workspace.pk, activity_start, activity_end, today
        )
    result["health"] = get_dashboard_health_summary(workspace=workspace)
    return result


def _period_activity(loans, workspace_id, start, end, today):
    current = get_current_counter_cash(loans=loans, start=start, end=end)
    activity = _activity(workspace_id, start, end, today, current)
    activity["receipts"] = _receipt_activity(
        workspace_id, start, end, today, current["receipts"]
    )
    return activity


def _activity(workspace_id, start, end, today, current):
    # Reversed issues are excluded using today's knowledge even when the reversal
    # falls outside the selected issue period. Closed loans remain historical issues.
    reversals = PawnLoanEvent.objects.filter(
        workspace_id=workspace_id,
        reversal_of_id=OuterRef("pk"),
        effective_date__lte=today,
    )
    openings = PawnLoanEvent.objects.filter(
        workspace_id=workspace_id,
        effective_date__range=(start, end),
        event_kind__in=("DISBURSAL", "RENEWAL_OPENING"),
    ).filter(~Exists(reversals))
    counts = openings.aggregate(
        new_loans=Count("pk", filter=Q(event_kind="DISBURSAL")),
        renewals=Count("pk", filter=Q(event_kind="RENEWAL_OPENING")),
    )
    counts["new_loans"] += current["new_loans"]
    counts["renewals"] += current["renewals"]
    cash = current["new_loan_cash"]
    unavailable = current["unavailable_cash_count"]
    for payload in (
        openings.filter(event_kind="DISBURSAL")
        .values_list("payload", flat=True)
        .iterator(chunk_size=1000)
    ):
        try:
            values = payload["values"]
            if not isinstance(values, dict):
                raise ValueError("Malformed disbursal cash evidence.")
            # Legacy principal-only disbursals have no deductions in their contract.
            amount = Decimal(str(values.get("net_cash", values["principal"])))
            principal = Decimal(str(values["principal"]))
            if (
                not amount.is_finite()
                or not principal.is_finite()
                or not ZERO < amount <= principal
            ):
                raise ValueError("Invalid disbursal cash evidence.")
            cash += amount
        except KeyError, TypeError, ValueError, InvalidOperation:
            unavailable += 1
    days = (end - start).days + 1
    return dict(
        start=start,
        end=end,
        calendar_days=days,
        **counts,
        average_per_day=Decimal(counts["new_loans"]) / Decimal(days),
        new_loan_cash=cash if not unavailable else None,
        unavailable_cash_count=unavailable,
    )


def _receipt_activity(workspace_id, start, end, today, current):
    """Actual-date repayment/release receipts with existing reversal/component rules."""
    reversals = PawnLoanEvent.objects.filter(
        workspace_id=workspace_id,
        reversal_of_id=OuterRef("pk"),
        effective_date__lte=today,
    )
    receipts = PawnLoanEvent.objects.filter(
        workspace_id=workspace_id,
        effective_date__range=(start, end),
        event_kind__in=("REPAYMENT", "RELEASE_RECEIPT"),
    ).filter(~Exists(reversals))
    principal, interest, fees = (
        current[key] for key in ("principal", "interest", "fees")
    )
    count = current["receipts_count"]
    unavailable = current["unavailable_receipts"]
    for payload in receipts.values_list("payload", flat=True).iterator(chunk_size=250):
        count += 1
        try:
            values = payload["values"]
            amounts = tuple(
                Decimal(str(values[key])) for key in ("principal", "interest")
            ) + (Decimal(str(values.get("fees", "0"))),)
            if any(not amount.is_finite() or amount < ZERO for amount in amounts):
                raise ValueError("Invalid receipt components")
            received = payload.get("repayment", {}).get("amount_received")
            if received is not None and Decimal(str(received)) != sum(amounts, ZERO):
                raise ValueError("Receipt amount does not reconcile")
            principal += amounts[0]
            interest += amounts[1]
            fees += amounts[2]
        except KeyError, TypeError, ValueError, InvalidOperation, AttributeError:
            unavailable += 1
    return dict(
        receipts_count=count,
        unavailable_receipts=unavailable,
        principal=None if unavailable else principal,
        interest=None if unavailable else interest,
        fees=None if unavailable else fees,
        total=None if unavailable else principal + interest + fees,
    )


def get_daily_counter_activity(*, workspace, as_of_date=None):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Daily activity requires the matching Workspace context.")
    today = timezone.localdate()
    day = as_of_date or today
    if day > today:
        raise ValueError("Daily activity cannot include future dates.")
    loans = PawnLoan.objects.filter(workspace_id=workspace.pk)
    issues = _period_activity(loans, workspace.pk, day, day, today)
    return dict(
        as_of_date=day,
        new_loans=issues["new_loans"],
        proceeds=issues["new_loan_cash"],
        unavailable_proceeds=issues["unavailable_cash_count"],
        **issues["receipts"],
    )
