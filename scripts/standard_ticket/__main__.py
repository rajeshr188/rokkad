"""Offline feasibility proof. Fictional samples only, no models or issuance."""

from pathlib import Path
from dataclasses import dataclass
from html import escape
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

from apps.tenant_apps.loans.documents.standard_faces import (
    HERE,
    Shop,
    Ticket,
    BLUE,
    TEAL,
    FONTS,
    finish,
    front,
    rect,
    reverse,
    rule,
    stationery,
    text,
)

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
class Example(Ticket):
    number: str = "DEMO-00808"
    date: str = "24/12/2026"
    customer: str = "கயல்விழி · Kayalvizhi"
    contact: str = (
        "D/o R. Sample\n12, தென்றல் தெரு\nVellore · 632001\nPhone 00000 00000"
    )
    items: str = "தங்க வளையல்கள் · 2\nGold bangles · Pair, engraved · 22 ct"
    weight: str = "Gold  16.000 g"
    appraisal: str = "₹ 96,000"
    amount: str = "₹ 60,000"
    words: str = "Sixty thousand rupees only"
    months: str = "3 months"
    rate: str = "Interest 12% per annum"
    notice: str = "FICTIONAL SAMPLE   /   NOT FOR ISSUE"
    portrait: bytes = b""
    collateral: bytes = b""


def logo():
    # A fictional shop mark in a small, self-contained image.
    with fitz.open() as pdf:
        p = pdf.new_page(width=90, height=90)
        p.draw_circle((45, 45), 43, color=None, fill=(0.04, 0.32, 0.31))
        for x, y in [(28, 44), (45, 29), (62, 44), (45, 59)]:
            p.draw_circle((x, y), 11, color=(1, 0.79, 0.38), width=3)
        return p.get_pixmap(matrix=fitz.Matrix(5, 5), alpha=True).tobytes("png")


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
