"""Owner decision reports over canonical Loans evidence, without financial writes."""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.paginator import Paginator
from django.db.models import Exists, F, Max, OuterRef, Q, Subquery, Sum, TextField
from django.db.models.fields.json import KeyTextTransform, KeyTransform
from django.db.models.functions import Cast, Coalesce
from django.utils import timezone

from apps.tenant_apps.loans.domain.ltv import calculate_ltv
from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    PawnLoan,
    PawnCollateralCustodyEvent,
    PawnLoanCurrentBalance,
    PawnLoanEvent,
    LoanChangeLog,
    PawnLoanAuction,
    PawnLoanApprovalSnapshot,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanRenewal,
    current_tenant_workspace_id,
)
from .balances import (
    prepare_pawn_balance_inputs,
    _optional_policy_snapshot,
)
from .loan_cash import (
    CASH_KINDS,
    LoanCash,
    current_auction_remittance_cash,
    current_auction_surplus_cash,
    confirmed_payout_cash,
    current_payout_cash,
    current_renewal_cash,
    event_cash,
)
from .loan_summary import ACCEPTED_MONTHS_BASIS, get_loan_summary, MONTHS_BASIS
from .assessment_evidence import snapshot_coverage_usable
from .portfolio_analysis import iter_recorded_portfolio_balances
from .risk_portfolio import snapshot_is_current
from .rate_impact import projected_positions
from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_verifications,
)

ZERO = Decimal("0")
BATCH_SIZE = 100
AGEING_EXPORT_LIMIT = 1000
DETAIL_EXPORT_LIMIT = 10000
OWNER_REPORT_SECTIONS = (
    ("monthly_business", "Monthly business statement"),
    ("interest_ageing", "Interest collection and ageing"),
    ("cash_daybook", "Loan cash daybook"),
    ("collateral_exposure", "Collateral coverage and exposure"),
    ("borrower_concentration", "Borrower concentration"),
    ("upcoming_maturities", "Upcoming maturities"),
    ("owner_exceptions", "Exceptions for owner review"),
)
CASH_FIELDS = (
    "received",
    "paid",
    "principal",
    "interest",
    "fees",
    "withheld_interest",
    "withheld_fees",
)
PERIOD_RECONCILIATION = (
    (
        "advance_principal",
        "Known original principal backed by a confirmed payout (INR)",
    ),
    ("principal", "Known principal received (INR)"),
    ("interest", "Known interest received (INR)"),
    ("renewal_paid", "Known cash paid at renewal (INR)"),
    ("renewal_received", "Known cash received at renewal (INR)"),
)
CURRENT_CASH_WARNING = (
    "Current-state loan activity falls in this period. Some sources still need "
    "cash reconciliation. Use the agreements, settlement records and the reconciled "
    "cashbook for complete amounts."
)
DAILY_ACTIVITY_SECTION = ("daily", "Daily activity")


def _result(
    section, columns, rows, *, scope, totals=(), warnings=(), page_obj=None, details=()
):
    return dict(
        title=dict((*OWNER_REPORT_SECTIONS, DAILY_ACTIVITY_SECTION))[section],
        columns=columns,
        rows=rows,
        totals=totals,
        scope=scope,
        warnings=tuple(warnings),
        page_obj=page_obj,
        details=details,
    )


def _row(cells, loan=None, *, party_id=None):
    return dict(
        cells=tuple(cells), loan_id=loan.pk if loan else None, party_id=party_id
    )


def _loans(workspace_id, license_id, series_id, query):
    loans = PawnLoan.objects.filter(workspace_id=workspace_id)
    if license_id:
        loans = loans.filter(license_id=license_id)
    if series_id:
        loans = loans.filter(series_id=series_id)
    if query:
        loans = loans.filter(
            Q(loan_number__icontains=query)
            | Q(borrower__display_name__icontains=query)
            | Q(borrower__party_code__icontains=query)
        )
    return (
        loans.select_related(
            "borrower", "policy_snapshot", "historical_import__archive_evidence"
        )
        .prefetch_related("loan_events")
        .order_by("pk")
    )


def _events(loans, start, end):
    return (
        PawnLoanEvent.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=loans.values("pk"),
            effective_date__range=(start, end),
        )
        .select_related("loan__borrower", "created_by", "reversal_of")
        .prefetch_related("reversed_by_event")
        .order_by("effective_date", "pk")
    )


def _balance(inputs, on):
    try:
        value = inputs.balance(as_of_date=on)
        if not value.principal_outstanding.is_finite():
            raise ValueError("Non-finite principal")
        return value
    except ValueError, InvalidOperation, TypeError, KeyError:
        return None


def get_owner_report(
    *,
    section,
    as_of_date,
    start_date=None,
    license_id=None,
    series_id=None,
    query="",
    horizon=30,
    page=1,
    export=False,
    monthly_cutoff=None,
):
    workspace_id = current_tenant_workspace_id()
    today = timezone.localdate()
    if (
        workspace_id is None
        or type(as_of_date) is not date
        or as_of_date > today
        or as_of_date.year < 2
    ):
        raise ValueError(
            "Owner reports require an active Workspace and a report date through today."
        )
    if section != "daily" and section not in dict(OWNER_REPORT_SECTIONS):
        raise ValueError("Unknown owner report.")
    if type(horizon) is not int or horizon not in (7, 30, 60):
        raise ValueError("Choose a maturity horizon of 7, 30 or 60 days.")
    start = (
        as_of_date if section == "daily" else start_date or as_of_date.replace(day=1)
    )
    if (
        type(start) is not date
        or not start <= as_of_date
        or (as_of_date - start).days > 365
    ):
        raise ValueError("Choose a valid date range of at most 366 days.")
    if section == "collateral_exposure" and as_of_date != today:
        raise ValueError("Collateral exposure is available only for today.")
    loans = _loans(workspace_id, license_id, series_id, query)
    if section == "monthly_business":
        cutoff = monthly_cutoff or min(_month_end(as_of_date), today)
        if type(cutoff) is not date or not as_of_date.replace(
            day=1
        ) <= cutoff <= _month_end(as_of_date):
            raise ValueError("Choose a valid monthly statement cutoff.")
        return _monthly(loans, as_of_date, cutoff=cutoff)
    if section in {"cash_daybook", "daily"}:
        return _daybook(
            loans, start, as_of_date, page, export, daily=section == "daily"
        )
    if section == "interest_ageing":
        return _ageing(loans, as_of_date, page, export)
    if section == "collateral_exposure":
        return _coverage(loans, as_of_date, page, export)
    if section == "owner_exceptions":
        return _exceptions(loans, start, as_of_date, page, export)
    return _principal_reports(loans, section, as_of_date, horizon, page, export)


def _paged(values, page, export, limit=DETAIL_EXPORT_LIMIT):
    if export:
        count = len(values) if isinstance(values, list) else values.count()
        if count > limit:
            raise ValueError(
                f"This download exceeds {limit:,} rows. Narrow the licence, series, search or date range."
            )
        return values, None
    result = Paginator(values, 50).get_page(page)
    return result.object_list, result


