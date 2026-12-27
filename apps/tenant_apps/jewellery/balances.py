"""Amounts have an explicit unit, direction and dated source."""

from decimal import Decimal
from django.db.models import Sum
from .models import Position, Allocation, Tender, Document
from .pricing import check, number, quote, value
from .stock import new, take, change, snapshot


def opposite(side):
    return {"pay": "receive", "receive": "pay"}[side]


def amount(raw, unit):
    check(unit in ("INR", "gold", "silver"), "Choose INR, fine gold or fine silver.")
    return number(raw, unit, places=2 if unit == "INR" else 15)


def add(doc, unit, qty, line=None, nature="trade", side=None, due=None):
    return Position.objects.create(
        document=doc,
        line=line,
        party=doc.party,
        side=side or doc.side,
        unit=unit,
        nature=nature,
        due=due if due else doc.due,
        original=qty,
        remaining=qty,
    )


def use(doc, p, qty, **links):
    check(
        p.party_id == doc.party_id
        and doc.day >= p.document.day
        and qty > 0
        and qty <= p.remaining,
        "Check party, eligibility date and remaining balance.",
    )
    p.remaining -= qty
    p.save(update_fields=["remaining"])
    return Allocation.objects.create(document=doc, position=p, amount=qty, **links)


def eligible(doc, unit, row):
    qs = (
        Position.objects.select_for_update(of=("self",))
        .select_related("document")
        .filter(
            workspace=doc.workspace,
            party=doc.party,
            unit=unit,
            side=doc.side,
            remaining__gt=0,
            document__day__lte=doc.day,
        )
    )
    if row.get("bill_id"):
        qs = qs.filter(document_id=row["bill_id"])
    if row.get("target"):
        qs = qs.filter(pk=row["target"])
    elif row.get("allocations"):
        qs = qs.filter(pk__in=row["allocations"])
    else:
        qs = qs.filter(nature="trade")
    return qs.order_by("document__day", "id")


def distribute(doc, unit, qty, row, *, fix=None, tender=None):
    remainder = qty
    paid = Decimal(0)
    overrides = row.get("allocations", {})
    seen = 0
    for p in eligible(doc, unit, row).iterator(chunk_size=100):
        if not remainder:
            break
        part = (
            amount(overrides[str(p.pk)], unit)
            if overrides
            else min(p.remaining, remainder)
        )
        check(part <= remainder, "Allocated amount exceeds the agreed amount.")
        links = {}
        if fix:
            # Compute the final share from the total, keeping the agreed paise.
            share = value(qty, fix) - paid if part == remainder else value(part, fix)
            check(share > 0, "Allocation is too small for paise. Review the split.")
            paid += share
            links["converted"] = add(doc, "INR", share, p.line, p.nature, due=p.due)
        use(doc, p, part, tender=tender, **links)
        remainder -= part
        seen += 1
    check(not overrides or len(overrides) == seen, "Review all allocation targets.")
    if remainder:
        check(
            tender and row.get("excess") and not overrides,
            "No matching open amount. Check unit, date, party and direction, or confirm an advance.",
        )
        add(doc, unit, remainder, nature="advance", side=opposite(doc.side))


def child(doc, kind, **kwargs):
    return Document.objects.create(
        actor=doc.actor,
        kind=kind,
        source=doc,
        party=doc.party,
        name=doc.name,
        day=doc.day,
        side=doc.side,
        **kwargs,
    )


def fix_rate(doc, row):
    unit = row["unit"]
    check(unit in ("gold", "silver"), "Fix one named metal.")
    raw = (
        row.get("qty")
        or sum(amount(v, unit) for v in row.get("allocations", {}).values())
        or eligible(doc, unit, row).aggregate(total=Sum("remaining"))["total"]
    )
    qty = amount(raw, unit)
    q = quote(row)
    doc.evidence = dict(unit=unit, quantity=str(qty), quote=q, INR=str(value(qty, q)))
    doc.save(update_fields=["evidence"])
    distribute(doc, unit, qty, row, fix=q)


def settle(doc, rows):
    check(0 < len(rows) <= 30, "Enter actual payment or receipt components.")
    for row in rows:
        check(
            not (row.get("advance") and (row.get("target") or row.get("allocations"))),
            "Choose either a balance or an advance.",
        )
        unit = row["unit"]
        accepted = amount(row["qty"], unit)
        target = unit
        total = accepted
        s = q = None
        if unit != "INR":
            if doc.side == "pay":
                s = take(doc, row)
                check(
                    s.metal == unit and s.net,
                    "Select the measured stock of this metal.",
                )
                change(
                    doc,
                    s,
                    "metal paid",
                    here=False,
                    owner="other",
                    holder=doc.party,
                    place="",
                )
            else:
                s = new(
                    doc,
                    {**row, "tracking": "weight", "group": "loose", "metal": unit},
                    action="metal received",
                )
            if row.get("rate"):
                q = quote(row)
                target = "INR"
                total = value(accepted, q)
                check(total > 0, "Check agreed conversion amount.")
        tender = Tender.objects.create(
            document=doc,
            stock=s,
            measured=snapshot(s) if s else None,
            method=row.get("payment_method", ""),
            unit=unit,
            accepted=accepted,
            valuation=q,
            value=total,
        )
        if row.get("advance"):
            add(doc, target, total, nature="advance", side=opposite(doc.side))
        else:
            distribute(doc, target, total, row, tender=tender)


def offset(doc, row):
    a, b = int(row["credit"]), int(row["target"])
    items = {
        p.pk: p
        for p in Position.objects.select_for_update()
        .filter(workspace=doc.workspace, party=doc.party, pk__in=[a, b])
        .order_by("pk")
    }
    check(
        len(items) == 2
        and items[a].unit == items[b].unit
        and items[a].side != items[b].side,
        "Offset requires opposite positions of the same party and unit.",
    )
    qty = amount(row["qty"], items[a].unit)
    for p in items.values():
        use(doc, p, qty)
