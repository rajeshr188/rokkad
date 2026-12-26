"""Read-only Form E working register. Unknown evidence never becomes a guessed fact."""

from dataclasses import dataclass
from itertools import batched
from datetime import date
from decimal import Decimal

from django.core.exceptions import PermissionDenied
from django.db.models import (
    Exists,
    OuterRef,
    Prefetch,
    Q,
    Subquery,
    F,
    Value,
    prefetch_related_objects,
)
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.models import (
    HistoricalLoanEvidence,
    LoanDocumentIssue,
    LoanLicense,
    LoanSeries,
    PawnLoan,
    PawnLoanAuction,
    PawnLoanPayment,
    PawnLoanDisbursalSnapshot,
    PawnLoanEvent,
    PawnLoanRelease,
    PawnLoanReleaseItem,
    PawnLoanCurrentBalance,
    LoanChangeLog,
    PawnCollateralItem,
)
from apps.tenant_apps.loans.documents.display import display_date, display_money
from apps.tenant_apps.loans.services.action_access import require_workspace_action
from apps.tenant_apps.loans.services.opening_evidence import read_opening_evidence
from .loan_cash import current_payout_cash

MAX_ENTRIES = 100
MAX_WORKING_ENTRIES = 10000
ORIGINS = ("DISBURSAL", "MIGRATION_OPENING", "RENEWAL_OPENING")
COLLECTIONS = ("REPAYMENT", "RELEASE_RECEIPT", "AUCTION_RECOVERY")
UNKNOWN = "Not recorded"


@dataclass
class PledgeBookReport:
    license: object
    series: object
    start: date
    end: date
    cutoff: date
    generated_at: object
    entries: list
    archive_count: int
    excluded_count: int
    pending_count: int = 0


def _money(value):
    return UNKNOWN if value is None else "Rs " + display_money(value, grouping=True)


def _number(value):
    return UNKNOWN if value is None else format(Decimal(str(value)).normalize(), "f")


def _event_line(event, reversed_ids):
    values = event.payload.get("values", {})
    amounts = {
        k: Decimal(str(values.get(k, "0"))) for k in ("principal", "interest", "fees")
    }
    amount = sum(amounts.values(), Decimal("0"))
    prefix = "REVERSED " if event.pk in reversed_ids else ""
    label = {
        "REPAYMENT": "Payment",
        "RELEASE_RECEIPT": "Release receipt",
        "AUCTION_RECOVERY": "Auction recovery",
    }[event.event_kind]
    if (
        event.payload.get("release", {}).get("paper_closure", {}).get("closure_basis")
        == "PAPER_SETTLEMENT"
    ):
        label = "Paper closing settlement (physical cash unconfirmed)"
    # Concessions are not money received and must not inflate the receipt.
    text = f"{prefix}{display_date(event.effective_date)} {label}: {_money(amount)} (principal {_money(amounts['principal'])}, interest {_money(amounts['interest'])}, fees {_money(amounts['fees'])}); event {event.pk}"
    if Decimal(str(values.get("interest_concession", "0"))):
        text += "; interest concession " + _money(values["interest_concession"])
    correction = event.payload.get("history_correction")
    if correction:
        text += f"; historical correction: {correction.get('description', 'Revised historical evidence')}; source event {correction.get('source_event_id') or 'missing receipt'}; recorded {display_date(event.created_at)}; no new collection"
    agreement = event.payload.get("agreement_correction")
    if agreement:
        text += f"; agreement correction: {agreement['reason']}; source event {agreement['source_event_id']}; no new collection"
    return text


def _current_payment_line(payment, cutoff):
    void = payment.voided_at and timezone.localdate(payment.voided_at) <= cutoff
    return (
        f"{'VOID ' if void else ''}{display_date(payment.payment_date)} "
        f"Payment: {_money(payment.total_paid)} "
        f"(principal {_money(payment.principal_paid)}, interest {_money(payment.interest_paid)}, "
        f"fees {_money(payment.fees_paid)}); receipt {payment.pk}"
    )


def _current_release_particulars(release):
    snapshot = release.valuation_snapshot or {}
    batch_line = getattr(release, "batch_line", None)
    collector = next(
        (
            snapshot[key]["name"]
            for key in (
                "borrower_handover",
                "agent_handover",
                "representative_handover",
                "assignment_handover",
                "ownership_handover",
            )
            if snapshot.get(key)
        ),
        batch_line.collector_name if batch_line else UNKNOWN,
    )
    label = "Redemption" if release.is_full_release else "Partial collateral release"
    day = display_date(release.effective_date)
    return (
        f"{day} {label}; release {release.release_number}",
        f"{day} {collector}; address {UNKNOWN}",
    )


