"""Native bilingual A5 faces. Store static artwork on the layout revision."""

from dataclasses import dataclass
from html import escape
from pathlib import Path
import fitz
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.units import mm

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[3] / "static/fonts"
INK = "#142535"
BLUE = "#214c82"
TEAL = "#105d5c"
RULE = (0.21, 0.28, 0.31)

CSS = """
@font-face {font-family: Ticket; src:url(NotoSansTamil-Regular.ttf);}
@font-face {font-family: Ticket; font-weight:bold; src:url(NotoSansTamil-Bold.ttf);}
* {margin:0;padding:0}
body {font-family: Ticket;}
"""


@dataclass(frozen=True)
class Shop:
    name: str
    tamil: str
    address: str
    tamil_address: str
    proprietor: str
    licence: str
    logo: bytes | None = None
    phone: str = ""


@dataclass(frozen=True)
class Ticket:
    number: str
    date: str
    customer: str
    contact: str
    items: str
    weight: str
    appraisal: str
    amount: str
    words: str
    months: str
    rate: str
    notice: str
    portrait: bytes = b""
    collateral: bytes = b""


def rect(x, y, w, h):
    return fitz.Rect(x * mm, y * mm, (x + w) * mm, (y + h) * mm)


def box(p, x, y, w, h):
    p.draw_rect(rect(x, y, w, h), width=0.55, color=RULE)


def rule(p, x, y, xx, yy):
    p.draw_line((x * mm, y * mm), (xx * mm, yy * mm), width=0.5, color=RULE)


def text(
    p,
    x,
    y,
    w,
    h,
    value,
    size=9,
    align="left",
    bold=False,
    color=INK,
    minimum=0.86,
    leading=1.22,
):
    if value is None:
        return 1
    if not value.strip():
        raise ValueError("Ticket text cannot be blank.")
    # A whole script run is shaped together. Never place Tamil codepoints individually.
    style = f"font-size:{size}pt;line-height:{leading};text-align:{align};color:{color};font-weight:{'bold' if bold else 'normal'}"
    html = (
        '<div style="' + style + '">' + escape(value).replace("\n", "<br>") + "</div>"
    )
    free, scale = p.insert_htmlbox(
        rect(x, y, w, h),
        html,
        css=CSS,
        archive=fitz.Archive(str(FONTS)),
        scale_low=minimum,
    )
    if free < 0 or scale < minimum - 0.001:
        raise ValueError(
            "Text does not fit in "
            + (
                "the licence number"
                if y == 16.4
                else (
                    "the business identity"
                    if y < 50 or y in (180, 187)
                    else (
                        "the borrower or loan details"
                        if y < 84
                        else (
                            "the article list"
                            if y < 128
                            else (
                                "the loan amounts or terms" if y < 153 else "the ticket"
                            )
                        )
                    )
                )
            )
            + ". Check the details or choose a roomier design. Keep all required information."
        )
    # Shaped ligatures need the original Unicode for copy/search. Wrap only
    # the new Form invocation. UTF-16 hex keeps user content out of PDF syntax.
    if any("\u0b80" <= ch <= "\u0bff" for ch in value):
        ref = p.get_contents()[-1]
        encoded = value.encode("utf-16-be").hex()
        marked = f"/Span << /ActualText <FEFF{encoded}> >> BDC\n".encode("ascii")
        p.parent.update_stream(ref, marked + p.parent.xref_stream(ref) + b"\nEMC\n")
    return scale


def finish(doc):
    doc.subset_fonts()
    return doc.tobytes(garbage=4, deflate=True)


