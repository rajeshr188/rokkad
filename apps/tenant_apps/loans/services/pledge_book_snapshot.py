"""Operational pledge book built from accepted Workspace loan records."""

from datetime import date
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.core.exceptions import PermissionDenied
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.models import LoanLicense, PawnLoan
from apps.tenant_apps.loans.selectors.pledge_book import (
    check_working_report_unchanged,
    pledge_book_report,
)

COLUMNS = (
    "Licence",
    "Register",
    "Loan number",
    "Loan date",
    "Borrower",
    "Principal (INR)",
    "Status",
)


FORM_E_COLUMNS = (
    ("number", "Pledge number", 20),
    ("date", "Loan date", 15),
    ("borrower", "Pawner name", 26),
    ("address", "Pawner full address", 38),
    ("principal_amount", "Principal (INR)", 18),
    ("rates", "Interest charged and basis", 34),
    ("tenure", "Agreed redemption period", 25),
    ("descriptions", "Pledged articles and weights", 48),
    ("valuations", "Article values", 29),
    ("payments", "Every payment and date", 46),
    ("closures", "Redemption or auction particulars", 46),
    ("owner", "Other owner name and address", 38),
    ("recipients", "Redeemer or buyer name and address", 46),
    ("source", "Recorded source evidence", 46),
    ("reconciliation", "Source review required", 55),
)
FORM_E_REVIEW_SHEETS = ("Form E review", "Form E scope", "Form E continued")
MAX_FORM_E_EXCEL_ENTRIES_PER_LICENCE = 50_000


def snapshot_export(workspace, generated_at, export_format, *, actor, selection=None):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Pledge book requires the matching Workspace context.")
    caption = f"{workspace.name} | Generated {generated_at:%d %b %Y, %H:%M %Z}"
    if export_format == "xlsx":
        with form_e_workbook(
            workspace, actor, generated_at.date(), caption, selection
        ) as output:
            return output.getvalue(), EXCEL_CONTENT_TYPE
    loans = (
        PawnLoan.objects.filter(workspace=workspace, state__in=("ACTIVE", "CLOSED"))
        .select_related("license", "series", "borrower")
        .prefetch_related("series__number_sequences")
        .order_by(
            "license__license_number",
            "license_id",
            "series__name",
            "series_id",
            "loan_date",
            "sequence_number",
            "loan_number",
            "pk",
        )
    )
    rows = (
        (
            loan.license.license_number,
            loan.series.pawn_display_name,
            loan.loan_number,
            loan.loan_date,
            loan.borrower.display_name,
            loan.principal_amount,
            loan.get_state_display(),
        )
        for loan in loans.iterator(chunk_size=1000)
    )
    return _pdf(rows, caption), "application/pdf"


def _pdf(rows, caption):
    output = BytesIO()
    width, height = landscape(A4)
    pdf = Canvas(output, pagesize=(width, height), pageCompression=1)
    pdf.setTitle("Pledge book")
    font = "RokkadPledgeBook"
    if font not in pdfmetrics.getRegisteredFontNames():
        path = (
            Path(__file__).resolve().parents[4]
            / "static/fonts/NotoSansTamil-Regular.ttf"
        )
        pdfmetrics.registerFont(TTFont(font, str(path)))
    style = ParagraphStyle("Pledge book", fontName=font, fontSize=9, leading=11)
    margin = 30
    widths = (100, 115, 110, 80, 200, 100, width - 2 * margin - 705)

    def new_page():
        pdf.setFont(font, 15)
        pdf.drawString(margin, height - 35, "Pledge book")
        subtitle = Paragraph(escape(caption), style)
        _, subtitle_height = subtitle.wrap(width - 2 * margin, height)
        subtitle_y = height - 42 - subtitle_height
        subtitle.drawOn(pdf, margin, subtitle_y)
        table_top = subtitle_y - 24
        pdf.setFont(font, 9)
        pdf.drawRightString(width - margin, 18, f"Page {pdf.getPageNumber()}")
        pdf.setFillColor(colors.HexColor("#e2e8f0"))
        pdf.rect(margin, table_top, width - 2 * margin, 18, fill=1, stroke=0)
        pdf.setFillColor(colors.black)
        x = margin
        for label, cell_width in zip(COLUMNS, widths, strict=True):
            pdf.drawString(x + 4, table_top + 6, label)
            x += cell_width
        return table_top

    y = new_page()
    for row in rows:
        cells = []
        row_height = 17
        for value, cell_width in zip(row, widths, strict=True):
            value = "" if value is None else str(value)
            paragraph = None
            cell_height = 0
            if pdfmetrics.stringWidth(value, font, 9) > cell_width - 8:
                paragraph = Paragraph(escape(value), style)
                _, cell_height = paragraph.wrap(cell_width - 8, height)
                row_height = max(row_height, cell_height + 6)
            cells.append((value, paragraph, cell_height))
        if y - row_height < margin:
            pdf.showPage()
            y = new_page()
        x = margin
        for (value, paragraph, cell_height), cell_width in zip(
            cells, widths, strict=True
        ):
            if paragraph is None:
                pdf.drawString(x + 4, y - 12, value)
            else:
                paragraph.drawOn(pdf, x + 4, y - cell_height - 3)
            x += cell_width
        y -= row_height
        pdf.setStrokeColor(colors.HexColor("#cbd5e1"))
        pdf.line(margin, y, width - margin, y)
    pdf.save()
    return output.getvalue()


