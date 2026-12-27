"""The overview, registers and Excel share filters and effective quantities."""

from datetime import date, timedelta
from django.contrib.postgres.expressions import ArraySubquery
from django.db.models.functions import JSONObject
from decimal import Decimal
from django.db.models import CharField, Count, F, Q, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Cast, Coalesce
from django.utils import timezone
from .models import (
    Stock,
    StockChange,
    Position,
    Allocation,
    TradeLine,
    Observation,
    Document,
    Tender,
)
from .pricing import check

REPORTS = {
    "purchases": "Purchases",
    "sales": "Sales",
    "statement": "Party statement",
    "pay": "Supplier payables",
    "receive": "Customer receivables",
    "dues": "Outstanding and ageing",
    "stock": "Stock register",
    "custody": "Locations and approvals",
    "movements": "Metal and movements",
    "exposure": "Metal exposure",
    "fix": "Rate fixings",
    "settlements": "Receipts and payments",
    "old": "Old gold and exchange",
    "pending": "Pending work",
    "count": "Stock verification",
    "changes": "Returns and corrections",
    "opening": "Opening reconciliation",
}
OPEN = ("pay", "receive", "dues", "exposure")


def display(x):
    if x is None or x == "":
        return "—"
    if isinstance(x, Decimal):
        return (
            format(x, "f").rstrip("0").rstrip(".")
            if x.as_tuple().exponent < 0
            else str(x)
        )
    if isinstance(x, dict):
        return (
            " · ".join(
                f"{k.replace('_',' ')} {display(v)}"
                for k, v in x.items()
                if v not in (None, "", [])
            )
            or "—"
        )
    if isinstance(x, list):
        return " / ".join(map(display, x))
    return str(x)


def positions(w, day):
    qs = Position.objects.filter(workspace=w, document__day__lte=day)
    if day == timezone.localdate():
        return qs.annotate(balance=F("remaining"))
    past = (
        Allocation.objects.filter(
            workspace=w, position=OuterRef("pk"), document__day__lte=day
        )
        .values("position")
        .annotate(n=Sum("amount"))
        .values("n")
    )
    return qs.annotate(
        balance=F("original") - Coalesce(Subquery(past), Value(Decimal(0)))
    )


def totals(qs):
    data = {
        (r["unit"], r["side"]): r["n"]
        for r in qs.values("unit", "side").annotate(n=Sum("balance")).order_by()
    }
    result = []
    for unit in ("INR", "gold", "silver"):
        a, b = (data.get((unit, k), 0) for k in ("receive", "pay"))
        result.append((unit, display(a), display(b), display(a - b)))
    return result


def code_prefix(raw):
    # PostgreSQL renders UUID text with hyphens. Scanners return plain hex.
    compact = raw.strip().replace("-", "").lower()
    if not compact or any(c not in "0123456789abcdef" for c in compact):
        return raw
    return "-".join(
        compact[i:j]
        for i, j in ((0, 8), (8, 12), (12, 16), (16, 20), (20, None))
        if i < len(compact)
    )


def stock_query(w):
    return Stock.objects.filter(workspace=w).filter(
        Q(here=True) | Q(owner="ours") | Q(pending__isnull=False)
    )


def overview(w):
    today = timezone.localdate()
    balances = positions(w, today).filter(remaining__gt=0)
    trade = balances.filter(nature="trade")
    stock = stock_query(w)
    groups = (
        stock.values("metal", "group", "owner", "here")
        .annotate(
            pieces=Sum("pieces"),
            grams=Sum("net"),
            fine=Sum(F("net") * F("purity") / 1000),
            unknown=Count("pk", filter=Q(net=None) | Q(purity=None)),
            unplaced=Count("pk", filter=Q(here=True, place="")),
            available=Sum("net", filter=Q(owner="ours", here=True, pending=None)),
        )
        .order_by("metal", "group", "owner", "here")
    )
    pending = (
        stock.filter(pending__isnull=False)
        .values("pending__kind")
        .annotate(n=Count("pk"))
        .order_by("pending__kind")
    )
    return dict(
        day=today,
        totals=totals(trade),
        groups=groups,
        pending=pending,
        credits=balances.exclude(nature="trade").count(),
        overdue=trade.filter(due__lt=today).count(),
        differences=Observation.objects.filter(
            workspace=w, resolution=None, observed__isnull=False
        ).count(),
    )


