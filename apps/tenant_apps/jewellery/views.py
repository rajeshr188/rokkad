from urllib.parse import urlencode
from uuid import uuid4
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import models, IntegrityError, DataError
from django.db.models import Q
from django.http import Http404, JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods
from django.views.decorators.cache import never_cache
from apps.tenant_apps.party.models import Party
from . import reports, opening, slips
from .models import Stock, Position, Document, TradeLine, Observation, Allocation
from .services import authorize, dated
from .pricing import check

ACTIONS = {
    "purchase": "Purchase",
    "sale": "Sale",
    "receive": "Receive",
    "pay": "Pay",
    "fix": "Fix rate",
    "inward": "Receive on approval",
    "outward": "Give on approval",
    "unbilled": "Goods before bill",
    "handover": "Receive or dispatch",
    "bill": "Accept and bill",
    "send_back": "Return approval goods",
    "return": "Trade return",
    "place": "Place or transfer",
    "split": "Split stock",
    "count": "Start stock count",
    "observe": "Record observation",
    "resolve": "Resolve difference",
    "correct": "Correct entry",
    "offset": "Apply credit",
    "cutover": "Opening position",
}


def page(request, view, **kwargs):
    return render(
        request,
        "jewellery/" + view + ".html",
        dict(w=request.workspace, registers=reports.REPORTS, actions=ACTIONS, **kwargs),
    )


@never_cache
@require_GET
def home(request):
    w = request.workspace
    authorize(w, request.user)
    return page(request, "home", **reports.overview(w))


@never_cache
@require_GET
def register(request, name):
    w = request.workspace
    access = authorize(w, request.user)
    params = request.GET
    if name not in reports.REPORTS:
        raise Http404
    try:
        day = dated(params.get("day") or timezone.localdate())
        if params.get("start"):
            check(dated(params["start"]) <= day, "Check the period.")
        cutoff = Document.objects.filter(workspace=w, kind="cutover").first()
        check(not cutoff or cutoff.day <= day, "No position is known before opening.")
        qs, labels, row, summary = reports.report(w, name, day, params)
        headers = ["Source", "Date"] + labels.split("|")

        def cells(obj):
            doc, items, action, defaults = row(obj)
            return (
                doc,
                [str(doc), doc.day] + [reports.display(v) for v in items],
                action,
                urlencode(defaults),
                defaults.get("stock") if name == "stock" else None,
            )

        if params.get("xlsx"):
            access.require("data.export")
            check(
                qs.count() <= 2000,
                "Filter to 2,000 rows or fewer for a counter download.",
            )
            return opening.excel(
                name, headers, (cells(o)[1] for o in qs.iterator(chunk_size=100))
            )
        results = Paginator(qs, 50).get_page(params.get("page"))
        query = params.copy()
        query.pop("page", None)
        return page(
            request,
            "report",
            title=reports.REPORTS[name],
            name=name,
            day=day,
            headers=headers,
            rows=[cells(o) for o in results],
            results=results,
            query=query.urlencode(),
            **summary,
        )
    except (ValueError, ValidationError, DataError) as exc:
        return HttpResponseBadRequest(
            (
                " ".join(exc.messages)
                if isinstance(exc, ValidationError)
                else "Check the report filters."
            ),
            content_type="text/plain",
        )


@never_cache
@require_GET
def template(request):
    w = request.workspace
    access = authorize(w, request.user)
    if request.GET.get("saved"):
        access.require("data.export")
        batch = Document.objects.filter(workspace=w, kind="cutover").first()
        return opening.excel(
            "Opening",
            opening.COLUMNS,
            (
                [r.get(k) for k in opening.COLUMNS]
                for r in (batch.evidence.get("rows", []) if batch else [])
            ),
        )
    return opening.excel("Opening", opening.COLUMNS, [])


@never_cache
@require_http_methods(["GET", "POST"])
def detail(request, pk):
    w = request.workspace
    authorize(w, request.user)
    doc = get_object_or_404(Document, workspace=w, pk=pk)
    if request.method == "POST":
        slips.issue(w, request.user, pk)
        return redirect("jewellery:detail", w.slug, pk)
    return page(
        request,
        "detail",
        doc=doc,
        rows=doc.issued["rows"] if doc.issued else slips.receipt(doc),
        children=Document.objects.filter(workspace=w, source=doc).order_by("pk")[:100],
        positions=Position.objects.filter(workspace=w, document=doc)[:200],
        uses=Allocation.objects.filter(
            workspace=w, position__document=doc
        ).select_related("document", "position")[:200],
        lines=TradeLine.objects.filter(workspace=w, document=doc).select_related(
            "stock"
        )[:100],
        opening_stock=(
            Stock.objects.filter(workspace=w, origin=doc) if doc.kind == "stock" else []
        ),
        pending_items=Stock.objects.filter(workspace=w, pending=doc)[:100],
    )


