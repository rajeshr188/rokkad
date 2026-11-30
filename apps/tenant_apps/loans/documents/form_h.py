"""Printable Form H redemption receipt, based on the supplied counter layout."""

from pathlib import Path
from xml.sax.saxutils import escape

import fitz

from .display import display_date


def render_form_h(
    *,
    business_name,
    address,
    licence_number,
    release_number,
    receipt_date,
    payer,
    pledge_number,
    pledge_date,
    amounts,
    note,
):
    navy = (0.10, 0.17, 0.33)
    white = (1, 1, 1)
    paper = fitz.paper_rect("a4")
    fonts = fitz.Archive(str(Path(__file__).resolve().parents[4] / "static/fonts"))
    with fitz.open() as document:
        page = document.new_page(width=paper.width, height=paper.height)
        left, top = (paper.width - 510) / 2, 35

        def box(x, y, width, height):
            return fitz.Rect(left + x, top + y, left + x + width, top + y + height)

        def label(x, baseline, value, size=12, font="tibo", color=navy):
            page.insert_text(
                (left + x, top + baseline),
                value,
                fontsize=size,
                fontname=font,
                color=color,
            )

        def value(x, y, width, height, content, size=12, align="left", bold=False):
            if not content:
                return
            css = (
                "@font-face {font-family: receipt; src: url(NotoSansTamil-Regular.ttf);}"
                "@font-face {font-family: receipt; src: url(NotoSansTamil-Bold.ttf); font-weight:bold;}"
                "body {margin:0; font-family:receipt,sans-serif; color:#192b54;"
                f" font-size:{size}pt; text-align:{align};"
                f' font-weight:{"bold" if bold else "normal"}; line-height:1.12;}}'
            )
            text = escape(" ".join(str(content).split()))
            page.insert_htmlbox(box(x, y, width, height), text, css=css, archive=fonts)

        def rule(x1, y, x2):
            page.draw_line(
                (left + x1, top + y),
                (left + x2, top + y),
                color=navy,
                width=0.6,
                dashes="[1 2] 0",
            )

        page.draw_rect(box(0, 0, 510, 432), color=navy, width=1.6)
        label(12, 26, "Form H", 18)
        page.draw_rect(box(198, 9, 114, 32), color=navy, fill=navy)
        label(208, 32, "RECEIPT", 22, color=white)
        value(319, 13, 179, 30, f"P.B.L. No. {licence_number}", 11, "right", True)
        label(143, 59, "(Section 10 (1)(b)(v) and Rule 8)", 13)
        value(12, 66, 486, 47, business_name, 23, "center", True)
        value(18, 114, 474, 36, address, 11, "center")

        label(12, 170, "No.", 15)
        value(44, 157, 258, 21, release_number, 13, bold=True)
        label(328, 170, "Date:", 13)
        value(370, 157, 126, 21, display_date(receipt_date))
        rule(368, 173, 497)

        label(12, 201, "Received from", 14)
        value(111, 187, 386, 24, payer)
        rule(109, 205, 497)
        label(12, 229, "on pledge No.", 14)
        value(111, 215, 227, 23, pledge_number)
        rule(109, 233, 338)
        label(345, 229, "Date:", 13)
        value(381, 215, 115, 23, display_date(pledge_date))
        rule(379, 233, 497)

        label(12, 260, "and received the articles in full satisfaction.", 13)
        headers = ("Rs.", "P.")
        table_left, paise, right = 330, 447, 498
        page.draw_rect(
            box(table_left, 245, right - table_left, 23), color=navy, fill=navy
        )
        for x, heading in zip((378, 468), headers, strict=True):
            label(x, 261, heading, 13, color=white)

        row_height = 24
        bottom = 268 + row_height * len(amounts)
        page.draw_rect(
            box(table_left, 268, right - table_left, bottom - 268), color=navy
        )
        page.draw_line(
            (left + paise, top + 268), (left + paise, top + bottom), color=navy
        )
        for index, (title, amount) in enumerate(amounts):
            y = 268 + row_height * index
            if index:
                page.draw_line(
                    (left + table_left, top + y),
                    (left + right, top + y),
                    color=navy,
                    width=0.6,
                )
            value(146, y + 3, 172, 20, title, 13, "right", True)
            if amount is not None:
                rupees, fraction = format(amount, ".2f").split(".")
                value(
                    table_left + 4,
                    y + 3,
                    paise - table_left - 10,
                    20,
                    rupees,
                    13,
                    "right",
                )
                value(paise + 3, y + 3, right - paise - 7, 20, fraction, 13, "center")

        value(12, 289, 123, 69, note, 9)
        rule(16, 398, 175)
        rule(304, 398, 495)
        label(16, 419, "Signature", 14)
        label(304, 419, "Signature of pawnbroker or agent", 12)
        return document.tobytes(garbage=4, deflate=True)
