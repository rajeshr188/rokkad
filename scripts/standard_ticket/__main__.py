"""Offline feasibility proof. Fictional samples only, no models or issuance."""

from dataclasses import dataclass
from html import escape
from pathlib import Path
import argparse

import fitz
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.units import mm

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    built_in_print_profile,
    PrintProfileValidator,
)

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "static/fonts"
INK = "#142535"
BLUE = "#214c82"
TEAL = "#105d5c"
RULE = (0.21, 0.28, 0.31)
ARCHIVE = fitz.Archive(str(FONTS))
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


BASE = Shop(
    "Malar Pawn Brokers",
    "மலர் அடகு வியாபாரம்",
    "18, Sample Street, Vellore · 632001",
    "18, மாதிரி தெரு, வேலூர் · 632001",
    "M. Kavin",
    "DEMO-018",
)
ALT = Shop(
    "Kurinji Community Pawn Brokers",
    "குறிஞ்சி மக்கள் நல அடகு வணிக நிறுவனம்",
    "42, Sample Market Road, North Gate, Madurai · 625001",
    "42, மாதிரி சந்தைச் சாலை, வடக்கு வாசல், மதுரை · 625001",
    "K. Nila",
    "DEMO-042",
)


@dataclass(frozen=True)
class Example:
    number: str = "DEMO-00808"
    date: str = "24/12/2026"
    customer: str = "கயல்விழி · Kayalvizhi"
    contact: str = "D/o R. Sample\n12, தென்றல் தெரு\nVellore · 632001\nPhone 00000 00000"
    items: str = "தங்க வளையல்கள் · 2\nGold bangles · Pair, engraved · 22 ct"
    weight: str = "Gold  16.000 g"
    appraisal: str = "₹ 96,000"
    amount: str = "₹ 60,000"
    words: str = "Sixty thousand rupees only"
    months: str = "3 months"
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
    if not value.strip():
        raise ValueError("Ticket text cannot be blank.")
    # A whole script run is shaped together. Never place Tamil codepoints individually.
    style = f"font-size:{size}pt;line-height:{leading};text-align:{align};color:{color};font-weight:{'bold' if bold else 'normal'}"
    html = (
        '<div style="' + style + '">' + escape(value).replace("\n", "<br>") + "</div>"
    )
    free, scale = p.insert_htmlbox(
        rect(x, y, w, h), html, css=CSS, archive=ARCHIVE, scale_low=minimum
    )
    if free < 0:
        raise ValueError(
            f"Text does not fit at {x},{y} mm. Review the wording or frame."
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


def logo():
    # A fictional shop mark in a small, self-contained image.
    with fitz.open() as pdf:
        p = pdf.new_page(width=90, height=90)
        p.draw_circle((45, 45), 43, color=None, fill=(0.04, 0.32, 0.31))
        for x, y in [(28, 44), (45, 29), (62, 44), (45, 59)]:
            p.draw_circle((x, y), 11, color=(1, 0.79, 0.38), width=3)
        return p.get_pixmap(matrix=fitz.Matrix(5, 5), alpha=True).tobytes("png")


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
        for x in (40.5, 95.3):
            rule(p, x, 15.3, x, 21.6)
        text(p, 12, 16.5, 28, 4.6, "Sec 7 Rules 8", 8.6)
        text(p, 41, 16.3, 54, 5.2, "Pawn Ticket  அடகு ரசீது", 9.4, "center", True)
        text(p, 97, 16.4, 40, 4.9, "P.B.L No:  " + shop.licence, 8.7)
        start = 40 if shop.logo else 11
        if shop.logo:
            p.insert_image(rect(14, 25, 22, 22), stream=shop.logo)
        text(
            p, start, 23.1, 138 - start, 7.6, shop.name, 15, "center", True, BLUE, 0.76
        )
        text(
            p,
            start,
            30.6,
            138 - start,
            6.4,
            shop.tamil,
            11.4,
            "center",
            True,
            INK,
            0.76,
        )
        text(p, start, 37, 138 - start, 7.4, shop.address, 8.5, "center")
        text(
            p,
            start,
            44,
            138 - start,
            5.6,
            "Proprietor: " + shop.proprietor,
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
            text(p, 11, 180, 126, 6.2, shop.tamil, 11.5, "center", True)
            text(p, 11, 187, 126, 6, shop.tamil_address, 8.2, "center")
        return finish(doc)


def reverse(duplicate):
    filename = "d3.txt" if duplicate else "conditions.txt"
    title, *lines = (HERE / filename).read_text(encoding="utf8").splitlines()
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
        text(p, 40, 53, 59, 7, loan.customer, 10.1, bold=True)
        text(p, 40, 60, 59, 22, loan.contact, 9.2, leading=1.38)
        text(p, 100, 52, 36, 5.6, loan.number, 11, bold=True, color=BLUE)
        text(p, 100, 58, 36, 6, loan.date, 10)
        qr = QrCodeWidget(loan.number, barWidth=18 * mm, barHeight=18 * mm)
        drawing = Drawing(18 * mm, 18 * mm)
        drawing.add(qr)
        with fitz.open(stream=renderPDF.drawToString(drawing), filetype="pdf") as code:
            p.show_pdf_page(rect(100, 65, 18, 18), code, 0)
        text(p, 12, 92, 96, 30, loan.items, 10.5, leading=1.5)
        text(p, 26, 130.7, 67, 6, loan.weight, 9.4, bold=True)
        text(p, 110, 130.7, 27, 6, loan.appraisal, 9.2, "right", True)
        text(p, 26.8, 139.8, 25, 6.6, loan.amount, 10.6, "left", True)
        text(p, 72, 140.2, 65, 6.1, loan.words, 8.6)
        text(p, 65, 147.6, 25, 4.4, loan.months, 8.3, bold=True)
        text(p, 92, 147.6, 45, 4.4, "Interest 12% per annum", 8.2, "right")
        text(
            p,
            10,
            195.5,
            128,
            5,
            "FICTIONAL SAMPLE   /   NOT FOR ISSUE   /   " + loan.number,
            7.6,
            "center",
            True,
            BLUE,
        )
        return finish(doc)


def surfaces(shop, loan):
    return {
        "ORIGINAL_FRONT": front(stationery(shop, False), loan),
        "DUPLICATE_FRONT": front(stationery(shop, True), loan),
        "ORIGINAL_TERMS": reverse(False),
        "DUPLICATE_D3": reverse(True),
    }


def package(parts, composition):
    settings = built_in_print_profile(composition).canonical_dict()
    settings.update(scaling_policy="ACTUAL_SIZE")
    return ConfigurableDocumentRenderer._package_surfaces(
        parts, PrintProfileValidator.load(settings)
    )


def tamil_proof():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from io import BytesIO

    sample = "கி கீ கு கூ கெ கே கை கொ கோ கௌ க்ஷேத்திரம்"
    # The unshaped line is an intentional control for the pinned ReportLab version.
    font = "PrototypeControl"
    pdfmetrics.registerFont(TTFont(font, str(FONTS / "NotoSansTamil-Regular.ttf")))
    control = BytesIO()
    c = Canvas(control, pagesize=(190 * mm, 17 * mm))
    c.setFont(font, 16)
    c.drawString(0, 6 * mm, sample)
    c.save()
    with fitz.open() as doc:
        p = doc.new_page(width=210 * mm, height=297 * mm)
        text(
            p,
            12,
            12,
            184,
            8,
            "ROKKAD    /    TYPE PROOF     •     SAMPLE ONLY",
            10,
            bold=True,
            color=TEAL,
        )
        text(p, 12, 24, 186, 16, "Tamil print verification", 25, bold=True)
        text(
            p,
            12,
            46,
            184,
            8,
            "01    Registered font only   /   ReportLab 4.2.2 control   /   do not use",
            10,
            color=BLUE,
        )
        with fitz.open(stream=control.getvalue(), filetype="pdf") as ctrl:
            p.show_pdf_page(rect(12, 54, 190, 17), ctrl, 0)
        text(
            p,
            12,
            77,
            184,
            8,
            "02    Complex shaping   /   PyMuPDF   /   compare the vowel signs",
            10,
            color=BLUE,
        )
        text(p, 12, 87, 184, 16, sample, 16)
        rule(p, 12, 104, 198, 104)
        for i, (label, value) in enumerate(
            [
                ("Business and licence", ALT.tamil),
                ("Long address", ALT.tamil_address),
                ("Mixed borrower text", Example.customer),
                (
                    "Collateral and currency",
                    "தங்க வளையல்கள் · 2    /    Gold    /    ₹ 60,000",
                ),
                ("Terms excerpt", "ஒரு வருடம் 7 நாட்களுக்குமேல்"),
                ("Signature excerpt", "அடகு வைத்தவரின் கையொப்பம்"),
            ]
        ):
            y = 112 + 27 * i
            text(p, 12, y, 186, 7, label, 10, color=TEAL, bold=True)
            text(p, 12, y + 8, 186, 16, value, 16, bold=i == 0)
        text(
            p,
            12,
            279,
            185,
            8,
            "Review the letters, combinations, line breaks and numerals at actual size.",
            10,
        )
        return finish(doc)


def generate(out):
    from dataclasses import replace

    loan = Example(
        portrait=(HERE / "customer.jpg").read_bytes(),
        collateral=(HERE / "bangles.jpg").read_bytes(),
    )
    standard = surfaces(BASE, loan)
    other = surfaces(replace(ALT, logo=logo()), replace(loan, number="DEMO-00421"))
    out.mkdir(exist_ok=True, parents=True)
    (out / "Tamil-type-proof.pdf").write_bytes(tamil_proof())
    for name, parts, composition in [
        ("A-front-a4", standard, "A4_SIDE_BY_SIDE"),
        ("B-duplex-a4", standard, "A4_SIDE_BY_SIDE_DUPLEX"),
        ("C-separate-a5", standard, "A5_BOTH_SIMPLEX"),
        ("C-duplex-a5", standard, "A5_BOTH_DUPLEX"),
        ("D-alternate-a4", other, "A4_SIDE_BY_SIDE_DUPLEX"),
    ]:
        (out / (name + ".pdf")).write_bytes(package(parts, composition))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    generate(parser.parse_args().out)