EXCEL_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def form_e_workbook(workspace, actor, cutoff, caption, selection, *, reports=None):
    workbook = Workbook(write_only=True)
    append_form_e_review(
        workbook,
        workspace=workspace,
        actor=actor,
        cutoff=cutoff,
        caption=caption,
        selection=selection,
        reports=reports,
    )
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def append_form_e_review(
    workbook, *, workspace, actor, cutoff, caption, selection=None, reports=None
):
    sheet = workbook.create_sheet(FORM_E_REVIEW_SHEETS[0])
    sheet.freeze_panes = "A3"
    headings = ("Licence", "Register", *(label for _, label, _ in FORM_E_COLUMNS))
    widths = (22, 24, *(width for _, _, width in FORM_E_COLUMNS))
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    sheet.append([_text_cell(sheet, f"Form E review | {caption}")])
    sheet.append(headings)
    scope = workbook.create_sheet(FORM_E_REVIEW_SHEETS[1])
    scope.append(("Loan dates from", "Loan dates to", "Activity through"))
    continuation = None
    last_row = 2
    licences = LoanLicense.objects.filter(workspace=workspace)
    if selection:
        licences = licences.filter(pk=selection["license"].pk)
        cutoff = selection["cutoff"]
    start = selection["start"] if selection else date.min
    end = selection["end"] if selection else cutoff
    series = selection["series"] if selection else None
    scope.append(
        (
            start.isoformat() if selection else "Earliest recorded",
            end.isoformat(),
            cutoff.isoformat(),
        )
    )
    scope.append(
        (
            "Licence",
            "Register",
            "Pledges exported",
            "Loan records outside Form E selection",
            "Workspace archival records outside report",
        )
    )
    for license_id in licences.order_by("license_number", "pk").values_list(
        "pk", flat=True
    ):
        report = pledge_book_report(
            workspace=workspace,
            actor=actor,
            license_id=license_id,
            series_id=series.pk if series else None,
            start=start,
            end=end,
            cutoff=cutoff,
            exporting=True,
            working=True,
            working_entry_limit=MAX_FORM_E_EXCEL_ENTRIES_PER_LICENCE,
        )
        scope.append(
            (
                _text_cell(scope, report.license.license_number),
                _text_cell(
                    scope, series.pawn_display_name if series else "All registers"
                ),
                report.pending_count,
                report.excluded_count,
                report.archive_count,
            )
        )
        for entry in report.entries:
            reference = (
                report.license.license_number,
                entry["series"],
                entry["number"],
            )
            entry["reconciliation"] = "\n".join(
                [*entry["warnings"], *entry["blockers"]]
            )
            cells = [_text_cell(sheet, value) for value in reference[:2]]
            for key, heading, _ in FORM_E_COLUMNS:
                value = entry[key]
                if value is None or value == "":
                    cells.append(None)
                    continue
                if isinstance(value, str) and len(value) > 32767:
                    if continuation is None:
                        continuation = workbook.create_sheet(FORM_E_REVIEW_SHEETS[2])
                        continuation.append(
                            (
                                "Licence",
                                "Register",
                                "Pledge number",
                                "Field",
                                "Part",
                                "Evidence",
                            )
                        )
                    for part, offset in enumerate(range(0, len(value), 32000), start=1):
                        continuation.append(
                            [
                                *(
                                    _text_cell(continuation, reference_value)
                                    for reference_value in reference
                                ),
                                heading,
                                part,
                                _text_cell(
                                    continuation, value[offset : offset + 32000]
                                ),
                            ]
                        )
                    value = "See Form E continued"
                if isinstance(value, str):
                    cell = _text_cell(sheet, value)
                else:
                    cell = WriteOnlyCell(sheet, value=value)
                    if key == "date":
                        cell.number_format = "dd/mm/yyyy"
                    elif key == "principal_amount":
                        cell.number_format = "#,##0.00"
                cells.append(cell)
            sheet.append(cells)
            last_row += 1
        if reports is None:
            check_working_report_unchanged(report, workspace=workspace)
        else:
            # The job checks all licences together before and after storage.
            reports.append(report)
    sheet.auto_filter.ref = f"A2:{get_column_letter(len(headings))}{last_row}"


def _text_cell(sheet, value):
    cell = WriteOnlyCell(sheet, value=ILLEGAL_CHARACTERS_RE.sub("", value))
    cell.data_type = "s"
    return cell
