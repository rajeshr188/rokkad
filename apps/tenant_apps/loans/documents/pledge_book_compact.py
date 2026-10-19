"""Current Form E reports: compact rows, complete columns, file-backed output.

This renderer never changes an issued physical book or loads database records.
"""

from collections import defaultdict
from itertools import batched
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory, TemporaryFile
from xml.sax.saxutils import escape

import fitz

from .display import display_date
from .pledge_book import LANDSCAPE

COMPACT_LAYOUTS = {
    "compact_a4": ("Compact A4 landscape", "a4-l", 7.4),
    "compact_a3": ("Compact A3 landscape", "a3-l", 8.5),
}
COMPACT_CHOICES = [(key, value[0]) for key, value in COMPACT_LAYOUTS.items()]
VERSION = "form-e-current-compact/1"


def _text(value):
    return escape(str(value)).replace("\n", "<br/>")


def _compact(row):
    """Shorter labels retain every recorded amount, date and article particular."""
    values = dict(row)
    values["identity"] = row["borrower"] + "\n" + row["address"]
    values["date"] = display_date(row["date"])
    values["rates"] = row["rates"].replace(" / month", "/mo")
    values["descriptions"] = (
        row["descriptions"].replace("; gross ", "; G ").replace("; net ", "; N ")
    )
    for key in ("payments", "closures"):
        values[key] = re.sub(r"; event \d+", "", row[key])
    values["closures"] = (
        values["closures"]
        .replace("Redemption", "Released")
        .replace(
            "Paper financial closure; customer handover unconfirmed",
            "Settled; handover unconfirmed",
        )
    )
    return values


def _ranges(numbers):
    """Compress only genuinely consecutive, equally padded numbered references."""
    result = []
    first = last = None
    last_parts = None

    def finish():
        if first is not None:
            result.append(first if first == last else first + " to " + last)

    for number in numbers:
        parts = re.fullmatch(r"(.*?)(\d+)", number)
        current = (parts[1], len(parts[2]), int(parts[2])) if parts else None
        follows = (
            current
            and last_parts
            and current[:2] == last_parts[:2]
            and current[2] == last_parts[2] + 1
        )
        if not follows:
            finish()
            first = number
        last = number
        last_parts = current
    finish()
    return ", ".join(result)