@never_cache
@require_GET
def label(request, pk):
    from django.utils.safestring import mark_safe
    from reportlab.graphics.barcode import createBarcodeDrawing
    from reportlab.graphics import renderSVG

    w = request.workspace
    authorize(w, request.user)
    stock = get_object_or_404(reports.stock_query(w), pk=pk)
    # Only the immutable UUID enters the drawing. All text is escaped in the template.
    drawing = createBarcodeDrawing("QR", value=stock.code.hex, width=100, height=100)
    svg = renderSVG.drawToString(drawing)
    return page(
        request,
        "label",
        title="Stock label",
        stock=stock,
        qr=mark_safe(svg[svg.index("<svg") :]),
    )


@never_cache
@require_GET
def find(request, kind):
    w = request.workspace
    authorize(w, request.user)
    q = request.GET.get("q", "").strip()[:100]
    selected = request.GET.get("selected", "")
    first = Q(pk=selected) if selected.isdigit() and len(selected) < 18 else Q(pk=-1)
    if kind == "party":
        qs = Party.objects.filter(workspace=w, status="ACTIVE").filter(
            Q(display_name__icontains=q) | Q(party_code__icontains=q)
        )
        rows = [
            (p.pk, str(p))
            for p in qs.order_by(
                models.Case(models.When(first, then=0), default=1), "display_name"
            )[:30]
        ]
    elif kind == "stock":
        qs = (
            Stock.objects.filter(workspace=w, owner="ours", here=True, pending=None)
            .filter(
                Q(description__icontains=q)
                | Q(tag__icontains=q)
                | Q(code__istartswith=reports.code_prefix(q))
            )
            .order_by("-pk")
        )
        rows = [
            (
                s.pk,
                f"{s} · {s.metal} · {reports.display(s.pieces)} pcs · {reports.display(s.net)} g",
            )
            for s in qs.order_by(
                models.Case(models.When(first, then=0), default=1), "-pk"
            )[:30]
        ]
    else:
        if not request.GET.get("party", "").isdigit():
            return JsonResponse([], safe=False)
        qs = (
            Position.objects.filter(
                workspace=w, party_id=request.GET["party"], remaining__gt=0
            )
            .select_related("document")
            .order_by("document__day", "pk")
        )
        if q:
            qs = qs.filter(document__reference__icontains=q)
        rows = [
            (
                p.pk,
                f"{p.document} · {p.nature} · {p.side} {reports.display(p.remaining)} {p.unit}",
            )
            for p in qs.order_by(
                models.Case(models.When(first, then=0), default=1),
                "document__day",
                "pk",
            )[:60]
        ]
    return JsonResponse(rows, safe=False)


@never_cache
@require_http_methods(["POST"])
def estimate(request):
    from types import SimpleNamespace
    from .pricing import measure, price, number

    w = request.workspace
    authorize(w, request.user, True)
    try:
        row = payload(request, "estimate")["lines"][0]
        if row.get("stock"):
            stock = get_object_or_404(Stock, workspace=w, pk=row["stock"])
            if row.get("net"):
                stock.net = number(row["net"], "Net g")
            if row.get("pieces"):
                stock.pieces = number(row["pieces"], "Pieces", places=0)
        else:
            stock = SimpleNamespace(
                **measure(row), metal=row["metal"], group=row.get("group", "finished")
            )
        result = price(stock, dict(row, old_purchase=stock.group == "old"))
        net = stock.net
        fine = net * stock.purity / 1000 if net and stock.purity else None
        show = reports.display
        summary = [f"Net {show(net)} g", f"Physical fine {show(fine)} g"]
        if result["terms"].get("chargeable"):
            summary.append(f'Chargeable {result["terms"]["chargeable"]} g')
        if result["unfixed"]:
            summary.append(f'Unfixed {show(result["unfixed"])} fine g {stock.metal}')
        if result["money"]:
            summary.append(f'₹{show(result["money"])}')
        return JsonResponse({"summary": " · ".join(summary)})
    except (ValidationError, KeyError, IndexError, ValueError, ArithmeticError) as exc:
        return JsonResponse(
            {
                "summary": (
                    " ".join(exc.messages)
                    if isinstance(exc, ValidationError)
                    else "Complete the price to calculate."
                )
            }
        )


