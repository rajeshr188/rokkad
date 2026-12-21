"""Strict, read-only preview parser for the simple business XLSX contract."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
import json
import uuid
import zipfile

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from openpyxl import load_workbook
from apps.orgs.models import Company
from apps.tenant_apps.loans.domain.agreed_interest import (
    INTEREST_TERM_FIELDS,
    normalize_agreed_interest_terms,
    validate_payout_deductions,
)
from apps.tenant_apps.loans.domain.assignment_handover import (
    ASSIGNMENT_DATE_FIELDS,
    ASSIGNMENT_HANDOVER_FIELDS,
    ASSIGNMENT_REFERENCE_FIELDS,
    assignment_handover_evidence,
)
from apps.tenant_apps.loans.domain.current_state_interest import (
    InterestTranche,
    SimpleInterestPosition,
)
from apps.tenant_apps.loans.domain.interest import calculate_period_interest
from apps.tenant_apps.loans.domain.ownership_handover import ownership_handover_evidence
from apps.tenant_apps.loans.domain.representative_handover import (
    representative_handover_evidence,
)
from apps.tenant_apps.loans.domain.series_numbering import (
    TicketNumberError,
    TicketRegister,
    number_from_current_format,
)

from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanLicense,
    LoanNumberSequence,
    LoanProductVersion,
    LoanSeries,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanAuction,
    PawnLoanAuctionItem,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
    PawnLoanRelease,
    PawnLoanReleaseItem,
)
from apps.tenant_apps.loans.selectors.loan_cash import confirmed_payout_cash
from apps.tenant_apps.loans.services.auction_surplus import record_auction_surplus
from apps.tenant_apps.loans.services.pawn_auctions import PawnAuctionError
from apps.tenant_apps.loans.services.action_access import require_workspace_action
from apps.tenant_apps.loans.services.pledge_book_snapshot import FORM_E_REVIEW_SHEETS
from apps.tenant_apps.loans.services.current_state_payoff import store_interest_position
from apps.tenant_apps.loans.services.recorded_numbers import (
    identity,
    licence_ticket_references,
    ticket_reference_index,
)
from apps.tenant_apps.loans.selectors.series_chronology import (
    read_ticket_register,
    reviewed_retained_ticket_numbers,
)
from apps.tenant_apps.party.models import Party, PartyAddress
from apps.tenant_apps.rates.models import Rate, RateSource

from .simple_business_data import (
    AUCTION_EVIDENCE_SHEETS,
    COLLATERAL_TERMS_COLUMNS,
    COLLATERAL_RELEASE_COLUMNS,
    COLLATERAL_INTEREST_POSITION_COLUMNS,
    LOAN_DESTINATION_COLUMNS,
    LOAN_ASSIGNMENT_HANDOVER_COLUMNS,
    LOAN_BORROWER_HANDOVER_COLUMNS,
    LOAN_AGENT_HANDOVER_COLUMNS,
    LOAN_LOST_TICKET_HANDOVER_COLUMNS,
    LOAN_OWNERSHIP_HANDOVER_COLUMN,
    LOAN_INTEREST_POSITION_COLUMNS,
    LOAN_PAYOUT_COLUMNS,
    LOAN_CONFIRMED_PAYOUT_COLUMNS,
    LOAN_CONFIRMED_PAYOUT_FIELDS,
    LOAN_RELEASE_COLUMNS,
    LOAN_RELEASE_HOLD_COLUMNS,
    LOAN_REPRESENTATIVE_HANDOVER_COLUMNS,
    PAYMENT_PAYER_COLUMNS,
    REPRESENTATIVE_HANDOVER_FIELDS,
    SHEETS,
)

MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_EXPANDED_BYTES = 64 * 1024 * 1024
MAX_ROWS_PER_SHEET = 100_000
FORBIDDEN_PARTS = ("vbaProject", "externalLinks/", "embeddings/", "connections.xml")


class SimpleBusinessImportError(ValueError):
    pass


@dataclass(frozen=True)
class SimpleBusinessPreview:
    rows: dict[str, tuple[dict, ...]]
    interest_positions: dict
    auctions: dict

    @property
    def counts(self):
        return {name: len(records) for name, records in self.rows.items()}


@dataclass(frozen=True)
class SimpleBusinessImportConfig:
    workspace_id: int
    license_id: int | None = None
    series_id: int | None = None
    product_version_id: int | None = None
    historical: bool = False


@dataclass(frozen=True)
class SimpleBusinessImportResult:
    counts: dict[str, int]


def _preflight(content):
    if not isinstance(content, bytes) or not content or len(content) > MAX_FILE_BYTES:
        raise SimpleBusinessImportError("Workbook must be a nonempty XLSX up to 16 MB.")
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            members = archive.infolist()
            names = [member.filename for member in members]
            if sum(member.file_size for member in members) > MAX_EXPANDED_BYTES:
                raise SimpleBusinessImportError("Expanded workbook exceeds 64 MB.")
            if any(any(part in name for part in FORBIDDEN_PARTS) for name in names):
                raise SimpleBusinessImportError(
                    "Macros, external links, connections and embedded files are unsupported."
                )
            if "xl/workbook.xml" not in names:
                raise SimpleBusinessImportError("File is not an XLSX workbook.")
    except (zipfile.BadZipFile, OSError) as exc:
        raise SimpleBusinessImportError("File is not a valid XLSX workbook.") from exc


def _sheet_rows(sheet, headers):
    actual = tuple(cell.value for cell in sheet[1])
    if sheet.title == "Auctions" and actual == headers[:-1]:
        headers = actual
    if sheet.title == "Payments" and actual == headers[: -len(PAYMENT_PAYER_COLUMNS)]:
        headers = actual
    if sheet.title == "Loans":
        before_unknown_rules = headers[:-1]
        before_current_terms = before_unknown_rules[:-1]
        before_confirmed_payout = before_current_terms[
            : -len(LOAN_CONFIRMED_PAYOUT_COLUMNS)
        ]
        before_ownership = before_confirmed_payout[:-1]
        before_assignment = before_ownership[: -len(LOAN_ASSIGNMENT_HANDOVER_COLUMNS)]
        before_representative = before_assignment[
            : -len(LOAN_REPRESENTATIVE_HANDOVER_COLUMNS)
        ]
        before_lost_ticket = before_representative[
            : -len(LOAN_LOST_TICKET_HANDOVER_COLUMNS)
        ]
        before_agent = before_lost_ticket[: -len(LOAN_AGENT_HANDOVER_COLUMNS)]
        before_handover = before_agent[: -len(LOAN_BORROWER_HANDOVER_COLUMNS)]
        before_hold = before_handover[: -len(LOAN_RELEASE_HOLD_COLUMNS)]
        before_review = before_hold[:-1]
        before_position = before_hold[: -len(LOAN_INTEREST_POSITION_COLUMNS)]
        before_payout = before_position[: -len(LOAN_PAYOUT_COLUMNS)]
        before_interest = before_payout[: -len(INTEREST_TERM_FIELDS)]
        before_release = before_interest[: -len(LOAN_RELEASE_COLUMNS)]
        previous = before_release[: -len(LOAN_DESTINATION_COLUMNS)]
        if actual in (
            before_unknown_rules,
            before_current_terms,
            before_confirmed_payout,
            before_ownership,
            before_assignment,
            before_representative,
            before_lost_ticket,
            before_agent,
            before_handover,
            before_hold,
            before_review,
            before_position,
            before_payout,
            before_interest,
            before_release,
            previous,
            previous[:-1],
        ):
            headers = actual
    if sheet.title == "Collateral":
        before_position = headers[: -len(COLLATERAL_INTEREST_POSITION_COLUMNS)]
        before_release = before_position[: -len(COLLATERAL_RELEASE_COLUMNS)]
        if actual in (
            before_position,
            before_release,
            before_release[: -len(COLLATERAL_TERMS_COLUMNS)],
        ):
            headers = actual
    if actual != headers:
        raise SimpleBusinessImportError(
            f"{sheet.title} headers must exactly match the Rokkad template."
        )
    records = []
    seen = set()
    for row_number, cells in enumerate(sheet.iter_rows(min_row=2), 2):
        if row_number > MAX_ROWS_PER_SHEET + 1:
            raise SimpleBusinessImportError(
                f"{sheet.title} exceeds {MAX_ROWS_PER_SHEET:,} records."
            )
        if any(cell.data_type == "f" for cell in cells):
            raise SimpleBusinessImportError(
                f"{sheet.title} row {row_number} contains a formula; use plain values."
            )
        values = tuple(cell.value for cell in cells[: len(headers)])
        if not any(value not in (None, "") for value in values):
            continue
        values += (None,) * (len(headers) - len(values))
        identifier = values[0]
        if identifier in (None, ""):
            raise SimpleBusinessImportError(
                f"{sheet.title} row {row_number} requires {headers[0]}."
            )
        identifier = str(identifier).strip()
        if headers[0] in {"collateral_id", "payment_id"}:
            identifier = str(_uuid(identifier, f"{sheet.title} {identifier}"))
        key = (
            (identifier, values[1])
            if sheet.title == "Auction items"
            else (
                (identifier, values[2])
                if sheet.title == "Auction surplus"
                else identifier
            )
        )
        if key in seen:
            if key == identifier:
                raise SimpleBusinessImportError(
                    f"{sheet.title} contains duplicate {headers[0]} {identifier}."
                )
            raise SimpleBusinessImportError(
                f"{sheet.title} row {row_number} contains duplicate reference {key}."
            )
        seen.add(key)
        record = dict(zip(headers, values))
        record[headers[0]] = identifier
        if sheet.title == "Loans":
            terms = _worksheet_interest_terms(record)
            if "current_pawn_terms" in record:
                record["current_pawn_terms"] = _boolean(
                    record["current_pawn_terms"] or "", "Current pawn terms"
                )
            unknown_on = _date(
                record.get("unknown_rules_recorded_on"),
                f"Loans row {row_number} unknown rules recording date",
                required=False,
            )
            if unknown_on is not None and (
                not record.get("current_pawn_terms")
                or terms is not None
                or _boolean(
                    record.get("imported_closed_position") or "", "Closed position"
                )
                or not _date(record["loan_date"], "Loan date")
                < unknown_on
                <= timezone.localdate()
            ):
                raise SimpleBusinessImportError(
                    f"Loans row {row_number}: unavailable rules require an earlier pawn agreement without saved calculation rules."
                )
            if record.get("current_pawn_terms"):
                if (
                    (not terms and unknown_on is None)
                    or not record.get("license_number")
                    or not record.get("series_code")
                    or record.get("product_code") not in (None, "")
                    or record.get("product_version") not in (None, "")
                ):
                    raise SimpleBusinessImportError(
                        f"Loans row {row_number} needs a register, saved pawn terms and no product mapping."
                    )
            deductions = _worksheet_payout(record, terms)
            _worksheet_confirmed_payout(record)
            if (
                terms is not None
                or any(value is not None for value in deductions.values())
            ) and _boolean(
                record.get("imported_closed_position") or "",
                f"Loans row {row_number} imported closed position",
            ):
                raise SimpleBusinessImportError(
                    f"Loans row {row_number} is a retained closed position and cannot carry a new agreement."
                )
        records.append(record)
    return tuple(records)


def _require_references(rows):
    customers = {row["customer_id"] for row in rows["Customers"]}
    loans = {row["loan_id"] for row in rows["Loans"]}
    for row in rows["Loans"]:
        if row["customer_id"] not in customers:
            raise SimpleBusinessImportError(
                f"Loan {row['loan_id']} references missing customer {row['customer_id']}."
            )
    for sheet_name in ("Collateral", "Payments"):
        for row in rows[sheet_name]:
            if row["loan_id"] not in loans:
                raise SimpleBusinessImportError(
                    f"{sheet_name} {row[next(iter(SHEETS[sheet_name]))]} references missing loan {row['loan_id']}."
                )


def preview_simple_business_data(content):
    """Validate and return plain rows. This function performs no database writes."""
    _preflight(content)
    workbook = None
    try:
        workbook = load_workbook(
            BytesIO(content), read_only=True, data_only=False, keep_links=False
        )
        extended_sheets = SHEETS | AUCTION_EVIDENCE_SHEETS
        names = tuple(workbook.sheetnames)
        for review_suffix in (FORM_E_REVIEW_SHEETS, FORM_E_REVIEW_SHEETS[:2]):
            if names[-len(review_suffix) :] == review_suffix:
                names = names[: -len(review_suffix)]
                break
        if names == tuple(SHEETS):
            sheets = SHEETS
        elif names == tuple(extended_sheets):
            sheets = extended_sheets
        else:
            raise SimpleBusinessImportError(
                "Workbook must contain Customers, Loans, Collateral, Payments and Rates in that order. The auction and Form E review sheets may follow."
            )
        if any(sheet.sheet_state != "visible" for sheet in workbook.worksheets):
            raise SimpleBusinessImportError("All workbook worksheets must be visible.")
        rows = {
            name: _sheet_rows(workbook[name], headers)
            for name, headers in sheets.items()
        }
        _require_references(rows)
        for row in rows["Loans"]:
            _worksheet_release_hold(row)
            _worksheet_handover(row)
        return SimpleBusinessPreview(
            rows=rows,
            interest_positions=_interest_positions(rows),
            auctions=_auction_positions(rows),
        )
    except SimpleBusinessImportError:
        raise
    except Exception as exc:
        raise SimpleBusinessImportError(
            "Malformed or unsupported XLSX workbook."
        ) from exc
    finally:
        if workbook is not None:
            workbook.close()


def _text(value, label, *, required=False, maximum=None):
    result = "" if value is None else str(value).strip()
    if required and not result:
        raise SimpleBusinessImportError(f"{label} is required.")
    if maximum and len(result) > maximum:
        raise SimpleBusinessImportError(f"{label} exceeds {maximum} characters.")
    return result


def _decimal(value, label, *, minimum=None, required=True):
    if value in (None, "") and not required:
        return None
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise SimpleBusinessImportError(f"{label} must be a valid amount.") from exc
    if not result.is_finite() or (minimum is not None and result < minimum):
        raise SimpleBusinessImportError(f"{label} must be at least {minimum}.")
    return result


def _integer(value, label, *, minimum=1, required=True):
    if value in (None, "") and not required:
        return None
    try:
        result = int(value)
    except (TypeError, ValueError) as exc:
        raise SimpleBusinessImportError(f"{label} must be a whole number.") from exc
    if result < minimum or str(result) != str(value).split(".")[0]:
        raise SimpleBusinessImportError(
            f"{label} must be a whole number of at least {minimum}."
        )
    return result


def _date(value, label, *, required=True):
    if value in (None, "") and not required:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise SimpleBusinessImportError(f"{label} must be an ISO date.") from exc


def _datetime(value, label):
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(str(value))
        except (TypeError, ValueError) as exc:
            raise SimpleBusinessImportError(
                f"{label} must be an ISO date and time."
            ) from exc
    return timezone.make_aware(result) if timezone.is_naive(result) else result


def _boolean(value, label):
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0", ""}:
        return False
    raise SimpleBusinessImportError(f"{label} must be true or false.")


def _auction_positions(rows):
    auctions = {}
    loans = {row["loan_id"]: row for row in rows["Loans"]}
    payments = {row["payment_id"]: row for row in rows["Payments"]}
    collateral = {row["collateral_id"]: row for row in rows["Collateral"]}
    collateral_counts = defaultdict(int)
    for row in collateral.values():
        collateral_counts[row["loan_id"]] += 1
    disposed = {
        key
        for key, row in collateral.items()
        if row["custody_state"] == "AUCTION_DISPOSED"
    }
    auctioned_loans, auctioned_items, allocations = set(), set(), set()
    for row in rows.get("Auctions", ()):
        number = row["auction_number"]
        label = f"Auction {number}"
        loan_id = row["loan_id"]
        if row["state"] != "COMPLETED" or row["legacy_recovery_event_id"] not in (
            None,
            "",
        ):
            raise SimpleBusinessImportError(
                f"{label} requires full recovery for open, cancelled or legacy auction history."
            )
        if loan_id not in loans or loan_id in auctioned_loans:
            raise SimpleBusinessImportError(f"{label} requires a unique matching loan.")
        loan = loans[loan_id]
        notice = _date(row["notice_date"], f"{label} notice date")
        scheduled = _date(row["scheduled_date"], f"{label} scheduled date")
        sale_on = _date(row["sale_date"], f"{label} sale date")
        issue_on = _date(loan["loan_date"], f"{label} loan issue date")
        completed = _datetime(row["completed_at"], f"{label} completion time")
        started = (
            _datetime(row["started_at"], f"{label} start time")
            if row["started_at"]
            else None
        )
        if (
            not issue_on
            <= notice
            < scheduled
            <= sale_on
            <= timezone.localdate(completed)
            <= timezone.localdate()
            or started
            and started > completed
            or row["cancelled_at"]
            or row["cancellation_reason"]
            or loan["status"] not in {"ACTIVE", "CLOSED"}
            or loan["release_number"]
        ):
            raise SimpleBusinessImportError(
                f"{label} has inconsistent dates, loan status or release evidence."
            )

        def amount(field, *, optional=False):
            value = _decimal(
                row[field],
                f"{label} {field}",
                minimum=Decimal(0),
                required=not optional,
            )
            if value is not None and (
                value >= 10**14 or value != value.quantize(Decimal("0.01"))
            ):
                raise SimpleBusinessImportError(
                    f"{label} {field} must fit an INR amount with two decimal places."
                )
            return value.quantize(Decimal("0.01")) if value is not None else None

        gross, costs = amount("gross_proceeds_inr"), amount("sale_costs_inr")
        principal, interest, fees, recovery = (
            amount(field)
            for field in (
                "principal_applied_inr",
                "interest_applied_inr",
                "fees_applied_inr",
                "recovery_applied_inr",
            )
        )
        surplus = amount("surplus_inr")
        shortfall = amount("shortfall_inr", optional=True) or Decimal(0)
        if (
            gross <= 0
            or costs > gross
            or recovery != principal + interest + fees
            or gross - costs != recovery + surplus
            or shortfall
            and surplus
            or (loan["status"] == "ACTIVE" and not shortfall)
        ):
            raise SimpleBusinessImportError(
                f"{label} sale, debt allocation and surplus totals do not reconcile."
            )
        sale = {
            "effective_date": sale_on.isoformat(),
            "gross_proceeds": str(gross),
            "sale_costs": str(costs),
            "sale_reference": _text(
                row["sale_reference"],
                f"{label} sale reference",
                required=True,
                maximum=255,
            ),
            "sale_cost_reference": _text(
                row["sale_cost_reference"],
                f"{label} sale cost reference",
                required=bool(costs),
                maximum=255,
            ),
            "surplus": str(surplus),
            "pawnbroker_is_buyer": _boolean(
                str(row["pawnbroker_is_buyer"] or ""), f"{label} pawnbroker was buyer"
            ),
            "paid_by": "",
            "payment_id": None,
            "receipt_at_sale_entry": None,
            "imported_from_workbook": True,
        }
        if shortfall:
            sale["shortfall"] = str(shortfall)
        receipt = None
        payment_id = row["payment_id"]
        receipt_recording = row.get("remittance_recording") or ""
        if receipt_recording not in {"", "WITH_SALE", "LATER"}:
            raise SimpleBusinessImportError(
                f"{label} has an invalid remittance recording mode."
            )
        if any(
            row[field] not in (None, "")
            for field in (
                "remittance_date",
                "remittance_inr",
                "remitter",
                "remittance_reference",
                "payment_id",
            )
        ):
            receipt_on = _date(row["remittance_date"], f"{label} remittance date")
            received = amount("remittance_inr")
            payer = _text(
                row["remitter"], f"{label} remitter", required=True, maximum=255
            )
            payment = payments.get(payment_id)
            if (
                not sale_on <= receipt_on <= timezone.localdate()
                or not received
                or received != gross - costs
                or not payment
                or payment_id in allocations
                or payment["loan_id"] != loan_id
                or payment["status"] != "RECORDED"
                or _date(payment["payment_date"], f"{label} payment date") != receipt_on
                or tuple(
                    _decimal(payment[field], f"{label} {field}")
                    for field in (
                        "principal_paid",
                        "interest_paid",
                        "fees_paid",
                    )
                )
                != (principal, interest, fees)
                or (payment.get("paid_by") or "") != payer
            ):
                raise SimpleBusinessImportError(
                    f"{label} remittance does not match the recorded payment allocation."
                )
            receipt = {
                "received_on": receipt_on.isoformat(),
                "amount": str(received),
                "paid_by": payer,
                "reference": _text(
                    row["remittance_reference"],
                    f"{label} remittance reference",
                    required=True,
                    maximum=255,
                ),
            }
            allocations.add(payment_id)
        elif receipt_recording:
            raise SimpleBusinessImportError(
                f"{label} has a remittance mode without receipt evidence."
            )
        auctions[number] = {
            "loan_id": loan_id,
            "payment_id": payment_id,
            "receipt": receipt,
            "receipt_with_sale": receipt_recording == "WITH_SALE",
            "fields": {
                "auction_number": _text(
                    number, "Auction number", required=True, maximum=96
                ),
                "attempt_number": _integer(
                    row["attempt_number"], f"{label} attempt number"
                ),
                "state": "COMPLETED",
                "notice_date": notice,
                "scheduled_date": scheduled,
                "started_at": started,
                "completed_at": completed,
                "buyer_name": _text(
                    row["buyer_name"], f"{label} buyer", required=True, maximum=255
                ),
                "buyer_reference": _text(
                    row["buyer_reference"], f"{label} buyer reference", maximum=120
                ),
                "recovery_amount": recovery,
                "principal_amount": principal,
                "interest_amount": interest,
                "fee_amount": fees,
                "current_state_sale": sale,
            },
            "items": [],
            "surplus": [],
        }
        auctioned_loans.add(loan_id)
    for row in rows.get("Auction items", ()):
        auction = auctions.get(row["auction_number"])
        item_id = str(_uuid(row["collateral_id"], "Auction item collateral ID"))
        if (
            not auction
            or item_id not in disposed
            or item_id in auctioned_items
            or collateral[item_id]["loan_id"] != auction["loan_id"]
        ):
            raise SimpleBusinessImportError(
                f"Auction item {item_id} must belong to its auction loan and have auction-disposed custody."
            )
        disposed_at = (
            _datetime(row["disposed_at"], f"Auction item {item_id} disposal time")
            if row["disposed_at"]
            else None
        )
        if (
            disposed_at
            and timezone.localdate(disposed_at).isoformat()
            != auction["fields"]["current_state_sale"]["effective_date"]
        ):
            raise SimpleBusinessImportError(
                f"Auction item {item_id} disposal time does not match the sale date."
            )
        for field in (
            "gross_weight_g",
            "net_weight_g",
            "purity_percent",
            "appraised_value_inr",
        ):
            value = _decimal(
                row[field],
                f"Auction item {item_id} {field}",
                minimum=Decimal(0),
                required=False,
            )
            if field == "purity_percent" and value is not None and value > 100:
                raise SimpleBusinessImportError(
                    f"Auction item {item_id} purity cannot exceed 100 percent."
                )
        auction["items"].append(row | {"collateral_id": item_id})
        auctioned_items.add(item_id)
    if disposed != auctioned_items:
        raise SimpleBusinessImportError(
            f"Collateral {min(disposed - auctioned_items)} was sold at auction and requires its matching auction item evidence."
        )
    for number, auction in auctions.items():
        if (
            not auction["items"]
            or len(auction["items"]) != collateral_counts[auction["loan_id"]]
        ):
            raise SimpleBusinessImportError(
                f"Auction {number} must include every disposed collateral item for the loan."
            )
    for row in rows.get("Auction surplus", ()):
        auction = auctions.get(row["auction_number"])
        if not auction or row["loan_id"] != auction["loan_id"]:
            raise SimpleBusinessImportError(
                f"Auction {row['auction_number']} surplus refers to a different or missing loan."
            )
        auction["surplus"].append(row)
    for payment_id, payment in payments.items():
        if (
            payment["loan_id"] in auctioned_loans
            and (payment.get("note") or "").startswith(
                "Auction proceeds applied to debt ("
            )
            and payment_id not in allocations
        ):
            raise SimpleBusinessImportError(
                f"Payment {payment_id} requires its matching auction remittance."
            )
    return auctions


def _restore_auctions(auctions, *, config, actor, loans, items, payments):
    for number, evidence in auctions.items():
        label = f"Auction {number}"
        loan = loans[evidence["loan_id"]]
        receipt = evidence["receipt"]
        fields = evidence["fields"].copy()
        if receipt:
            payment_pk = payments[evidence["payment_id"]].pk
            if evidence["receipt_with_sale"]:
                fields["current_state_sale"] = fields["current_state_sale"] | {
                    "receipt_at_sale_entry": receipt,
                    "payment_id": payment_pk,
                    "paid_by": receipt["paid_by"],
                }
                receipt = None
            else:
                receipt = receipt | {"payment_id": payment_pk}
        auction = _save(
            PawnLoanAuction(
                workspace_id=config.workspace_id,
                loan=loan,
                request_key=f"workbook:{number}",
                created_by=actor,
                current_state_remittance=receipt,
                **fields,
            ),
            label,
        )
        for row in evidence["items"]:
            disposed_at = row["disposed_at"]
            snapshot = {
                key: (str(row[column]) if row[column] is not None else None)
                for key, column in (
                    ("description", "description"),
                    ("metal", "metal"),
                    ("gross_weight", "gross_weight_g"),
                    ("net_weight", "net_weight_g"),
                    ("purity_percentage", "purity_percent"),
                    ("latest_appraised_value", "appraised_value_inr"),
                )
            }
            _save(
                PawnLoanAuctionItem(
                    workspace_id=config.workspace_id,
                    auction=auction,
                    collateral_item=items[row["collateral_id"]],
                    snapshot=snapshot,
                    disposed_at=(
                        _datetime(disposed_at, f"{label} disposal time")
                        if disposed_at
                        else None
                    ),
                ),
                f"{label} item {row['collateral_id']}",
            )
        for row in evidence["surplus"]:
            try:
                record_auction_surplus(
                    auction.pk,
                    action=row["action"],
                    occurred_on=_date(row["occurred_on"], f"{label} surplus date"),
                    reference=row["reference"],
                    recipient=row["recipient"],
                    amount=_decimal(
                        row["amount_inr"], f"{label} surplus amount", required=False
                    ),
                    no_demand_confirmed=_boolean(
                        row["no_demand_confirmed"] or "",
                        f"{label} no demand confirmation",
                    ),
                    actor=actor,
                )
            except PawnAuctionError as exc:
                raise SimpleBusinessImportError(
                    f"{label} surplus {row['action']}: {exc}"
                ) from exc


def _worksheet_interest_terms(row):
    terms = {
        name: row[name]
        for name in INTEREST_TERM_FIELDS
        if row.get(name) not in (None, "")
    }
    if not terms:
        return None
    label = f"Loan {row['loan_id']} calculation rules"
    if "minimum_first_month" in terms:
        terms["minimum_first_month"] = _boolean(terms["minimum_first_month"], label)
    for name in (
        "partial_month_cutoff_days",
        "capitalization_interval_periods",
        "advance_interest_periods",
    ):
        if name in terms:
            amount = _decimal(terms[name], label)
            if amount != amount.to_integral_value():
                raise SimpleBusinessImportError(
                    f"{label}: {name} must be a whole number."
                )
            # The domain validator applies the field's bounds.
            if not 0 <= amount <= 32767:
                raise SimpleBusinessImportError(
                    f"{label}: {name} is outside its supported range."
                )
            terms[name] = int(amount)
    try:
        return normalize_agreed_interest_terms(terms)
    except ValueError as exc:
        raise SimpleBusinessImportError(f"{label}: {exc}") from exc


def _worksheet_payout(row, terms):
    label = f"Loan {row['loan_id']} payout"
    amounts = {
        name: _decimal(
            row.get(name),
            f"{label} {name.replace('_', ' ')}",
            minimum=0,
            required=False,
        )
        for name in LOAN_PAYOUT_COLUMNS
    }
    if any(value is not None for value in amounts.values()):
        principal = _decimal(row.get("principal_amount"), f"{label} principal")
        try:
            validate_payout_deductions(
                principal,
                terms,
                amounts["advance_interest_deducted"],
                amounts["fees_deducted_at_payout"],
            )
        except ValueError as exc:
            raise SimpleBusinessImportError(f"{label}: {exc}") from exc
    return amounts


def _worksheet_confirmed_payout(row):
    if all(row.get(column) in (None, "") for column in LOAN_CONFIRMED_PAYOUT_COLUMNS):
        return None
    label = f"Loan {row['loan_id']} confirmed payout"
    if _text(row["status"], f"{label} loan status") not in {
        "ACTIVE",
        "CLOSED",
    } or _boolean(
        row.get("imported_closed_position") or "", f"{label} retained closed position"
    ):
        raise SimpleBusinessImportError(f"{label} requires a recorded loan agreement.")
    day = _date(row.get("confirmed_payout_date"), f"{label} date")
    issue_date = _date(row.get("loan_date"), f"{label} loan date")
    if not issue_date <= day <= timezone.localdate():
        raise SimpleBusinessImportError(
            f"{label} date must be between the loan date and today."
        )
    payout = {
        field: str(
            _position_decimal(
                row.get(f"confirmed_payout_{field}"),
                f"{label} {field.replace('_', ' ')}",
                "0.0001",
                minimum=0,
            )
        )
        for field in LOAN_CONFIRMED_PAYOUT_FIELDS
    }
    try:
        confirmed_payout_cash(payout)
    except ValueError as exc:
        raise SimpleBusinessImportError(f"{label}: {exc}.") from exc
    return {"date": day.isoformat(), **payout}


def _interest_positions(rows):
    loan_rows = {
        row["loan_id"]: row
        for row in rows["Loans"]
        if any(
            row.get(name) not in (None, "")
            for name in LOAN_INTEREST_POSITION_COLUMNS[:-1]
        )
    }
    for row in rows["Loans"]:
        review_required = _boolean(
            row.get("interest_review_required") or "", "Interest review required"
        )
        if review_required and (
            row["status"] != "ACTIVE" or row["loan_id"] in loan_rows
        ):
            raise SimpleBusinessImportError(
                f"Loan {row['loan_id']} must have an active balance awaiting interest review."
            )
    collateral = defaultdict(list)
    for row in rows["Collateral"]:
        loan_id = row["loan_id"]
        if loan_id in loan_rows:
            collateral[loan_id].append(row)
        elif any(
            row.get(name) not in (None, "")
            for name in COLLATERAL_INTEREST_POSITION_COLUMNS
        ):
            raise SimpleBusinessImportError(
                f"Loan {loan_id} needs a recognition date for its collateral calculation inputs."
            )

    positions = {}
    for loan_id, row in loan_rows.items():
        label = f"Loan {loan_id} interest position"
        terms = _worksheet_interest_terms(row)
        if (
            row["status"] != "ACTIVE"
            or not terms
            or terms["interest_method"] != "SIMPLE"
        ):
            raise SimpleBusinessImportError(
                f"{label} requires an active simple-interest loan."
            )
        through = _date(
            row.get("interest_recognized_through"), f"{label} recognition date"
        )
        opening = _date(row["loan_date"], f"{label} loan date")
        position_date = _date(row["position_date"], f"{label} balance date")
        if not opening <= through == position_date <= timezone.localdate():
            raise SimpleBusinessImportError(
                f"{label} recognition date must equal the accepted balance date."
            )
        carry = _position_decimal(
            row.get("interest_rounding_carry"), f"{label} rounding carry", "0.0001"
        )
        if abs(carry) > Decimal("0.005"):
            raise SimpleBusinessImportError(f"{label} has an invalid rounding carry.")
        advance_paid = _worksheet_payout(row, terms)["advance_interest_deducted"]
        if advance_paid is None:
            raise SimpleBusinessImportError(
                f"{label} requires the original advance deduction."
            )

        quantum = Decimal(terms["currency_quantum"]).normalize()
        items = []
        original_total = Decimal("0")
        for item in collateral[loan_id]:
            item_label = f"Collateral {item['collateral_id']}"
            order = _integer(
                item.get("principal_allocation_order"), f"{item_label} allocation order"
            )
            original = _position_decimal(
                item.get("allocated_principal"),
                f"{item_label} original principal",
                "0.01",
                minimum=0,
            )
            current = _position_decimal(
                item.get("remaining_principal"),
                f"{item_label} remaining principal",
                "0.01",
                minimum=0,
            )
            basis = _position_decimal(
                item.get("period_start_principal"),
                f"{item_label} period-start principal",
                "0.01",
                minimum=0,
            )
            advance = _position_decimal(
                item.get("advance_interest_remaining"),
                f"{item_label} remaining advance",
                "0.0001",
                minimum=0,
            )
            rate = _position_decimal(
                item.get("monthly_interest_rate"),
                f"{item_label} monthly rate",
                "0.000001",
                minimum=0,
            )
            if not current <= basis <= original or rate > 100:
                raise SimpleBusinessImportError(
                    f"{item_label} has inconsistent principal or rate."
                )
            _, monthly = calculate_period_interest(
                calculation_base=original,
                monthly_interest_rate=rate,
                period_fraction=Decimal("1"),
                currency_quantum=quantum,
            )
            if advance > monthly * terms["advance_interest_periods"]:
                raise SimpleBusinessImportError(
                    f"{item_label} remaining advance exceeds its original advance."
                )
            original_total += original
            items.append(
                (
                    order,
                    item["collateral_id"],
                    InterestTranche(current, rate, basis, advance),
                )
            )
        items.sort(key=lambda item: item[0])
        if not items or [order for order, _, _ in items] != list(
            range(1, len(items) + 1)
        ):
            raise SimpleBusinessImportError(
                f"{label} requires consecutive, unique allocation order across its items."
            )
        tranches = tuple(tranche for _, _, tranche in items)
        if (
            original_total
            != _decimal(row["principal_amount"], f"{label} original principal")
            or sum(tranche.principal for tranche in tranches)
            != _decimal(row["principal_outstanding"], f"{label} principal outstanding")
            or sum(tranche.advance_remaining for tranche in tranches) > advance_paid
        ):
            raise SimpleBusinessImportError(
                f"{label} item amounts do not reconcile to the loan."
            )
        positions[loan_id] = (
            SimpleInterestPosition(through, tranches, carry),
            tuple(item_id for _, item_id, _ in items),
        )
    for row in rows["Payments"]:
        if row["loan_id"] in positions and row["status"] == "RECORDED":
            position, _ = positions[row["loan_id"]]
            paid_on = _date(row["payment_date"], f"Payment {row['payment_id']} date")
            if paid_on > position.through:
                raise SimpleBusinessImportError(
                    f"Payment {row['payment_id']} is later than the loan's interest position."
                )
    return positions


def _position_decimal(value, label, quantum, *, minimum=None):
    amount = _decimal(value, label, minimum=minimum)
    try:
        if amount == amount.quantize(Decimal(quantum)):
            return amount
    except InvalidOperation:
        pass
    raise SimpleBusinessImportError(f"{label} has unsupported precision.")


def _uuid(value, label):
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise SimpleBusinessImportError(f"{label} must be a UUID.") from exc


def _save(instance, label, *, exclude=None):
    try:
        instance.full_clean(exclude=exclude)
        if isinstance(instance, PawnCollateralItem):
            instance.save(historical_admission=True)
        else:
            instance.save()
    except ValidationError as exc:
        raise SimpleBusinessImportError(f"{label} is invalid: {exc}") from exc
    return instance


def _require_empty_workspace(workspace_id):
    occupied = (
        Party.objects.filter(workspace_id=workspace_id).exists()
        or PawnLoan.objects.filter(workspace_id=workspace_id).exists()
        or Rate.objects.filter(workspace_id=workspace_id).exists()
    )
    if occupied:
        raise SimpleBusinessImportError(
            "Simple business import requires a prepared workspace with no customers, loans or rates."
        )


def _configured_objects(config, rows=()):
    try:
        license_ = LoanLicense.objects.get(
            pk=config.license_id, workspace_id=config.workspace_id
        )
        series = LoanSeries.objects.get(
            pk=config.series_id, workspace_id=config.workspace_id, license=license_
        )
        product = None
        if not rows or not all(row.get("current_pawn_terms") for row in rows):
            product = LoanProductVersion.objects.select_related("product").get(
                pk=config.product_version_id, product__workspace_id=config.workspace_id
            )
    except (
        LoanLicense.DoesNotExist,
        LoanSeries.DoesNotExist,
        LoanProductVersion.DoesNotExist,
    ) as exc:
        raise SimpleBusinessImportError(
            "Import license, series and product version must belong to the target workspace."
        ) from exc
    return license_, series, product


def _restore_destinations(rows, config):
    destinations = {}
    cache = {}
    fallback = None
    for row in rows:
        current = row.get("current_pawn_terms")
        key = tuple(row.get(name) for name in LOAN_DESTINATION_COLUMNS)
        if not any(value not in (None, "") for value in key):
            if fallback is None:
                fallback = _configured_objects(config)
            destinations[row["loan_id"]] = fallback
            continue
        license_number, series_code, product_code, version = key
        closed = _boolean(
            row.get("imported_closed_position") or "", "Imported closed position"
        )
        key = (key, closed, current)
        if key not in cache:
            try:
                series = LoanSeries.objects.select_related("license").get(
                    workspace_id=config.workspace_id,
                    license__workspace_id=config.workspace_id,
                    license__license_number=license_number,
                    code=series_code,
                )
                product = None
                if not closed and not current:
                    product = LoanProductVersion.objects.get(
                        workspace_id=config.workspace_id,
                        product__workspace_id=config.workspace_id,
                        product__code=product_code,
                        version=_integer(version, "Product version"),
                    )
            except (LoanSeries.DoesNotExist, LoanProductVersion.DoesNotExist) as exc:
                raise SimpleBusinessImportError(
                    f"Loan {row['loan_id']}: configure the matching licence, series and product in the destination Workspace."
                ) from exc
            cache[key] = series.license, series, product
        destinations[row["loan_id"]] = cache[key]
    return destinations


def _advance_sequence(
    config,
    series,
    document_kind,
    references,
    *,
    preview=False,
    mapped=False,
    closed_references=(),
):
    if not references:
        return
    try:
        sequences = LoanNumberSequence.objects.all()
        if not preview:
            sequences = sequences.select_for_update()
        sequence = sequences.get(
            workspace_id=config.workspace_id,
            series=series,
            document_kind=document_kind,
            is_active=True,
        )
    except LoanNumberSequence.DoesNotExist as exc:
        raise SimpleBusinessImportError(
            f"An active {document_kind} number sequence is required."
        ) from exc
    if sequence.chronological:
        return  # Validated together with dates before writing any loan.
    largest = 0
    for reference in references:
        number = number_from_current_format(reference, sequence.prefix, sequence.width)
        if number is None:
            if mapped and reference in closed_references:
                continue
            raise SimpleBusinessImportError(
                f"Reference {reference} does not match the configured {document_kind} sequence."
            )
        largest = max(largest, number)
    if largest > sequence.maximum_number:
        raise SimpleBusinessImportError(
            f"{document_kind} reference exceeds the configured sequence."
        )
    restore_live_sequence = (
        document_kind == "PAWN_LOAN"
        and (sequence.starting_number is not None or mapped)
        and not config.historical
    )
    if (
        not preview
        and (document_kind != "PAWN_LOAN" or restore_live_sequence)
        and sequence.next_number <= largest
    ):
        sequence.next_number = largest + 1
        sequence.save(update_fields=("next_number", "updated_at"))


def _chronological_workbook_numbers(rows, series, sequence):
    """Validate the whole merged register before creating any business rows."""
    try:
        register = read_ticket_register(
            workspace_id=series.workspace_id, series_id=series.pk, sequence=sequence
        )
        if register.locked:
            raise TicketNumberError("This register is locked for new loans.")
        occupied = ticket_reference_index(series.workspace_id, series.pk)
        retained_numbers = (
            reviewed_retained_ticket_numbers(sequence)
            if register.cutoff is not None
            else set()
        )
        additions = []
        numbers = {}
        for row in rows:
            reference = _loan_number(row, historical=False)
            if reference is None:
                continue
            try:
                number = number_from_current_format(
                    reference, sequence.prefix, sequence.width
                )
                if number is None:
                    raise TicketNumberError(
                        "Ticket does not match the register format."
                    )
                if row["loan_date"] in (None, ""):
                    raise TicketNumberError(
                        "The original issue date is required in a chronological register."
                    )
                day = _date(row["loan_date"], "Issue date")
                key = identity(reference)
                if key in occupied:
                    raise TicketNumberError(
                        "Ticket is already recorded or retained in historical evidence."
                    )
                occupied.add(key)
                if register.cutoff is not None and number < register.minimum:
                    if number in retained_numbers:
                        raise TicketNumberError(
                            "This paper number was reserved by the register's cutoff review."
                        )
                    if number in sequence.skipped_earlier_numbers:
                        raise TicketNumberError(
                            "This paper number was marked as skipped."
                        )
                    if day > register.cutoff:
                        raise TicketNumberError(
                            "A retained ticket below the cutoff must be dated on or before the cutoff."
                        )
                    continue
                register.validate(number, day)
            except ValueError as exc:
                raise SimpleBusinessImportError(
                    f"Loan {row['loan_id']}: {exc}"
                ) from exc
            additions.append((number, day))
            numbers[row["loan_id"]] = number
        if register.cutoff is not None and additions:
            first = register.next_number()
            if any(
                number != expected
                for expected, (number, _) in enumerate(sorted(additions), start=first)
            ):
                raise TicketNumberError(
                    "Governed workbook tickets must continue the sequential register without gaps."
                )
        TicketRegister(
            (*register.records, *additions),
            minimum=register.minimum,
            maximum=register.maximum,
            today=register.today,
            cutoff=register.cutoff,
        )
        return numbers
    except TicketNumberError as exc:
        raise SimpleBusinessImportError(f"Register {series.code}: {exc}") from exc


def _historical_boundary_errors(preview, config, series, *, lock=False):
    if preview.rows["Rates"]:
        raise SimpleBusinessImportError(
            "Leave Rates empty when importing historical loans."
        )
    sequences = LoanNumberSequence.objects.filter(
        workspace_id=config.workspace_id, series=series, document_kind="PAWN_LOAN"
    )
    if lock:
        sequences = sequences.select_for_update()
    sequence = sequences.first()
    chronological = sequence is not None and sequence.chronological
    if chronological and not lock:
        _chronological_workbook_numbers(preview.rows["Loans"], series, sequence)
    if not chronological and (
        sequence is None
        or sequence.starting_number is None
        or sequence.live_start_date is None
    ):
        raise SimpleBusinessImportError(
            "Historical import requires a verified live starting number and date for this series."
        )
    # Admission adds to an existing book. A full restore separately preserves
    # authentic duplicate references for reconciliation.
    if lock:
        LoanLicense.objects.select_for_update(no_key=True).get(
            pk=series.license_id, workspace_id=config.workspace_id
        )
    retained = licence_ticket_references(series)
    occupied = (
        set()
        if chronological
        else set(
            PawnLoan.objects.filter(
                workspace_id=config.workspace_id,
                loan_number__in=[
                    _text(row["loan_number"], "Loan number")
                    for row in preview.rows["Loans"]
                ],
            ).values_list("loan_number", flat=True)
        )
    )
    errors = []
    for row in preview.rows["Loans"]:
        number = _text(row["loan_number"], "Loan number", required=True)
        if not chronological:
            ticket = number_from_current_format(number, sequence.prefix, sequence.width)
            if ticket is None:
                errors.append(f"Loan {number} does not match the selected series.")
            elif ticket >= sequence.starting_number:
                errors.append(
                    f"Loan {number} is not below the live starting number {sequence.starting_number}."
                )
            elif ticket in sequence.skipped_earlier_numbers:
                errors.append(f"Loan {number} was marked as skipped.")
        if number in occupied or identity(number) in retained:
            errors.append(f"Loan {number} is already recorded.")
        for field in (
            "principal_outstanding",
            "interest_outstanding",
            "fees_outstanding",
        ):
            try:
                amount = _decimal(
                    row[field],
                    f"Loan {number} {field.replace('_', ' ')}",
                    minimum=Decimal("0"),
                )
                if amount and _text(row["status"], "Loan status") == "CLOSED":
                    errors.append(
                        f"Closed loan {number} must have zero {field.replace('_', ' ')}."
                    )
            except SimpleBusinessImportError as exc:
                errors.append(str(exc))
        try:
            loan_date = _date(row["loan_date"], f"Loan {number} date")
        except SimpleBusinessImportError as exc:
            errors.append(str(exc))
        else:
            if not chronological and loan_date > sequence.live_start_date:
                errors.append(
                    f"Loan {number} is dated after the live start date {sequence.live_start_date}."
                )
    return errors


def _missing_measurements(item):
    # Only historical admission and Business Data recovery can omit these.
    return {
        field
        for field in ("gross_weight", "net_weight", "purity_percentage")
        if getattr(item, field) is None
    }


def _collateral_from_row(
    row, workspace_id, loan, monthly_interest_rate, *, historical=True
):
    collateral_id = row["collateral_id"]
    return PawnCollateralItem(
        workspace_id=workspace_id,
        loan=loan,
        description=_text(
            row["description"],
            f"Collateral {collateral_id} description",
            required=True,
            maximum=255,
        ),
        quantity=_integer(
            row["quantity"], f"Collateral {collateral_id} quantity", required=historical
        ),
        metal=_text(row["metal"], f"Collateral {collateral_id} metal", required=True),
        gross_weight=_decimal(
            row["gross_weight_g"],
            f"Collateral {collateral_id} gross weight",
            minimum=Decimal("0.0001"),
            required=False,
        ),
        net_weight=_decimal(
            row["net_weight_g"],
            f"Collateral {collateral_id} net weight",
            minimum=Decimal("0.0001"),
            required=False,
        ),
        purity_percentage=_decimal(
            row["purity_percent"],
            f"Collateral {collateral_id} purity",
            minimum=Decimal("0.0001"),
            required=False,
        ),
        latest_appraised_value=_decimal(
            row["appraised_value"],
            f"Collateral {collateral_id} appraisal",
            minimum=Decimal("0.01"),
            required=False,
        ),
        allocated_principal=_decimal(
            row.get("allocated_principal"),
            f"Collateral {collateral_id} allocated principal",
            minimum=Decimal("0"),
            required=False,
        ),
        monthly_interest_rate=(
            _decimal(
                row["monthly_interest_rate"],
                f"Collateral {collateral_id} monthly rate",
                minimum=Decimal("0"),
                required=False,
            )
            if "monthly_interest_rate" in row
            else monthly_interest_rate
        ),
        interest_rate_override=_decimal(
            row.get("interest_rate_override"),
            f"Collateral {collateral_id} rate override",
            minimum=Decimal("0"),
            required=False,
        ),
        interest_override_reason=_text(
            row.get("interest_override_reason"),
            f"Collateral {collateral_id} override reason",
            maximum=255,
        ),
        custody_state=_text(
            row["custody_state"],
            f"Collateral {collateral_id} custody",
            required=True,
        ),
    )


def _payment_from_row(row, workspace_id, actor, loan):
    payment_id = row["payment_id"]
    status = _text(row["status"], f"Payment {payment_id} status", required=True)
    void_reason = _text(
        row["void_reason"], f"Payment {payment_id} void reason", maximum=500
    )
    return PawnLoanPayment(
        workspace_id=workspace_id,
        loan=loan,
        payment_date=_date(row["payment_date"], f"Payment {payment_id} date"),
        principal_paid=_decimal(
            row["principal_paid"],
            f"Payment {payment_id} principal",
            minimum=Decimal("0"),
        ),
        interest_paid=_decimal(
            row["interest_paid"],
            f"Payment {payment_id} interest",
            minimum=Decimal("0"),
        ),
        fees_paid=_decimal(
            row["fees_paid"], f"Payment {payment_id} fees", minimum=Decimal("0")
        ),
        status=status,
        note=_text(row["note"], f"Payment {payment_id} note", maximum=500),
        paid_by=_text(row.get("paid_by"), f"Payment {payment_id} payer", maximum=255),
        recorded_by=actor,
        void_reason=void_reason,
        voided_by=actor if status == "VOID" else None,
        voided_at=timezone.now() if status == "VOID" else None,
    )


def _resolve_customer(row, config):
    customer_id = row["customer_id"]
    customer_code = _text(
        row["customer_code"],
        f"Customer {customer_id} code",
        required=True,
        maximum=32,
    )
    if config.historical:
        existing = Party.objects.filter(
            workspace_id=config.workspace_id, party_code=customer_code
        ).first()
        if existing is not None:
            if (
                existing.display_name != _text(row["display_name"], "customer name")
                or existing.party_type != row["customer_type"]
            ):
                raise SimpleBusinessImportError(
                    f"Customer code {customer_code} belongs to a different customer. Check the name and type."
                )
            return customer_code, existing
    return customer_code, None


def _customer_from_row(row, config, actor, customer_code):
    customer_id = row["customer_id"]
    return Party(
        workspace_id=config.workspace_id,
        party_code=customer_code,
        party_type=_text(
            row["customer_type"], f"Customer {customer_id} type", required=True
        ),
        display_name=_text(
            row["display_name"],
            f"Customer {customer_id} name",
            required=True,
            maximum=255,
        ),
        legal_name=_text(row["legal_name"], "legal name", maximum=255),
        relation_label=_text(row["relation_label"], "relation label"),
        relation_name=_text(row["relation_name"], "relation name", maximum=255),
        primary_phone=_text(row["primary_phone"], "phone", maximum=32),
        primary_email=_text(row["primary_email"], "email"),
        tax_pan=_text(row["tax_pan"], "PAN", maximum=16),
        gstin=_text(row["gstin"], "GSTIN", maximum=24),
        risk_level=_text(row["risk_level"], "risk level", maximum=32),
        credit_hold=_boolean(row["credit_hold"], "credit hold"),
        status=_text(row["status"], f"Customer {customer_id} status", required=True),
        created_by=actor,
        updated_by=actor,
    )


def _loan_number(row, *, historical):
    return (
        _text(
            row["loan_number"],
            f"Loan {row['loan_id']} number",
            required=historical or row["status"] != "CANCELLED",
            maximum=64,
        )
        or None
    )


def _loan_from_row(row, config, actor, license_, series, product, borrower):
    loan_id = row["loan_id"]
    state = _text(row["status"], f"Loan {loan_id} status", required=True)
    closed_position = _boolean(
        row.get("imported_closed_position") or "",
        f"Loan {loan_id} imported closed position",
    )
    if closed_position and (config.historical or state != "CLOSED"):
        raise SimpleBusinessImportError(
            f"Loan {loan_id}: imported closed positions require a closed loan in a Workspace restore."
        )
    terms = _worksheet_interest_terms(row)
    return PawnLoan(
        workspace_id=config.workspace_id,
        license=license_,
        series=series,
        borrower=borrower,
        product_version=(
            None if closed_position or row.get("current_pawn_terms") else product
        ),
        is_imported_closed_position=closed_position,
        loan_number=_loan_number(row, historical=config.historical),
        state=state,
        loan_date=_date(
            row["loan_date"], f"Loan {loan_id} date", required=not closed_position
        ),
        principal_amount=_decimal(
            row["principal_amount"],
            f"Loan {loan_id} principal",
            minimum=Decimal("0.01"),
            required=not closed_position,
        ),
        monthly_interest_rate=_decimal(
            row["monthly_interest_rate"],
            f"Loan {loan_id} rate",
            minimum=Decimal("0"),
            required=not closed_position,
        ),
        tenure_months=_integer(
            row["tenure_months"], f"Loan {loan_id} tenure", required=not closed_position
        ),
        agreed_interest_terms=terms,
        unknown_rules_recorded_on=_date(
            row.get("unknown_rules_recorded_on"),
            "Unknown rules recording date",
            required=False,
        ),
        **_worksheet_payout(row, terms),
        created_by=actor,
        updated_by=actor,
    )


def _worksheet_release_hold(row):
    label = f"Loan {row['loan_id']} release hold"
    reference = _text(
        row.get("release_hold_reference"), f"{label} reference", maximum=255
    )
    reason = _text(row.get("release_hold_reason"), f"{label} reason", maximum=500)
    if bool(reference) != bool(reason) or (reference and row["status"] != "ACTIVE"):
        raise SimpleBusinessImportError(
            f"{label} requires an active loan, authority reference and reason."
        )
    return {"release_hold_reference": reference, "release_hold_reason": reason}


def _balance_from_row(row, config, actor, loan):
    loan_id = row["loan_id"]
    balance = PawnLoanCurrentBalance(
        workspace_id=config.workspace_id,
        loan=loan,
        principal_outstanding=_decimal(
            row["principal_outstanding"],
            f"Loan {loan_id} principal outstanding",
            minimum=Decimal("0"),
        ),
        interest_outstanding=_decimal(
            row["interest_outstanding"],
            f"Loan {loan_id} interest outstanding",
            minimum=Decimal("0"),
        ),
        fees_outstanding=_decimal(
            row["fees_outstanding"],
            f"Loan {loan_id} fees outstanding",
            minimum=Decimal("0"),
        ),
        position_date=_date(row["position_date"], f"Loan {loan_id} position date"),
        interest_review_required=_boolean(
            row.get("interest_review_required") or "",
            f"Loan {loan_id} interest review required",
        ),
        **_worksheet_release_hold(row),
        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        source_fingerprint=(
            "simple-business-import-closed-position"
            if loan.is_imported_closed_position
            else "simple-business-import"
        ),
        revision=1,
        updated_by=actor,
    )
    if row["status"] == "CLOSED" and balance.total_due:
        raise SimpleBusinessImportError(
            f"Closed loan {loan_id} must have zero outstanding debt."
        )
    return balance


def _address_from_row(row, config, party):
    customer_id = row["customer_id"]
    line1 = _text(row["address_line_1"], "address line 1")
    city = _text(row["city"], "city")
    if line1 or city:
        if not line1 or not city:
            raise SimpleBusinessImportError(
                f"Customer {customer_id} address requires both address line 1 and city."
            )
        return PartyAddress(
            workspace_id=config.workspace_id,
            party=party,
            address_type="HOME",
            line1=line1,
            line2=_text(row["address_line_2"], "address line 2"),
            area=_text(row["area"], "area"),
            city=city,
            state=_text(row["state"], "state"),
            postal_code=_text(row["postal_code"], "postal code"),
            country=_text(row["country"], "country") or "IN",
            is_default=True,
        )
    return None


def _worksheet_ownership(value, *, label, loan_date, effective_date):
    fields = {"name", "declaration_reference", "borrower_notice", "claimant_notices"}

    def parse_notice(notice, *, other_claimant=False):
        expected = {"registered_post_reference", "posted_on", "expected_delivery_on"}
        if other_claimant:
            expected.add("recipient")
        if (
            not isinstance(notice, dict)
            or notice.keys() != expected
            or not all(isinstance(field, str) for field in notice.values())
        ):
            raise ValueError(
                "Each ownership notice requires a registered-post reference and both dates."
            )
        return {
            **notice,
            "posted_on": _date(notice["posted_on"], "posting date"),
            "expected_delivery_on": _date(
                notice["expected_delivery_on"], "expected delivery date"
            ),
        }

    try:
        evidence = json.loads(value)
        if (
            not isinstance(evidence, dict)
            or evidence.keys() != fields
            or not isinstance(evidence["name"], str)
            or not isinstance(evidence["declaration_reference"], str)
            or not isinstance(evidence["claimant_notices"], list)
        ):
            raise ValueError("Enter the complete ownership handover evidence.")
        return ownership_handover_evidence(
            loan_date=loan_date,
            effective_date=effective_date,
            name=evidence["name"],
            declaration_reference=evidence["declaration_reference"],
            borrower_notice=parse_notice(evidence["borrower_notice"]),
            claimant_notices=[
                parse_notice(notice, other_claimant=True)
                for notice in evidence["claimant_notices"]
            ],
        )
    except (TypeError, ValueError, RecursionError) as exc:
        raise SimpleBusinessImportError(f"{label}: {exc}") from exc


def _worksheet_handover(row):
    label = f"Loan {row['loan_id']} handover"
    name = _text(
        row.get("release_borrower_collector_name"), f"{label} name", maximum=255
    )
    code = _text(
        row.get("release_borrower_collector_code"), f"{label} code", maximum=32
    )
    agent = _text(row.get("release_agent_name"), f"{label} agent name", maximum=255)
    reference = _text(
        row.get("release_agent_declaration_reference"),
        f"{label} signed declaration",
        maximum=255,
    )
    declaration = _text(
        row.get("release_lost_ticket_declaration_reference"),
        f"{label} signed lost-ticket declaration",
        maximum=255,
    )
    security = _text(
        row.get("release_lost_ticket_security_reference"),
        f"{label} security reference",
        maximum=255,
    )
    try:
        representative = representative_handover_evidence(
            **{
                field: row.get(f"release_representative_{field}")
                for field in REPRESENTATIVE_HANDOVER_FIELDS
            }
        )
    except ValueError as exc:
        raise SimpleBusinessImportError(f"{label}: {exc}") from exc
    assignment_cells = {
        field: row.get(f"release_assignment_{field}")
        for field in ASSIGNMENT_HANDOVER_FIELDS
    }
    has_assignment = any(value not in (None, "") for value in assignment_cells.values())
    ownership = row.get(LOAN_OWNERSHIP_HANDOVER_COLUMN)
    if ownership not in (None, ""):
        if (
            has_assignment
            or representative
            or any((name, code, agent, reference, declaration, security))
        ):
            raise SimpleBusinessImportError(f"{label} records more than one collector.")
        if not row.get("release_number") or not row.get("release_date"):
            raise SimpleBusinessImportError(f"{label} requires a recorded release.")
        return {
            "ownership_handover": _worksheet_ownership(
                ownership,
                label=label,
                loan_date=_date(
                    row.get("loan_date"), f"{label} loan date", required=False
                ),
                effective_date=_date(row["release_date"], f"{label} release date"),
            )
        }
    if has_assignment:
        if representative or any((name, code, agent, reference, declaration, security)):
            raise SimpleBusinessImportError(f"{label} records more than one collector.")
        if not row.get("release_number") or not row.get("release_date"):
            raise SimpleBusinessImportError(f"{label} requires a recorded release.")
        effective_date = _date(row["release_date"], f"{label} release date")
        postal_dates = {
            field: _date(assignment_cells[field], f"{label} {field}", required=False)
            for field in ASSIGNMENT_DATE_FIELDS
        }
        try:
            assignment = assignment_handover_evidence(
                effective_date=effective_date,
                **{
                    field: assignment_cells[field]
                    for field in ASSIGNMENT_REFERENCE_FIELDS
                },
                **postal_dates,
            )
        except ValueError as exc:
            raise SimpleBusinessImportError(f"{label}: {exc}") from exc
        if not assignment:
            raise SimpleBusinessImportError(f"{label} requires assignment evidence.")
        return {"assignment_handover": assignment}
    if representative:
        if any((name, code, agent, reference, declaration, security)):
            raise SimpleBusinessImportError(f"{label} records more than one collector.")
        if not row.get("release_number") or not row.get("release_date"):
            raise SimpleBusinessImportError(f"{label} requires a recorded release.")
        return {"representative_handover": representative}
    if (declaration or security) and (
        agent or reference or not declaration or not name or not code
    ):
        raise SimpleBusinessImportError(
            f"{label} requires a named borrower and signed lost-ticket declaration reference."
        )
    if agent or reference:
        if name or code:
            raise SimpleBusinessImportError(
                f"{label} records both a borrower and agent as collector."
            )
        if (
            not agent
            or not reference
            or not row.get("release_number")
            or not row.get("release_date")
        ):
            raise SimpleBusinessImportError(
                f"{label} requires a named agent, signed declaration reference and recorded release."
            )
        return {"agent_handover": {"name": agent, "declaration_reference": reference}}
    if not name and not code:
        return {}
    if (
        not name
        or not code
        or not row.get("release_number")
        or not row.get("release_date")
    ):
        raise SimpleBusinessImportError(
            f"{label} requires a named borrower and recorded release."
        )
    borrower = {"name": name, "party_code": code}
    if declaration:
        borrower["lost_ticket_declaration_reference"] = declaration
    if security:
        borrower["lost_ticket_security_reference"] = security
    return {"borrower_handover": borrower}


def _release_from_row(row, config, actor, loan):
    release_number = _text(row["release_number"], "release number")
    if not release_number:
        if any(row.get(field) not in (None, "") for field in LOAN_RELEASE_COLUMNS):
            raise SimpleBusinessImportError(
                f"Loan {row['loan_id']} has settlement values without a release number."
            )
        if row["release_date"] not in (None, ""):
            raise SimpleBusinessImportError(
                f"Loan {row['loan_id']} has a release date without a release number."
            )
        if config.historical and row["status"] == "CLOSED":
            raise SimpleBusinessImportError(
                f"Closed loan {row['loan_id']} requires a release number."
            )
        return None
    has_amounts = any(
        row.get(field) not in (None, "") for field in LOAN_RELEASE_COLUMNS
    )
    amounts = {
        field.removeprefix("release_"): (
            _decimal(
                row.get(field),
                f"Loan {row['loan_id']} {field.replace('_', ' ')}",
                minimum=Decimal("0"),
            )
            if has_amounts
            else Decimal("0")
        )
        for field in LOAN_RELEASE_COLUMNS
        if field != "release_is_full_release"
    }
    full_release = row.get("release_is_full_release")
    if has_amounts and full_release in (None, ""):
        raise SimpleBusinessImportError(
            f"Loan {row['loan_id']} requires a full release value."
        )
    return PawnLoanRelease(
        workspace_id=config.workspace_id,
        loan=loan,
        release_number=release_number,
        request_key=f"simple-import:{loan.pk if loan else row['loan_id']}",
        effective_date=_date(
            row["release_date"], f"Loan {row['loan_id']} release date"
        ),
        is_full_release=_boolean(full_release, "Full release") if has_amounts else True,
        **amounts,
        valuation_snapshot=_worksheet_handover(row),
        created_by=actor,
    )


def preview_historical_business_data(content, *, config, actor):
    preview = preview_simple_business_data(content)
    if preview.auctions:
        raise SimpleBusinessImportError(
            "Import completed auctions only into an empty prepared Workspace."
        )
    license_, series, product = _configured_objects(config, preview.rows["Loans"])
    require_workspace_action(license_.workspace, actor, "data.import")
    errors = _historical_boundary_errors(preview, config, series)
    seen_codes = set()
    for row in preview.rows["Customers"]:
        try:
            code, existing = _resolve_customer(row, config)
            if code in seen_codes:
                raise SimpleBusinessImportError(f"Duplicate customer code {code}.")
            seen_codes.add(code)
            if existing is None:
                party = _customer_from_row(row, config, actor, code)
                party.full_clean()
                address = _address_from_row(row, config, party)
                if address is not None:
                    address.full_clean(exclude={"party"})
        except (SimpleBusinessImportError, ValidationError) as exc:
            errors.append(f"Customer {row['customer_id']}: {exc}")
    release_numbers = set()
    for row in preview.rows["Loans"]:
        try:
            loan = _loan_from_row(row, config, actor, license_, series, product, None)
            loan.full_clean(exclude={"borrower"})
            _balance_from_row(row, config, actor, loan).full_clean(exclude={"loan"})
            release = _release_from_row(row, config, actor, None)
            if release is not None:
                release.full_clean(
                    exclude={"loan", "request_key", "valuation_snapshot"}
                )
                if release.release_number in release_numbers:
                    raise SimpleBusinessImportError("Duplicate release number.")
                release_numbers.add(release.release_number)
        except (SimpleBusinessImportError, ValidationError) as exc:
            errors.append(f"Loan {row['loan_id']}: {exc}")
    for sheet, key, build in (
        (
            "Collateral",
            "collateral_id",
            lambda row: _collateral_from_row(
                row, config.workspace_id, None, Decimal("0")
            ),
        ),
        (
            "Payments",
            "payment_id",
            lambda row: _payment_from_row(row, config.workspace_id, actor, None),
        ),
    ):
        for row in preview.rows[sheet]:
            try:
                instance = build(row)
                excluded = {"loan"}
                if sheet == "Collateral":
                    excluded.update(_missing_measurements(instance))
                instance.full_clean(exclude=excluded)
            except (SimpleBusinessImportError, ValidationError) as exc:
                errors.append(f"{sheet} {row[key]}: {exc}")
    if errors:
        raise SimpleBusinessImportError(" ".join(errors[:20]))
    _advance_sequence(
        config, series, "PAWN_LOAN_RELEASE", sorted(release_numbers), preview=True
    )
    return preview


@transaction.atomic
def apply_simple_business_data(content, *, config, actor):
    """Apply validated current rows to an empty configured Workspace atomically."""
    if actor is None or not getattr(actor, "pk", None):
        raise SimpleBusinessImportError("Import requires an authenticated actor.")
    preview = preview_simple_business_data(content)
    workspace = Company.objects.get(pk=config.workspace_id)
    require_workspace_action(workspace, actor, "data.import")
    if preview.auctions:
        if config.historical:
            raise SimpleBusinessImportError(
                "Import completed auctions only into an empty prepared Workspace."
            )
        require_workspace_action(
            workspace, actor, "workspace.settings.manage", "data.edit"
        )
    Company.objects.select_for_update().get(pk=config.workspace_id)
    loan_rows = preview.rows["Loans"]
    if config.historical:
        license_, series, product = _configured_objects(config, loan_rows)
        LoanSeries.objects.select_for_update().get(
            pk=series.pk, workspace_id=config.workspace_id
        )
        errors = _historical_boundary_errors(preview, config, series, lock=True)
        if errors:
            raise SimpleBusinessImportError(" ".join(errors[:20]))
        destinations = {
            row["loan_id"]: (license_, series, product) for row in loan_rows
        }
    else:
        _require_empty_workspace(config.workspace_id)
        destinations = _restore_destinations(loan_rows, config)

    rows_by_series = defaultdict(list)
    for row in loan_rows:
        rows_by_series[destinations[row["loan_id"]][1].pk].append(row)
    chronological_sequences = {}
    for series in (
        LoanSeries.objects.select_for_update()
        .filter(workspace_id=config.workspace_id, pk__in=rows_by_series)
        .order_by("pk")
    ):
        sequence = (
            LoanNumberSequence.objects.select_for_update()
            .filter(
                workspace_id=config.workspace_id,
                series=series,
                document_kind="PAWN_LOAN",
            )
            .first()
        )
        if sequence is not None and sequence.chronological:
            chronological_sequences[series.pk] = sequence
    sequence_numbers = {}
    for series_id, sequence in chronological_sequences.items():
        sequence_numbers.update(
            _chronological_workbook_numbers(
                rows_by_series[series_id], sequence.series, sequence
            )
        )

    loan_references = defaultdict(list)
    release_references = defaultdict(list)
    mapped_series = set()
    closed_references = defaultdict(set)
    for row in loan_rows:
        series = destinations[row["loan_id"]][1]
        if row.get("series_code") and not config.historical:
            mapped_series.add(series)
        number = _loan_number(row, historical=config.historical)
        if number is not None:
            loan_references[series].append(number)
            if (
                row.get("series_code")
                and row["status"] == "CLOSED"
                and not config.historical
            ):
                closed_references[series].add(number)
        release_number = _text(
            row["release_number"], f"Loan {row['loan_id']} release number"
        )
        if release_number:
            release_references[series].append(release_number)
    for series in sorted(
        loan_references.keys() | release_references.keys(), key=lambda item: item.pk
    ):
        _advance_sequence(
            config,
            series,
            "PAWN_LOAN",
            loan_references[series],
            mapped=series in mapped_series,
            closed_references=closed_references[series],
        )
        _advance_sequence(
            config, series, "PAWN_LOAN_RELEASE", release_references[series]
        )

    customers = {}
    for row in preview.rows["Customers"]:
        customer_id = row["customer_id"]
        customer_code, existing = _resolve_customer(row, config)
        if existing is not None:
            customers[customer_id] = existing
            continue
        party = _save(
            _customer_from_row(row, config, actor, customer_code),
            f"Customer {customer_id}",
        )
        customers[customer_id] = party
        address = _address_from_row(row, config, party)
        if address is not None:
            _save(address, f"Customer {customer_id} address")

    loans = {}
    balances = {}
    for row in loan_rows:
        loan_id = row["loan_id"]
        license_, series, product = destinations[loan_id]
        loan = _loan_from_row(
            row,
            config,
            actor,
            license_,
            series,
            product,
            customers[row["customer_id"]],
        )
        loan.sequence_number = sequence_numbers.get(loan_id)
        unknown_terms = {
            field
            for field in (
                "product_version",
                "principal_amount",
                "monthly_interest_rate",
                "loan_date",
                "tenure_months",
            )
            if loan.is_imported_closed_position and getattr(loan, field) is None
        }
        _save(loan, f"Loan {loan_id}", exclude=unknown_terms)
        loans[loan_id] = loan
        payout = _worksheet_confirmed_payout(row)
        if payout is not None:
            LoanChangeLog.objects.create(
                workspace_id=config.workspace_id,
                loan=loan,
                actor=actor,
                event_kind="CURRENT_STATE_ORIGINATED",
                to_state=loan.state,
                metadata={"payout": payout, "source": "business-workbook"},
            )
        balance = _save(
            _balance_from_row(row, config, actor, loan), f"Loan {loan_id} balance"
        )
        if loan_id in preview.interest_positions:
            balances[loan_id] = balance

    collateral = defaultdict(list)
    allocation_orders = {
        item_id: order
        for _, item_ids in preview.interest_positions.values()
        for order, item_id in enumerate(item_ids, start=1)
    }
    restored_item_ids = {}
    auction_items = {}
    for row in sorted(
        preview.rows["Collateral"],
        key=lambda row: allocation_orders.get(row["collateral_id"], 0),
    ):
        collateral_id = row["collateral_id"]
        loan = loans[row["loan_id"]]
        item = _collateral_from_row(
            row,
            config.workspace_id,
            loan,
            loan.monthly_interest_rate,
            historical=config.historical,
        )
        _save(item, f"Collateral {collateral_id}", exclude=_missing_measurements(item))
        collateral[loan.pk].append((item, row))
        if preview.auctions:
            auction_items[collateral_id] = item
        if collateral_id in allocation_orders:
            restored_item_ids[collateral_id] = item.pk

    for loan_id, (position, item_ids) in preview.interest_positions.items():
        balance = balances[loan_id]
        balance.interest_position = store_interest_position(
            position, (restored_item_ids[item_id] for item_id in item_ids)
        )
        balance.save(update_fields=("interest_position",))

    payments = {}
    for row in preview.rows["Payments"]:
        payment = _save(
            _payment_from_row(row, config.workspace_id, actor, loans[row["loan_id"]]),
            f"Payment {row['payment_id']}",
        )
        if preview.auctions:
            payments[row["payment_id"]] = payment
    if preview.auctions:
        _restore_auctions(
            preview.auctions,
            config=config,
            actor=actor,
            loans=loans,
            items=auction_items,
            payments=payments,
        )

    for row in preview.rows["Loans"]:
        loan = loans[row["loan_id"]]
        release = _release_from_row(row, config, actor, loan)
        if release is None:
            continue
        if any(
            item_row.get("release_item_number") == release.release_number
            and not item_row.get("returned_at")
            and item.custody_state == "WITH_CUSTOMER"
            for item, item_row in collateral[loan.pk]
        ):
            release.valuation_snapshot.update(
                {
                    "profile": "simple-business-data-release/1",
                    "date_precision": "DAY",
                }
            )
        _save(release, f"Loan {row['loan_id']} release", exclude={"valuation_snapshot"})
        for item, item_row in collateral[loan.pk]:
            if item_row.get("release_item_number") != release.release_number:
                continue
            returned_at = item_row.get("returned_at")
            if not returned_at and item.custody_state != "WITH_CUSTOMER":
                continue
            _save(
                PawnLoanReleaseItem(
                    workspace_id=config.workspace_id,
                    release=release,
                    collateral_item=item,
                    valuation_snapshot={},
                    returned_at=(
                        _datetime(returned_at, "Collateral return time")
                        if returned_at
                        else None
                    ),
                ),
                f"Loan {row['loan_id']} release item",
                exclude={"valuation_snapshot"},
            )

    sources = {}
    for row in preview.rows["Rates"]:
        rate_id = row["rate_id"]
        source_key = (
            _text(row["source_name"], f"Rate {rate_id} source", required=True),
            _text(row["source_location"], f"Rate {rate_id} location", required=True),
            _boolean(row["tax_included"], f"Rate {rate_id} tax included"),
        )
        source = sources.get(source_key)
        if source is None:
            source = _save(
                RateSource(
                    workspace_id=config.workspace_id,
                    name=source_key[0],
                    location=source_key[1],
                    tax_included=source_key[2],
                ),
                f"Rate {rate_id} source",
            )
            sources[source_key] = source
        status = _text(row["status"], f"Rate {rate_id} status", required=True)
        if status not in {"AVAILABLE", "WITHDRAWAL"}:
            raise SimpleBusinessImportError(
                f"Rate {rate_id} status must be AVAILABLE or WITHDRAWAL."
            )
        _save(
            Rate(
                workspace_id=config.workspace_id,
                metal=row["metal"],
                purity=row["purity"],
                currency=row["currency"],
                buying_rate=_decimal(
                    row["buying_rate_per_g"],
                    f"Rate {rate_id} buying rate",
                    minimum=Decimal("0.01"),
                ),
                selling_rate=_decimal(
                    row["selling_rate_per_g"],
                    f"Rate {rate_id} selling rate",
                    minimum=Decimal("0.01"),
                ),
                effective_at=_datetime(
                    row["effective_at"], f"Rate {rate_id} effective time"
                ),
                rate_source=source,
                recorded_by=actor,
                is_withdrawal=status == "WITHDRAWAL",
                reason=_text(row["reason"], f"Rate {rate_id} reason", maximum=500),
            ),
            f"Rate {rate_id}",
        )

    return SimpleBusinessImportResult(counts=preview.counts)
