"""Export the Workspace's accepted business rows and retained auction facts."""

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from itertools import batched
import json
from tempfile import TemporaryFile

from django.db.models import F, OuterRef, Subquery, TextField, prefetch_related_objects
from django.db.models.fields.json import KeyTextTransform
from django.db.models.functions import Cast, Coalesce, JSONObject
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from apps.tenant_apps.loans.domain.agreed_interest import INTEREST_TERM_FIELDS
from apps.tenant_apps.loans.domain.assignment_handover import ASSIGNMENT_HANDOVER_FIELDS
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanAuction,
    PawnLoanAuctionItem,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanReleaseItem,
)
from apps.tenant_apps.loans.selectors.balances import calculate_pawn_loan_balance
from apps.tenant_apps.loans.selectors.servicing_contract import (
    resolve_servicing_contract,
)
from apps.tenant_apps.loans.selectors.loan_cash import confirmed_payout_cash
from apps.tenant_apps.loans.selectors.retained_agreement import (
    original_payout_deductions,
    retained_agreed_interest,
    retained_payout,
)
from apps.tenant_apps.party.models import Party, PartyAddress
from apps.tenant_apps.rates.models import Rate

LOAN_DESTINATION_COLUMNS = (
    "license_number",
    "series_code",
    "product_code",
    "product_version",
)

LOAN_RELEASE_FIELDS = (
    "is_full_release",
    "settlement_amount",
    "principal_amount",
    "interest_amount",
    "fee_amount",
)
LOAN_RELEASE_COLUMNS = tuple(f"release_{field}" for field in LOAN_RELEASE_FIELDS)
LOAN_PAYOUT_COLUMNS = ("advance_interest_deducted", "fees_deducted_at_payout")
LOAN_CONFIRMED_PAYOUT_FIELDS = (
    "principal",
    "advance_interest",
    "deducted_fees",
    "net_cash",
)
LOAN_CONFIRMED_PAYOUT_COLUMNS = (
    "confirmed_payout_date",
    *(f"confirmed_payout_{field}" for field in LOAN_CONFIRMED_PAYOUT_FIELDS),
)
PAYMENT_PAYER_COLUMNS = ("paid_by",)
LOAN_INTEREST_POSITION_COLUMNS = (
    "interest_recognized_through",
    "interest_rounding_carry",
    "interest_review_required",
)
LOAN_RELEASE_HOLD_COLUMNS = ("release_hold_reference", "release_hold_reason")
LOAN_BORROWER_HANDOVER_COLUMNS = (
    "release_borrower_collector_name",
    "release_borrower_collector_code",
)
LOAN_AGENT_HANDOVER_COLUMNS = (
    "release_agent_name",
    "release_agent_declaration_reference",
)
LOAN_LOST_TICKET_HANDOVER_COLUMNS = (
    "release_lost_ticket_declaration_reference",
    "release_lost_ticket_security_reference",
)
REPRESENTATIVE_HANDOVER_FIELDS = (
    "name",
    "court_order_reference",
    "declaration_reference",
    "bond_reference",
)
LOAN_REPRESENTATIVE_HANDOVER_COLUMNS = tuple(
    f"release_representative_{field}" for field in REPRESENTATIVE_HANDOVER_FIELDS
)
LOAN_ASSIGNMENT_HANDOVER_COLUMNS = tuple(
    f"release_assignment_{field}" for field in ASSIGNMENT_HANDOVER_FIELDS
)
LOAN_OWNERSHIP_HANDOVER_COLUMN = "release_ownership_handover"

COLLATERAL_RELEASE_COLUMNS = ("release_item_number", "returned_at")
COLLATERAL_INTEREST_POSITION_COLUMNS = (
    "principal_allocation_order",
    "remaining_principal",
    "period_start_principal",
    "advance_interest_remaining",
)

COLLATERAL_TERMS_COLUMNS = (
    "allocated_principal",
    "monthly_interest_rate",
    "interest_rate_override",
    "interest_override_reason",
)