def _cash_totals(
    events,
    payment_rows=(),
    releases=(),
    payouts=(),
    renewals=(),
    auction_remittances=(),
    auction_surplus=(),
    *,
    daybook_sources=None,
    include_recorded_date=False,
):
    fields = (*CASH_FIELDS, "advance_principal", "renewal_paid", "renewal_received")
    totals = dict.fromkeys(fields, ZERO)
    missing = dict.fromkeys(fields, 0)
    counts = dict(new_loans=0, closures=0, renewals=0, openings=0)
    unconfirmed_payout = False

    def accumulate(field, amount):
        if amount is None:
            missing[field] += 1
        else:
            totals[field] += amount

    def add(cash, kind=None):
        for field in CASH_FIELDS:
            accumulate(field, getattr(cash, field))
        if kind == "DISBURSAL":
            components = (cash.paid, cash.withheld_interest, cash.withheld_fees)
            accumulate(
                "advance_principal",
                None if None in components else sum(components, ZERO),
            )
        elif kind == "RENEWAL_SETTLEMENT":
            accumulate("renewal_paid", cash.paid)
            accumulate("renewal_received", cash.received)

    def append(loan, day, label, cash, order, pk, recorded_at):
        row = _daybook_row(loan, day, label, cash)
        if include_recorded_date:
            recorded = timezone.localdate(recorded_at) if recorded_at else None
            cells = row["cells"]
            row["cells"] = (*cells[:2], recorded, *cells[2:])
        daybook_sources.append((day, order, pk, row))

    for origin in payouts:
        cash = current_payout_cash(origin)
        add(cash, "DISBURSAL")
        if not origin.issuance_cancelled:
            if cash.paid is None:
                unconfirmed_payout = True
            else:
                counts["new_loans"] += 1
        if daybook_sources is not None:
            day = (
                date.fromisoformat(origin.payout_date)
                if origin.payout_date is not None
                else origin.loan.loan_date
            )
            label = (
                f"Cancelled issuance #{origin.pk}"
                if origin.issuance_cancelled
                else f"Loan payout #{origin.pk}"
            )
            append(origin.loan, day, label, cash, 0, origin.pk, origin.created_at)
    for payment, day, label, cash, recorded_at in payment_rows:
        add(cash)
        if daybook_sources is not None:
            append(payment.loan, day, label, cash, 1, payment.pk, recorded_at)
    for release in releases:
        corrected = getattr(release, "reversal", None)
        counts["closures"] += int(release.is_full_release and not corrected)
        if daybook_sources is not None:
            day = release.effective_date
            payment_id = release.valuation_snapshot.get("payment_id")
            note = (
                f"Settlement shown on payment receipt #{payment_id}"
                if payment_id
                else "Collateral handover; no payment at release"
            )
            if corrected:
                note = (
                    "Release recorded by mistake; no new payment or physical handover"
                )
            append(
                release.loan,
                day,
                f"Collateral release {release.release_number}",
                LoanCash(note=note),
                2,
                release.pk,
                release.created_at,
            )
    for renewal in renewals:
        if renewal.source_in_scope:
            counts["renewals"] += 1
            cash = current_renewal_cash(renewal)
            add(cash, "RENEWAL_SETTLEMENT")
            loan = renewal.source_loan
        else:
            cash = LoanCash(
                note=f"Successor opened by renewal; cash is recorded on source loan {renewal.source_loan.loan_number}"
            )
            loan = renewal.successor_loan
        if daybook_sources is not None:
            day = renewal.renewal_date
            label = f"Renewal {renewal.renewal_number}"
            append(loan, day, label, cash, 3, renewal.pk, renewal.created_at)
    for event in events:
        cash = event_cash(event)
        add(cash, event.event_kind)
        if daybook_sources is not None:
            day = event.effective_date
            label = f"{event.get_event_kind_display()} #{event.pk}"
            append(event.loan, day, label, cash, 0, event.pk, event.created_at)
        if not getattr(event, "reversed_by_event", None):
            key = {
                "DISBURSAL": "new_loans",
                "RELEASE_RECEIPT": "closures",
                "RENEWAL_SETTLEMENT": "renewals",
                "MIGRATION_OPENING": "openings",
            }.get(event.event_kind)
            if key and (
                key != "closures"
                or event.payload.get("release", {}).get("is_full_release")
            ):
                counts[key] += 1
    for auction in auction_remittances:
        cash = current_auction_remittance_cash(auction)
        add(cash)
        if daybook_sources is not None:
            day = date.fromisoformat(auction.receipt_date)
            label = f"Auction remittance {auction.auction_number}"
            append(
                auction.loan,
                day,
                label,
                cash,
                4,
                auction.pk,
                getattr(auction, "receipt_recorded_at", None),
            )
    for entry in auction_surplus:
        cash = current_auction_surplus_cash(entry.metadata)
        add(cash)
        if daybook_sources is not None:
            day = date.fromisoformat(entry.metadata["occurred_on"])
            label = f"Auction surplus {entry.metadata['auction_number']}"
            append(entry.loan, day, label, cash, 5, entry.pk, entry.created_at)
    if unconfirmed_payout:
        counts["new_loans"] = None
    return totals, missing, counts


def _current_payouts(loans, start, end):
    from apps.tenant_apps.loans.services.current_state_cancellation import (
        issuance_cancellations,
    )

    return (
        LoanChangeLog.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=loans.values("pk"),
            event_kind="CURRENT_STATE_ORIGINATED",
        )
        .exclude(loan__origin_renewal__is_current_state=True)
        .annotate(
            payout_date=KeyTextTransform("date", KeyTransform("payout", "metadata")),
            issuance_cancelled=Exists(
                issuance_cancellations().filter(loan_id=OuterRef("loan_id"))
            ),
        )
        .filter(
            Q(payout_date__range=(start.isoformat(), end.isoformat()))
            | Q(payout_date__isnull=True, loan__loan_date__range=(start, end))
        )
        .select_related("loan__borrower")
    )


def _auction_receipt_date():
    return Coalesce(
        KeyTextTransform("received_on", "current_state_remittance"),
        KeyTextTransform(
            "received_on", KeyTransform("receipt_at_sale_entry", "current_state_sale")
        ),
    )


def _current_payments(loans, start, end):
    workspace_id = current_tenant_workspace_id()
    loan_ids = loans.values("pk")
    window = (start, end)
    # An auction's remittance can include more than the amount applied to debt.
    # Its linked payment is evidence of that allocation, not a second receipt.
    auction_payment = (
        PawnLoanAuction.objects.filter(
            workspace_id=workspace_id, loan_id=OuterRef("loan_id")
        )
        .alias(
            sale_payment_id=KeyTextTransform("payment_id", "current_state_sale"),
            remittance_payment_id=KeyTextTransform(
                "payment_id", "current_state_remittance"
            ),
            receipt_date=_auction_receipt_date(),
        )
        .filter(
            Q(sale_payment_id=Cast(OuterRef("pk"), TextField()))
            | Q(remittance_payment_id=Cast(OuterRef("pk"), TextField()))
        )
    )
    false_release = (
        PawnLoanRelease.objects.filter(
            workspace_id=workspace_id,
            loan_id=OuterRef("loan_id"),
            reversal__isnull=False,
            reversal__loan_event__isnull=True,
            effective_date=OuterRef("payment_date"),
            principal_amount=OuterRef("principal_paid"),
            interest_amount=OuterRef("interest_paid"),
            fee_amount=OuterRef("fees_paid"),
        )
        .alias(
            payment_id_text=KeyTextTransform("payment_id", "valuation_snapshot"),
        )
        .filter(payment_id_text=Cast(OuterRef("pk"), TextField()))
    )
    return (
        PawnLoanPayment.objects.filter(workspace_id=workspace_id, loan_id__in=loan_ids)
        .filter(Q(payment_date__range=window) | Q(voided_at__date__range=window))
        .alias(
            from_auction=Exists(auction_payment),
            has_remittance=Exists(
                auction_payment.filter(
                    state="COMPLETED",
                    loan_event__isnull=True,
                    receipt_date=Cast(OuterRef("payment_date"), TextField()),
                )
            ),
        )
        .annotate(release_recording_error=Exists(false_release))
        .select_related("loan__borrower")
    )


