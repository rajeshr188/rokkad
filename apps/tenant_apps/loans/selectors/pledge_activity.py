"""Annotation aid: recorded dates reveal late business events; never claims filing."""

from datetime import date
from types import SimpleNamespace

from django.db.models import Exists, OuterRef
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnLoanAuction,
    PawnLoanEvent,
    PawnLoanPayment,
    PledgeBookEntry,
    PawnLoanRelease,
    PawnLoanReleaseItem,
)
from apps.tenant_apps.loans.selectors.pledge_book import (
    COLLECTIONS,
    _current_payment_line,
    _current_release_particulars,
    _event_line,
    UNKNOWN,
)
from apps.tenant_apps.loans.services.pledge_book import authorize


def daily_activity(book, *, actor, start, end, basis="recorded"):
    authorize(book.workspace, actor)
    if (
        basis not in {"recorded", "business"}
        or not start <= end <= timezone.localdate()
    ):
        raise ValueError(
            "Choose valid dates and a recording-date or business-date filter."
        )
    kinds = (
        *COLLECTIONS,
        "REVERSAL",
        "RENEWAL_SETTLEMENT",
        "RENEWAL_OPENING",
        "DISBURSAL",
    )
    field = (
        "created_at__date__range" if basis == "recorded" else "effective_date__range"
    )
    events = list(
        PawnLoanEvent.objects.filter(
            workspace=book.workspace,
            loan__series=book.series,
            event_kind__in=kinds,
            **{field: (start, end)},
        )
        .select_related("loan", "created_by", "reversal_of")
        .order_by("created_at", "pk")[:501]
    )
    native = _current_activity(book, start=start, end=end, basis=basis)
    if len(events) + len(native) > 500:
        raise ValueError(
            "More than 500 events: narrow the date range before printing this activity list."
        )
    loan_ids = {event.loan_id for event in events} | {
        event.loan_id for event, _ in native
    }
    entries = {
        e.loan_id: e
        for e in PledgeBookEntry.objects.filter(
            loan_id__in=loan_ids, workspace=book.workspace
        ).select_related("batch__book")
    }
    releases = {
        r.loan_event_id: r
        for r in PawnLoanRelease.objects.filter(
            loan_event_id__in=[e.pk for e in events]
        ).select_related("batch_line")
    }
    reversed_ids = set(
        PawnLoanEvent.objects.filter(
            reversal_of_id__in=[e.pk for e in events]
        ).values_list("reversal_of_id", flat=True)
    )
    rows = []
    for event in events:
        if event.event_kind in COLLECTIONS:
            detail = _event_line(event, reversed_ids)
        elif event.event_kind == "REVERSAL":
            original = event.reversal_of
            detail = f"Reversal of event {original.pk} ({original.event_kind}, business date {original.effective_date:%d/%m/%Y}). Preserve the original and annotate the correction."
        elif event.event_kind.startswith("RENEWAL"):
            detail = "Renewal: review both linked pledges; not assumed to be a cash receipt or physical redemption."
            from .recorded_settlements import correction_label

            if correction_label(event):
                detail += " " + correction_label(event) + "."
        else:
            detail = "New payout: use the pending pledge queue. A later correction does not replace the saved page."
        release = releases.get(event.pk)
        line = getattr(release, "batch_line", None) if release else None
        if release:
            detail += (
                " Full redemption."
                if release.is_full_release
                else " Partial collateral release; remaining pledge continues."
            )
        if event.event_kind in {"RELEASE_RECEIPT", "AUCTION_RECOVERY"}:
            recipient = (
                line.collector_name
                if line
                else (
                    event.payload.get("release", {})
                    .get("paper_closure", {})
                    .get("collector_name")
                    or event.payload.get("auction", {}).get("buyer_name", UNKNOWN)
                )
            )
            detail += f" Recipient: {recipient}; recipient address: {UNKNOWN}."
        native.append((event, detail))
    for event, detail in sorted(native, key=lambda row: row[0].created_at):
        entry = entries.get(event.loan_id)
        rows.append(
            dict(
                event=event,
                entry=entry,
                detail=detail,
                reference=(
                    f"{entry.batch.book.reference}, pages {entry.first_page}-{entry.last_page}"
                    if entry
                    else "No saved page; check earlier paper book / pending queue"
                ),
                included=bool(
                    entry
                    and event.created_at <= entry.batch.created_at
                    and event.effective_date <= entry.batch.cutoff
                ),
                late=timezone.localdate(event.created_at) > event.effective_date,
            )
        )
    return rows