def _entry(loan, tickets, *, start, end, cutoff=None, imported_particulars=None):
    cutoff = cutoff or end
    events = loan.register_events
    reversed_ids = {event.reversal_of_id for event in events if event.reversal_of_id}
    origins = [e for e in events if e.event_kind in ORIGINS]
    warnings = []
    historical_articles = []
    native = [
        s
        for s in loan.register_disbursals
        if start <= s.loan_event.effective_date <= end
    ]
    live_native = [s for s in native if s.loan_event_id not in reversed_ids]
    snapshot = (live_native or native or [None])[-1]
    opening = next((e for e in origins if e.event_kind == "MIGRATION_OPENING"), None)
    recorded_renewal = next(
        (
            e
            for e in origins
            if e.event_kind == "RENEWAL_OPENING"
            and e.payload.get("recording", {}).get("schema") == "recorded-renewal/1"
        ),
        None,
    )
    approval_id = None
    pledge_identity = {}
    current_origin = False
    closed_position = None
    closed_source_name = None
    if snapshot:
        if snapshot.basis == "RECORDED":
            recording = snapshot.evidence["recording"]
            source = recording["terms"]
            source_label = f"Recorded paper payout {snapshot.loan_event_id}; source {recording['source_reference']}"
            warnings.append(
                "Original contract recorded afterward; no contemporaneous digital lending approval is claimed."
            )
        else:
            source = snapshot.approval_snapshot.payload
            if snapshot.basis == "CORRECTED":
                from apps.tenant_apps.loans.services.agreement_corrections import (
                    corrected_agreement_source,
                )

                source = corrected_agreement_source(loan, source)
                correction = snapshot.evidence["agreement_correction"]
                warnings.append(
                    f"Reviewed agreement correction: {correction['reference']}; {correction['reason']}; original approval retained, no new payout."
                )
            source_label = f"Disbursal {snapshot.loan_event_id}; approval {snapshot.approval_snapshot_id}"
        approval_id = snapshot.approval_snapshot_id
        items = source.get("collateral", [])
        principal = snapshot.gross_principal
        loan_day = snapshot.loan_event.effective_date
        number = source.get("loan_number", loan.loan_number)
        tenure = str(source.get("tenure_months", UNKNOWN)) + " months"
        if len(native) > 1 or snapshot.loan_event_id in reversed_ids:
            warnings.append(
                "Disbursal correction/reversal exists. Review every attempt before assigning a permanent book entry."
            )
        for event in origins:
            if event.event_kind == "DISBURSAL":
                values = event.payload.get("values", {})
                if Decimal(str(values.get("advance_interest", "0"))) or Decimal(
                    str(values.get("fees", "0"))
                ):
                    warnings.append(
                        f"Disbursal {event.pk}: advance interest {_money(values.get('advance_interest', '0'))}, deducted fees {_money(values.get('fees', '0'))}; deductions, not a later cash payment."
                    )
    elif recorded_renewal:
        recording = recorded_renewal.payload["recording"]
        source = recording["terms"]
        items = source["collateral"]
        principal = Decimal(source["principal_amount"])
        loan_day = recorded_renewal.effective_date
        number = source["loan_number"]
        tenure = str(source["tenure_months"]) + " months"
        source_label = f"Recorded paper renewal {recorded_renewal.pk}; source {recording['source_reference']}"
        from .recorded_settlements import opening_cash

        cash, correction_status = opening_cash(recorded_renewal)
        if correction_status:
            warnings.append(correction_status)
        if cash:
            handling = (
                "stayed held" if cash["custody"] == "HELD" else "returned and repledged"
            )
            warnings.append(
                f"Recorded renewal: principal carried {_money(cash['principal_carried'])}; gross new advance {_money(cash['gross_advance'])}; cash received {_money(cash['cash_received'])}; cash paid {_money(cash['cash_paid'])}; old interest offset {_money(cash['interest_offset'])}; collateral {handling}. No original digital approval is claimed."
            )
        else:
            warnings.append(
                "Principal carried from the preceding loan; collateral remained held. No fresh cash payout or original digital approval is claimed."
            )
    elif opening and loan.is_imported_closed_position:
        closed_position = read_opening_evidence(loan, opening)["review"]["position"]
        from ..services.closed_principal_corrections import accepted_original_principal

        from .archive import historical_pledge_lines

        retained = closed_position["retained_evidence"]
        historical_articles = historical_pledge_lines(retained)
        if retained:
            closed_source_name = retained["facts"]["borrower_name"]
        items = []
        source = {}
        principal = accepted_original_principal(loan)
        loan_day, number = loan.loan_date, loan.loan_number
        tenure = (
            f"{loan.tenure_months} months"
            if loan.tenure_months is not None
            else UNKNOWN
        )
        source_label = f"Imported closed position {opening.pk}"
        warnings.append(
            "Accepted closed position. Check the original pledge book for article particulars and earlier receipts."
        )
        if principal is None:
            warnings.append(
                "Original principal requires reconciliation against the original pledge record."
            )
    elif opening:
        opening_evidence = read_opening_evidence(loan, opening)
        review = opening_evidence["review"]
        items = [
            dict(
                item_id=opening_evidence["item_mapping"][i["id"]],
                description=i["description"],
                quantity=i.get("quantity"),
                metal=i["metal"],
                gross_weight=i.get("gross_weight"),
                net_weight=i["net_weight"],
                latest_appraised_value=(
                    i["valuation"].get("amount")
                    if i["valuation"].get("date") == review["terms"]["original_date"]
                    else None
                ),
                monthly_interest_rate=i["monthly_rate"],
            )
            for i in review["collateral"]
        ]
        principal = sum(
            (Decimal(i["original_principal"]) for i in review["collateral"]),
            Decimal("0"),
        )
        loan_day = date.fromisoformat(review["terms"]["original_date"])
        number = review["source"]["number"]
        tenure = UNKNOWN
        source = {}
        source_label = f"Imported opening {opening.pk}"
        warnings.append(
            "Imported opening: complete earlier payments and dated original valuation are not established. Reconcile the legacy pledge book."
        )
    elif not origins and PawnLoanCurrentBalance.accepted_for(loan) is not None:
        current_origin = True
        source = {"monthly_interest_rate": loan.monthly_interest_rate}
        origin = next(iter(loan.register_current_origins), None)
        pledge_identity = origin.metadata.get("pledge_identity", {}) if origin else {}
        appraisals = origin.metadata.get("original_appraisals", {}) if origin else {}
        items = [
            {
                "item_id": item.pk,
                "description": item.description,
                "metal": item.get_metal_display(),
                "quantity": item.quantity,
                "gross_weight": item.gross_weight,
                "net_weight": item.net_weight,
                "monthly_interest_rate": item.monthly_interest_rate,
                "latest_appraised_value": appraisals.get(str(item.pk)),
            }
            for item in loan.register_collateral_items
        ]
        principal = loan.principal_amount
        loan_day, number = loan.loan_date, loan.loan_number
        tenure = f"{loan.tenure_months} months"
        source_label = f"Accepted current-state agreement {loan.pk}"
        warnings.append(
            "Review the accepted agreement and article particulars against the source. Earlier receipts may be incomplete."
        )
        preceding = getattr(loan, "origin_renewal", None)
        if preceding and preceding.is_current_state:
            net = preceding.valuation_snapshot.get("net_cash_paid_to_customer")
            warnings.append(
                f"Renewal {preceding.renewal_number}; principal carried {_money(preceding.source_principal_amount)}, "
                f"actual net top-up paid {_money(net)}."
            )
        else:
            payout = current_payout_cash(origin)
            if getattr(origin, "issuance_cancelled", False):
                source_label = "Cancelled issuance. No payout or pledge"
                warnings.append(payout.note + ".")
            elif payout.paid is None:
                warnings.append(payout.note + ".")
            else:
                warnings.append(
                    f"Original net cash paid {_money(payout.paid)}. "
                    f"The payout withheld {_money(payout.withheld_interest)} in advance interest "
                    f"and {_money(payout.withheld_fees)} in fees."
                )
    else:
        # Retain an explicit row for legacy/native contracts lacking snapshots.
        source = {}
        items = []
        principal = None
        loan_day = next((e.effective_date for e in origins), loan.loan_date)
        number, tenure = loan.loan_number, UNKNOWN
        source_label = "Origination event without supported frozen particulars"
        warnings.append(
            "Origination/renewal evidence needs a dedicated mapping; no current collateral or balances substituted."
        )
    ticket = next(
        (
            t
            for t in tickets.get(str(loan.pk), [])
            if (t.source_snapshot or {}).get("approval_id") == approval_id
            and (approval_id is not None or current_origin)
        ),
        None,
    )
    fields = (ticket.source_snapshot or {}).get("fields", {}) if ticket else {}
    borrower = (
        pledge_identity.get("name")
        or fields.get("borrower.name")
        or (fields.get("borrower.display") if current_origin else None)
        or UNKNOWN
    )
    address = (
        pledge_identity.get("address") or fields.get("borrower.address") or UNKNOWN
    )
    if opening and not snapshot and imported_particulars:
        borrower = imported_particulars["borrower"] or UNKNOWN
        address = imported_particulars["address"] or UNKNOWN
        if imported_particulars["tenure_months"] is not None:
            tenure = (
                str(imported_particulars["tenure_months"])
                + " months (recorded in source)"
            )
        elif imported_particulars["tenure_basis"] == "OWNER_MISSING_MATURITY_RULE":
            warnings.append(
                "Original tenure was not recorded; the migration uses a separately accepted maturity assumption."
            )
        warnings.append(
            "Borrower/address are retained source-snapshot particulars as of "
            + display_date(date.fromisoformat(imported_particulars["snapshot_date"]))
            + "; not proof of their particulars on the original pawning day. Current customer edits are not substituted."
        )
    elif closed_source_name:
        borrower = closed_source_name
        warnings.append(
            "Pawner name comes from the retained import source. Verify the original address against the pledge record."
        )
    elif pledge_identity:
        if not pledge_identity.get("address") and not fields.get("borrower.address"):
            warnings.append("Original pawner address requires source review.")
    elif not ticket:
        warnings.append(
            "Original name/address snapshot unavailable. The current customer profile is not substituted."
        )
    else:
        warnings.append(
            f"Name/address from ticket issued {display_date(ticket.issued_at)}; verify these were the particulars at pawning."
        )
    corrections = getattr(loan, "register_corrections", None)
    if corrections is None:
        corrections = (
            list(
                loan.change_log.filter(event_kind="COLLATERAL_CORRECTED").order_by("pk")
            )
            if hasattr(loan, "change_log")
            else []
        )
    if corrections and items:
        from apps.tenant_apps.loans.services.collateral_corrections import (
            corrected_collateral_source,
        )

        items = corrected_collateral_source(loan, items)
        warnings.append(
            "Reviewed collateral transcription corrections: "
            + "; ".join(f"audit #{row.pk}: {row.reason}" for row in corrections)
            + ". Original source particulars remain retained."
        )
    descriptions = [
        f"{i}. {line} (retained source)"
        for i, line in enumerate(historical_articles, 1)
    ]
    valuations, rates = [], []
    if closed_position is not None and loan.monthly_interest_rate is not None:
        rates.append(f"Loan: {_number(loan.monthly_interest_rate)}% / month")
    for index, item in enumerate(items, 1):
        descriptions.append(
            f"{index}. {item['description']}; {item.get('metal', UNKNOWN)}; qty {_number(item.get('quantity'))}; gross {_number(item.get('gross_weight'))} g; net {_number(item.get('net_weight'))} g"
        )
        valuations.append(f"{index}. {_money(item.get('latest_appraised_value'))}")
        rate = item.get("monthly_interest_rate")
        if rate is None:
            rate = source.get("monthly_interest_rate")
        rate_label = f"Item {index}: " if len(items) > 1 or closed_position else ""
        rate_value = f"{_number(rate)}% / month" if rate is not None else UNKNOWN
        rates.append(f"{rate_label}{rate_value}")
    if any(i.get("latest_appraised_value") is None for i in items) or not items:
        warnings.append("Original article valuation is missing for one or more items.")
    payments = [
        (e.effective_date, _event_line(e, reversed_ids))
        for e in events
        if e.event_kind in COLLECTIONS
    ]
    payments.extend(
        (payment.payment_date, _current_payment_line(payment, cutoff))
        for payment in getattr(loan, "register_current_payments", ())
    )
    closures, recipients = [], []
    if closed_position is not None:
        closed_on = closed_position["loan"]["closed_on"]
        if closed_on:
            closed_date = date.fromisoformat(closed_on)
            if closed_date <= cutoff:
                closures.append(f"{display_date(closed_date)} Recorded closed position")
    release_by_event = {r.loan_event_id: r for r in loan.register_releases}
    financial_restatements = {
        e.reversal_of_id
        for e in events
        if e.event_kind == "REVERSAL"
        and e.payload.get("history_correction", {}).get("schema")
        == "recorded-history-correction/1"
    }
    for e in events:
        if e.event_kind not in {
            "RELEASE_RECEIPT",
            "AUCTION_RECOVERY",
            "REVERSAL",
            "RENEWAL_SETTLEMENT",
            "RENEWAL_OPENING",
        }:
            continue
        if e.event_kind == "REVERSAL":
            warnings.append(
                f"{display_date(e.effective_date)} reversal of event {e.reversal_of_id}; recorded {display_date(e.created_at)}. Keep the original entry and correction trace."
            )
            continue
        if e.event_kind.startswith("RENEWAL"):
            renewal = e.payload.get("renewal", {})
            cash = renewal.get("cash_evidence")
            if e.event_kind == "RENEWAL_SETTLEMENT" and e.pk in reversed_ids:
                warnings.append(
                    f"Superseded renewal settlement event {e.pk}; original cash evidence retained in loan history."
                )
                continue
            if e.payload.get("history_correction", {}).get("role") == "SETTLEMENT":
                from .recorded_settlements import correction_label

                warnings.append(correction_label(e))
            if e.event_kind == "RENEWAL_SETTLEMENT" and cash:
                payments.append(
                    (
                        e.effective_date,
                        f"{display_date(e.effective_date)} Renewal receipt: {_money(cash['cash_received'])}; cash paid {_money(cash['cash_paid'])}; principal paid {_money(cash['principal_paid'])}; interest settled {_money(cash['interest_settled'])} including offset {_money(cash['interest_offset'])}; principal carried {_money(cash['principal_carried'])}; gross new advance {_money(cash['gross_advance'])}",
                    )
                )
                if cash["custody"] == "RETURNED_REPLEDGED":
                    closures.append(
                        f"{display_date(e.effective_date)} Returned and repledged to successor loan; event {e.pk}"
                    )
                    recipients.append(
                        f"{display_date(e.effective_date)} {cash['recipient']}; address {UNKNOWN}"
                    )
                else:
                    warnings.append(
                        f"{display_date(e.effective_date)} Renewal collateral stayed held; no physical return."
                    )
                continue
            if e.event_kind == "RENEWAL_SETTLEMENT" and e.payload.get(
                "recorded_admission"
            ):
                payments.append(
                    (
                        e.effective_date,
                        f"{display_date(e.effective_date)} Renewal receipt: {_money(renewal['amount_received'])} (principal {_money(renewal['principal_paid'])}, interest {_money(e.payload['values']['interest'])}); principal carried {_money(renewal['successor_principal'])}",
                    )
                )
            warnings.append(
                f"{display_date(e.effective_date)} {e.event_kind.replace('_', ' ').lower()} event {e.pk}; not treated as a cash receipt or physical redemption."
            )
            continue
        release = release_by_event.get(e.pk)
        if e.payload.get("history_correction", {}).get("role") == "SETTLEMENT":
            from .recorded_settlements import correction_label

            warnings.append(correction_label(e))
            # The original custody entry already records the physical return.
            continue
        paper_settlement = (
            e.payload.get("release", {}).get("paper_closure", {}).get("closure_basis")
            == "PAPER_SETTLEMENT"
        )
        label = (
            "Paper financial closure; customer handover unconfirmed"
            if paper_settlement
            else (
                "Auction"
                if e.event_kind == "AUCTION_RECOVERY"
                else (
                    "Partial collateral release"
                    if release and not release.is_full_release
                    else "Redemption"
                )
            )
        )
        status = (
            (
                "Settlement corrected; handover remains unconfirmed: "
                if paper_settlement
                else "Settlement corrected; original handover retained: "
            )
            if e.pk in financial_restatements
            else ("REVERSED " if e.pk in reversed_ids else "")
        )
        if paper_settlement:
            warnings.append(
                "Paper closure establishes financial settlement; physical cash and customer handover were not confirmed."
            )
        closures.append(
            f"{status}{display_date(e.effective_date)} {label}; event {e.pk}"
        )
        line = getattr(release, "batch_line", None) if release else None
        name = (
            line.collector_name
            if line
            else (
                e.payload.get("release", {})
                .get("paper_closure", {})
                .get("collector_name")
                or e.payload.get("auction", {}).get("buyer_name", UNKNOWN)
            )
        )
        recipients.append(f"{display_date(e.effective_date)} {name}; address {UNKNOWN}")
    for release in loan.register_releases:
        if release.loan_event_id is not None or not getattr(
            release, "register_has_returned_items", False
        ):
            continue
        reversal = getattr(release, "reversal", None)
        if reversal and timezone.localdate(reversal.created_at) <= cutoff:
            warnings.append(
                f"Release {release.release_number} recorded by mistake. No handover took place."
            )
            continue
        detail, recipient = _current_release_particulars(release)
        closures.append(detail)
        recipients.append(recipient)
    for auction in getattr(loan, "register_current_auctions", ()):
        sale_date = date.fromisoformat(auction.current_state_sale["effective_date"])
        if sale_date <= cutoff:
            sold = display_date(sale_date)
            closures.append(f"{sold} Auction sale; {auction.auction_number}")
            recipients.append(f"{sold} {auction.buyer_name}; address {UNKNOWN}")
    successor = (
        getattr(loan, "renewal_as_source", None)
        if getattr(loan, "current_balance", None)
        else None
    )
    if successor and successor.is_current_state and successor.renewal_date <= cutoff:
        closures.append(
            f"{display_date(successor.renewal_date)} Renewal {successor.renewal_number}; collateral retained in successor pledge"
        )
    warnings.append(
        "Separate article owner and address not recorded; do not assume the pawner is the owner."
    )
    blockers = []
    if closed_position is not None:
        blockers.append(
            "Original article particulars require paper-book reconciliation."
        )
    elif not snapshot and not opening and not recorded_renewal and not current_origin:
        blockers.append("Unsupported origination or renewal evidence.")
    if snapshot and (len(native) > 1 or snapshot.loan_event_id in reversed_ids):
        blockers.append(
            "Disbursal attempts/reversals require a dedicated original-entry reconciliation."
        )
    if recipients:
        warnings.append(
            "Redeemer/purchaser address requires source review; current customer address is not proof of recipient address."
        )
    return dict(
        loan_id=loan.pk,
        number=number,
        date=loan_day,
        borrower=borrower,
        address=address,
        principal=_money(principal),
        principal_amount=principal,
        rates="\n".join(rates) or UNKNOWN,
        tenure=tenure,
        descriptions="\n".join(descriptions) or UNKNOWN,
        valuations="\n".join(valuations) or UNKNOWN,
        payments="\n".join(
            line for _, line in sorted(payments, key=lambda entry: entry[0])
        ),
        closures="\n".join(closures),
        owner=UNKNOWN,
        recipients="\n".join(recipients),
        warnings=warnings,
        source=source_label,
        series=loan.series.pawn_display_name,
        blockers=blockers,
    )