def payload(request, kind):
    raw = {
        k: v.strip()
        for k, v in request.POST.items()
        if v.strip() and k not in ("csrfmiddlewaretoken", "token", "key")
    }

    def section(prefix):
        return {k[len(prefix) :]: raw.pop(k) for k in list(raw) if k.startswith(prefix)}

    for field in ("", "cash_", "metal_", "fix_"):
        splits = section(field + "allocate_")
        if splits:
            check(
                not raw.get(field + "target"),
                "Choose a specific bill or enter a split.",
            )
            raw[field + "allocations"] = splits
    if kind == "cutover":
        upload = request.FILES.get("file")
        check(
            upload and upload.size <= 2_000_000,
            "Choose an opening workbook up to 2 MB.",
        )
        raw["rows"] = opening.read(upload.read())
    if kind == "return":
        raw["consideration"] = section("back_")
    lines = []
    for i in range(1, 101):
        line = section(f"item{i}_")
        if not line:
            continue
        charges = []
        for label in ("hallmark", "stone", "making", "other"):
            rate = line.pop(label, None)
            if rate:
                charges.append(
                    dict(
                        label=label,
                        basis=line.pop(label + "_basis", "fixed"),
                        rate=rate,
                        additional=line.get("additional"),
                    )
                )
        if charges:
            line["charges"] = charges
        lines.append(line)
    if lines:
        raw["lines"] = lines
    check(not any(k.startswith("item") for k in raw), "Review up to 100 goods lines.")
    exchange = section("old_")
    if exchange:
        if exchange.get("method") == "touch":
            from .pricing import number

            exchange["touch"] = str(number(exchange.get("purity"), "Assay") / 10)
        raw["exchange"] = exchange
    fix = section("fix_")
    if fix:
        raw["fix"] = fix
    tenders = []
    for prefix in ("cash_", "metal_", "second_"):
        t = section(prefix)
        if t:
            if prefix != "metal_":
                t["unit"] = "INR"
            tenders.append(t)
    if tenders:
        raw["tenders"] = tenders
    raw["kind"] = kind
    return raw


@never_cache
@require_http_methods(["GET", "POST"])
def entry(request, kind):
    if kind not in ACTIONS:
        raise Http404
    w = request.workspace
    authorize(w, request.user, True)
    if request.method == "POST":
        try:
            data = payload(request, kind)
            token = request.POST.get("token")
            result = slips.submit(w, request.user, request.POST.get("key"), data, token)
            if token:
                from django.urls import reverse

                result = {"url": reverse("jewellery:detail", args=[w.slug, result.pk])}
            return JsonResponse(result)
        except (ValidationError, DataError, IntegrityError, ValueError) as exc:
            msg = (
                " ".join(exc.messages)
                if isinstance(exc, ValidationError)
                else "Review duplicate references and field lengths. Nothing was saved."
            )
            return JsonResponse({"error": msg}, status=400)
    params = request.GET
    source = stock = party = line = obs = None

    def selected(model, key):
        return (
            get_object_or_404(model, workspace=w, pk=params[key])
            if params.get(key, "").isdigit()
            else None
        )

    if kind in (
        "bill",
        "handover",
        "send_back",
        "return",
        "correct",
        "observe",
        "resolve",
    ):
        source = selected(Document, "source")
        if not source:
            raise Http404
    if kind not in ("purchase", "inward"):
        stock = selected(Stock, "stock")
    party = selected(Party, "party")
    line = selected(TradeLine, "line")
    obs = selected(Observation, "observation")
    positions = (
        Position.objects.filter(workspace=w, line=line, nature="trade").select_related(
            "document"
        )
        if line
        else []
    )
    return page(
        request,
        "entry",
        kind=kind,
        title=ACTIONS[kind],
        day=timezone.localdate(),
        key=uuid4(),
        source=source,
        stock=stock,
        party=party,
        line=line,
        observation=obs,
        positions=positions,
        has_party=kind
        in (
            "purchase",
            "sale",
            "receive",
            "pay",
            "fix",
            "inward",
            "outward",
            "unbilled",
            "offset",
        ),
        choose_stock=kind in ("sale", "outward", "place", "split"),
        buy=kind in ("purchase", "inward", "unbilled"),
        trade=kind in ("purchase", "sale", "bill"),
        payment=kind in ("receive", "pay"),
        charges=("hallmark", "stone", "making", "other"),
    )