def _current_activity(book, *, start, end, basis):
    """Project actual current-state records using the existing activity table."""
    scope = {"workspace": book.workspace, "loan__series": book.series}
    date_range = (start, end)
    payment_date = (
        "recorded_at__date__range" if basis == "recorded" else "payment_date__range"
    )
    release_date = (
        "created_at__date__range" if basis == "recorded" else "effective_date__range"
    )
    payments = PawnLoanPayment.objects.filter(**scope).select_related(
        "loan", "recorded_by", "voided_by"
    )
    releases = (
        PawnLoanRelease.objects.filter(
            **scope,
            loan_event__isnull=True,
            **{release_date: date_range},
        )
        .filter(Exists(PawnLoanReleaseItem.objects.filter(release_id=OuterRef("pk"))))
        .select_related("loan", "created_by", "batch_line", "reversal")
    )
    sale_filter = (
        {"completed_at__date__range": date_range}
        if basis == "recorded"
        else {
            "current_state_sale__effective_date__range": (
                start.isoformat(),
                end.isoformat(),
            )
        }
    )
    auctions = PawnLoanAuction.objects.filter(
        **scope,
        state="COMPLETED",
        current_state_sale__isnull=False,
        **sale_filter,
    ).select_related("loan")

    def row(source, business_date, recorded_at, actor, detail):
        return (
            SimpleNamespace(
                loan=source.loan,
                loan_id=source.loan_id,
                effective_date=business_date,
                created_at=recorded_at,
                created_by=actor,
            ),
            detail,
        )

    result = []
    # Keep the recorded timestamp separate from the protected payout date.
    origins = LoanChangeLog.objects.filter(
        **scope,
        event_kind="CURRENT_STATE_ORIGINATED",
        metadata__payout__date__isnull=False,
    ).select_related("loan", "actor")
    if basis == "recorded":
        origins = origins.filter(created_at__date__range=date_range)
    else:
        origins = origins.filter(
            metadata__payout__date__range=(start.isoformat(), end.isoformat())
        )
    for origin in origins[:501]:
        try:
            business_date = date.fromisoformat(origin.metadata["payout"]["date"])
        except TypeError, ValueError:
            raise ValueError(
                "Review the invalid payout date before printing activity."
            ) from None
        source = (
            "Imported payout"
            if origin.metadata.get("source") == "business-workbook"
            else "Payout"
        )
        result.append(
            row(
                origin,
                business_date,
                origin.created_at,
                origin.actor,
                f"{source} evidence #{origin.pk}. Check the original ticket and any later corrections.",
            )
        )
    for payment in payments.filter(**{payment_date: date_range})[:501]:
        result.append(
            row(
                payment,
                payment.payment_date,
                payment.recorded_at,
                payment.recorded_by,
                _current_payment_line(payment, payment.payment_date),
            )
        )
    for payment in payments.filter(voided_at__date__range=date_range)[:501]:
        result.append(
            row(
                payment,
                timezone.localdate(payment.voided_at),
                payment.voided_at,
                payment.voided_by,
                f"Receipt {payment.pk} voided. Preserve the original and annotate the correction.",
            )
        )
    for release in releases[:501]:
        detail, recipient = _current_release_particulars(release)
        description = (
            f"Release {release.release_number} recorded by mistake. No handover took place."
            if getattr(release, "reversal", None)
            else f"{detail}. Recipient: {recipient}."
        )
        result.append(
            row(
                release,
                release.effective_date,
                release.created_at,
                release.created_by,
                description,
            )
        )
    for auction in auctions[:501]:
        sale_date = date.fromisoformat(auction.current_state_sale["effective_date"])
        result.append(
            row(
                auction,
                sale_date,
                auction.completed_at,
                None,
                f"Auction sale {auction.auction_number}. Purchaser: {auction.buyer_name}; address {UNKNOWN}.",
            )
        )
    return result