SHEETS = {
    "Customers": (
        "customer_id",
        "customer_code",
        "customer_type",
        "display_name",
        "legal_name",
        "relation_label",
        "relation_name",
        "primary_phone",
        "primary_email",
        "tax_pan",
        "gstin",
        "risk_level",
        "credit_hold",
        "status",
        "address_line_1",
        "address_line_2",
        "area",
        "city",
        "state",
        "postal_code",
        "country",
    ),
    "Loans": (
        "loan_id",
        "loan_number",
        "customer_id",
        "status",
        "loan_date",
        "principal_amount",
        "monthly_interest_rate",
        "tenure_months",
        "principal_outstanding",
        "interest_outstanding",
        "fees_outstanding",
        "position_date",
        "release_number",
        "release_date",
        "imported_closed_position",
        *LOAN_DESTINATION_COLUMNS,
        *LOAN_RELEASE_COLUMNS,
        *INTEREST_TERM_FIELDS,
        "interest_basis",
        *LOAN_PAYOUT_COLUMNS,
        *LOAN_INTEREST_POSITION_COLUMNS,
        *LOAN_RELEASE_HOLD_COLUMNS,
        *LOAN_BORROWER_HANDOVER_COLUMNS,
        *LOAN_AGENT_HANDOVER_COLUMNS,
        *LOAN_LOST_TICKET_HANDOVER_COLUMNS,
        *LOAN_REPRESENTATIVE_HANDOVER_COLUMNS,
        *LOAN_ASSIGNMENT_HANDOVER_COLUMNS,
        LOAN_OWNERSHIP_HANDOVER_COLUMN,
        *LOAN_CONFIRMED_PAYOUT_COLUMNS,
        "current_pawn_terms",
        "unknown_rules_recorded_on",
    ),
    "Collateral": (
        "collateral_id",
        "loan_id",
        "description",
        "quantity",
        "metal",
        "gross_weight_g",
        "net_weight_g",
        "purity_percent",
        "appraised_value",
        "custody_state",
        *COLLATERAL_TERMS_COLUMNS,
        *COLLATERAL_RELEASE_COLUMNS,
        *COLLATERAL_INTEREST_POSITION_COLUMNS,
    ),
    "Payments": (
        "payment_id",
        "loan_id",
        "payment_date",
        "principal_paid",
        "interest_paid",
        "fees_paid",
        "status",
        "note",
        "void_reason",
        *PAYMENT_PAYER_COLUMNS,
    ),
    "Rates": (
        "rate_id",
        "metal",
        "purity",
        "currency",
        "buying_rate_per_g",
        "selling_rate_per_g",
        "effective_at",
        "source_name",
        "source_location",
        "tax_included",
        "status",
        "reason",
    ),
}


class SimpleBusinessExportError(ValueError):
    pass


AUCTION_EVIDENCE_SHEETS = {
    "Auctions": (
        "auction_number",
        "loan_id",
        "attempt_number",
        "state",
        "notice_date",
        "scheduled_date",
        "started_at",
        "completed_at",
        "cancelled_at",
        "cancellation_reason",
        "buyer_name",
        "buyer_reference",
        "sale_date",
        "gross_proceeds_inr",
        "sale_costs_inr",
        "sale_reference",
        "sale_cost_reference",
        "pawnbroker_is_buyer",
        "principal_applied_inr",
        "interest_applied_inr",
        "fees_applied_inr",
        "recovery_applied_inr",
        "shortfall_inr",
        "surplus_inr",
        "remittance_date",
        "remittance_inr",
        "remitter",
        "remittance_reference",
        "payment_id",
        "legacy_recovery_event_id",
        "remittance_recording",
    ),
    "Auction items": (
        "auction_number",
        "collateral_id",
        "disposed_at",
        "description",
        "metal",
        "gross_weight_g",
        "net_weight_g",
        "purity_percent",
        "appraised_value_inr",
    ),
    "Auction surplus": (
        "auction_number",
        "loan_id",
        "action",
        "occurred_on",
        "amount_inr",
        "reference",
        "recipient",
        "no_demand_confirmed",
    ),
}


_TEXT_ALIGNMENT = Alignment(vertical="top")


