"""Plain five-sheet export of the Workspace's accepted current business rows."""

from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
import json

from django.db.models import F, OuterRef, Subquery
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from apps.tenant_apps.loans.domain.agreed_interest import INTEREST_TERM_FIELDS
from apps.tenant_apps.loans.domain.assignment_handover import ASSIGNMENT_HANDOVER_FIELDS
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanReleaseItem,
)
from apps.tenant_apps.loans.selectors.current_position import get_current_loan_position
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
    "name", "court_order_reference", "declaration_reference", "bond_reference",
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
        *LOAN_PAYOUT_COLUMNS,
        *LOAN_INTEREST_POSITION_COLUMNS,
        *LOAN_RELEASE_HOLD_COLUMNS,
        *LOAN_BORROWER_HANDOVER_COLUMNS,
        *LOAN_AGENT_HANDOVER_COLUMNS,
        *LOAN_LOST_TICKET_HANDOVER_COLUMNS,
        *LOAN_REPRESENTATIVE_HANDOVER_COLUMNS,
        *LOAN_ASSIGNMENT_HANDOVER_COLUMNS,
        LOAN_OWNERSHIP_HANDOVER_COLUMN,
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


def _safe_text(value):
    if not isinstance(value, str):
        return value
    # Treat owner-entered strings as data even when a spreadsheet would parse them.
    return value


def _append(sheet, values, *, header=False):
    cells = []
    for value in values:
        if isinstance(value, datetime) and timezone.is_aware(value):
            value = timezone.make_naive(value, timezone.get_current_timezone())
        cell = WriteOnlyCell(sheet, value=_safe_text(value))
        if isinstance(value, str):
            cell.data_type = "s"
            cell.alignment = Alignment(vertical="top")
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


def _customer_rows(workspace_id):
    addresses = {}
    for row in PartyAddress.objects.filter(workspace_id=workspace_id).order_by(
        "party_id", "-is_default", "id"
    ):
        addresses.setdefault(row.party_id, row)
    for party in Party.objects.filter(workspace_id=workspace_id).order_by(
        "party_code", "id"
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


def _loan_rows(workspace_id, as_of_date, balances):
    releases = PawnLoanRelease.objects.filter(
        workspace_id=workspace_id, loan_id=OuterRef("pk")
    ).order_by("-effective_date", "-id")
    loans = (
        PawnLoan.objects.filter(workspace_id=workspace_id)
        .select_related(
            "borrower",
            "license",
            "series",
            "product_version__product",
            "policy_snapshot",
            "disbursal_snapshot__loan_event__reversed_by_event",
        )
        .annotate(
            workbook_release_number=Subquery(releases.values("release_number")[:1]),
            workbook_release_date=Subquery(releases.values("effective_date")[:1]),
            workbook_collector_name=Subquery(
                releases.values("valuation_snapshot__borrower_handover__name")[:1]
            ),
            workbook_collector_code=Subquery(
                releases.values("valuation_snapshot__borrower_handover__party_code")[:1]
            ),
            workbook_agent_name=Subquery(
                releases.values("valuation_snapshot__agent_handover__name")[:1]
            ),
            workbook_agent_declaration=Subquery(
                releases.values(
                    "valuation_snapshot__agent_handover__declaration_reference"
                )[:1]
            ),
            workbook_lost_ticket_declaration=Subquery(
                releases.values(
                    "valuation_snapshot__borrower_handover__lost_ticket_declaration_reference"
                )[:1]
            ),
            workbook_lost_ticket_security=Subquery(
                releases.values(
                    "valuation_snapshot__borrower_handover__lost_ticket_security_reference"
                )[:1]
            ),
            **{
                f"workbook_representative_{field}": Subquery(
                    releases.values(f"valuation_snapshot__representative_handover__{field}")[:1]
                )
                for field in REPRESENTATIVE_HANDOVER_FIELDS
            },
            **{
                f"workbook_release_{field}": Subquery(releases.values(field)[:1])
                for field in LOAN_RELEASE_FIELDS
            },
            workbook_assignment=Subquery(releases.values("valuation_snapshot__assignment_handover")[:1]),
            workbook_ownership=Subquery(releases.values("valuation_snapshot__ownership_handover")[:1]),
        )
        .order_by("id")
    )
    for loan in loans.iterator(chunk_size=1000):
        payout = retained_payout(loan)
        terms = (
            loan.agreed_interest_terms or retained_agreed_interest(loan, payout) or {}
        )
        advance, deducted = original_payout_deductions(loan, payout)
        balance = balances.get(loan.pk)
        ownership = json.dumps(loan.workbook_ownership, separators=(",", ":")) if loan.workbook_ownership else None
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
        elif balance is None:
            position = get_current_loan_position(loan.pk, as_of_date=as_of_date)
            principal = position.principal_outstanding
            interest = position.recorded_interest_outstanding
            fees = position.fees_outstanding
            position_date = as_of_date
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
            loan.workbook_release_number or "",
            loan.workbook_release_date,
            loan.is_imported_closed_position,
            loan.license.license_number,
            loan.series.code,
            loan.product_version.product.code if loan.product_version_id else None,
            loan.product_version.version if loan.product_version_id else None,
            *(
                getattr(loan, f"workbook_release_{field}")
                for field in LOAN_RELEASE_FIELDS
            ),
            *(terms.get(field) for field in INTEREST_TERM_FIELDS),
            advance,
            deducted,
            interest_position.get("through"),
            interest_position.get("rounding_carry"),
            True if balance and balance.interest_review_required else None,
            balance.release_hold_reference if balance else "",
            balance.release_hold_reason if balance else "",
            loan.workbook_collector_name,
            loan.workbook_collector_code,
            loan.workbook_agent_name,
            loan.workbook_agent_declaration,
            loan.workbook_lost_ticket_declaration,
            loan.workbook_lost_ticket_security,
            *(getattr(loan, f"workbook_representative_{field}") for field in REPRESENTATIVE_HANDOVER_FIELDS),
            *((loan.workbook_assignment or {}).get(field) for field in ASSIGNMENT_HANDOVER_FIELDS),
            ownership,
        )