def _current_auction_remittances(loans, start, end, *, include_recorded_date=False):
    workspace_id = current_tenant_workspace_id()
    linked_payment = (
        PawnLoanPayment.objects.filter(
            workspace_id=workspace_id,
            loan_id=OuterRef("loan_id"),
            status=PawnLoanPayment.Status.RECORDED,
            principal_paid=OuterRef("principal_amount"),
            interest_paid=OuterRef("interest_amount"),
            fees_paid=OuterRef("fee_amount"),
        )
        .alias(
            payment_id_text=Cast("pk", TextField()),
            date_text=Cast("payment_date", TextField()),
        )
        .filter(
            payment_id_text=OuterRef("receipt_payment_id"),
            date_text=OuterRef("receipt_date"),
        )
    )
    auctions = (
        PawnLoanAuction.objects.filter(
            workspace_id=workspace_id,
            loan_id__in=loans.values("pk"),
            state="COMPLETED",
            loan_event__isnull=True,
        )
        .alias(
            receipt_payment_id=Coalesce(
                KeyTextTransform("payment_id", "current_state_remittance"),
                KeyTextTransform("payment_id", "current_state_sale"),
            )
        )
        .annotate(
            receipt_date=_auction_receipt_date(), matches_payment=Exists(linked_payment)
        )
        .filter(receipt_date__range=(start.isoformat(), end.isoformat()))
        .select_related("loan__borrower")
    )
    if include_recorded_date:
        auctions = auctions.annotate(
            receipt_recorded_at=Subquery(linked_payment.values("recorded_at")[:1])
        )
    return auctions


def _payment_cash_rows(payments, start, end):
    for payment in payments.iterator(chunk_size=BATCH_SIZE):
        unresolved = LoanCash(
            received=None,
            paid=None,
            principal=None,
            interest=None,
            fees=None,
            note="Voided receipt; actual cash resolution is unconfirmed",
        )
        if payment.release_recording_error and payment.voided_at:
            unresolved = LoanCash(
                note="Settlement was recorded by mistake; no money was received"
            )
        if start <= payment.payment_date <= end:
            cash = (
                unresolved
                if payment.voided_at
                else LoanCash(
                    received=payment.total_paid,
                    principal=payment.principal_paid,
                    interest=payment.interest_paid,
                    fees=payment.fees_paid,
                    note="Recorded payment receipt",
                )
            )
            yield (
                payment,
                payment.payment_date,
                f"Payment receipt #{payment.pk}",
                cash,
                payment.recorded_at,
            )
        if payment.voided_at:
            void_date = timezone.localdate(payment.voided_at)
            if start <= void_date <= end:
                yield (
                    payment,
                    void_date,
                    f"Payment void #{payment.pk}",
                    unresolved,
                    payment.voided_at,
                )


def _current_releases(loans, start, end, payments):
    matching_payment = payments.alias(payment_id_text=Cast("pk", TextField())).filter(
        from_auction=False,
        status=PawnLoanPayment.Status.RECORDED,
        payment_id_text=OuterRef("settlement_payment_id"),
        loan_id=OuterRef("loan_id"),
        payment_date=OuterRef("effective_date"),
        principal_paid=OuterRef("principal_amount"),
        interest_paid=OuterRef("interest_amount"),
        fees_paid=OuterRef("fee_amount"),
    )
    return (
        PawnLoanRelease.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=loans.values("pk"),
            loan_event__isnull=True,
            effective_date__range=(start, end),
        )
        .alias(
            settlement_payment_id=KeyTextTransform("payment_id", "valuation_snapshot"),
            matches_payment=Exists(matching_payment),
        )
        .select_related("loan__borrower", "reversal")
    )


def _current_renewals(loans, start, end):
    loan_ids = loans.values("pk")
    return (
        PawnLoanRenewal.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            is_current_state=True,
            renewal_date__range=(start, end),
        )
        .filter(Q(source_loan_id__in=loan_ids) | Q(successor_loan_id__in=loan_ids))
        .annotate(source_in_scope=Exists(loans.filter(pk=OuterRef("source_loan_id"))))
        .select_related("source_loan__borrower", "successor_loan__borrower")
    )


RECONCILED_CURRENT_RELEASE = Q(
    valuation_snapshot__has_key="profile",
    valuation_snapshot__profile="current-state-release/1",
    settlement_amount=F("principal_amount") + F("interest_amount") + F("fee_amount"),
) & (
    Q(settlement_amount=0, settlement_payment_id__isnull=True)
    | Q(matches_payment=True)
    | Q(reversal__isnull=False, reversal__loan_event__isnull=True)
)


def _current_auction_surplus(loans, start, end):
    return LoanChangeLog.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id__in=loans.values("pk"),
        event_kind="AUCTION_SURPLUS_RECORDED",
        metadata__action__in=(
            "MONEY_ORDER_SENT",
            "MONEY_ORDER_PAID",
            "MONEY_ORDER_RETURNED",
            "CLAIM_PAID",
            "DEPOSITED",
        ),
        metadata__occurred_on__range=(start.isoformat(), end.isoformat()),
    ).select_related("loan__borrower")


def _current_cash_outside_report(start, end, payments, releases):
    return (
        payments.filter(from_auction=True)
        .filter(Q(has_remittance=False) | Q(voided_at__date__range=(start, end)))
        .exists()
        or releases.exclude(RECONCILED_CURRENT_RELEASE).exists()
    )


def _month_end(on):
    return min(on.replace(day=monthrange(on.year, on.month)[1]), timezone.localdate())


def get_current_counter_cash(*, loans, start, end):
    """Current-state issues and ordinary receipts using the daybook's sources."""
    payouts = _current_payouts(loans, start, end).select_related(None).only("metadata")
    new_loans = unknown_payouts = 0
    paid = ZERO
    for origin in payouts.iterator(chunk_size=BATCH_SIZE):
        if origin.issuance_cancelled:
            continue
        new_loans += 1
        cash = current_payout_cash(origin)
        if cash.paid is None:
            unknown_payouts += 1
        else:
            paid += cash.paid

    payments = _current_payments(loans, start, end)
    ordinary = (
        payments.filter(from_auction=False)
        .select_related(None)
        .only(
            "payment_date",
            "recorded_at",
            "voided_at",
            "principal_paid",
            "interest_paid",
            "fees_paid",
        )
    )
    principal = interest = fees = ZERO
    receipts = 0
    unresolved = set()
    for payment, _, _, cash, _ in _payment_cash_rows(ordinary, start, end):
        if payment.release_recording_error and payment.voided_at:
            continue
        if cash.received is None:
            unresolved.add(payment.pk)
            continue
        receipts += 1
        principal += cash.principal
        interest += cash.interest
        fees += cash.fees
    unresolved_releases = (
        _current_releases(loans, start, end, payments)
        .exclude(RECONCILED_CURRENT_RELEASE)
        .count()
    )
    return {
        "new_loans": new_loans,
        "new_loan_cash": paid,
        "unavailable_cash_count": unknown_payouts,
        "renewals": _current_renewals(loans, start, end).count(),
        "receipts": {
            "receipts_count": receipts,
            "unavailable_receipts": len(unresolved) + unresolved_releases,
            "principal": principal,
            "interest": interest,
            "fees": fees,
        },
    }


