from decimal import Decimal
from django.db import transaction
from django.core import signing
from .models import Document, TradeLine, StockChange, Position, Allocation, Tender
from .services import record, authorize, digest
from .pricing import check
from .reports import display


def trade_terms(terms):
    """Describe saved terms without recomputing the price or looking up rates."""
    parts = []
    if "touch" in terms:
        origin = " from fineness" if terms.get("touch_from_fineness") else ""
        parts.append(f"Touch {terms['touch']}%{origin}")
    if "va" in terms:
        parts.append(f"VA {terms['va']}%")
    if "chargeable" in terms:
        parts.append(f"{terms['chargeable']} g chargeable")
    quote = terms.get("quote")
    if quote:
        basis = "fine" if quote["basis"] == "fine" else f"{quote['grade']} ‰"
        if quote["basis"] == "convert":
            basis += " converted to fine"
        parts.append(f"₹{quote['rate']} per {quote['per']} g {basis}")
    if terms.get("charges") or Decimal(terms.get("adjustment", 0)):
        parts.append(f"Base ₹{terms['base']}")
    for charge in terms.get("charges", []):
        label = charge["label"].capitalize()
        if charge.get("additional"):
            label = "Additional " + label.lower()
        text = f"{label} ₹{charge['amount']}"
        if charge["basis"] != "fixed":
            text += f" ({charge['basis']} · {charge['rate']} × {charge['factor']})"
        parts.append(text)
    if Decimal(terms.get("adjustment", 0)):
        parts.append(f"Adjustment ₹{terms['adjustment']}")
    return " · ".join(parts) or "Direct price"


def receipt(doc):
    """Keep the saved copy independent of later Party, stock and balance changes."""
    docs = [doc]
    if doc.kind in ("purchase", "sale", "return", "receive", "pay", "bill"):
        docs += list(
            Document.objects.filter(
                source=doc,
                kind__in=[
                    "purchase",
                    "sale",
                    "credit",
                    "offset",
                    "fix",
                    "pay",
                    "receive",
                ],
            ).order_by("pk")
        )
    result = []

    def show(label, *values):
        result.append(
            [label, " · ".join(display(v) for v in values if v not in (None, "", {}))]
        )

    for d in docs:
        evidence = d.evidence
        if d.kind == "return" and evidence.get("components"):
            show("Return", d.day, d.name, d.source)
            for part in evidence["components"]:
                show(
                    part.get("reference") or part["source"][:10],
                    part["unit"],
                    "Agreed return",
                    Decimal(part["agreed_return"]),
                    "Outstanding reduced",
                    Decimal(part["reduction"]),
                    "Credit created",
                    Decimal(part["credit"]),
                )
            continue
        if d.kind == "credit" and doc.kind == "return":
            # Its actual direction and remaining amount appear in the positions below.
            continue
        if d.kind == "cutover":
            show("Opening", d.day)
            for label, value in evidence["totals"].items():
                show(label, Decimal(value))
            continue
        if d.kind == "correct" and "before" in evidence:
            show("Correction", d.day, d.source, evidence.get("note"))
            for field, value in evidence["after"].items():
                old = evidence["before"].get(field)
                if field == "amount":
                    old, value = Decimal(old), Decimal(value)
                if old != value:
                    show(
                        field.replace("_", " ").capitalize(),
                        f"{display(old)} → {display(value)}",
                        evidence["after"].get("unit")
                        or (evidence.get("unit") if field == "amount" else ""),
                    )
            for part in evidence.get("bills", []):
                show(
                    part["bill"],
                    f"Applied ₹{display(part['allocated_before'], 'amount')} → ₹{display(part['allocated_after'], 'amount')}",
                    f"Outstanding ₹{display(part['open_before'], 'amount')} → ₹{display(part['open_after'], 'amount')}",
                )
            continue
        show(
            d.kind.replace("_", " ").title(),
            d.day,
            d.reference,
            d.name,
            d.side,
            evidence,
        )
        if d.due:
            show("Due", d.due)
    for t in TradeLine.objects.filter(document__in=docs).order_by("pk"):
        m = t.measurement
        show(
            m["description"],
            m["tag"],
            f"{display(m['pieces'])} pcs",
            f"{display(m['net'])} g net",
            f"{display(m['purity'])} ‰",
            m["metal"],
            trade_terms(t.terms),
        )
        show(
            "Agreed",
            f"₹{display(t.money)}" if t.money else "",
            f"{display(t.unfixed)} fine g {m['metal']}" if t.unfixed else "",
        )
    for change in StockChange.objects.filter(document__in=docs).order_by("pk"):
        r = change.after
        show(
            change.action,
            change.day,
            r["description"],
            r["tag"],
            r["metal"],
            r["group"],
            f"{display(r['pieces'])} pcs",
            f"{display(r['net'])} g",
            r["owner"],
            "Here" if r["here"] else "Away",
            r["place"],
            f"v{r['version']}",
        )
    for t in (
        Tender.objects.filter(document__in=docs)
        .select_related("document")
        .order_by("pk")
    ):
        measured = t.measured or {}
        show(
            "Actual " + t.document.side,
            t.method,
            (
                f"{measured['net']} g at {display(measured['purity'])} ‰"
                if measured
                else ""
            ),
            t.accepted,
            t.unit,
            t.valuation,
            f"₹{display(t.value)}" if t.valuation else "",
        )
    for a in (
        Allocation.objects.filter(document__in=docs)
        .select_related("position__document", "tender")
        .order_by("pk")
    ):
        p = a.position
        show(
            "Allocated",
            a.tender.unit if a.tender else "",
            a.tender.method if a.tender else "",
            (
                p.document.kind
                if p.document_id in {d.pk for d in docs}
                else str(p.document)
            ),
            p.document.day,
            p.side,
            p.unit,
            a.amount,
            "Left",
            p.remaining,
        )
    for p in Position.objects.filter(document__in=docs).order_by("pk"):
        show(p.nature.title(), p.side, p.unit, p.original, "Left", p.remaining)
    if doc.kind == "cutover":
        show("Opening rows", len(doc.evidence.get("rows", [])))
    if doc.kind == "count":
        from .models import Observation

        show(
            "Expected stock",
            Observation.objects.filter(document=doc).count(),
            "entries",
        )
    return result


@transaction.atomic
def submit(w, actor, key, data, review=None):
    """The same locked service builds and commits a reviewed result."""
    authorize(w, actor, True)
    existing = Document.objects.filter(
        workspace=w, key=key, actor=actor, fingerprint=digest(data)
    ).first()
    if existing and review:
        return existing
    doc = record(w, actor, key, data)
    rows = receipt(doc)
    token = digest([w.pk, actor.pk, str(key), data, rows])
    signer = signing.TimestampSigner(salt="jewellery-review")
    if not review:
        transaction.set_rollback(True)
        return dict(rows=rows, token=signer.sign(token))
    try:
        valid = signer.unsign(review, max_age=900) == token
    except signing.BadSignature:
        valid = False
    check(valid, "The review changed or expired. Review again before saving.")
    return doc


@transaction.atomic
def issue(w, actor, pk):
    authorize(w, actor, True)
    doc = Document.objects.select_for_update().get(workspace=w, pk=pk)
    if doc.issued is None:
        doc.issued = {
            "business": w.name,
            "recorded_by": str(doc.actor) or doc.actor.get_username(),
            "rows": receipt(doc),
        }
        doc.save(update_fields=["issued"])
    return doc