def _append(sheet, values, *, header=False):
    cells = []
    for value in values:
        # A bare None preserves the column offset without serializing an empty cell.
        if value is None or (isinstance(value, str) and not value):
            cells.append(None)
            continue
        if isinstance(value, datetime) and timezone.is_aware(value):
            value = timezone.make_naive(value, timezone.get_current_timezone())
        cell = WriteOnlyCell(sheet, value=value)
        if isinstance(value, str):
            cell.data_type = "s"
            cell.alignment = _TEXT_ALIGNMENT
        elif isinstance(value, Decimal):
            cell.number_format = "#,##0.00##"
        elif isinstance(value, datetime):
            cell.number_format = "yyyy-mm-dd hh:mm"
        elif isinstance(value, date):
            cell.number_format = "yyyy-mm-dd"
        if header:
            cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        cells.append(cell)
    sheet.append(cells)


def _business_key(prefix, value):
    return f"{prefix}:{value}"


def _auction_rows(auctions):
    allocation = (
        PawnLoanPayment.objects.filter(
            workspace_id=OuterRef("workspace_id"),
            loan_id=OuterRef("loan_id"),
        )
        .alias(id_text=Cast("pk", TextField()))
        .filter(id_text=OuterRef("allocation_id"))
    )
    auctions = auctions.alias(
        allocation_id=Coalesce(
            KeyTextTransform("payment_id", "current_state_remittance"),
            KeyTextTransform("payment_id", "current_state_sale"),
        ),
    ).annotate(allocation_key=Subquery(allocation.values("public_id")[:1]))
    for auction in auctions.iterator(chunk_size=1000):
        sale = auction.current_state_sale or {}
        receipt = (
            auction.current_state_remittance or sale.get("receipt_at_sale_entry") or {}
        )
        yield (
            auction.auction_number,
            _business_key("loan", auction.loan_id),
            auction.attempt_number,
            auction.state,
            auction.notice_date,
            auction.scheduled_date,
            auction.started_at,
            auction.completed_at,
            auction.cancelled_at,
            auction.cancellation_reason,
            auction.buyer_name,
            auction.buyer_reference,
            sale.get("effective_date"),
            _auction_amount(sale.get("gross_proceeds")),
            _auction_amount(sale.get("sale_costs")),
            sale.get("sale_reference"),
            sale.get("sale_cost_reference"),
            sale.get("pawnbroker_is_buyer"),
            auction.principal_amount,
            auction.interest_amount,
            auction.fee_amount,
            auction.recovery_amount,
            _auction_amount(sale.get("shortfall")),
            _auction_amount(sale.get("surplus")),
            receipt.get("received_on"),
            _auction_amount(receipt.get("amount")),
            receipt.get("paid_by"),
            receipt.get("reference"),
            str(auction.allocation_key) if auction.allocation_key else None,
            auction.loan_event_id,
            (
                "WITH_SALE"
                if sale.get("receipt_at_sale_entry")
                else "LATER" if auction.current_state_remittance else None
            ),
        )


def _auction_amount(value):
    return Decimal(str(value)) if value not in (None, "", "None") else None


def _auction_items(workspace_id):
    items = PawnLoanAuctionItem.objects.filter(
        workspace_id=workspace_id
    ).select_related("auction", "collateral_item")
    for item in items.iterator(chunk_size=1000):
        snapshot = item.snapshot
        yield (
            item.auction.auction_number,
            str(item.collateral_item.public_id),
            item.disposed_at,
            snapshot.get("description"),
            snapshot.get("metal"),
            _auction_amount(snapshot.get("gross_weight")),
            _auction_amount(snapshot.get("net_weight")),
            _auction_amount(snapshot.get("purity_percentage")),
            _auction_amount(snapshot.get("latest_appraised_value")),
        )


def _auction_surplus_rows(entries):
    for entry in entries.iterator(chunk_size=1000):
        evidence = entry.metadata
        yield (
            evidence["auction_number"],
            _business_key("loan", entry.loan_id),
            evidence["action"],
            evidence["occurred_on"],
            _auction_amount(evidence["amount"]),
            evidence["reference"],
            evidence["recipient"],
            evidence.get("no_demand_confirmed"),
        )