def _reconciled_current_principal(current, day, *, include_refinancing=False):
    """Use dated principal evidence only where it reconciles to the accepted row."""
    origin = LoanChangeLog.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id=OuterRef("loan_id"),
        event_kind="CURRENT_STATE_ORIGINATED",
    )
    corrections = LoanChangeLog.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id=OuterRef("loan_id"),
        event_kind="CURRENT_STATE_CORRECTED",
    ).order_by("-pk")
    eligible = current.filter(
        loan__state__in=("ACTIVE", "CLOSED"),
        loan__auctions__isnull=True,
    ).exclude(Exists(origin.order_by("pk")[1:2]))
    # Reconcile linked principal independently of the payment register.
    links = {}
    if include_refinancing:
        ids = current.values("loan_id")
        renewals = PawnLoanRenewal.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            is_current_state=True,
            top_up_amount=0,
            principal_paid=0,
            source_principal_amount=F("successor_principal_amount"),
            source_loan__state="CLOSED",
            successor_loan__loan_date=F("renewal_date"),
            successor_loan__principal_amount=F("successor_principal_amount"),
        ).filter(Q(source_loan_id__in=ids) | Q(successor_loan_id__in=ids))
        for link in renewals.iterator(chunk_size=BATCH_SIZE):
            if current_renewal_cash(link).paid is not None:
                links[link.pk] = (link.renewal_date, link.source_principal_amount)
    receipts = "loan__current_state_payments__principal_paid"
    rows = eligible.annotate(
        payout=Subquery(origin.values("metadata__payout")[:1]),
        restated=Subquery(corrections.values("metadata__after__principal_amount")[:1]),
        paid=Sum(receipts, default=ZERO),
        prior=Sum(
            receipts,
            filter=Q(loan__current_state_payments__payment_date__lt=day),
            default=ZERO,
        ),
        today=Sum(
            receipts,
            filter=Q(loan__current_state_payments__payment_date=day),
            default=ZERO,
        ),
        invalid=Exists(
            PawnLoanPayment.objects.filter(loan_id=OuterRef("loan_id")).exclude(
                status=PawnLoanPayment.Status.RECORDED,
                payment_date__gte=OuterRef("loan__loan_date"),
                payment_date__lte=OuterRef("position_date"),
            )
        ),
    ).values_list(
        "loan_id",
        "loan__loan_date",
        "loan__principal_amount",
        "principal_outstanding",
        "payout",
        "restated",
        "paid",
        "prior",
        "today",
        "invalid",
        "loan__origin_renewal__pk",
        "loan__renewal_as_source__pk",
    )
    for (
        pk,
        issued,
        principal,
        outstanding,
        payout,
        restated,
        paid,
        prior,
        today,
        invalid,
        incoming,
        outgoing,
    ) in rows.iterator(chunk_size=BATCH_SIZE):
        if invalid or not issued or principal is None:
            continue
        if outgoing:
            if outgoing not in links:
                continue
            date_settled, carried = links[outgoing]
            if date_settled < issued or outstanding != ZERO:
                continue
            paid += carried
            if date_settled < day:
                prior += carried
            elif date_settled == day:
                today += carried
        if principal - paid != outstanding:
            continue
        if incoming:
            if payout is not None or links.get(incoming) != (issued, principal):
                continue
        else:
            if not isinstance(payout, dict) or payout.get("date") != issued.isoformat():
                continue
            try:
                confirmed_payout_cash(payout)
                if Decimal(str(payout["principal"])) != principal and (
                    restated is None or Decimal(str(restated)) != principal
                ):
                    continue
            except ValueError, TypeError, InvalidOperation:
                continue
        # The corrected agreement restates original principal. Protected cash
        # evidence remains independent and never supplies an inferred receipt.
        opening = principal - prior if issued < day else ZERO
        opened = principal if issued == day else ZERO
        yield pk, issued, opening, opened, today


def _period_yield(loans, start, end, interest):
    """Daily closing principal, weighted by days held, for fully evidenced books."""
    if interest is None:
        return None, None
    cohort = loans.exclude(state__in=("DRAFT", "CANCELLED")).filter(
        Q(loan_date__lte=end) | Q(loan_date__isnull=True)
    )
    current = PawnLoanCurrentBalance.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        loan_id__in=cohort.values("pk"),
    )
    periods = {}
    weighted = ZERO
    for pk, issued, opening, opened, settled in _reconciled_current_principal(
        current, end
    ):
        first = max(start, issued)
        periods[pk] = first
        weighted += (opening + opened - settled) * ((end - first).days + 1)
    if not periods or len(periods) != cohort.count():
        return None, None
    # Each recovered amount remained outstanding up to the previous close.
    receipts = PawnLoanPayment.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id__in=cohort.values("pk"),
        payment_date__range=(start, end),
        status=PawnLoanPayment.Status.RECORDED,
    ).values_list("loan_id", "payment_date", "principal_paid", "interest_paid")
    collected = ZERO
    for pk, paid_on, principal, amount in receipts.iterator(chunk_size=BATCH_SIZE):
        if pk not in periods:
            return None, None
        weighted += principal * (paid_on - periods[pk]).days
        collected += amount
    if collected != interest or weighted <= ZERO:
        return None, None
    average = weighted / ((end - start).days + 1)
    return average, collected * 100 / average


def _daily_current_principal(current, day, position):
    covered = set()
    totals = position["balances"]
    for pk, _, opening, opened, today in _reconciled_current_principal(
        current, day, include_refinancing=True
    ):
        totals["opening"] += opening
        totals["opened"] += opened
        totals["settled"] += today
        totals["closing"] += opening + opened - today
        covered.add(pk)
    return covered


def _monthly_balances(loans, windows, *, daily=False):
    positions = [
        dict(
            balances=dict.fromkeys(
                ("opening", "closing", "opened", "settled", "adjusted", "conceded"),
                ZERO,
            ),
            unavailable=0,
            current_movements_unavailable=0,
            missing=dict(opening=0, closing=0),
        )
        for _ in windows
    ]
    # Later original loans cannot affect an earlier month. Unknown-date closed
    # positions stay included and conservatively disclose unavailable history.
    end = max(end for _, end in windows)
    cohort = loans.filter(Q(loan_date__lte=end) | Q(loan_date__isnull=True))
    accepted = Q(
        current_balance__workspace_id=current_tenant_workspace_id(),
        current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
    )
    covered = set()
    if daily:
        current = PawnLoanCurrentBalance.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            loan_id__in=cohort.values("pk"),
        )
        covered = _daily_current_principal(current, end, positions[0])
    # Read the one-to-one balance on the filtered loan, without joining
    # the loan table a second time for the agreement date.
    current_rows = cohort.filter(accepted).values_list(
        "pk",
        "loan_date",
        "current_balance__position_date",
        "current_balance__principal_outstanding",
    )
    for pk, original_date, position_date, principal in current_rows.iterator(
        chunk_size=BATCH_SIZE
    ):
        if pk in covered:
            continue
        for position, (start, window_end) in zip(positions, windows):
            if original_date and original_date > window_end:
                continue
            opening_date = start - timedelta(days=1)
            missing_endpoint = False
            for key, endpoint in (("opening", opening_date), ("closing", window_end)):
                if original_date and original_date > endpoint:
                    continue  # The loan did not exist on this date.
                if endpoint < position_date:
                    position["missing"][key] += 1
                    missing_endpoint = True
                else:
                    position["balances"][key] += principal
            if missing_endpoint:
                position["unavailable"] += 1
            if position_date >= start and not missing_endpoint:
                # The latest observation supplies principal at the supported
                # endpoint. It cannot account for every movement in the month.
                position["current_movements_unavailable"] += 1

    cohort = cohort.exclude(accepted)
    opening_date = PawnLoanEvent.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id=OuterRef("pk"),
        event_kind="MIGRATION_OPENING",
    ).values("effective_date")[:1]
    cohort = cohort.annotate(report_history_from=Subquery(opening_date))
    # Pre-cutover positions are unknown, without loading their retained JSON.
    # This never establishes an available balance or bypasses its validation.
    for position, (_, window_end) in zip(positions, windows):
        future_openings = cohort.filter(
            Q(loan_date__lte=window_end) | Q(loan_date__isnull=True),
            report_history_from__gt=window_end,
        ).count()
        position["unavailable"] += future_openings
        for key in position["missing"]:
            position["missing"][key] += future_openings
    readable = (
        cohort.filter(
            Q(report_history_from__lte=end) | Q(report_history_from__isnull=True)
        )
        .select_related(None)
        .select_related("policy_snapshot", "historical_import__archive_evidence")
    )
    for loan in readable.iterator(chunk_size=BATCH_SIZE):
        # This loan's immutable input is shared by adjacent month endpoints.
        # Keep only its three dated canonical results, then release them with
        # the batch. No portfolio cache or new balance authority is introduced.
        dated = {}
        try:
            inputs = prepare_pawn_balance_inputs(
                loan,
                events=loan.loan_events.all(),
                collateral_items=(),
                policy_snapshot=_optional_policy_snapshot(loan),
            )
        except ValueError, InvalidOperation, TypeError, KeyError:
            inputs = None
        for position, (start, window_end) in zip(positions, windows):
            if loan.loan_date and loan.loan_date > window_end:
                continue
            if loan.report_history_from and loan.report_history_from > window_end:
                continue  # Already counted as unavailable without decoding JSON.
            dates = (start - timedelta(days=1), window_end)
            for on in dates:
                if on not in dated:
                    dated[on] = _balance(inputs, on) if inputs is not None else None
            before, after = (dated[on] for on in dates)
            balances, missing = position["balances"], position["missing"]
            for key, balance in (("opening", before), ("closing", after)):
                if balance is None:
                    missing[key] += 1
                else:
                    balances[key] += balance.principal_outstanding
            if before is None or after is None:
                position["unavailable"] += 1
                continue
            balances["opened"] += after.principal_disbursed - before.principal_disbursed
            balances["settled"] += after.principal_paid - before.principal_paid
            balances["adjusted"] += (
                after.opening_principal
                + after.principal_capitalized
                - before.opening_principal
                - before.principal_capitalized
            )
            balances["conceded"] += after.interest_conceded - before.interest_conceded
    return positions


