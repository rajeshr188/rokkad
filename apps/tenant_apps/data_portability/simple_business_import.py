"""Strict, read-only preview parser for the simple business XLSX contract."""

from dataclasses import dataclass
from io import BytesIO
import zipfile

from openpyxl import load_workbook

from .simple_business_data import SHEETS


MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_EXPANDED_BYTES = 64 * 1024 * 1024
MAX_ROWS_PER_SHEET = 100_000
FORBIDDEN_PARTS = ("vbaProject", "externalLinks/", "embeddings/", "connections.xml")


class SimpleBusinessImportError(ValueError):
    pass


@dataclass(frozen=True)
class SimpleBusinessPreview:
    rows: dict[str, tuple[dict, ...]]

    @property
    def counts(self):
        return {name: len(records) for name, records in self.rows.items()}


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
        identifier = values[0]
        if identifier in (None, ""):
            raise SimpleBusinessImportError(
                f"{sheet.title} row {row_number} requires {headers[0]}."
            )
        identifier = str(identifier).strip()
        if identifier in seen:
            raise SimpleBusinessImportError(
                f"{sheet.title} contains duplicate {headers[0]} {identifier}."
            )
        seen.add(identifier)
        record = dict(zip(headers, values))
        record[headers[0]] = identifier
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
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=False, keep_links=False)
        if workbook.sheetnames != list(SHEETS):
            raise SimpleBusinessImportError(
                "Workbook must contain only Customers, Loans, Collateral, Payments and Rates in that order."
            )
        if any(sheet.sheet_state != "visible" for sheet in workbook.worksheets):
            raise SimpleBusinessImportError("All five worksheets must be visible.")
        rows = {
            name: _sheet_rows(workbook[name], headers)
            for name, headers in SHEETS.items()
        }
        _require_references(rows)
        return SimpleBusinessPreview(rows=rows)
    except SimpleBusinessImportError:
        raise
    except Exception as exc:
        raise SimpleBusinessImportError("Malformed or unsupported XLSX workbook.") from exc
    finally:
        if workbook is not None:
            workbook.close()
