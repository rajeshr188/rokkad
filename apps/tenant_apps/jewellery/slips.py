from django.db import transaction
from django.core import signing
from .models import Document, TradeLine, StockChange, Position, Allocation, Tender
from .services import record, authorize, digest
from .pricing import check
from .reports import display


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
        show(
            d.kind.title(),
            d.day,
            d.reference,
            d.name,
            d.side,
            d.evidence.get("totals", d.evidence),
        )
        if d.due:
            show("Due", d.due)
    for t in TradeLine.objects.filter(document__in=docs).order_by("pk"):
        m = t.measurement
        show(
            m["description"],
            m["tag"],
            f'{display(m["pieces"])} pcs',
            f'{display(m["net"])} g net',
            f'{display(m["purity"])} ‰',
            t.terms,
        )
        show(
            "Agreed",
            f"₹{display(t.money)}",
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
            f'{display(r["pieces"])} pcs',
            f'{display(r["net"])} g',
            r["owner"],
            "Here" if r["here"] else "Away",
            r["place"],
            f'v{r["version"]}',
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
                f'{measured["net"]} g at {display(measured["purity"])} ‰'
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
            (f"{a.tender.unit} · {a.tender.method}" if a.tender else ""),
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
        doc.issued = {"business": w.name, "rows": receipt(doc)}
        doc.save(update_fields=["issued"])
    return doc
