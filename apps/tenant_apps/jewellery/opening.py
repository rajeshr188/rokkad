"""Bounded v1 Excel opening, separate from the lossless Cloud owner copy."""

import json
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from openpyxl import load_workbook, Workbook
from openpyxl.cell import WriteOnlyCell
from apps.tenant_apps.data_portability.simple_business_import import _preflight
from apps.tenant_apps.party.models import Party
from .models import Document, Stock, StockChange
from .balances import add, amount
from .stock import prepare_stock, snapshot
from .pricing import check

COLUMNS = "source kind party_code reference date side unit outstanding original confirmed due description metal group tracking pieces gross deduction net purity assay owner custody place tag category certificate verified note".split()


MAX_OPENING_ROWS = 10000


def excel(title, columns, rows, *, summaries=()):
    book = Workbook(write_only=True)
    sheet = book.create_sheet(title)
    sheet.freeze_panes = "B2"
    from openpyxl.utils import get_column_letter

    for i, k in enumerate(columns, 1):
        sheet.column_dimensions[get_column_letter(i)].width = max(
            18, min(46, len(k) + 8)
        )
    sheet.append(columns)
    for values in rows:
        cells = []
        for value in values:
            cell = WriteOnlyCell(sheet, value="" if value is None else str(value))
            cell.data_type = "s"
            cells.append(cell)
        sheet.append(cells)
    if title == "Opening":
        guide = book.create_sheet("Guide")
        guide.column_dimensions["A"].width = 110
        for text in (
            "Use Opening only in an empty Jewellery business. Keep a unique source per row.",
            "Use existing Party codes. Optional columns may be omitted or reordered. Blank means unknown.",
            "Use YYYY-MM-DD. Amounts are INR or fine grams of gold or silver. Enter pay or receive.",
            "detail requires a real bill reference and outstanding. Original means the full amount before payments.",
            "residual needs confirmed equal to the total of detail and residual for this Party, direction and unit.",
            "advance uses the direction of the credit owed. Owned physical metal is a separate stock row.",
            "stock requires verified yes after physical review, a description, metal, owner and custody.",
            "Use article, lot or weight. Enter gross, non-metal deduction and net in grams, purity in parts per thousand.",
            "Use ours, other or unknown for owner. Custody can be here, away, inward, outward or awaiting.",
            "Include the other Party for approval and off-site stock. Tag, location and category are optional.",
            "Limit 10,000 rows and 2 MB. Use literal values only. Review the preview before confirming.",
        ):
            guide.append([text])
    if summaries:
        total = book.create_sheet("Summary")
        for column in "ABCDE":
            total.column_dimensions[column].width = 28
        for values in summaries:
            cells = []
            for v in values:
                c = WriteOnlyCell(total, value=str(v))
                c.data_type = "s"
                cells.append(c)
            total.append(cells)
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="jewellery-{title}.xlsx"'
    book.save(response)
    return response


def read(content):
    check(len(content) <= 2_000_000, "Use a workbook under 2 MB.")
    try:
        _preflight(content)
        book = load_workbook(BytesIO(content), read_only=True, keep_links=False)
        try:
            check(
                "Opening" in book.sheetnames
                and set(book.sheetnames) <= {"Opening", "Guide"},
                "Use only the Opening template and its optional Guide.",
            )
            sheet = book["Opening"]
            sheet.reset_dimensions()
            rows = sheet.iter_rows()
            headers = [str(c.value).strip().lower() for c in next(rows)]
            check(
                len(set(headers)) == len(headers)
                and set(headers) <= set(COLUMNS)
                and {"source", "kind"} <= set(headers),
                "Review duplicate, missing or unknown headings.",
            )
            result = []
            for i, cells in enumerate(rows, 2):
                check(
                    i <= MAX_OPENING_ROWS + 1 and len(cells) <= len(headers),
                    f"Row {i} exceeds the 10,000 row template or has unlabelled cells.",
                )
                row = {}
                for k, c in zip(headers, cells):
                    check(
                        c.data_type not in ("e", "f") and len(str(c.value)) <= 200,
                        f"Row {i} needs short literal values.",
                    )
                    if c.value is not None:
                        row[k] = str(
                            c.value.date() if isinstance(c.value, datetime) else c.value
                        ).strip()
                if row:
                    result.append(row)
            check(result, "Enter opening facts in the template.")
            return result
        finally:
            book.close()
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(
            "Unable to read this opening workbook. Use the supplied XLSX template."
        ) from exc