def _month_metrics(loans, start, end, *, position=None):
    if position is None:
        position = _monthly_balances(loans, ((start, end),))[0]
    balances = position["balances"]
    unavailable, missing_balances = position["unavailable"], position["missing"]
    events = _events(loans, start, end)
    payments = _current_payments(loans, start, end)
    releases = _current_releases(loans, start, end, payments)
    totals, missing, counts = _cash_totals(
        events.filter(event_kind__in=(*CASH_KINDS, "REVERSAL")).iterator(
            chunk_size=BATCH_SIZE
        ),
        _payment_cash_rows(payments.filter(from_auction=False), start, end),
        releases.filter(RECONCILED_CURRENT_RELEASE).iterator(chunk_size=BATCH_SIZE),
        _current_payouts(loans, start, end).iterator(chunk_size=BATCH_SIZE),
        _current_renewals(loans, start, end).iterator(chunk_size=BATCH_SIZE),
        _current_auction_remittances(loans, start, end).iterator(chunk_size=BATCH_SIZE),
        _current_auction_surplus(loans, start, end).iterator(chunk_size=BATCH_SIZE),
    )
    counts["openings"] = events.filter(event_kind="MIGRATION_OPENING").count()
    movements_unavailable = unavailable or position["current_movements_unavailable"]
    metrics = {
        key: value if not missing_balances.get(key, movements_unavailable) else None
        for key, value in balances.items()
    }
    metrics.update(
        {key: totals[key] if not missing[key] else None for key in CASH_FIELDS}
    )
    metrics.update(counts)
    metrics["net_cash"] = (
        totals["received"] - totals["paid"]
        if not missing["received"] and not missing["paid"]
        else None
    )
    return metrics, unavailable, missing, balances, missing_balances


def _monthly(loans, on, *, cutoff=None):
    start, end = on.replace(day=1), cutoff or _month_end(on)
    previous_end = start - timedelta(days=1)
    previous_start = previous_end.replace(day=1)
    current_position, previous_position = _monthly_balances(
        loans, ((start, end), (previous_start, previous_end))
    )
    current, unavailable, missing, current_known, current_balance_errors = (
        _month_metrics(loans, start, end, position=current_position)
    )
    (
        previous,
        previous_unavailable,
        previous_missing,
        previous_known,
        previous_balance_errors,
    ) = _month_metrics(loans, previous_start, previous_end, position=previous_position)
    fields = (
        ("opening", "Principal outstanding at start"),
        ("opened", "Principal opened, including renewals (net of reversals)"),
        ("settled", "Principal settled, including renewals (net of reversals)"),
        ("adjusted", "Opening checkpoints and capitalization (non-cash)"),
        ("closing", "Principal outstanding at end"),
        ("received", "Actual cash received"),
        ("paid", "Actual cash paid"),
        ("net_cash", "Net recorded cash movement"),
        ("principal", "Principal component of cash receipts"),
        ("interest", "Interest component of cash receipts"),
        ("fees", "Fee component of cash receipts"),
        ("withheld_interest", "Interest withheld at payout"),
        ("withheld_fees", "Fees withheld at payout"),
        ("conceded", "Interest concessions (net of reversals)"),
        ("new_loans", "New loan payouts recorded"),
        ("closures", "Full closures recorded"),
        ("renewals", "Renewals recorded"),
        ("openings", "Imported opening positions recorded (not cash)"),
    )
    warnings = []
    current_state_activity = False
    for metrics, first_day, last_day in (
        (current, start, end),
        (previous, previous_start, previous_end),
    ):
        payments = _current_payments(loans, first_day, last_day)
        releases = _current_releases(loans, first_day, last_day, payments)
        if _current_cash_outside_report(first_day, last_day, payments, releases):
            current_state_activity = True
            for key in (*CASH_FIELDS, "net_cash", "new_loans", "closures", "renewals"):
                metrics[key] = None
    if current_state_activity:
        warnings.append(CURRENT_CASH_WARNING)
    if unavailable or previous_unavailable:
        warnings.append(
            f"One or both balance dates are unavailable for {unavailable} loans in the selected month and {previous_unavailable} in the previous month. Known principal subtotals appear below."
        )
    if (
        current_position["current_movements_unavailable"]
        or previous_position["current_movements_unavailable"]
        or unavailable
        or previous_unavailable
    ):
        warnings.append(
            "Principal movements and interest concessions are shown where complete histories support them. An accepted balance supplies principal from its balance date. The cash rows use recorded transactions."
        )
    if any(missing.values()) or any(previous_missing.values()):
        warnings.append(
            "Some cash amounts or receipt allocations are unconfirmed. Affected totals are unavailable; review the cash daybook for sources. Net renewal cash does not establish a principal/interest cash split."
        )
    if current["openings"] or previous["openings"]:
        warnings.append(
            "Opening checkpoints establish debt, not earlier cash. Cash totals cover recorded sources only; earlier activity is unavailable."
        )
    return _result(
        "monthly_business",
        ("Measure", f"{start} to {end}", f"{previous_start} to {previous_end}"),
        [_row((label, current[key], previous[key])) for key, label in fields],
        scope="Ordinary loans only. Current corrected knowledge on original business dates; selected calendar month (through today if current) versus the full previous month. Principal openings/settlements include non-cash renewals and reversals. Cash, withheld deductions and concessions are separate. This is not profit or a till/bank balance. Amounts are INR; the final four measures are counts.",
        warnings=warnings,
        details=(
            [
                (
                    f"Selected month: known {key} principal subtotal (INR)",
                    current_known[key],
                    current_balance_errors[key],
                )
                for key in ("opening", "closing")
            ]
            + [
                (
                    f"Previous month: known {key} principal subtotal (INR)",
                    previous_known[key],
                    previous_balance_errors[key],
                )
                for key in ("opening", "closing")
            ]
            if unavailable or previous_unavailable
            else []
        ),
    )


def _daybook_row(loan, day, label, cash):
    return _row(
        (
            loan.loan_number,
            day,
            loan.borrower.display_name,
            label,
            *(getattr(cash, field) for field in CASH_FIELDS),
            cash.note,
        ),
        loan,
    )