def allocations(w, day, **filters):
    qs = Allocation.objects.filter(
        workspace=w, document__day__lte=day, **filters
    ).order_by("pk")
    return ArraySubquery(
        qs.annotate(
            detail=JSONObject(
                source="position__document__key",
                unit="position__unit",
                amount=Cast("amount", output_field=CharField()),
                direction="position__side",
            )
        ).values("detail")
    )


def statement(w, docs, day, party, start, summary):
    balances = positions(w, day)
    if party:
        balances = balances.filter(party_id=party)
    summary["totals"] = totals(balances.filter(nature="trade"))
    summary["credits"] = totals(balances.exclude(nature="trade"))
    if start:
        previous = positions(w, date.fromisoformat(start) - timedelta(days=1))
        if party:
            previous = previous.filter(party_id=party)
        summary["brought"] = totals(previous.filter(nature="trade"))
        summary["prior_credit"] = totals(previous.exclude(nature="trade"))

    def amounts(qs, **fields):
        return ArraySubquery(
            qs.order_by("pk").annotate(items=JSONObject(**fields)).values("items")
        )

    created = Position.objects.filter(workspace=w, document=OuterRef("pk"))
    actual = Tender.objects.filter(workspace=w, document=OuterRef("pk"))
    docs = (
        docs.filter(party__isnull=False)
        .select_related("source")
        .annotate(
            opened=amounts(
                created,
                direction="side",
                unit="unit",
                nature="nature",
                amount=Cast("original", output_field=CharField()),
            ),
            applied=allocations(w, day, document=OuterRef("pk")),
            paid=amounts(
                actual,
                accepted=Cast("accepted", output_field=CharField()),
                unit="unit",
                method="method",
            ),
        )
        .order_by("day", "pk")
    )

    def event(d):
        return (
            d,
            [d.name, d.kind, d.side, d.opened, d.applied, d.paid, d.source, d.evidence],
            "",
            {},
        )

    return (
        docs,
        "Party|Event|Direction|New obligations or credits|Allocated against|Actual tender|Related|Details",
        event,
        summary,
    )