def _collateral_rows(workspace_id, balances):
    allocation_orders = defaultdict(int)
    latest_releases = PawnLoanRelease.objects.filter(
        workspace_id=workspace_id, loan_id=OuterRef("loan_id")
    ).order_by("-effective_date", "-id")
    release_items = PawnLoanReleaseItem.objects.filter(
        workspace_id=workspace_id,
        collateral_item_id=OuterRef("pk"),
        release_id=OuterRef("workbook_latest_release_id"),
    ).order_by()
    rows = (
        PawnCollateralItem.objects.filter(workspace_id=workspace_id)
        .annotate(
            workbook_loan_state=F("loan__state"),
            workbook_latest_release_id=Subquery(latest_releases.values("pk")[:1]),
            workbook_item_release_number=Subquery(
                release_items.values("release__release_number")[:1]
            ),
            workbook_returned_at=Subquery(release_items.values("returned_at")[:1]),
        )
        .order_by("id")
    )
    for item in rows:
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
            item.workbook_item_release_number,
            (
                item.workbook_returned_at.isoformat()
                if item.workbook_returned_at
                else None
            ),
            order,
            position.get("principal"),
            position.get("period_principal"),
            position.get("advance_remaining"),
        )


def _payment_rows(workspace_id):
    rows = PawnLoanPayment.objects.filter(workspace_id=workspace_id).order_by("id")
    for payment in rows:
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
    for rate in rows:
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


def export_simple_business_data(*, workspace_id, as_of_date=None):
    """Return a values-only workbook. This function does not mutate business data."""
    as_of_date = as_of_date or timezone.localdate()
    workbook = Workbook(write_only=True)
    balance_rows = PawnLoanCurrentBalance.objects.filter(workspace_id=workspace_id)
    balances = {row.loan_id: row for row in balance_rows}
    sources = {
        "Customers": _customer_rows(workspace_id),
        "Loans": _loan_rows(workspace_id, as_of_date, balances),
        "Collateral": _collateral_rows(workspace_id, balances),
        "Payments": _payment_rows(workspace_id),
        "Rates": _rate_rows(workspace_id),
    }
    for name, headers in SHEETS.items():
        sheet = workbook.create_sheet(name)
        sheet.freeze_panes = "A2"
        for index, label in enumerate(headers, 1):
            sheet.column_dimensions[get_column_letter(index)].width = min(
                28, max(14, len(label) + 2)
            )
        _append(sheet, headers, header=True)
        for row in sources[name]:
            _append(sheet, row)
    output = BytesIO()
    workbook.save(output)
    if dict(balance_rows.values_list("loan_id", "revision")) != {
        loan_id: row.revision for loan_id, row in balances.items()
    }:
        raise SimpleBusinessExportError(
            "A loan balance changed during export. Request a new workbook."
        )
    return output.getvalue()