def stationery(shop, duplicate):
    with fitz.open() as doc:
        p = doc.new_page(width=148 * mm, height=210 * mm)
        box(p, 8.5, 8.5, 131, 193)
        text(
            p,
            10,
            10.2,
            128,
            4.4,
            "Duplicate Copy" if duplicate else "Original Copy",
            8,
            "center",
            True,
            BLUE,
        )
        box(p, 10, 15.3, 128, 6.3)
        # Give long numbers the full right side, preserving the title and rule.
        split = 73 if len(shop.licence) > 13 else 95.3
        left = 33 if split == 73 else 40.5
        for x in (left, split):
            rule(p, x, 15.3, x, 21.6)
        text(p, 11, 16.5, left - 11, 4.6, "Sec 7 Rules 8", 8.4)
        text(
            p,
            left + 0.5,
            16.3,
            split - left - 1,
            5.2,
            "Pawn Ticket  அடகு ரசீது",
            8 if split == 73 else 9.4,
            "center",
            True,
        )
        text(p, split + 1, 16.4, 136 - split, 4.9, "P.B.L No: " + shop.licence, 8.4)
        start = 40 if shop.logo else 11
        if shop.logo:
            p.insert_image(rect(14, 25, 22, 22), stream=shop.logo)
        # When no regional name was supplied, spend that space on the business name.
        text(
            p,
            start,
            23,
            138 - start,
            7.7 if shop.tamil else 13.5,
            shop.name,
            11 if len(shop.name) > 34 else 15,
            "center",
            True,
            BLUE,
            0.78,
            1.16,
        )
        if shop.tamil:
            text(
                p,
                start,
                30.7,
                138 - start,
                6.3,
                shop.tamil,
                10.5,
                "center",
                True,
                INK,
                0.80,
                1.1,
            )
        text(p, start, 37, 138 - start, 7, shop.address, 8.5, "center", leading=1.15)
        text(
            p,
            start,
            44,
            138 - start,
            5.6,
            " · ".join(
                filter(
                    None,
                    (
                        ("Proprietor: " + shop.proprietor) if shop.proprietor else "",
                        shop.phone,
                    ),
                )
            )
            or None,
            8.6,
            "center",
        )
        box(p, 10, 50.2, 128, 33.8)
        text(p, 10, 84.7, 128, 4.2, "The following articles are pawned with me:", 8.8)
        box(p, 10, 89, 128, 38)
        box(p, 10, 128.5, 128, 18.5)
        rule(p, 10, 137.75, 138, 137.75)
        rule(p, 95, 128.5, 95, 137.75)
        rule(p, 52.5, 137.75, 52.5, 147)
        for x, y, v in [
            (12, 131.2, "Weight"),
            (97, 131.2, "Value"),
            (12, 140.3, "Amount"),
            (54, 140.3, "In Words"),
        ]:
            text(p, x, y, 17, 5, v, 8.2)
        text(p, 10, 147.6, 56, 4.4, "The time agreed for redemption is", 8.4)
        text(p, 10, 152, 125, 4, "என் குடும்பத்தின் வருமானம் ரூ :", 8.2)
        box(p, 10, 156.5, 128, 13.4)
        rule(p, 74, 156.5, 74, 169.9)
        text(p, 10, 166, 64, 3.8, "Signature/Thumb Impression of pawner", 7.1, "center")
        text(p, 74, 166, 64, 3.8, "Signature of Pawn Broker/Agent", 7.1, "center")
        text(
            p,
            10,
            170.6,
            128,
            4,
            "Working Hours: 9:00 am to 1:00 pm & 2:00 pm to 7:00pm Sunday Holiday",
            7.9,
            "center",
        )
        text(
            p,
            10,
            174.8,
            128,
            4,
            "The conditions printed overleaf were read and understood by me before signing",
            7.8,
            "center",
        )
        box(p, 10, 179, 128, 15)
        if duplicate:
            text(
                p,
                12,
                179.7,
                124,
                14,
                "Principle Rs........................Interest.......................Total Rs........................In words\nRs............................................................................................................................\nPaid on..............................and redeemed my jewels with good condition and this cancels my account.\nSignature /Thumb Impression of the pawner",
                6.9,
                leading=1.31,
            )
        else:
            text(
                p,
                11,
                179.5,
                126,
                7.5,
                shop.tamil or shop.name,
                10.6,
                "center",
                True,
                leading=1.1,
            )
            text(p, 11, 187, 126, 6, shop.tamil_address or shop.address, 8.2, "center")
        return finish(doc)


