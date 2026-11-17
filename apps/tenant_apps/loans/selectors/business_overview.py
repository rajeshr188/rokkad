"""Workspace business metrics from canonical records, without risk recalculation."""

from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from apps.tenant_apps.party.facade import party_detail_queryset
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanEvent,
    current_tenant_workspace_id,
)
from .assessment_evidence import snapshot_coverage_usable
from .risk_portfolio import snapshot_is_current
from .balances import (
    PawnLoanBalanceSelectorError,
    calculate_pawn_loan_balance,
    _optional_policy_snapshot,
)
from .dashboard_health import get_dashboard_health_summary
from .khata_summary import portfolio_summary
from apps.tenant_apps.loans.models import KhataAccount

ZERO = Decimal("0")
BALANCE_BATCH_SIZE = 250


def _metal_bucket(loan):
    metals = {item.metal for item in loan.collateral_items.all()}
    if not metals:
        return "UNSPECIFIED", "Unspecified"
    if len(metals) > 1:
        return "MIXED", "Mixed metals"
    metal = metals.pop()
    return metal, metal.title()


def _finish_metal_summary(groups):
    rows = []
    for key in sorted(groups, key=lambda value: (value in {"MIXED", "UNSPECIFIED"}, value)):
        group = groups[key]
        coverage_complete = group["coverage_count"] == group["loan_count"]
        collateral = group["collateral_value"] if coverage_complete else None
        exposure = group["ltv_exposure"] if coverage_complete else None
        rows.append(
            {
                "metal": key,
                "label": group["label"],
                "loan_count": group["loan_count"],
                "principal_outstanding": (
                    group["principal_outstanding"]
                    if group["principal_complete"]
                    else None
                ),
                "collateral_value": collateral,
                # Weighted portfolio LTV is additive and does not let a tiny loan
                # count as much as a large one. It uses the same economic exposure
                # as each saved current assessment, not principal outstanding.
                "average_ltv": (
                    exposure / collateral
                    if collateral is not None and collateral > ZERO
                    else None
                ),
                "coverage_count": group["coverage_count"],
                "coverage_complete": coverage_complete,
            }
        )
    return rows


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
    events = PawnLoanEvent.objects.filter(workspace_id=workspace.pk)
    # Share the repayment/reversal fold, batch database reads, and bound retained
    # models to one batch. No schedule, appraisal, price or health calculation.
    rows = (
        active.select_related("policy_snapshot", "risk_snapshot")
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
            ),
            Prefetch(
                "collateral_items",
                queryset=PawnCollateralItem.objects.filter(
                    workspace_id=workspace.pk
                ).only("pk", "loan_id", "metal"),
            ),
        )
        .order_by("pk")
    )
    metal_groups = {}
    for loan in rows.iterator(chunk_size=BALANCE_BATCH_SIZE):
        metal, metal_label = _metal_bucket(loan)
        group = metal_groups.setdefault(
            metal,
            dict(
                label=metal_label,
                loan_count=0,
                principal_outstanding=ZERO,
                principal_complete=True,
                collateral_value=ZERO,
                ltv_exposure=ZERO,
                coverage_count=0,
            ),
        )
        group["loan_count"] += 1
        snapshot = getattr(loan, "risk_snapshot", None)
        if (
            snapshot is not None
            and snapshot_is_current(snapshot, today)
            and snapshot_coverage_usable(snapshot)
        ):
            group["coverage_count"] += 1
            group["collateral_value"] += snapshot.collateral_value
            group["ltv_exposure"] += snapshot.exposure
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
            group["principal_outstanding"] += balance.principal_outstanding
        except PawnLoanBalanceSelectorError, ValueError, InvalidOperation, TypeError:
            unavailable += 1
            group["principal_complete"] = False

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
        metal_summary=_finish_metal_summary(metal_groups),
    )
    if activity_start is not None:
        weeks = [
            {
                "start": start,
                "end": min(start + timedelta(days=6), activity_end),
                "cash": ZERO,
                "receipts": ZERO,
            }
            for offset in range(0, (activity_end - activity_start).days + 1, 7)
            for start in (activity_start + timedelta(days=offset),)
        ]
        result["activity"] = _activity(
            workspace.pk, activity_start, activity_end, today, weeks=weeks
        )
        result["activity"]["receipts"] = _receipt_activity(
            workspace.pk, activity_start, activity_end, today, weeks=weeks
        )
        result["activity"]["weeks"] = weeks
        result["activity"]["weekly_max"] = max(
            (row[key] or ZERO for row in weeks for key in ("cash", "receipts")),
            default=ZERO,
        )
    result["health"] = get_dashboard_health_summary(workspace=workspace)
    result["metal_chart_max"] = max(
        (row["principal_outstanding"] or ZERO for row in result["metal_summary"]),
        default=ZERO,
    )
    health = result["health"]
    result["overdue_bands"] = [
        {"label": label, "work": work, "count": health[key]}
        for label, work, key in (
            ("1–29 days", "dpd1", "dpd_1_29"),
            ("30–59 days", "dpd30", "dpd_30_59"),
            ("60–89 days", "dpd60", "dpd_60_89"),
            ("90+ days", "dpd90", "dpd_90_plus"),
        )
    ]
    result["overdue_chart_max"] = max(row["count"] for row in result["overdue_bands"])
    result["known_overdue_count"] = sum(row["count"] for row in result["overdue_bands"])
    return result


def _add_week_amount(weeks, start, effective_date, key, amount):
    if weeks is None:
        return
    row = weeks[(effective_date - start).days // 7]
    if row[key] is not None:
        row[key] = None if amount is None else row[key] + amount


def _activity(workspace_id, start, end, today, *, weeks=None):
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
    cash = ZERO
    unavailable = 0
    for effective_date, payload in (
        openings.filter(event_kind="DISBURSAL")
        .values_list("effective_date", "payload")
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
            amount = None
        _add_week_amount(weeks, start, effective_date, "cash", amount)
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


def _receipt_activity(workspace_id, start, end, today, *, weeks=None):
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
    principal = interest = fees = ZERO
    count = unavailable = 0
    for effective_date, payload in receipts.values_list(
        "effective_date", "payload"
    ).iterator(chunk_size=250):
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
            total = sum(amounts, ZERO)
        except KeyError, TypeError, ValueError, InvalidOperation, AttributeError:
            unavailable += 1
            total = None
        _add_week_amount(weeks, start, effective_date, "receipts", total)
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
    receipts = _receipt_activity(workspace.pk, day, day, today)
    issues = _activity(workspace.pk, day, day, today)
    return dict(
        as_of_date=day,
        new_loans=issues["new_loans"],
        proceeds=issues["new_loan_cash"],
        unavailable_proceeds=issues["unavailable_cash_count"],
        **receipts,
    )