def _customer_rows(workspace_id):
    addresses = {}
    for row in (
        PartyAddress.objects.filter(workspace_id=workspace_id)
        .order_by("party_id", "-is_default", "id")
        .iterator(chunk_size=1000)
    ):
        addresses.setdefault(row.party_id, row)
    for party in (
        Party.objects.filter(workspace_id=workspace_id)
        .order_by("party_code", "id")
        .iterator(chunk_size=1000)
    ):
        address = addresses.get(party.pk)
        yield (
            party.party_code,
            party.party_code,
            party.party_type,
            party.display_name,
            party.legal_name,
            party.relation_label,
            party.relation_name,
            party.primary_phone,
            party.primary_email,
            party.tax_pan,
            party.gstin,
            party.risk_level,
            party.credit_hold,
            party.status,
            *(
                getattr(address, name, "") if address else ""
                for name in (
                    "line1",
                    "line2",
                    "area",
                    "city",
                    "state",
                    "postal_code",
                    "country",
                )
            ),
        )


def _confirmed_payout_cells(loan):
    snapshot = loan.workbook_payout
    if loan.state not in {"ACTIVE", "CLOSED"} or not snapshot:
        return (None,) * len(LOAN_CONFIRMED_PAYOUT_COLUMNS)
    try:
        confirmed_payout_cash(snapshot)
        day = date.fromisoformat(snapshot["date"])
        amounts = tuple(
            Decimal(str(snapshot[field])) for field in LOAN_CONFIRMED_PAYOUT_FIELDS
        )
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError) as exc:
        raise SimpleBusinessExportError(
            f"Review the confirmed payout for loan {loan.loan_number} before exporting."
        ) from exc
    # Excel numeric cells retain up to 15 significant digits.
    return (
        day,
        *(
            (
                format(amount, "f")
                if len(amount.normalize().as_tuple().digits) > 15
                else amount
            )
            for amount in amounts
        ),
    )


def _loans_with_recorded_history(loans, balances):
    for batch in batched(loans.iterator(chunk_size=1000), 100):
        legacy = [
            loan for loan in batch if loan.state == "ACTIVE" and loan.pk not in balances
        ]
        prefetch_related_objects(legacy, "loan_events", "collateral_items")
        yield from batch