def report(w, name, day, params):
    party = params.get("party")
    q = params.get("q", "").strip()
    start = params.get("start")
    docs = Document.objects.filter(workspace=w, day__lte=day)
    if start:
        docs = docs.filter(day__gte=start)
    if party:
        docs = docs.filter(party_id=party)
    if q:
        docs = docs.filter(
            Q(name__icontains=q)
            | Q(reference__icontains=q)
            | Q(key__istartswith=code_prefix(q))
        )
    summary = {}
    check(name in REPORTS, "Select a report.")
    if name == "statement":
        return statement(w, docs, day, party, start, summary)
    if name in OPEN:
        qs = positions(w, day).filter(balance__gt=0).select_related("document", "party")
        if party:
            qs = qs.filter(party_id=party)
        if q:
            qs = qs.filter(
                Q(party__display_name__icontains=q)
                | Q(document__reference__icontains=q)
            )
        if name in ("pay", "receive"):
            qs = qs.filter(side=name)
        if name == "exposure":
            qs = qs.exclude(unit="INR").filter(nature="trade")
        if params.get("unit"):
            qs = qs.filter(unit=params["unit"])
        if params.get("queue") == "overdue":
            qs = qs.filter(due__lt=day, nature="trade")
        if params.get("queue") == "credits":
            qs = qs.exclude(nature="trade")
        summary["totals"] = totals(qs.filter(nature="trade"))
        summary["credits"] = totals(qs.exclude(nature="trade"))

        def position(p):
            late = (day - p.due).days if p.due else None
            bucket = (
                "Unknown"
                if late is None
                else (
                    "Current"
                    if late <= 0
                    else "1–30" if late <= 30 else "31–60" if late <= 60 else "61+"
                )
            )
            return (
                p.document,
                [
                    p.party.display_name,
                    p.nature,
                    p.side,
                    p.unit,
                    p.original,
                    p.balance,
                    p.due,
                    bucket,
                ],
                ("pay" if p.side == "pay" else "receive"),
                dict(party=p.party_id, target=p.pk, unit=p.unit),
            )

        return (
            qs.order_by("due", "document__day", "id"),
            "Party|Type|Direction|Unit|Agreed|Open|Due|Days overdue",
            position,
            summary,
        )
    if name in ("stock", "custody", "pending"):
        history = day != timezone.localdate()
        if history:
            latest = StockChange.objects.filter(
                workspace=w, day__lte=day, stock=OuterRef("stock")
            ).order_by("-day", "-pk")
            qs = (
                StockChange.objects.filter(
                    workspace=w, pk=Subquery(latest.values("pk")[:1])
                )
                .filter(
                    Q(after__here=True)
                    | Q(after__owner="ours")
                    | ~Q(after__pending=None)
                )
                .select_related("document")
            )
            prefix = "after__"
            if name == "pending":
                qs = qs.exclude(after__pending=None)
        else:
            qs = stock_query(w).select_related("pending", "holder", "origin")
            prefix = ""
            if name == "pending":
                qs = qs.filter(pending__isnull=False)
            if params.get("here") in ("1", "0"):
                qs = qs.filter(here=params["here"] == "1")
            if params.get("queue"):
                qs = qs.filter(pending__kind=params["queue"])
            if party:
                qs = qs.filter(
                    Q(holder_id=party)
                    | Q(pending__party_id=party)
                    | Q(origin__party_id=party)
                )
        for k in ("metal", "place", "tracking", "group", "owner"):
            if params.get(k):
                qs = qs.filter(**{prefix + k: params[k]})
        if q:
            qs = qs.filter(
                Q(**{prefix + "description__icontains": q})
                | Q(**{prefix + "tag__icontains": q})
                | Q(**{prefix + "code__istartswith": code_prefix(q)})
            )

        def item(s):
            if history:
                row = s.after
                doc = s.document
                fine = (
                    Decimal(row["net"]) * Decimal(row["purity"]) / 1000
                    if row["net"] and row["purity"]
                    else None
                )
                pending = row["pending"]
                action, defaults = "", {}
            else:
                from .stock import snapshot

                row = snapshot(s)
                doc = s.pending or s.origin
                fine = s.fine
                pending = s.pending.kind if s.pending_id else None
                action = (
                    "sale"
                    if s.available
                    else (
                        "handover"
                        if pending in ("sale", "purchase", "awaiting")
                        else "bill" if pending else ""
                    )
                )
                defaults = dict(stock=s.pk, source=doc.pk)
            return (
                doc,
                [
                    row["tag"] or row["code"].replace("-", "")[:12],
                    row["description"],
                    row["metal"],
                    row["group"],
                    row["tracking"],
                    row["pieces"],
                    row["gross"],
                    row["net"],
                    fine,
                    row["owner"],
                    (row["place"] or "Unplaced") if row["here"] else "Away",
                    row["holder"],
                    pending
                    or (
                        "Available"
                        if row["owner"] == "ours" and row["here"]
                        else "Held"
                    ),
                    doc.due,
                    (day - doc.day).days if pending else None,
                ],
                action,
                defaults,
            )

        return (
            qs.order_by("-pk"),
            "Tag / code|Description|Metal|Group|Form|Pieces|Gross g|Net g|Fine g|Owner|Location|Other party|Status|Expected|Days pending",
            item,
            summary,
        )
    if name in ("purchases", "sales", "old"):
        qs = TradeLine.objects.filter(
            workspace=w,
            document__in=docs,
            document__side="receive" if name == "sales" else "pay",
        ).select_related("document", "stock")
        if name == "old":
            qs = qs.filter(measurement__group="old")
        if params.get("metal"):
            qs = qs.filter(measurement__metal=params["metal"])
        summary["trade"] = (
            qs.values("measurement__metal")
            .annotate(INR=Sum("money"), unfixed=Sum("unfixed"))
            .order_by()
        )
        returns = Document.objects.filter(
            workspace=w,
            source_id=OuterRef("document_id"),
            kind="return",
            day__lte=day,
            evidence__original_stock=OuterRef("measurement__code"),
        )
        outstanding = positions(w, day).filter(line=OuterRef("pk"), balance__gt=0)
        qs = qs.select_related("document__source", "stock__pending").annotate(
            returned=ArraySubquery(
                returns.order_by("day").values("evidence__returned")
            ),
            open_legs=ArraySubquery(
                outstanding.order_by("pk")
                .annotate(
                    leg=JSONObject(
                        unit="unit",
                        side="side",
                        nature="nature",
                        balance=Cast("balance", output_field=CharField()),
                    )
                )
                .values("leg")
            ),
        )
        historical = day != timezone.localdate()
        if historical:
            latest = StockChange.objects.filter(
                workspace=w, stock=OuterRef("stock_id"), day__lte=day
            ).order_by("-day", "-pk")
            qs = qs.annotate(
                as_of_pending=Subquery(latest.values("after__pending")[:1])
            )

        def line(t):
            m = t.measurement
            return (
                t.document,
                [
                    t.document.name,
                    m["description"],
                    m["pieces"],
                    m["net"],
                    m["metal"],
                    t.method,
                    t.terms,
                    t.money,
                    t.unfixed,
                    t.returned,
                    (t.as_of_pending if historical else t.stock.pending),
                    t.document.source,
                    t.open_legs,
                ],
                "return",
                dict(source=t.document_id, line=t.pk, stock=t.stock_id),
            )

        return (
            qs.order_by("-document__day", "-pk"),
            "Party|Goods|Pieces|Net g|Metal|Method|Agreed terms|INR|Unfixed g|Goods returned|Still pending|Linked agreement|Outstanding and credits",
            line,
            summary,
        )
    if name == "movements":
        qs = StockChange.objects.filter(
            workspace=w, document__in=Document.objects.filter(workspace=w), day__lte=day
        ).select_related("document")
        if start:
            qs = qs.filter(day__gte=start)
        if party:
            qs = qs.filter(document__party_id=party)
        if params.get("metal"):
            qs = qs.filter(after__metal=params["metal"])
        if q:
            qs = qs.filter(
                Q(after__tag__icontains=q) | Q(after__description__icontains=q)
            )
        return (
            qs.order_by("-day", "-pk"),
            "Actual date|Action|Before|After",
            lambda m: (m.document, [m.day, m.action, m.before, m.after], "", {}),
            summary,
        )
    if name == "count":
        qs = Observation.objects.filter(workspace=w, document__in=docs).select_related(
            "document", "stock", "resolution"
        )
        if params.get("queue") == "differences":
            qs = qs.filter(observed__isnull=False, resolution=None)
        if params.get("source"):
            qs = qs.filter(document_id=params["source"])
        if q:
            qs = (
                Observation.objects.filter(workspace=w, document__day__lte=day)
                .filter(
                    Q(expected__description__icontains=q)
                    | Q(expected__tag__icontains=q)
                    | Q(expected__code__istartswith=code_prefix(q))
                )
                .select_related("document", "stock", "resolution")
            )
            if params.get("source"):
                qs = qs.filter(document_id=params["source"])
            if params.get("queue") == "differences":
                qs = qs.filter(observed__isnull=False, resolution=None)

        def observation(o):
            status = (
                "Resolved"
                if o.resolution_id
                else (
                    "Changed"
                    if o.stock and o.expected["version"] != o.stock.version
                    else "Review" if o.observed else "Count"
                )
            )
            return (
                o.document,
                [o.expected, o.observed, status, o.resolution],
                "" if o.resolution_id else "resolve" if o.observed else "observe",
                dict(source=o.document_id, observation=o.pk),
            )

        return (
            qs.order_by("pk"),
            "Expected|Observed|Status|Resolution",
            observation,
            summary,
        )
    if name == "settlements":
        qs = (
            Tender.objects.filter(workspace=w, document__in=docs)
            .select_related("document")
            .annotate(applied=allocations(w, day, tender=OuterRef("pk")))
        )
        return (
            qs.order_by("-document__day", "-pk"),
            "Party|Direction|Method|Actual metal|Unit|Accepted|Conversion|Applied basis|Allocations",
            lambda t: (
                t.document,
                [
                    t.document.name,
                    t.document.side,
                    t.method,
                    t.measured,
                    t.unit,
                    t.accepted,
                    t.valuation,
                    t.value,
                    t.applied,
                ],
                "",
                {},
            ),
            summary,
        )
    if name == "changes":
        docs = docs.filter(kind__in=["return", "credit", "correct", "resolve"])
    if name == "opening":
        docs = docs.filter(
            Q(kind="cutover")
            | Q(source__kind="cutover")
            | Q(kind="correct", source__source__kind="cutover")
        )
    if name == "fix":
        docs = docs.filter(kind="fix").annotate(
            applied=allocations(w, day, document=OuterRef("pk"))
        )
        return (
            docs.order_by("-day", "-pk"),
            "Party|Direction|Agreed fixing|Sources and quantities",
            lambda d: (d, [d.name, d.side, d.evidence, d.applied], "", {}),
            summary,
        )
    return (
        docs.select_related("actor", "source").order_by("-day", "-pk"),
        "Party|Action|Direction|Origin|Terms and changes|Recorded by",
        lambda d: (
            d,
            [
                d.name,
                d.kind,
                d.side,
                d.source,
                d.evidence.get("totals", d.evidence),
                d.actor,
            ],
            "",
            {},
        ),
        summary,
    )