def _eligible_loans(base, origins, start, end, cutoff):
    # Legacy payouts and accepted current-state positions admit pledges.
    from apps.tenant_apps.loans.services.current_state_cancellation import (
        issuance_cancellations,
    )

    cancelled_issuance = issuance_cancellations().filter(loan_id=OuterRef("pk"))
    native = origins.filter(
        event_kind__in=("DISBURSAL", "RENEWAL_OPENING"),
        effective_date__range=(start, end),
    )
    opening = origins.filter(event_kind="MIGRATION_OPENING", effective_date__lte=cutoff)
    return base.filter(
        Exists(native)
        | (Exists(opening) & Q(loan_date__range=(start, end)))
        | (
            Q(
                current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                loan_date__range=(start, end),
            )
            & (
                Q(state__in=("ACTIVE", "CLOSED"))
                | (Q(state="CANCELLED") & Exists(cancelled_issuance))
            )
        )
    )


def large_form_e_export(*, workspace, actor, selection, cutoff, limit):
    """Stop after the first entry beyond the synchronous export budget."""
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Pledge book requires the matching Workspace context.")
    require_workspace_action(workspace, actor, "data.export")
    base = PawnLoan.objects.filter(workspace=workspace)
    start, end = date.min, cutoff
    if selection is not None:
        base = base.filter(license=selection["license"])
        if selection["series"]:
            base = base.filter(series=selection["series"])
        start, end, cutoff = (selection[k] for k in ("start", "end", "cutoff"))
    origins = PawnLoanEvent.objects.filter(workspace=workspace, loan_id=OuterRef("pk"))
    selected = _eligible_loans(base, origins, start, end, cutoff)
    return selected.order_by()[limit : limit + 1].exists()