def _loan_rows(workspace_id, as_of_date, balances):
    release_rows = (
        PawnLoanRelease.objects.filter(
            workspace_id=workspace_id, loan_id=OuterRef("pk"), reversal__isnull=True
        )
        .order_by("-effective_date", "-id")
        .annotate(
            workbook_release=JSONObject(
                release_number=F("release_number"),
                effective_date=F("effective_date"),
                is_full_release=F("is_full_release"),
                **{
                    field: Cast(field, TextField())
                    for field in LOAN_RELEASE_FIELDS
                    if field != "is_full_release"
                },
                borrower_handover=JSONObject(
                    **{
                        field: F(f"valuation_snapshot__borrower_handover__{field}")
                        for field in (
                            "name",
                            "party_code",
                            "lost_ticket_declaration_reference",
                            "lost_ticket_security_reference",
                        )
                    }
                ),
                agent_handover=JSONObject(
                    name=F("valuation_snapshot__agent_handover__name"),
                    declaration_reference=F(
                        "valuation_snapshot__agent_handover__declaration_reference"
                    ),
                ),
                representative_handover=JSONObject(
                    **{
                        field: F(
                            f"valuation_snapshot__representative_handover__{field}"
                        )
                        for field in REPRESENTATIVE_HANDOVER_FIELDS
                    }
                ),
                assignment_handover=F("valuation_snapshot__assignment_handover"),
                ownership_handover=F("valuation_snapshot__ownership_handover"),
            )
        )
    )
    payout_evidence = LoanChangeLog.objects.filter(
        workspace_id=workspace_id,
        loan_id=OuterRef("pk"),
        event_kind="CURRENT_STATE_ORIGINATED",
        metadata__has_key="payout",
    ).order_by()
    loans = (
        PawnLoan.objects.filter(workspace_id=workspace_id)
        .select_related(
            "borrower",
            "license",
            "series",
            "policy_snapshot",
            "disbursal_snapshot__loan_event__reversed_by_event",
        )
        .prefetch_related("product_version__product")
        .annotate(
            workbook_payout=Subquery(payout_evidence.values("metadata__payout")[:1]),
            workbook_release=Subquery(release_rows.values("workbook_release")[:1]),
        )
        .order_by("id")
    )
    for loan in _loans_with_recorded_history(loans, balances):
        payout = retained_payout(loan)
        terms = (
            loan.agreed_interest_terms or retained_agreed_interest(loan, payout) or {}
        )
        advance, deducted = original_payout_deductions(loan, payout)
        balance = balances.get(loan.pk)
        release = loan.workbook_release or {}
        borrower_handover = release.get("borrower_handover") or {}
        agent = release.get("agent_handover") or {}
        representative = release.get("representative_handover") or {}
        assignment = release.get("assignment_handover") or {}
        ownership_handover = release.get("ownership_handover")
        ownership = (
            json.dumps(ownership_handover, separators=(",", ":"))
            if ownership_handover
            else None
        )
        if ownership and len(ownership) > 32767:
            raise SimpleBusinessExportError(
                f"The ownership evidence for loan {loan.loan_number} exceeds the Excel cell limit."
            )
        interest_position = (
            balance.interest_position if balance and loan.state == "ACTIVE" else None
        ) or {}
        if balance is None and loan.state == "CLOSED":
            principal = interest = fees = Decimal("0")
            position_date = as_of_date
        elif balance is None and loan.state in {"DRAFT", "APPROVED", "CANCELLED"}:
            principal = interest = fees = Decimal("0")
            position_date = loan.loan_date or as_of_date
        elif balance is None and loan.state == "ACTIVE":
            # Export recorded debt only. Validate frozen origins, but do not
            # forecast interest, compute delinquency or quote a settlement.
            resolve_servicing_contract(loan, as_of_date=as_of_date)
            recorded = calculate_pawn_loan_balance(
                loan,
                events=loan.loan_events.all(),
                collateral_items=loan.collateral_items.all(),
                policy_snapshot=loan.policy_snapshot,
                as_of_date=as_of_date,
                pending_delivery_blocks=False,
            )
            principal = recorded.principal_outstanding
            interest = recorded.interest_outstanding
            fees = recorded.fees_outstanding
            position_date = as_of_date
        elif balance is None:
            raise SimpleBusinessExportError(
                "Review the unsupported loan state before export."
            )
        else:
            principal = balance.principal_outstanding
            interest = balance.interest_outstanding
            fees = balance.fees_outstanding
            position_date = balance.position_date
        yield (
            _business_key("loan", loan.pk),
            loan.loan_number or "",
            loan.borrower.party_code,
            loan.state,
            loan.loan_date,
            loan.principal_amount,
            loan.monthly_interest_rate,
            loan.tenure_months,
            principal,
            interest,
            fees,
            position_date,
            release.get("release_number", ""),
            date.fromisoformat(release["effective_date"]) if release else None,
            loan.is_imported_closed_position,
            loan.license.license_number,
            loan.series.code,
            loan.product_version.product.code if loan.product_version_id else None,
            loan.product_version.version if loan.product_version_id else None,
            release.get("is_full_release"),
            *(
                Decimal(release[field]) if release else None
                for field in LOAN_RELEASE_FIELDS[1:]
            ),
            *(terms.get(field) for field in INTEREST_TERM_FIELDS),
            terms.get("interest_basis"),
            advance,
            deducted,
            interest_position.get("through"),
            interest_position.get("rounding_carry"),
            True if balance and balance.interest_review_required else None,
            balance.release_hold_reference if balance else "",
            balance.release_hold_reason if balance else "",
            borrower_handover.get("name"),
            borrower_handover.get("party_code"),
            agent.get("name"),
            agent.get("declaration_reference"),
            borrower_handover.get("lost_ticket_declaration_reference"),
            borrower_handover.get("lost_ticket_security_reference"),
            *(representative.get(field) for field in REPRESENTATIVE_HANDOVER_FIELDS),
            *(assignment.get(field) for field in ASSIGNMENT_HANDOVER_FIELDS),
            ownership,
            *_confirmed_payout_cells(loan),
            (
                True
                if not loan.product_version_id and not loan.is_imported_closed_position
                else None
            ),
            loan.unknown_rules_recorded_on,
        )


