"""A neutral physical-size check; no loan data, printer access or saved state."""

import fitz


def ticket_alignment_pdf(profile):
    mm = 72 / 25.4
    width, height = {"A4": (210, 297), "A5": (148, 210), "LETTER": (215.9, 279.4)}[
        profile.paper_size
    ]
    if profile.orientation == "LANDSCAPE":
        width, height = height, width
    with fitz.open() as pdf:
        for index, surfaces in enumerate(profile.sheets):
            page = pdf.new_page(width=width * mm, height=height * mm)
            slot_width = width / len(surfaces)
            for slot, surface in enumerate(surfaces):
                left = slot * slot_width

                def text(x, y, value, size=8):
                    page.insert_text(((left + x) * mm, y * mm), value, fontsize=size)

                text(10, 10, "ALIGNMENT TEST - NOT A LOAN TICKET", 9)
                text(
                    10,
                    17,
                    f"Page {index+1}: {surface.replace('_', ' ')} - TOP / FEED REFERENCE",
                )
                text(10, 24, "Print at Actual size / 100%. Measure the 100 mm ruler.")
                page.draw_line(
                    ((left + 10) * mm, 35 * mm), ((left + 110) * mm, 35 * mm), width=0.6
                )
                for tick in range(101):
                    x = (left + 10 + tick) * mm
                    page.draw_line(
                        (x, 35 * mm),
                        (x, (35 - (3 if tick % 10 == 0 else 1)) * mm),
                        width=0.4,
                    )
                    if tick % 10 == 0:
                        text(9 + tick, 40, str(tick), 7)
                for x in range(10, int(slot_width) - 9, 10):
                    page.draw_line(
                        ((left + x) * mm, 50 * mm),
                        ((left + x) * mm, (height - 25) * mm),
                        color=(0.8, 0.8, 0.8),
                        width=0.3,
                    )
                page.draw_line(
                    ((left + 7) * mm, 60 * mm), ((left + 7) * mm, 160 * mm), width=0.6
                )
                for tick in range(0, 101, 10):
                    page.draw_line(
                        ((left + 5) * mm, (60 + tick) * mm),
                        ((left + 9) * mm, (60 + tick) * mm),
                        width=0.5,
                    )
                for y in range(50, int(height) - 24, 10):
                    page.draw_line(
                        ((left + 10) * mm, y * mm),
                        ((left + slot_width - 10) * mm, y * mm),
                        color=(0.8, 0.8, 0.8),
                        width=0.3,
                    )
                text(
                    10,
                    height - 18,
                    "Grid: 10 mm on paper. Mark feed edge; compare front/back by light.",
                )
                text(
                    10,
                    height - 12,
                    "Use blank test paper. This PDF does not calibrate your printer.",
                )
        return pdf.tobytes(garbage=4, deflate=True)