def _daybook(loans, start, end, page, export, *, daily=False):
    events = _events(loans, start, end).filter(
        event_kind__in=(
            "DISBURSAL",
            "REPAYMENT",
            "RELEASE_RECEIPT",
            "RENEWAL_SETTLEMENT",
            "AUCTION_RECOVERY",
            "REVERSAL",
            "MIGRATION_OPENING",
            "OPENING_CORRECTION",
        )
    )
    payments = _current_payments(loans, start, end)
    included_payments = payments.filter(from_auction=False)
    releases = _current_releases(loans, start, end, payments)
    included_releases = releases.filter(RECONCILED_CURRENT_RELEASE)
    payouts = _current_payouts(loans, start, end)
    renewals = _current_renewals(loans, start, end)
    auction_remittances = _current_auction_remittances(
        loans, start, end, include_recorded_date=daily
    )
    auction_surplus = _current_auction_surplus(loans, start, end)
    auction_sales = (
        PawnLoanAuction.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=loans.values("pk"),
            state="COMPLETED",
            loan_event__isnull=True,
            current_state_sale__effective_date=end.isoformat(),
        ).select_related("loan__borrower")
        if daily
        else PawnLoanAuction.objects.none()
    )
    if (
        events.count()
        + included_payments.count()
        + included_releases.count()
        + payouts.count()
        + renewals.count()
        + auction_remittances.count()
        + auction_surplus.count()
        + auction_sales.count()
        > DETAIL_EXPORT_LIMIT
    ):
        raise ValueError(
            "This cash daybook exceeds 10,000 source events. Narrow the filters or date range."
        )
    sources = []
    totals, missing, counts = _cash_totals(
        events.iterator(chunk_size=BATCH_SIZE),
        _payment_cash_rows(included_payments, start, end),
        included_releases.iterator(chunk_size=BATCH_SIZE),
        payouts.iterator(chunk_size=BATCH_SIZE),
        renewals.iterator(chunk_size=BATCH_SIZE),
        auction_remittances.iterator(chunk_size=BATCH_SIZE),
        auction_surplus.iterator(chunk_size=BATCH_SIZE),
        daybook_sources=sources,
        include_recorded_date=daily,
    )
    for sale in auction_sales.iterator(chunk_size=BATCH_SIZE):
        row = _daybook_row(
            sale.loan,
            end,
            f"Auction sale {sale.auction_number}",
            LoanCash(
                note="Collateral disposal. See the auction remittance for the receipt."
            ),
        )
        cells = row["cells"]
        row["cells"] = (*cells[:2], timezone.localdate(sale.completed_at), *cells[2:])
        sources.append((end, 6, sale.pk, row))
    if len(sources) > DETAIL_EXPORT_LIMIT:
        raise ValueError(
            "This cash daybook exceeds 10,000 source rows. Narrow the filters or date range."
        )
    sources.sort(key=lambda source: source[:3])
    selected, page_obj = _paged(sources, page, export)
    rows = [row for _, _, _, row in selected]
    warnings = []
    current_state_activity = _current_cash_outside_report(
        start, end, payments, releases
    )
    if current_state_activity:
        warnings.append(CURRENT_CASH_WARNING)
    if any(missing.values()):
        warnings.append(
            "Unavailable cells are excluded from known subtotals. These are incomplete wherever cash or component allocations are unresolved. A financial reversal alone does not prove a refund."
        )
    if counts["openings"]:
        warnings.append(
            "Imported openings do not provide earlier payout/receipt history. No cash is inferred from their outstanding balances."
        )
    complete = lambda field: (
        totals[field] if not current_state_activity and not missing[field] else None
    )
    reconciliation = (
        []
        if daily
        else [
            (label, totals[field], missing[field])
            for field, label in PERIOD_RECONCILIATION
        ]
    )
    if not daily:
        average, period_yield = _period_yield(loans, start, end, complete("interest"))
        reconciliation.extend(
            [
                (
                    "Average daily closing principal (INR)",
                    average,
                    int(average is None),
                ),
                ("Period interest yield (%)", period_yield, int(period_yield is None)),
            ]
        )
    if daily:
        position = _monthly_balances(
            loans.exclude(state__in=("DRAFT", "CANCELLED")), ((start, end),), daily=True
        )[0]
        balances = position["balances"]
        gaps = position["unavailable"] + position["current_movements_unavailable"]
        for key, label in (
            ("opening", "Opening principal"),
            ("opened", "Principal originated"),
            ("settled", "Principal settled"),
            ("adjusted", "Other principal movements"),
            ("closing", "Closing principal"),
        ):
            missing_count = position["missing"].get(key, gaps)
            reconciliation.append(
                (label, None if missing_count else balances[key], missing_count)
            )
        received, paid = complete("received"), complete("paid")
        net = received - paid if received is not None and paid is not None else None
        reconciliation.append(
            (
                "Net recorded loan cash movement",
                net,
                missing["paid"] + missing["received"],
            )
        )
        returned = (
            PawnCollateralCustodyEvent.objects.filter(
                workspace_id=current_tenant_workspace_id(),
                collateral_item__loan_id__in=loans.values("pk"),
                effective_date=end,
                to_state="WITH_CUSTOMER",
                release__isnull=False,
                release__reversal__isnull=True,
            )
            .values("release_id")
            .distinct()
            .count()
        )
        reconciliation.append(("Physical handovers recorded", returned, 0))
        if gaps:
            warnings.append(
                "Some principal histories cannot be reconciled. Missing amounts are unavailable. Recorded cash remains separate."
            )
    other_subtotals = (
        [
            (f"Known {key.replace('_', ' ')} subtotal (INR)", totals[key], missing[key])
            for key in CASH_FIELDS
            if daily or key not in {"principal", "interest"}
        ]
        if any(missing.values())
        else []
    )
    return _result(
        "daily" if daily else "cash_daybook",
        (
            "Loan",
            "Business date",
            *(("Recorded date",) if daily else ()),
            "Borrower",
            "Source event",
            "Cash in (INR)",
            "Cash out (INR)",
            "Principal received (INR)",
            "Interest received (INR)",
            "Fees received (INR)",
            "Interest withheld (INR)",
            "Fees withheld (INR)",
            "Evidence",
        ),
        rows,
        scope=(
            (
                f"Business date {end}. Recorded date is when the source row was saved in this Workspace. "
                if daily
                else f"{start} to {end}, inclusive. "
            )
            + f"Knowledge date {timezone.localdate()}. Corrected historical facts restate their original date; superseded sources remain visible without duplicate cash. Upfront deductions are not cash inflows. Ordinary loans only; excludes Khata, business expenses and funding accounts. No opening/closing cash balance is asserted."
            + (
                " Reconciliation uses known source amounts. Original principal is separate from cash paid, and renewal cash excludes carried principal and non-cash offsets. Period yield divides collected interest by average daily closing principal over the inclusive dates. It is unannualized and requires reconciled current-state history and a positive denominator."
                if not daily
                else ""
            )
        ),
        totals=(
            "Complete totals",
            "",
            *(("",) if daily else ()),
            "",
            "",
            *(complete(key) for key in CASH_FIELDS),
            "All matching records",
        ),
        warnings=warnings,
        page_obj=page_obj,
        details=reconciliation + other_subtotals,
    )