def _collateral_rows(workspace_id, balances):
    allocation_orders = defaultdict(int)
    latest_releases = PawnLoanRelease.objects.filter(
        workspace_id=workspace_id, loan_id=OuterRef("loan_id"), reversal__isnull=True
    ).order_by("-effective_date", "-id")
    release_items = (
        PawnLoanReleaseItem.objects.filter(
            workspace_id=workspace_id,
            collateral_item_id=OuterRef("pk"),
            release_id=OuterRef("workbook_latest_release_id"),
        )
        .order_by()
        .annotate(
            workbook_release=JSONObject(
                number=F("release__release_number"), returned_at=F("returned_at")
            )
        )
    )
    rows = (
        PawnCollateralItem.objects.filter(workspace_id=workspace_id)
        .alias(workbook_latest_release_id=Subquery(latest_releases.values("pk")[:1]))
        .annotate(
            workbook_loan_state=F("loan__state"),
            workbook_release=Subquery(release_items.values("workbook_release")[:1]),
        )
        .order_by("id")
    )
    for item in rows.iterator(chunk_size=1000):
        release = item.workbook_release or {}
        returned_at = release.get("returned_at")
        order, position = None, {}
        balance = balances.get(item.loan_id)
        if (
            balance
            and balance.interest_position
            and item.workbook_loan_state == "ACTIVE"
        ):
            position = balance.interest_position["items"][str(item.pk)]
            allocation_orders[item.loan_id] += 1
            order = allocation_orders[item.loan_id]
        yield (
            str(item.public_id),
            _business_key("loan", item.loan_id),
            item.description,
            item.quantity,
            item.metal,
            item.gross_weight,
            item.net_weight,
            item.purity_percentage,
            item.latest_appraised_value,
            item.custody_state,
            item.allocated_principal,
            item.monthly_interest_rate,
            item.interest_rate_override,
            item.interest_override_reason,
            release.get("number"),
            datetime.fromisoformat(returned_at).isoformat() if returned_at else None,
            order,
            position.get("principal"),
            position.get("period_principal"),
            position.get("advance_remaining"),
        )


def _payment_rows(workspace_id):
    rows = PawnLoanPayment.objects.filter(workspace_id=workspace_id).order_by("id")
    for payment in rows.iterator(chunk_size=1000):
        yield (
            str(payment.public_id),
            _business_key("loan", payment.loan_id),
            payment.payment_date,
            payment.principal_paid,
            payment.interest_paid,
            payment.fees_paid,
            payment.status,
            payment.note,
            payment.void_reason,
            payment.paid_by,
        )


def _rate_rows(workspace_id):
    rows = (
        Rate.objects.filter(workspace_id=workspace_id, successor__isnull=True)
        .select_related("rate_source")
        .order_by("id")
    )
    for rate in rows.iterator(chunk_size=1000):
        yield (
            _business_key("rate", rate.pk),
            rate.metal,
            rate.purity,
            rate.currency,
            rate.buying_rate,
            rate.selling_rate,
            rate.effective_at,
            rate.rate_source.name,
            rate.rate_source.location,
            rate.rate_source.tax_included,
            rate.record_status.upper(),
            rate.reason,
        )


