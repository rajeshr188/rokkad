"""The overview, registers and Excel share filters and effective quantities."""

import re
from datetime import date, timedelta
from django.contrib.postgres.expressions import ArraySubquery
from django.db.models.functions import JSONObject
from django.db.models.fields.json import KT
from decimal import Decimal
from django.db.models import (
    Case,
    When,
    CharField,
    Count,
    Min,
    F,
    Q,
    OuterRef,
    Subquery,
    Sum,
    Value,
)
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


# Report JSON and saved evidence carry exact decimals as text. Keep identifiers
# and free text (including numeric-looking tags and references) verbatim.
_DECIMAL_FIELDS = frozenset(
    "amount accepted agreed fixed_INR remaining balance left quantity original "
    "open_before agreed_return reduction credit INR gold silver base adjustment "
    "net gross deduction purity touch va chargeable rate per grade factor "
    "allocated_before allocated_after open_after".split()
)


def display(x, field=None):
    if x is None or x == "":
        return "—"
    if (
        field in _DECIMAL_FIELDS
        and isinstance(x, str)
        and re.fullmatch(r"-?\d+(?:\.\d+)?(?:[Ee][+-]?\d{1,2})?", x)
    ):
        x = Decimal(x)
    if isinstance(x, Decimal):
        if not x:
            return "0"
        text = format(x, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    if isinstance(x, dict):
        return (
            " · ".join(
                f"{k.replace('_', ' ')} {display(v, k)}"
                for k, v in x.items()
                if v not in (None, "", [])
            )
            or "—"
        )
    if isinstance(x, list):
        return " / ".join(map(display, x)) or "—"
    return str(x) or "—"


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


def stock_on(w, day):
    if day == timezone.localdate():
        return stock_query(w)
    latest = StockChange.objects.filter(
        workspace=w, day__lte=day, stock=OuterRef("stock")
    ).order_by("-day", "-pk")
    return (
        StockChange.objects.filter(workspace=w, pk=Subquery(latest.values("pk")[:1]))
        .filter(Q(after__here=True) | Q(after__owner="ours") | ~Q(after__pending=None))
        .select_related("document")
    )


def stock_totals(stock):
    if stock.model is StockChange:
        # Apply the same totals to frozen measurements, never the live stock row.
        stock = stock.alias(
            **{
                field: Cast(KT("after__" + field), Stock._meta.get_field(field))
                for field in ("pieces", "net", "purity")
            },
            pending=KT("after__pending"),
            place=KT("after__place"),
        ).annotate(
            metal=KT("after__metal"),
            group=KT("after__group"),
            owner=KT("after__owner"),
            here=Cast(KT("after__here"), Stock._meta.get_field("here")),
        )
    return (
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


def metal_position(w, day, trade, credits, unit):
    """Keep shop stock, off-site title and contractual balances distinct."""
    groups = list(stock_totals(stock_on(w, day)))
    for (metal, _, _, net), (_, _, _, credit) in zip(trade, credits, strict=True):
        if metal == "INR" or (unit and metal != unit):
            continue
        owned = [r for r in groups if r["metal"] == metal and r["owner"] == "ours"]
        here, away = (
            sum((r["fine"] or 0) for r in owned if r["here"] == local)
            for local in (True, False)
        )
        unknown = sum(r["unknown"] for r in owned)
        uncertain = any(r["owner"] == "unknown" and r["metal"] == metal for r in groups)
        yield dict(
            metal=metal,
            here=display(here),
            away=display(away),
            trade=net,
            credits=credit,
            unknown=unknown,
            uncertain=uncertain,
            total=None
            if unknown or uncertain
            else display(here + away + Decimal(net) + Decimal(credit)),
        )


def open_differences(qs, day):
    return (
        qs.filter(observed__isnull=False)
        .filter(Q(resolution=None) | Q(resolution__day__gt=day))
        .exclude(observed__observed_day__gt=str(day))
    )


def overview(w):
    today = timezone.localdate()
    balances = positions(w, today).filter(remaining__gt=0)
    trade = balances.filter(nature="trade")
    stock = stock_query(w)
    groups = stock_totals(stock)
    pending = (
        stock.filter(pending__isnull=False)
        .values("pending__kind")
        .annotate(n=Count("pk"))
        .order_by("pending__kind")
    )
    return dict(
        day=today,
        first_entry=not Document.objects.filter(workspace=w).exists(),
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
    left = (
        F("position__remaining")
        if day == timezone.localdate()
        else Subquery(
            positions(w, day).filter(pk=OuterRef("position_id")).values("balance")[:1]
        )
    )
    return ArraySubquery(
        qs.annotate(
            detail=JSONObject(
                remaining=Cast(left, output_field=CharField()),
                source="position__document__key",
                reference="position__document__reference",
                agreed=Cast("position__original", output_field=CharField()),
                fixed_INR=Cast("converted__original", output_field=CharField()),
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
    trade = balances.filter(nature="trade")
    summary["totals"] = totals(trade)
    if party:
        summary["due_summary"] = list(
            trade.filter(balance__gt=0)
            .values("unit", "side")
            .annotate(
                overdue=Sum("balance", filter=Q(due__lt=day)),
                upcoming=Min("due", filter=Q(due__gte=day)),
                undated=Count("pk", filter=Q(due=None)),
            )
            .order_by("unit", "side")
        )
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
                due="due",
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


def ageing(day):
    return Case(
        When(due=None, then=Value("Unknown")),
        When(due__gte=day, then=Value("Current")),
        When(due__gte=day - timedelta(days=30), then=Value("1–30")),
        When(due__gte=day - timedelta(days=60), then=Value("31–60")),
        default=Value("61+"),
        output_field=CharField(),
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
    if name == "statement" and q:
        summary["scope_note"] = (
            "Search narrows events only. Balances include all events for the selected Party scope."
        )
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
            if not params.get("queue") and not params.get("unit"):
                unknown = Stock.objects.filter(
                    workspace=w, pending__kind="unbilled", pending__side=name
                )
                if party:
                    unknown = unknown.filter(pending__party_id=party)
                if q:
                    unknown = unknown.filter(pending__name__icontains=q)
                if day == timezone.localdate():
                    summary["unknown_bills"] = unknown.count()
        if name == "exposure":
            if not (party or q or params.get("queue") or start):
                credits = totals(qs.exclude(nature="trade").exclude(unit="INR"))
                summary["differences"] = open_differences(
                    Observation.objects.filter(workspace=w, document__day__lte=day), day
                ).count()
            else:
                summary["scope_note"] = (
                    "Filtered obligations only. Clear filters for the whole business metal position."
                )
            qs = qs.exclude(unit="INR").filter(nature="trade")
        if params.get("unit"):
            qs = qs.filter(unit=params["unit"])
        if params.get("queue") == "overdue":
            qs = qs.filter(due__lt=day, nature="trade")
        if params.get("queue") == "trade":
            qs = qs.filter(nature="trade")
        if params.get("queue") == "credits":
            qs = qs.exclude(nature="trade")
        summary["totals"] = totals(qs.filter(nature="trade"))
        summary["credits"] = totals(qs.exclude(nature="trade"))

        if name == "exposure" and "differences" in summary:
            summary["metal_position"] = list(
                metal_position(w, day, summary["totals"], credits, params.get("unit"))
            )
        if name == "exposure" and day == timezone.localdate():
            from apps.tenant_apps.rates.facade import get_current_workspace_quotes
            from .pricing import money

            quotes = get_current_workspace_quotes()
            summary["indications"] = []
            for unit, receive, pay, net in summary["totals"]:
                quote = quotes.get(unit.title())
                if (
                    unit in ("gold", "silver")
                    and quote
                    and (Decimal(receive) or Decimal(pay))
                ):
                    summary["indications"].append(
                        [
                            unit,
                            display(quote.buying_rate),
                            timezone.localtime(quote.effective_at).isoformat(
                                timespec="seconds"
                            ),
                            display(money(Decimal(net) * quote.buying_rate)),
                        ]
                    )
        qs = qs.annotate(bucket=ageing(day))
        if name == "dues":
            summary["ageing"] = list(
                qs.filter(nature="trade")
                .values("unit", "side", "bucket")
                .annotate(count=Count("pk"), amount=Sum("balance"))
                .order_by("unit", "side", "bucket")
            )

        def position(p):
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
                    p.bucket,
                ],
                p.side if day == timezone.localdate() else "",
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
            qs = stock_on(w, day)
            if params.get("here") in ("0", "1"):
                qs = qs.filter(after__here=params["here"] == "1")
            if params.get("queue") or params.get("side"):
                pending_docs = Document.objects.filter(workspace=w)
                if params.get("queue"):
                    pending_docs = pending_docs.filter(kind=params["queue"])
                if params.get("side"):
                    pending_docs = pending_docs.filter(side=params["side"])
                qs = qs.annotate(pending_ref=KT("after__pending")).filter(
                    pending_ref__in=pending_docs.annotate(
                        k=Cast("key", output_field=CharField())
                    ).values_list("k", flat=True)
                )
            if party:
                qs = qs.filter(
                    Q(document__party_id=party) | Q(stock__origin__party_id=party)
                )
            prefix = "after__"
            if name == "pending":
                qs = qs.exclude(after__pending=None)
        else:
            qs = stock_on(w, day).select_related("pending", "holder", "origin")
            prefix = ""
            if name == "pending":
                qs = qs.filter(pending__isnull=False)
            if params.get("here") in ("1", "0"):
                qs = qs.filter(here=params["here"] == "1")
            if params.get("queue"):
                qs = qs.filter(pending__kind=params["queue"])
            if params.get("side"):
                qs = qs.filter(pending__side=params["side"])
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

        summary["physical"] = list(stock_totals(qs))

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
                        else "bill"
                        if pending
                        else ""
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
                    row["holder"] if history or not s.holder_id else str(s.holder),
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
        # A return in this period may relate to a sale before the period.
        returned_in_period = docs.filter(
            kind="return", source__side="receive" if name == "sales" else "pay"
        )
        if name == "old":
            returned_in_period = returned_in_period.filter(
                evidence__returned__group="old"
            )
        if params.get("metal"):
            returned_in_period = returned_in_period.filter(
                evidence__returned__metal=params["metal"]
            )
        from django.db.models import DecimalField

        summary["returns"] = list(
            returned_in_period.values("evidence__returned__metal")
            .annotate(
                records=Count("pk"),
                pieces=Sum(
                    Cast(
                        KT("evidence__returned__pieces"),
                        DecimalField(max_digits=32, decimal_places=0),
                    )
                ),
                grams=Sum(
                    Cast(
                        KT("evidence__returned__net"),
                        DecimalField(max_digits=32, decimal_places=6),
                    )
                ),
            )
            .order_by()
        )
        reduction = (
            Allocation.objects.filter(workspace=w, document__in=returned_in_period)
            .values("position__unit")
            .annotate(amount=Sum("amount"))
            .order_by()
        )
        credits = (
            Position.objects.filter(
                workspace=w, document__source__in=returned_in_period, nature="credit"
            )
            .values("unit")
            .annotate(amount=Sum("original"))
            .order_by()
        )
        summary["return_value"] = (
            [
                (
                    unit,
                    display(
                        sum(
                            r["amount"]
                            for r in reduction
                            if r["position__unit"] == unit
                        )
                    ),
                    display(sum(r["amount"] for r in credits if r["unit"] == unit)),
                )
                for unit in ("INR", "gold", "silver")
            ]
            if summary["returns"]
            else []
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
        if name == "old":
            sale_dues = (
                positions(w, day)
                .filter(document_id=OuterRef("document__source_id"), unit="INR")
                .values("document")
                .annotate(value=Sum("balance"))
            )
            settled = (
                Tender.objects.filter(
                    workspace=w,
                    document__source_id=OuterRef("document__source_id"),
                    unit="INR",
                    document__day__lte=day,
                )
                .values("document__source_id")
                .annotate(value=Sum("accepted"))
            )
            qs = qs.annotate(
                sale_due=Subquery(sale_dues.values("value")),
                money_received=Subquery(settled.values("value")),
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
                    *([t.money_received, t.sale_due] if name == "old" else []),
                ],
                "return",
                dict(source=t.document_id, line=t.pk, stock=t.stock_id),
            )

        return (
            qs.order_by("-document__day", "-pk"),
            "Party|Goods|Pieces|Net g|Metal|Method|Agreed terms|INR|Unfixed g|Goods returned|Still pending|Linked agreement|Outstanding and credits"
            + ("|Actual sale receipt ₹|Sale remaining ₹" if name == "old" else ""),
            line,
            summary,
        )
    if name == "movements":
        qs = StockChange.objects.filter(workspace=w, day__lte=day).select_related(
            "document"
        )
        if day == timezone.localdate() and not party and not q:
            current = stock_query(w)
            if params.get("metal"):
                current = current.filter(metal=params["metal"])
            summary["physical"] = list(stock_totals(current))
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
        qs = Observation.objects.filter(
            workspace=w, document__day__lte=day
        ).select_related("document", "stock", "resolution")
        if q:
            qs = qs.filter(
                Q(expected__description__icontains=q)
                | Q(expected__tag__icontains=q)
                | Q(expected__code__istartswith=code_prefix(q))
                | Q(observed__description__icontains=q)
            )
        if params.get("source"):
            qs = qs.filter(document_id=params["source"])
        if params.get("queue") == "differences":
            qs = open_differences(qs, day)

        if day != timezone.localdate():
            qs = qs.exclude(stock=None, observed__observed_day__gt=str(day))

        def observation(o):
            if o.observed and o.observed.get("observed_day", "") > str(day):
                o.observed = None
            if o.resolution_id and o.resolution.day > day:
                o.resolution = None
            status = (
                "Resolved"
                if o.resolution_id
                else (
                    "Changed"
                    if o.stock and o.expected["version"] != o.stock.version
                    else "Review"
                    if o.observed
                    else "Count"
                )
            )
            return (
                o.document,
                [o.expected, o.observed, status, o.resolution, o.document.evidence],
                "" if o.resolution_id else "resolve" if o.observed else "observe",
                dict(source=o.document_id, observation=o.pk),
            )

        return (
            qs.order_by("pk"),
            "Expected|Observed|Status|Resolution|Frozen scope",
            observation,
            summary,
        )
    if name == "settlements":
        qs = (
            Tender.objects.filter(workspace=w, document__in=docs)
            .select_related("document")
            .annotate(
                applied=allocations(w, day, tender=OuterRef("pk")),
                unapplied=ArraySubquery(
                    positions(w, day)
                    .filter(
                        document_id=OuterRef("document_id"),
                        nature="advance",
                        balance__gt=0,
                    )
                    .annotate(
                        credit=JSONObject(
                            unit="unit",
                            direction="side",
                            left=Cast("balance", output_field=CharField()),
                        )
                    )
                    .values("credit")
                ),
            )
        )
        return (
            qs.order_by("-document__day", "-pk"),
            "Party|Direction|Method|Actual metal|Unit|Accepted|Conversion|Applied basis|Allocations|Unapplied on settlement",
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
                    t.unapplied,
                ],
                "",
                {},
            ),
            summary,
        )
    if name == "changes":
        docs = docs.filter(
            kind__in=["return", "credit", "correct", "resolve"]
        ).annotate(
            credit_usage=ArraySubquery(
                Allocation.objects.filter(
                    workspace=w,
                    position__document=OuterRef("pk"),
                    document__day__lte=day,
                )
                .annotate(
                    item=JSONObject(
                        event="document__kind",
                        date="document__day",
                        source="document__key",
                        amount=Cast("amount", output_field=CharField()),
                        unit="position__unit",
                    )
                )
                .values("item")
            )
        )
    if name == "opening":
        initial = (
            StockChange.objects.filter(
                workspace=w,
                day__lte=day,
                action__in=("opening", "correct"),
                stock__origin__in=docs,
                stock__origin__source__kind="cutover",
            )
            .order_by("stock_id", "-day", "-pk")
            .distinct("stock_id")
        )
        summary["physical"] = list(
            stock_totals(
                StockChange.objects.filter(workspace=w, pk__in=initial.values("pk"))
            )
        )
        opened = Position.objects.filter(
            workspace=w, document__in=docs, document__source__kind="cutover"
        ).annotate(balance=F("original"))
        summary["totals"] = totals(opened.filter(nature="trade"))
        summary["credits"] = totals(opened.exclude(nature="trade"))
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
        "Party|Action|Direction|Origin|Terms and changes|Recorded by"
        + ("|Applied credit or refund" if name == "changes" else ""),
        lambda d: (
            d,
            [
                d.name,
                d.kind,
                d.side,
                d.source,
                d.evidence.get("totals", d.evidence),
                d.actor,
                *([d.credit_usage] if name == "changes" else []),
            ],
            "",
            {},
        ),
        summary,
    )


def prepare(w, name, params):
    from .services import dated

    day = dated(params.get("day") or timezone.localdate())
    check(day.year > 1, "Check the report date.")
    cutoff = (
        Document.objects.filter(workspace=w, kind="cutover")
        .values_list("day", flat=True)
        .first()
    )
    if params.get("start"):
        start = dated(params["start"])
        check(start.year > 1 and start <= day, "Check the period.")
        check(not cutoff or start >= cutoff, "No position is known before opening.")
    check(not cutoff or cutoff <= day, "No position is known before opening.")
    qs, labels, row, summary = report(w, name, day, params)
    headers = ["Source", "Date"] + labels.split("|")

    def cells(obj):
        doc, items, action, defaults = row(obj)
        return doc, [str(doc), doc.day] + [display(v) for v in items], action, defaults

    return day, qs, headers, cells, summary


def workbook(name, prepared, *, queued=False):
    from .opening import excel

    day, qs, headers, cells, summary = prepared
    limit = 50000 if queued else 2000
    check(
        qs.count() <= limit,
        (
            "Narrow the report to 50,000 rows."
            if queued
            else "Use Prepare Excel for over 2,000 rows."
        ),
    )
    totals_rows = [["Through", str(day)], ["Register", REPORTS[name]]]
    if summary.get("scope_note"):
        totals_rows.append(["Scope", summary["scope_note"]])
    for k in ("brought", "prior_credit", "totals", "credits"):
        if k in summary:
            totals_rows.append(
                [
                    k.replace("_", " ").title(),
                    "Unit",
                    "Receive",
                    "Pay",
                    "Receive less pay",
                ]
            )
            totals_rows.extend([["", *r] for r in summary[k]])
    if "unknown_bills" in summary:
        totals_rows.append(["Unbilled", summary["unknown_bills"]])
    for k in ("trade", "returns", "ageing", "physical"):
        for record in summary.get(k, []):
            totals_rows.append([k.title(), display(record)])
    if "metal_position" in summary:
        totals_rows.append(["Unresolved stock differences", summary["differences"]])
        totals_rows.append(
            [
                "Fine grams",
                "Owned here (known)",
                "Owned away (known)",
                "Trade net",
                "Credits net",
                "Net position",
                "Unknown weight or purity",
                "Uncertain ownership",
            ]
        )
        for r in summary["metal_position"]:
            totals_rows.append(
                [
                    r["metal"],
                    r["here"],
                    r["away"],
                    r["trade"],
                    r["credits"],
                    r["total"] or "Incomplete",
                    r["unknown"],
                    "Yes" if r["uncertain"] else "No",
                ]
            )
    if summary.get("due_summary"):
        totals_rows.append(
            ["Unit", "Direction", "Overdue", "Next due", "Undated items"]
        )
        for r in summary["due_summary"]:
            totals_rows.append(
                [
                    r["unit"],
                    r["side"],
                    display(r["overdue"] or 0),
                    display(r["upcoming"]),
                    r["undated"],
                ]
            )
    if summary.get("indications"):
        totals_rows.append(
            [
                "Indicative trade obligations only",
                "INR per fine gram (buy)",
                "Effective",
                "Net INR",
            ]
        )
        totals_rows.extend(summary["indications"])
    if summary.get("return_value"):
        totals_rows.append(["Returns", "Unit", "Open amount reduced", "Credit created"])
        totals_rows.extend([["", *row] for row in summary["return_value"]])
    return excel(
        name,
        headers,
        (cells(o)[1] for o in qs.iterator(chunk_size=200)),
        summaries=totals_rows,
    )