def _ageing(loans, on, page, export):
    selected, page_obj = _paged(
        loans.filter(state="ACTIVE")
        .select_related("current_balance")
        .prefetch_related("loan_events__reversed_by_event"),
        page,
        export,
        AGEING_EXPORT_LIMIT,
    )
    selected = list(selected)
    workspace_id = current_tenant_workspace_id()
    accepted = {
        loan.pk
        for loan in selected
        if (balance := PawnLoanCurrentBalance.accepted_for(loan)) is not None
        and balance.workspace_id == workspace_id
    }
    current_receipts = dict(
        _current_payments(loans, date.min, on)
        .filter(loan_id__in=accepted, payment_date__lte=on, interest_paid__gt=ZERO)
        .filter(Q(from_auction=False) | Q(has_remittance=True))
        .filter(
            Q(status=PawnLoanPayment.Status.RECORDED)
            | Q(status=PawnLoanPayment.Status.VOID, voided_at__date__gt=on)
        )
        .order_by()
        .values("loan_id")
        .annotate(last=Max("payment_date"))
        .values_list("loan_id", "last")
    )
    rows, unknown, known = [], 0, [ZERO, ZERO, ZERO]
    bands = dict.fromkeys(
        (
            "No unpaid interest",
            "1 month",
            "2–3 months",
            "4–6 months",
            "Over 6 months",
            "Monthly attribution unavailable",
        ),
        0,
    )
    for loan in selected:
        summary = get_loan_summary(loan, as_of_date=on)
        balance, months = summary.balance, summary.unpaid_interest_months
        months_basis = summary.months_basis
        if loan.pk in accepted:
            months = None
            months_basis = ACCEPTED_MONTHS_BASIS
        last_receipt = max(
            filter(
                None,
                (
                    current_receipts.get(loan.pk),
                    _last_retained_interest_receipt(loan, on),
                ),
            ),
            default=None,
        )
        band = (
            "Monthly attribution unavailable"
            if months is None
            else (
                "No unpaid interest"
                if months == 0
                else (
                    "1 month"
                    if months == 1
                    else (
                        "2–3 months"
                        if months <= 3
                        else "4–6 months" if months <= 6 else "Over 6 months"
                    )
                )
            )
        )
        bands[band] += 1
        amounts = (
            (
                balance.principal_outstanding,
                balance.interest_outstanding,
                balance.total_due,
            )
            if balance
            else (None,) * 3
        )
        if balance:
            known = [a + b for a, b in zip(known, amounts)]
        else:
            unknown += 1
        rows.append(
            _row(
                (
                    loan.loan_number,
                    loan.borrower.display_name,
                    *amounts,
                    summary.age_months,
                    months,
                    band,
                    last_receipt or "No later interest receipt recorded",
                    summary.balance_basis,
                    months_basis,
                ),
                loan,
            )
        )
    scope = (
        f"Currently active ordinary loans as of {on}. Current-state loans use their recorded balances. Retained contracts include eligible unposted interest where available. Use the loan's payoff calculator for a settlement estimate. "
        + (
            "All matching loans in this download. "
            if export
            else "Amounts and ageing-band counts cover this page of up to 50 loans only. "
        )
        + MONTHS_BASIS
        + " This is monthly charge coverage, not contractual instalment DPD. Opening balances may have unknown monthly attribution or earlier receipt dates. Amounts are INR."
    )
    warnings = (
        [
            "Some balances are unavailable; the displayed amounts are known subtotals only."
        ]
        if unknown
        else []
    )
    return _result(
        "interest_ageing",
        (
            "Loan",
            "Borrower",
            "Principal (INR)",
            "Interest pending (INR)",
            "Total outstanding (INR)",
            "Loan age months",
            "Unpaid interest months",
            "Ageing band",
            "Last recorded interest receipt",
            "Balance basis",
            "Month basis",
        ),
        rows,
        scope=scope,
        totals=("Known amounts for these rows", "", *known, "", "", "", "", "", ""),
        warnings=warnings,
        page_obj=page_obj,
        details=[(name, count, 0) for name, count in bands.items()],
    )


def _last_retained_interest_receipt(loan, on):
    events = tuple(loan.loan_events.all())
    reversed_ids = {
        event.reversal_of_id
        for event in events
        if event.effective_date <= on and event.reversal_of_id
    }
    return max(
        (
            event.effective_date
            for event in events
            if event.effective_date <= on
            and event.pk not in reversed_ids
            and event.event_kind in {"REPAYMENT", "RELEASE_RECEIPT"}
            and (event_cash(event).interest or ZERO) > ZERO
        ),
        default=None,
    )


def _saved_coverage_cells(snapshot, on):
    try:
        current = snapshot_is_current(snapshot, on)
        usable = current and snapshot_coverage_usable(snapshot)
    except ValueError, TypeError, AttributeError, InvalidOperation:
        current = usable = False
    source = snapshot.source_provenance if current else {}
    coverage = source.get("coverage")
    transactions = source.get("transactions")
    flags = snapshot.flags if current else []
    complete = isinstance(transactions, dict) and transactions.get("complete") is True
    if not current:
        if snapshot is None:
            status = "Unassessed"
        elif snapshot.status == "ERROR":
            status = "Assessment error"
        else:
            status = "Assessment stale"
        evidence = "A current supported assessment is required"
    else:
        status = (
            coverage["status"].replace("_", " ").capitalize()
            if usable
            else "Coverage unavailable"
        )
        blockers = coverage.get("blockers") if isinstance(coverage, dict) else None
        evidence = str(
            source.get("valuation", {}).get("method_label")
            or "Valuation method unavailable"
        )
        if isinstance(blockers, list) and blockers:
            evidence += " / " + ", ".join(map(str, blockers))
        if snapshot.verification_hold:
            usable = False
            status = "Coverage unavailable"
            evidence = "Physical verification required"
            flags = []
    return (
        snapshot.exposure if usable else None,
        snapshot.collateral_value if usable else None,
        snapshot.ltv_ratio * 100 if usable else None,
        Decimal(coverage["shortfall"]) if usable else None,
        status,
        snapshot.assessed_at if snapshot else None,
        (
            ", ".join(str(flag).replace("_", " ").capitalize() for flag in flags)
            if isinstance(flags, list)
            else ""
        ),
        (
            "Complete represented position"
            if complete
            else "Provisional / unknown activity"
        ),
        evidence,
    )


def _live_coverage_cells(position):
    if position is None or position.days_past_due is None:
        return (
            None,
            None,
            None,
            None,
            "Coverage unavailable",
            None,
            "",
            "Provisional / unknown activity",
            "Review the accepted balance, terms and monitoring policy.",
        )
    result = calculate_ltv(
        exposure=position.recorded_due,
        collateral_value=position.collateral,
        allowed_ltv_ratio=position.reference_ltv,
    )
    ratio = result.ltv_ratio
    return (
        position.recorded_due,
        position.collateral,
        (
            ratio.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP) * 100
            if ratio is not None
            else None
        ),
        result.full_shortfall,
        (
            result.status.replace("_", " ").capitalize()
            if ratio is not None
            else "Coverage unavailable"
        ),
        "Live",
        ", ".join(flag.replace("_", " ").capitalize() for flag in position.flags),
        "Provisional / unknown activity",
        (
            "Calculated metal value"
            if ratio is not None
            else "Check custody, measurements and current metal prices."
        ),
    )