def export_simple_business_data(
    *, workspace_id, as_of_date=None, include_auction_evidence=False, form_e_review=None
):
    """Return a values-only workbook. This function does not mutate business data."""
    from .simple_business_import import (
        MAX_ROWS_PER_SHEET,
        SimpleBusinessImportError,
        _preflight,
    )

    as_of_date = as_of_date or timezone.localdate()
    workbook = Workbook(write_only=True)
    balance_rows = PawnLoanCurrentBalance.objects.filter(workspace_id=workspace_id)
    balances, balance_versions = {}, {}
    for row in balance_rows.iterator(chunk_size=1000):
        balance_versions[row.loan_id] = (row.revision, row.source)
        if row.source == PawnLoanCurrentBalance.Source.CURRENT_STATE:
            balances[row.loan_id] = row
    sources = {
        "Customers": _customer_rows(workspace_id),
        "Loans": _loan_rows(workspace_id, as_of_date, balances),
        "Collateral": _collateral_rows(workspace_id, balances),
        "Payments": _payment_rows(workspace_id),
        "Rates": _rate_rows(workspace_id),
    }
    auctions = PawnLoanAuction.objects.filter(workspace_id=workspace_id)
    surplus = LoanChangeLog.objects.filter(
        workspace_id=workspace_id,
        event_kind="AUCTION_SURPLUS_RECORDED",
    ).order_by("pk")
    auction_versions = (
        dict(auctions.values_list("pk", "updated_at"))
        if include_auction_evidence
        else {}
    )
    surplus_ids = (
        list(surplus.values_list("pk", flat=True)) if include_auction_evidence else []
    )
    sheets = dict(SHEETS)
    if auction_versions:
        sheets.update(AUCTION_EVIDENCE_SHEETS)
        sources.update(
            {
                "Auctions": _auction_rows(auctions),
                "Auction items": _auction_items(workspace_id),
                "Auction surplus": _auction_surplus_rows(surplus),
            }
        )
    for name, headers in sheets.items():
        sheet = workbook.create_sheet(name)
        sheet.freeze_panes = "A2"
        for index, label in enumerate(headers, 1):
            limit = 38 if label in LOAN_CONFIRMED_PAYOUT_COLUMNS else 28
            sheet.column_dimensions[get_column_letter(index)].width = min(
                limit, max(14, len(label) + 2)
            )
        _append(sheet, headers, header=True)
        for count, row in enumerate(sources[name], 1):
            if count > MAX_ROWS_PER_SHEET:
                # Finalize openpyxl's temporary sheets without publishing a partial file.
                with TemporaryFile() as discard:
                    workbook.save(discard)
                raise SimpleBusinessExportError(
                    f"{name} exceeds {MAX_ROWS_PER_SHEET:,} records. Prepare a complete business copy instead."
                )
            _append(sheet, row)
    if form_e_review is not None:
        from apps.tenant_apps.loans.services.pledge_book_snapshot import (
            append_form_e_review,
        )

        workspace, actor = form_e_review
        if workspace.pk != workspace_id:
            raise SimpleBusinessExportError(
                "Form E review must match the exported Workspace."
            )
        try:
            append_form_e_review(
                workbook,
                workspace=workspace,
                actor=actor,
                cutoff=as_of_date,
                caption=f"{workspace.name} | Activity through {as_of_date:%d %b %Y}",
            )
        except ValueError as exc:
            raise SimpleBusinessExportError(
                "The Form E review could not be completed. Retry, or export Business Data and use the Form E filters separately."
            ) from exc
    output = BytesIO()
    workbook.save(output)
    latest_balance_versions = {
        loan_id: (revision, source)
        for loan_id, revision, source in balance_rows.values_list(
            "loan_id", "revision", "source"
        )
    }
    if latest_balance_versions != balance_versions:
        raise SimpleBusinessExportError(
            "A loan balance changed during export. Request a new workbook."
        )
    if include_auction_evidence and (
        auction_versions != dict(auctions.values_list("pk", "updated_at"))
        or surplus_ids != list(surplus.values_list("pk", flat=True))
    ):
        raise SimpleBusinessExportError(
            "Auction evidence changed during export. Request a new workbook."
        )
    content = output.getvalue()

    try:
        _preflight(content)
    except SimpleBusinessImportError as exc:
        raise SimpleBusinessExportError(
            "The combined workbook exceeds the import limits. Export Business Data and Form E separately."
            if form_e_review is not None
            else "The workbook exceeds Excel exchange limits. Prepare a complete business copy instead."
        ) from exc
    return content