def pledge_book_report(
    *,
    workspace,
    actor,
    license_id,
    series_id=None,
    start,
    end,
    cutoff,
    exporting=False,
    pending=False,
    working=False,
    preview=False,
    working_entry_limit=None,
    page=1,
    loan_id=None,
):
    started = timezone.now()
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Pledge book requires the matching Workspace context.")
    require_workspace_action(workspace, actor, *(["data.export"] if exporting else []))
    if not start <= end <= cutoff <= timezone.localdate():
        raise ValueError(
            "Use a loan-date range ending on or before the activity cutoff; future dates are unavailable."
        )
    series = None
    if series_id:
        series = (
            LoanSeries.objects.select_related("license")
            .prefetch_related("number_sequences")
            .get(
                pk=series_id,
                workspace=workspace,
                license_id=license_id,
                license__workspace=workspace,
            )
        )
        license = series.license
    else:
        license = LoanLicense.objects.get(pk=license_id, workspace=workspace)
    base = PawnLoan.objects.filter(workspace=workspace, license=license)
    if series:
        base = base.filter(series=series)
    if loan_id is not None:
        base = base.filter(pk=loan_id)
    origins = PawnLoanEvent.objects.filter(workspace=workspace, loan_id=OuterRef("pk"))
    selected = _eligible_loans(base, origins, start, end, cutoff)
    eligible_ids = selected.values("pk")
    if pending:
        selected = selected.filter(pledge_book_entry__isnull=True)
    pending_count = selected.count()
    maximum = (working_entry_limit or MAX_WORKING_ENTRIES) if working else MAX_ENTRIES
    if pending_count > maximum and not pending and (not preview or exporting):
        raise ValueError(
            f"Select a shorter loan-date range or a series: this report supports up to {maximum:,} entries."
        )
    references = selected.annotate(
        register_day=Coalesce(
            Subquery(
                origins.filter(
                    event_kind__in=("DISBURSAL", "RENEWAL_OPENING"),
                    effective_date__range=(start, end),
                )
                .order_by("effective_date", "pk")
                .values("effective_date")[:1]
            ),
            F("loan_date"),
        )
    ).order_by("register_day", "loan_number", "pk")
    offset = (page - 1) * MAX_ENTRIES if preview else 0
    if offset and offset >= pending_count:
        raise ValueError("Page unavailable. View the register again.")
    ids = list(
        references.values_list("pk", flat=True)[
            offset : offset + MAX_ENTRIES if pending or preview else maximum
        ]
    )
    changes_at_start = (
        _working_report_changes(workspace, ids, started)
        if working and not preview
        else None
    )
    entries = _entry_batches(
        workspace,
        ids,
        start=start,
        end=end,
        cutoff=cutoff,
        reviews=not pending and loan_id is None,
    )
    # Only compact downloads iterate beyond 100. Existing immutable-book reports
    # retain the same materialized shape and projection semantics.
    if not working or preview:
        entries = list(entries)
        entries.sort(key=lambda e: (e["date"], e["number"], e["loan_id"]))
    archive_count = HistoricalLoanEvidence.objects.filter(workspace=workspace).count()
    excluded_count = (
        base.filter(loan_date__range=(start, end)).exclude(pk__in=eligible_ids).count()
    )
    report = PledgeBookReport(
        license,
        series,
        start,
        end,
        cutoff,
        started if working else timezone.now(),
        entries,
        archive_count,
        excluded_count,
        pending_count,
    )
    if working:
        report.working_ids = ids
        report.working_changes_at_start = changes_at_start
    return report