def admit(doc, data):
    check(
        not Document.objects.filter(workspace=doc.workspace)
        .exclude(pk=doc.pk)
        .exists(),
        "Opening must precede other Jewellery entries.",
    )
    rows = data["rows"]
    check(0 < len(rows) <= MAX_OPENING_ROWS, "Review up to 10,000 opening rows.")
    check(
        len(json.dumps(rows).encode()) <= 3_000_000,
        "Opening evidence is too large to restore safely. Remove unused columns.",
    )
    parties = {
        p.party_code: p
        for p in Party.objects.filter(
            workspace=doc.workspace,
            status="ACTIVE",
            party_code__in={r.get("party_code") for r in rows if r.get("party_code")},
        )
    }
    pending_stock = []
    tags = set()
    components = set()

    def flush():
        if not pending_stock:
            return
        Document.objects.bulk_create([s.origin for s in pending_stock], batch_size=200)
        Stock.objects.bulk_create(pending_stock, batch_size=200)
        StockChange.objects.bulk_create(
            [
                StockChange(
                    workspace=doc.workspace,
                    document=s.origin,
                    stock=s,
                    action="opening",
                    day=doc.day,
                    after=snapshot(s),
                )
                for s in pending_stock
            ],
            batch_size=200,
        )
        pending_stock.clear()

    amounts = defaultdict(Decimal)
    totals = defaultdict(Decimal)
    confirmed = {}
    ids = set()
    bills = {}
    for i, row in enumerate(rows, 2):
        try:
            check(set(row) <= set(COLUMNS), "Review heading names.")
            identity = row["source"].strip().casefold()
            check(identity and identity not in ids, "Use a unique source identity.")
            ids.add(identity)
            kind = row["kind"]
            party = None
            if row.get("party_code"):
                party = parties.get(row["party_code"])
                check(party, "Check the active Party code.")
            side = row.get("side", "")
            ref = row.get("reference", "").strip()
            if row.get("date"):
                check(
                    date.fromisoformat(row["date"]) <= doc.day,
                    "Source follows the opening boundary.",
                )
            if kind == "stock":
                custody = row["custody"]
                owner = row["owner"]
                check(
                    custody in ("here", "away", "inward", "outward", "awaiting")
                    and row.get("verified") == "yes",
                    "Verify custody and count before admission.",
                )
                check(
                    (custody == "here" and owner == "ours") or party,
                    "Identify the other party.",
                )
                check(
                    (custody != "inward" or owner == "other")
                    and (custody != "outward" or owner == "ours"),
                    "Check approval title.",
                )
                if custody in ("inward", "outward", "awaiting"):
                    kind = custody
                    side = "receive" if custody == "outward" else "pay"
            else:
                check(
                    kind in ("detail", "residual", "advance")
                    and party
                    and side in ("pay", "receive"),
                    "Choose a Party, obligation direction and opening type.",
                )
                if kind == "detail":
                    check(ref, "Enter the genuine bill reference.")
            args = dict(
                actor=doc.actor,
                party=party,
                name=party.display_name if party else "",
                day=doc.day,
                source=doc,
                kind=kind,
                reference=ref,
                side=side,
                due=date.fromisoformat(row["due"]) if row.get("due") else None,
                evidence=dict(row),
            )
            bill = (party, side, ref.casefold())
            if kind == "detail" and bill in bills:
                entry = bills[bill]
                check(
                    entry.due == args["due"]
                    and entry.evidence.get("date") == row.get("date"),
                    "Inconsistent bill dates.",
                )
            else:
                entry = Document(workspace=doc.workspace, **args)
                if row["kind"] != "stock":
                    entry.save()
                if kind == "detail":
                    bills[bill] = entry
            if row["kind"] == "stock":
                s = prepare_stock(
                    entry,
                    row,
                    owner,
                    custody in ("here", "inward"),
                    entry if kind != "stock" else None,
                )
                check(not s.tag or s.tag not in tags, "Tag occurs more than once.")
                if s.tag:
                    tags.add(s.tag)
                s.day = doc.day
                s.version = 1
                pending_stock.append(s)
                if len(pending_stock) == 200:
                    flush()
                label = f"{owner} {custody} {s.group} {s.metal}"
                for field in ("pieces", "net", "fine"):
                    val = getattr(s, field)
                    if val is None:
                        totals[label + " unknown " + field] += 1
                    else:
                        totals[label + " " + field] += val
            else:
                unit = row["unit"]
                qty = amount(row["outstanding"], unit)
                if row.get("original"):
                    check(
                        amount(row["original"], unit) >= qty,
                        "Outstanding exceeds original.",
                    )
                check(
                    (entry.pk, unit) not in components,
                    "Duplicate bill component.",
                )
                components.add((entry.pk, unit))
                if kind == "detail":
                    entry.evidence.setdefault("originals", {})[unit] = row.get(
                        "original"
                    )
                    entry.save(update_fields=["evidence"])
                add(
                    entry, unit, qty, nature="advance" if kind == "advance" else "trade"
                )
                label = f"{party.party_code} {side} {unit}"
                if kind == "advance":
                    totals[label + " advance"] += qty
                else:
                    amounts[label] += qty
                    if kind == "residual":
                        check(
                            label not in confirmed,
                            "Only one reviewed residual per balance.",
                        )
                        confirmed[label] = amount(row["confirmed"], unit)
        except (KeyError, ValueError, ValidationError) as exc:
            message = (
                " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
            )
            raise ValidationError(f"Opening row {i}. Check {message}") from exc
    flush()
    for label, expected in confirmed.items():
        check(expected == amounts[label], f"{label} must equal detail plus residual.")
    doc.evidence = {
        "rows": rows,
        "totals": {k: str(v) for k, v in {**amounts, **totals}.items()},
    }
    check(
        len(json.dumps(doc.evidence).encode()) <= 3_500_000,
        "Opening summary exceeds the portable evidence limit.",
    )
    doc.save(update_fields=["evidence"])