def _coverage(loans, on, page, export):
    # Select the page or capped export first. Avoid loading history, borrower
    # models and large snapshot JSON for current calculated-metal loans.
    selected, page_obj = _paged(
        loans.filter(state="ACTIVE").values_list(
            "pk", "loan_number", "borrower__display_name", named=True
        ),
        page,
        export,
    )
    ids = [loan.pk for loan in selected]
    positions, compatibility = projected_positions(
        PawnLoan.objects.filter(pk__in=ids), today=on
    )
    holds = unresolved_verifications().filter(
        workspace_id=current_tenant_workspace_id(),
        collateral_item__loan_id=OuterRef("loan_id"),
    )
    saved = {
        snapshot.loan_id: _saved_coverage_cells(snapshot, on)
        for snapshot in LoanRiskSnapshot.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=compatibility,
            loan__state="ACTIVE",
        )
        .annotate(verification_hold=Exists(holds))
        .iterator(chunk_size=250)
    }
    rows = []
    for loan in selected:
        if loan.pk in compatibility:
            cells = saved.get(loan.pk) or _saved_coverage_cells(None, on)
        else:
            cells = _live_coverage_cells(positions.get(loan.pk))
        rows.append(_row((loan.loan_number, loan.borrower__display_name, *cells), loan))
    return _result(
        "collateral_exposure",
        (
            "Loan",
            "Borrower",
            "Debt exposure (INR)",
            "Eligible collateral value (INR)",
            "Current LTV (%)",
            "Policy shortfall (INR)",
            "Coverage status",
            "Live or saved assessment time",
            "Monitoring flags",
            "Position coverage",
            "Evidence notes",
        ),
        rows,
        scope=f"Currently active ordinary loans, {on}. Live rows use accepted debt and current calculated metal value. Known debt can remain visible when collateral is unavailable. Historical and appraisal-based positions require current saved evidence. Viewing this report never refreshes an assessment. Shortfall is advisory. Original approval and monitoring thresholds are independent.",
        page_obj=page_obj,
    )


def _principal_reports(loans, section, on, horizon, page, export):
    rows, groups, unavailable = [], {}, 0
    limit = on + timedelta(days=horizon)
    active_loans = (
        loans.filter(state="ACTIVE")
        .prefetch_related(None)
        .select_related(None)
        .select_related("borrower")
    )
    for loan, balance in iter_recorded_portfolio_balances(
        active_loans.iterator(chunk_size=BATCH_SIZE), as_of_date=on
    ):
        if section == "upcoming_maturities":
            if balance is not None and balance.total == ZERO:
                continue
            if balance is None or balance.maturity is None:
                unavailable += 1
            elif on <= balance.maturity <= limit:
                rows.append(
                    _row(
                        (
                            loan.loan_number,
                            loan.borrower.display_name,
                            balance.maturity,
                            (balance.maturity - on).days,
                            balance.principal,
                            balance.interest,
                            balance.total,
                        ),
                        loan,
                    )
                )
        else:
            group = groups.setdefault(
                loan.borrower_id, [loan.borrower.display_name, 0, ZERO, ZERO, 0]
            )
            group[1] += 1
            if balance is None:
                group[4] += 1
                unavailable += 1
            else:
                group[2] += balance.principal
                group[3] += balance.interest
    if section == "borrower_concentration":
        total = sum((g[2] for g in groups.values()), ZERO)
        for party_id, group in sorted(
            groups.items(), key=lambda entry: (-entry[1][2], entry[0])
        ):
            name, count, principal, interest, errors = group
            share = (
                principal / total * 100
                if total and not unavailable
                else ZERO if not total and not unavailable else None
            )
            rows.append(
                _row(
                    (
                        name,
                        count,
                        principal if not errors else None,
                        interest if not errors else None,
                        share,
                        errors,
                    ),
                    party_id=party_id,
                )
            )
        columns = (
            "Borrower",
            "Active loans",
            "Principal (INR)",
            "Recorded interest (INR)",
            "Share of principal (%)",
            "Unavailable balances",
        )
        scope = f"Currently active ordinary loans; recorded balances as of {on}. Ranked by known principal. Shares are withheld if any required balance is unavailable. Borrowers are grouped by Party identity; relationships do not imply a common household or legal borrower. Pending unposted interest is excluded."
    else:
        rows.sort(key=lambda row: (row["cells"][2], row["loan_id"]))
        columns = (
            "Loan",
            "Borrower",
            "Maturity",
            "Days remaining",
            "Principal (INR)",
            "Recorded interest (INR)",
            "Recorded outstanding (INR)",
        )
        scope = f"Currently active ordinary loans maturing from {on} through {limit}, inclusive. Balances are recorded amounts as of {on}, not future repayment promises or settlement quotes. Unposted eligible interest is excluded. Open the loan for a collection quote and contact details."
    selected, page_obj = _paged(rows, page, export)
    warnings = (
        [
            f"{unavailable} active loan balance(s) or maturity dates are unavailable. Totals, rankings or maturity coverage may be incomplete."
        ]
        if unavailable
        else []
    )
    return _result(
        section, columns, selected, scope=scope, warnings=warnings, page_obj=page_obj
    )


def _exceptions(loans, start, end, page, export):
    changes = (
        LoanChangeLog.objects.filter(
            workspace_id=current_tenant_workspace_id(),
            loan_id__in=loans.values("pk"),
            created_at__date__range=(start, end),
        )
        .filter(
            Q(
                event_kind__in=(
                    "BORROWER_CORRECTED",
                    "COLLATERAL_CORRECTED",
                    "REVERSAL_RECORDED",
                )
            )
            | ~Q(reason="")
            | Q(metadata__agreement_correction__isnull=False)
            | Q(metadata__history_correction__isnull=False)
        )
        .select_related("loan__borrower", "actor")
        .order_by("-created_at", "-pk")
    )
    # Bound source gathering before materializing the merged review list.
    approvals = PawnLoanApprovalSnapshot.objects.filter(
        workspace_id=current_tenant_workspace_id(),
        loan_id__in=loans.values("pk"),
        approved_at__date__range=(start, end),
        payload__collateral_economics__ltv_exception__isnull=False,
    ).select_related("loan__borrower", "approved_by")
    concessions = _events(loans, date.min, timezone.localdate()).filter(
        event_kind="RELEASE_RECEIPT",
        created_at__date__range=(start, end),
        payload__values__interest_concession__isnull=False,
    )
    if changes.count() + approvals.count() + concessions.count() > DETAIL_EXPORT_LIMIT:
        raise ValueError(
            "This exception review exceeds 10,000 sources. Narrow the filters."
        )
    rows = [
        _row(
            (
                change.loan.loan_number,
                change.loan.borrower.display_name,
                change.created_at,
                change.get_event_kind_display(),
                str(change.actor) if change.actor else "Not recorded",
                change.reason or "See source history",
                f"Change #{change.pk}",
            ),
            change.loan,
        )
        for change in changes
    ]
    for approval in approvals:
        evidence = approval.payload["collateral_economics"]["ltv_exception"]
        rows.append(
            _row(
                (
                    approval.loan.loan_number,
                    approval.loan.borrower.display_name,
                    approval.approved_at,
                    "Approved LTV exception",
                    (
                        str(approval.approved_by)
                        if approval.approved_by
                        else "Not recorded"
                    ),
                    evidence.get("reason", "Not recorded"),
                    f"Approval #{approval.pk}: {evidence.get('normal_ltv_ratio')} to {evidence.get('approved_ltv_ratio')}",
                ),
                approval.loan,
            )
        )
    for event in concessions:
        cash = event.payload.get("values", {}).get("interest_concession")
        rows.append(
            _row(
                (
                    event.loan.loan_number,
                    event.loan.borrower.display_name,
                    event.created_at,
                    "Interest concession (retained source)",
                    str(event.created_by) if event.created_by else "Not recorded",
                    event.payload.get("release", {}).get(
                        "interest_concession_reason", "Not recorded"
                    ),
                    f"Event #{event.pk}: INR {cash}; review any reversal in source history",
                ),
                event.loan,
            )
        )
    rows.sort(key=lambda row: row["cells"][2], reverse=True)
    rows, page_obj = _paged(rows, page, export)
    return _result(
        "owner_exceptions",
        (
            "Loan",
            "Borrower",
            "Recorded at",
            "Action",
            "Recorded by",
            "Reason",
            "Source",
        ),
        rows,
        scope=f"Changes recorded {start} to {end}, inclusive (recording date, not backdated business date). Includes corrections, reversals and reason-bearing lifecycle actions. This is a review aid, not a complete authorization audit. Open the loan's immutable history for source amounts and approval evidence.",
        page_obj=page_obj,
    )