def _working_report_changes(workspace, ids, started):
    changes = set()
    for batch in batched(ids, 4000):
        changes.update(_working_batch_changes(workspace, batch, started))
    return changes


def _working_batch_changes(workspace, ids, started):
    # Imported timestamps and clocks can be ahead of the report's clock.
    # Compare the rows and timestamps before and after rendering, rather
    # than treating the mere presence of a later timestamp as a new write.
    def stamps(queryset, source, field):
        return (
            queryset.filter(**{f"{field}__gte": started})
            .order_by()
            .annotate(change_source=Value(source), change_time=F(field))
            .values_list("change_source", "pk", "change_time")
        )

    from ..models import PledgeBookReview

    reviews = PledgeBookReview.objects.filter(workspace=workspace, loan_id__in=ids)
    loans = PawnLoan.objects.filter(workspace=workspace, pk__in=ids)
    events = PawnLoanEvent.objects.filter(workspace=workspace, loan_id__in=ids)
    payments = PawnLoanPayment.objects.filter(workspace=workspace, loan_id__in=ids)
    corrections = LoanChangeLog.objects.filter(
        workspace=workspace, loan_id__in=ids, event_kind="COLLATERAL_CORRECTED"
    )
    tickets = LoanDocumentIssue.objects.filter(
        workspace=workspace,
        document_type="loan_ticket",
        source_type="PawnLoan",
        source_id__in=[str(pk) for pk in ids],
        issue_kind="OFFICIAL",
        source_snapshot__isnull=False,
    )
    return set(
        stamps(loans, "loan", "updated_at")
        .union(
            stamps(reviews, "review", "created_at"),
            stamps(events, "event", "created_at"),
            stamps(payments, "payment", "recorded_at"),
            stamps(payments, "void", "voided_at"),
            stamps(corrections, "collateral", "created_at"),
            stamps(tickets, "ticket", "issued_at"),
            all=True,
        )
        .order_by()
    )