def reverse(duplicate, *, practice=False):
    filename = "d3.txt" if duplicate else "conditions.txt"
    title, *lines = (HERE / filename).read_text(encoding="utf8").splitlines()
    if practice and not duplicate:
        lines[2] = (
            "See the front for the monthly interest rate and agreed redemption period."
        )
    with fitz.open() as doc:
        p = doc.new_page(width=148 * mm, height=210 * mm)
        if not duplicate:
            box(p, 8.5, 8.5, 131, 193)
        text(p, 10, 15, 128, 12, title, 16, "center", False, BLUE if duplicate else INK)
        rule(p, 59, 25, 89, 25)
        if duplicate:
            starts = [32, 53, 98, 111, 119, 127, 135, 145, 169, 177, 185, 193, 199]
            for i, v in enumerate(lines):
                x = 23 if i in (3, 4, 5, 6, 8, 9, 10, 11) else 10
                text(
                    p,
                    x,
                    starts[i],
                    138 - x,
                    starts[i + 1] - starts[i] - 0.4,
                    v,
                    8.5,
                    minimum=0.82,
                    leading=1.32,
                )
        else:
            starts = [34, 41, 73, 86, 94, 108, 116, 124, 132, 140, 148, 162, 184, 193]
            for i, v in enumerate(lines):
                x = 29 if i in (6, 7) else 16
                label = str(i + 1) + "." if i < 3 else ("–" if i in (6, 7) else "•")
                text(p, x - 6, starts[i], 5, 6, label, 8.5)
                text(
                    p,
                    x,
                    starts[i],
                    138 - x,
                    starts[i + 1] - starts[i] - 0.5,
                    v,
                    8.7,
                    minimum=0.86,
                    leading=1.42,
                )
        text(
            p,
            10,
            202,
            128,
            5,
            "SAMPLE ONLY  /  REFERENCE WORDING  /  NOT FOR ISSUE",
            7,
            "center",
            True,
            BLUE,
        )
        return finish(doc)


def front(art, loan):
    with fitz.open(stream=art, filetype="pdf") as doc:
        p = doc[0]
        for pic, r in [
            (loan.portrait, rect(12.1, 53, 25, 25)),
            (loan.collateral, rect(110, 104, 20, 20)),
        ]:
            if pic:
                p.insert_image(r, stream=pic)
        text(p, 40, 52, 59, 8, loan.customer, 9.7, bold=True, leading=1.14)
        text(p, 40, 60, 59, 23, loan.contact or None, 9.2, leading=1.23)
        text(p, 100, 52, 36, 5.6, loan.number, 11, bold=True, color=BLUE)
        text(p, 100, 58, 36, 6, loan.date, 10)
        qr = QrCodeWidget(loan.number, barWidth=18 * mm, barHeight=18 * mm)
        drawing = Drawing(18 * mm, 18 * mm)
        drawing.add(qr)
        with fitz.open(stream=renderPDF.drawToString(drawing), filetype="pdf") as code:
            p.show_pdf_page(rect(100, 65, 18, 18), code, 0)
        text(
            p,
            12,
            90.5,
            96 if loan.collateral else 124,
            35,
            loan.items,
            10,
            leading=1.26,
        )
        text(p, 26, 129, 67, 8, loan.weight, 9.4, bold=True, leading=1.13)
        text(p, 110, 130.7, 27, 6, loan.appraisal, 9.2, "right", True)
        text(
            p,
            26.8,
            139.8,
            25,
            6.6,
            loan.amount,
            8.8 if len(loan.amount) > 11 else 10.6,
            "left",
            True,
        )
        text(p, 71, 138.1, 66, 8.6, loan.words, 8.2, minimum=0.86, leading=1.12)
        text(p, 65, 147.6, 25, 4.4, loan.months, 8.3, bold=True)
        text(p, 92, 147.6, 45, 4.4, loan.rate, 8.2, "right")
        text(
            p,
            10,
            195.5,
            128,
            5,
            loan.notice,
            7.6,
            "center",
            True,
            BLUE,
        )
        return finish(doc)
