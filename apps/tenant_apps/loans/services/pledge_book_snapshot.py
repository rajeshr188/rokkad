"""Operational pledge book built from accepted Workspace loan records."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from django.core.exceptions import PermissionDenied
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.models import PawnLoan

COLUMNS = (
    "Licence",
    "Register",
    "Loan number",
    "Loan date",
    "Borrower",
    "Principal (INR)",
    "Status",
)


def snapshot_export(workspace, generated_at, export_format):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Pledge book requires the matching Workspace context.")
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
    caption = f"{workspace.name} | Generated {generated_at:%d %b %Y, %H:%M %Z}"
    if export_format == "xlsx":
        return _workbook(rows, caption)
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


def _workbook(rows, caption):
    workbook = Workbook(write_only=True)
    sheet = workbook.create_sheet("Pledge book")
    sheet.freeze_panes = "A3"
    for letter, width in zip("ABCDEFG", (22, 24, 22, 14, 34, 19, 16), strict=True):
        sheet.column_dimensions[letter].width = width
    sheet.append([_text_cell(sheet, caption)])
    sheet.append(COLUMNS)
    last_row = 2
    for last_row, row in enumerate(rows, start=3):
        cells = [
            _text_cell(sheet, value) if isinstance(value, str) else value
            for value in row
        ]
        cells[3] = WriteOnlyCell(sheet, value=row[3])
        cells[3].number_format = "dd/mm/yyyy"
        cells[5] = WriteOnlyCell(sheet, value=row[5])
        cells[5].number_format = "#,##0.00"
        sheet.append(cells)
    sheet.auto_filter.ref = f"A2:G{last_row}"
    output = BytesIO()
    workbook.save(output)
    return (
        output.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


def _text_cell(sheet, value):
    cell = WriteOnlyCell(sheet, value=ILLEGAL_CHARACTERS_RE.sub("", value))
    cell.data_type = "s"
    return cell