def check_working_report_unchanged(report, *, workspace):
    """Retry instead of issuing a long report across new loan/evidence writes.

    Keep ordinary request RLS/transaction context; do not change its isolation
    after middleware has already queried the database.
    """
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Select the matching Workspace.")
    changes = _working_report_changes(
        workspace, report.working_ids, report.generated_at
    )
    if changes != report.working_changes_at_start:
        raise ValueError(
            "Selected loan records changed while the report was generated. Download again to include the latest records."
        )


def _entry_batches(workspace, ids, *, start, end, cutoff, reviews=True):
    """Hydrate at most 100 loans/evidence graphs, with no per-loan history query."""
    for chunk in batched(ids, MAX_ENTRIES):
        rows = _load_entries(workspace, chunk, start=start, end=end, cutoff=cutoff)
        if reviews:
            from ..services.pledge_book import reviewed_rows

            rows = reviewed_rows(rows)
        yield from rows


def _load_entries(workspace, ids, *, start, end, cutoff):
    from apps.tenant_apps.loans.services.current_state_cancellation import (
        issuance_cancellations,
    )

    loans = list(
        PawnLoan.objects.filter(workspace=workspace, pk__in=ids)
        .select_related(
            "series__license",
            "disbursal_snapshot",
            "current_balance",
            "origin_renewal",
            "renewal_as_source",
        )
        .prefetch_related(
            "series__number_sequences",
            Prefetch(
                "loan_events",
                queryset=PawnLoanEvent.objects.filter(
                    effective_date__lte=cutoff
                ).order_by("effective_date", "pk"),
                to_attr="register_events",
            ),
            Prefetch(
                "disbursal_snapshots",
                queryset=PawnLoanDisbursalSnapshot.objects.select_related(
                    "approval_snapshot", "loan_event"
                )
                .filter(loan_event__effective_date__lte=cutoff)
                .order_by("created_at", "pk"),
                to_attr="register_disbursals",
            ),
            Prefetch(
                "releases",
                queryset=PawnLoanRelease.objects.select_related(
                    "batch_line", "reversal"
                )
                .filter(effective_date__lte=cutoff)
                .annotate(
                    register_has_returned_items=Exists(
                        PawnLoanReleaseItem.objects.filter(release_id=OuterRef("pk"))
                    )
                ),
                to_attr="register_releases",
            ),
            Prefetch(
                "current_state_payments",
                queryset=PawnLoanPayment.objects.filter(
                    payment_date__lte=cutoff
                ).order_by("payment_date", "pk"),
                to_attr="register_current_payments",
            ),
            Prefetch(
                "auctions",
                queryset=PawnLoanAuction.objects.filter(
                    state="COMPLETED", current_state_sale__isnull=False
                ),
                to_attr="register_current_auctions",
            ),
            Prefetch(
                "change_log",
                queryset=LoanChangeLog.objects.filter(
                    event_kind="COLLATERAL_CORRECTED"
                ).order_by("pk"),
                to_attr="register_corrections",
            ),
        )
    )
    current = []
    closed_positions = []
    with_collateral = []
    for loan in loans:
        is_current = PawnLoanCurrentBalance.accepted_for(loan) is not None
        if is_current:
            current.append(loan)
        if loan.is_imported_closed_position:
            closed_positions.append(loan)
        if is_current or loan.register_corrections:
            with_collateral.append(loan)
    if closed_positions:
        from ..services.closed_principal_corrections import correction_prefetch

        prefetch_related_objects(
            closed_positions,
            "historical_import__archive_evidence",
            correction_prefetch(),
        )
    if with_collateral:
        prefetch_related_objects(
            with_collateral,
            Prefetch(
                "collateral_items",
                queryset=PawnCollateralItem.objects.order_by("pk"),
                to_attr="register_collateral_items",
            ),
        )
    if current:
        prefetch_related_objects(
            current,
            Prefetch(
                "change_log",
                queryset=LoanChangeLog.objects.filter(
                    event_kind="CURRENT_STATE_ORIGINATED"
                )
                .annotate(
                    issuance_cancelled=Exists(
                        issuance_cancellations().filter(
                            loan_id=OuterRef("loan_id"),
                            created_at__date__lte=cutoff,
                        )
                    )
                )
                .order_by("pk"),
                to_attr="register_current_origins",
            ),
        )
    tickets = {}
    for ticket in LoanDocumentIssue.objects.filter(
        workspace=workspace,
        document_type="loan_ticket",
        source_type="PawnLoan",
        source_id__in=[str(l.pk) for l in loans],
        issue_kind="OFFICIAL",
        source_snapshot__isnull=False,
    ).order_by("issued_at", "pk"):
        tickets.setdefault(ticket.source_id, []).append(ticket)
    from apps.tenant_apps.data_portability.source_particulars import (
        imported_loan_particulars,
    )

    imported = imported_loan_particulars(
        [
            l
            for l in loans
            if any(e.event_kind == "MIGRATION_OPENING" for e in l.register_events)
        ]
    )
    mapping = {loan.pk: loan for loan in loans}
    if len(mapping) != len(ids):
        raise ValueError(
            "The selected loan records changed. Generate the report again."
        )
    return [
        _entry(
            mapping[pk],
            tickets,
            start=start,
            end=end,
            cutoff=cutoff,
            imported_particulars=imported.get(pk),
        )
        for pk in ids
    ]