def render_compact_pledge_book(report, layout="compact_a4"):
    """Return an open temporary PDF; the HTTP response owns and closes it."""
    if layout not in COMPACT_LAYOUTS:
        raise ValueError("Choose a compact pledge-book layout.")
    _, paper_name, size = COMPACT_LAYOUTS[layout]
    paper = fitz.paper_rect(paper_name)
    margin, top, bottom = 16, 104, paper.height - 24
    width = paper.width - 2 * margin
    weights = [column[2] for column in LANDSCAPE]
    total = sum(weights)
    archive = fitz.Archive(str(Path(__file__).resolve().parents[4] / "static/fonts"))
    css = f"""@font-face {{font-family: register; src: url(NotoSansTamil-Regular.ttf);}}
        body {{margin:0; font-family:register,sans-serif; font-size:{size}pt; line-height:1.12;}}
        table {{border-collapse:collapse; table-layout:fixed; width:100%;}}
        td {{padding:2pt; vertical-align:top; border:0.35pt solid #858585;}}
        p {{margin:0;}}"""

    def story(html):
        return fitz.Story(html=html, user_css=css, archive=archive)

    def table(values, labels=False):
        cells = []
        for (key, label, _), weight in zip(LANDSCAPE, weights, strict=True):
            text = label if labels else values[key]
            cells.append(
                f'<td style="width:{100 * weight / total:.5f}%;">{_text(text)}</td>'
            )
        return "<table><tr>" + "".join(cells) + "</tr></table>"

    heading = story(
        "<p>"
        + _text(
            "FORM E - PLEDGE BOOK | CURRENT REPORT\n"
            f"Licence {report.license.license_number} | Series {report.series.pawn_display_name if report.series else 'All series'} | "
            f"Loans {display_date(report.start)} to {display_date(report.end)} | Activity through {display_date(report.cutoff)}\n"
            f"Generated {display_date(report.generated_at)} | G: gross weight; N: net weight. All amounts in rupees. Evidence notes follow."
        )
        + "</p>"
    )
    headers = story(table({}, labels=True))
    warnings = defaultdict(list)
    output = TemporaryFile(mode="w+b")
    try:
        with TemporaryDirectory(prefix="rokkad-form-e-") as directory:
            path = Path(directory) / "report.pdf"
            sources = Path(directory) / "sources.txt"
            writer = fitz.DocumentWriter(str(path), "compress")
            page_count, count = 0, 0
            continuation_pages = []
            device = None
            y = top

            def begin(continuation="", notes=False):
                nonlocal device, page_count, y
                device = writer.begin_page(paper)
                page_count += 1
                heading.reset()
                more, _ = heading.place(fitz.Rect(margin, 12, paper.width - margin, 61))
                if more:
                    raise ValueError(
                        "Pledge-book scope heading does not fit; shorten the selected series label."
                    )
                heading.draw(device)
                if not notes:
                    headers.reset()
                    more, _ = headers.place(
                        fitz.Rect(margin, 63, paper.width - margin, top)
                    )
                    if more:
                        raise ValueError(
                            "Pledge-book column headings do not fit this layout."
                        )
                    headers.draw(device)
                if continuation:
                    label = story("<p>" + _text(continuation) + "</p>")
                    label.place(
                        fitz.Rect(
                            margin,
                            88 if notes else 51,
                            paper.width - margin,
                            top if notes else 63,
                        )
                    )
                    label.draw(device)
                footer = story(
                    f"<p>{VERSION} | PDF page {page_count} | Current records; no permanent book pages allocated.</p>"
                )
                footer.place(
                    fitz.Rect(
                        margin,
                        paper.height - 17,
                        paper.width - margin,
                        paper.height - 3,
                    )
                )
                footer.draw(device)
                y = top

            def end():
                nonlocal device
                if device is not None:
                    writer.end_page()
                    device = None

            try:
                with sources.open("w", encoding="utf-8") as notes:
                    for row in report.entries:
                        count += 1
                        values = _compact(row)
                        current = story(table(values))
                        more, measured = current.place(
                            fitz.Rect(margin, 0, paper.width - margin, 100000)
                        )
                        if more:
                            raise ValueError(
                                f"{row['number']}: particulars exceed the supported report size."
                            )
                        height = max(14, fitz.Rect(measured).height)
                        current.reset()
                        if device is None:
                            begin()
                        if y + height > bottom and y > top:
                            end()
                            begin()
                        if height > bottom - top:
                            # MuPDF tables cannot reliably split a single tall
                            # row. Continue each plain-text cell independently,
                            # as the original facing-page renderer does.
                            cells = [
                                story("<p>" + _text(values[key]) + "</p>")
                                for key, _, _ in LANDSCAPE
                            ]
                            more = True
                            continuations = 0
                            while more:
                                continuation_pages.append(page_count - 1)
                                more = False
                                cell_width = width / len(LANDSCAPE)
                                for index, cell in enumerate(cells):
                                    if index == 0 and continuations:
                                        cell = story(
                                            "<p>" + _text(values["number"]) + "</p>"
                                        )
                                    if cell is None:
                                        continue
                                    left = margin + index * cell_width
                                    remains, _ = cell.place(
                                        fitz.Rect(
                                            left + 2,
                                            top + 2,
                                            left + cell_width - 2,
                                            bottom - 2,
                                        )
                                    )
                                    cell.draw(device)
                                    if not remains:
                                        cells[index] = None
                                    more = more or bool(remains)
                                if more:
                                    continuations += 1
                                    if continuations > 50:
                                        raise ValueError(
                                            f"{row['number']}: more than 50 continuation pages; narrow the activity period."
                                        )
                                    end()
                                    begin("Continuation of pledge " + row["number"])
                            y = bottom
                        else:
                            more, _ = current.place(
                                fitz.Rect(
                                    margin,
                                    y,
                                    paper.width - margin,
                                    min(bottom, y + height + 1),
                                )
                            )
                            current.draw(device)
                            if more:
                                raise ValueError(
                                    f"{row['number']}: row failed its measured fit; no clipped PDF was produced."
                                )
                            y += height
                        particulars = []
                        for warning in row["warnings"]:
                            if re.match(r"^Disbursal \d+:", warning):
                                particulars.append(
                                    re.sub(r"^Disbursal \d+: ", "", warning)
                                )
                            else:
                                warnings[warning].append(row["number"])
                        notes.write(
                            row["number"]
                            + " | "
                            + row["source"]
                            + (" | " + " ".join(particulars) if particulars else "")
                            + "\n"
                        )
                if count != report.pending_count:
                    raise ValueError(
                        "The report selection changed. Generate the report again."
                    )
                if not count:
                    begin()
                    empty = story(
                        "<p>No eligible paid-out pledges in the selected period.</p>"
                    )
                    empty.place(
                        fitz.Rect(margin, top + 8, paper.width - margin, bottom)
                    )
                    empty.draw(device)
                end()

                def write_notes(text):
                    nonlocal y
                    content = story("<p>" + _text(text) + "</p>")
                    more = True
                    while more:
                        if device is None:
                            begin(
                                "Evidence notes - retain with the register", notes=True
                            )
                        more, filled = content.place(
                            fitz.Rect(margin, y, paper.width - margin, bottom)
                        )
                        content.draw(device)
                        y_end = fitz.Rect(filled).y1 + 5
                        if more or y_end > bottom - 14:
                            end()
                        else:
                            # Keep the next note on this page when space permits.
                            y = y_end

                write_notes(
                    f"{count:,} eligible pledges. {report.archive_count:,} Workspace archived records have no established licence/series mapping and are excluded; "
                    f"{report.excluded_count:,} other loans in the selected range lack eligible payout evidence.\n"
                    "Uses records available when generated, including late-recorded activity through the chosen business-date cutoff. "
                    "Amounts and original particulars are not recalculated. Released loans use their recorded release; an explicitly unconfirmed handover remains disclosed. "
                    "No collateral movement ledger or physical filing confirmation is produced."
                )
                for warning, numbers in warnings.items():
                    write_notes("Pledges " + _ranges(numbers) + ":\n" + warning)
                write_notes("Source references:")
                with sources.open(encoding="utf-8") as notes:
                    for lines in batched(notes, 100):
                        write_notes("".join(lines))
                end()
            finally:
                try:
                    end()
                finally:
                    try:
                        writer.close()
                    finally:
                        # MuPDF's close finalises PDF bytes; releasing the native
                        # writer also closes its file handle on Windows.
                        writer = None
            if continuation_pages:
                with fitz.open(path) as document:
                    cell_width = width / len(LANDSCAPE)
                    for index in continuation_pages:
                        for column in range(len(LANDSCAPE)):
                            left = margin + column * cell_width
                            document[index].draw_rect(
                                fitz.Rect(left, top, left + cell_width, bottom),
                                color=(0.5, 0.5, 0.5),
                                width=0.35,
                            )
                    document.saveIncr()
            with path.open("rb") as generated:
                shutil.copyfileobj(generated, output, length=1024 * 1024)
        output.seek(0)
        return output
    except BaseException:
        output.close()
        raise
