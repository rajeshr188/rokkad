from datetime import date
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
from django.views.decorators.vary import vary_on_headers
from apps.tenant_apps.party.models import Party
from . import reports, opening, slips
from .models import (
    Stock,
    Position,
    Document,
    TradeLine,
    Observation,
    Allocation,
    Tender,
)
from .services import authorize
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


PARTY_ACTIONS = (
    "purchase",
    "sale",
    "pay",
    "receive",
    "fix",
    "inward",
    "outward",
    "offset",
    "unbilled",
)


def page(request, view, *, partial="", **kwargs):
    return render(
        request,
        f"jewellery/{view}.html{partial}",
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
@vary_on_headers("HX-Request", "HX-Target", "HX-History-Restore-Request", "HX-Boosted")
def register(request, name):
    w = request.workspace
    access = authorize(w, request.user)
    params = request.GET
    if name not in reports.REPORTS:
        raise Http404
    try:
        prepared = reports.prepare(w, name, params)
        day, qs, headers, cells, summary = prepared
        if params.get("xlsx"):
            access.require("data.export")
            return reports.workbook(name, prepared)
        if name == "statement" and params.get("party"):
            summary["statement_party"] = get_object_or_404(
                Party.objects.only("display_name", "party_code"),
                workspace=w,
                pk=params["party"],
            )
        results = Paginator(qs, 50).get_page(params.get("page"))
        query = params.copy()
        query.pop("page", None)
        fragment = (
            name == "stock"
            and request.headers.get("HX-Request") == "true"
            and request.headers.get("HX-Target") == "stock-results"
            and request.headers.get("HX-History-Restore-Request") != "true"
            and request.headers.get("HX-Boosted") != "true"
        )
        response = page(
            request,
            "report",
            partial="#results" if fragment else "",
            title=reports.REPORTS[name],
            name=name,
            day=day,
            headers=headers,
            secondary=(
                "Tag / code",
                "Group",
                "Form",
                "Gross g",
                "Fine g",
                "Days pending",
                "Agreed",
                "Related",
                "Details",
                "Agreed terms",
                "Goods returned",
                "Linked agreement",
                "Conversion",
                "Allocations",
                "Frozen scope",
            ),
            rows=[
                (
                    doc,
                    list(zip(headers, values, strict=True)),
                    action,
                    urlencode(defaults),
                    defaults.get("stock") if name == "stock" else None,
                    defaults.get("unit") in ("gold", "silver")
                    and day == timezone.localdate(),
                )
                for doc, values, action, defaults in map(cells, results)
            ],
            results=results,
            query=query.urlencode(),
            carried={
                k: params[k]
                for k in (
                    "queue",
                    "source",
                    "here",
                    "owner",
                    "group",
                    "unit",
                    "side",
                    "party",
                )
                if params.get(k)
                and not (k == "party" and name in (*reports.OPEN, "statement"))
            },
            **summary,
        )
        if fragment:
            response["X-Rokkad-Fragment"] = "stock-results"
        return response
    except (ValueError, ValidationError, DataError, OverflowError) as exc:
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
        tenders=Tender.objects.filter(workspace=w, document=doc),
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
    unit = request.GET.get("unit")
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
        if unit in ("gold", "silver"):
            qs = qs.filter(metal=unit, net__isnull=False)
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
        if unit in ("INR", "gold", "silver"):
            qs = qs.filter(unit=unit)
        if request.GET.get("side") in ("pay", "receive"):
            qs = qs.filter(side=request.GET["side"])
        if request.GET.get("day"):
            try:
                qs = qs.filter(
                    document__day__lte=date.fromisoformat(request.GET["day"])
                )
            except ValueError:
                return JsonResponse([], safe=False)
        if request.GET.get("against"):
            against = request.GET["against"]
            if not against.isdecimal() or len(against) > 18:
                return JsonResponse([], safe=False)
            credit = qs.filter(pk=against).first()
            if not credit:
                return JsonResponse([], safe=False)
            qs = qs.filter(unit=credit.unit).exclude(side=credit.side)
        if q:
            qs = qs.filter(
                Q(document__reference__icontains=q)
                | Q(document__key__istartswith=reports.code_prefix(q))
            )
        rows = [
            (
                p.pk,
                f"{p.document} · {p.document.day} · {p.nature} · {p.side} {reports.display(p.remaining)} {p.unit}",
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
    for prefix in ("cash_", "metal_"):
        t = section(prefix)
        if t:
            if prefix == "cash_":
                t["unit"] = "INR"
            tenders.append(t)
    if kind in PARTY_ACTIONS:
        check(raw.get("party"), "Choose a Party. Search by name or Party code.")
    if tenders:
        for part in tenders:
            check(
                part.get("qty"),
                (
                    "Enter the amount in rupees or close the money section."
                    if part["unit"] == "INR"
                    else "Enter the accepted fine grams or close the metal section."
                ),
            )
        raw["tenders"] = tenders
    elif kind in ("pay", "receive"):
        check(
            False,
            "Enter a money amount or open actual metal settlement and enter fine grams.",
        )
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
    tender = selected(Tender, "tender")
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
        tender=tender,
        positions=positions,
        has_party=kind in PARTY_ACTIONS,
        choose_stock=kind in ("sale", "outward", "place", "split"),
        buy=kind in ("purchase", "inward", "unbilled"),
        trade=kind in ("purchase", "sale", "bill"),
        payment=kind in ("receive", "pay"),
        charges=("hallmark", "stone", "making", "other"),
    )
