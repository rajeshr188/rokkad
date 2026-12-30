from decimal import Decimal
from django.db.models import Q, Sum
from .models import (
    Position,
    Document,
    Stock,
    TradeLine,
    Observation,
    Allocation,
    StockChange,
    Tender,
)
from .balances import use, add, opposite, amount
from .pricing import check, measure, number
from .stock import snapshot, change, locked, portion, new


def returned(doc, row):
    source = doc.source
    line = TradeLine.objects.filter(document=source, pk=row["line"]).first()
    check(line, "Choose a line of the original trade.")
    s = locked(doc, row)
    parent = s
    while parent and parent.pk != line.stock_id:
        parent = parent.parent
    purchase = source.side == "pay"
    check(
        parent
        and not s.pending_id
        and (
            s.available
            if purchase
            else s.owner == "other" and not s.here and s.holder_id == doc.party_id
        ),
        "Check actual custody and original line.",
    )
    last = (
        StockChange.objects.filter(
            stock=s, action__in=["receipt", "title", "issue", "return", "metal paid"]
        )
        .order_by("-pk")
        .first()
    )
    check(
        not last
        or last.document_id == source.pk
        or last.document.source_id == source.pk
        or (purchase and last.action == "return" and last.document.side == "receive"),
        "Check later sales or transfers before returning these goods.",
    )
    s = portion(doc, s, row)
    prior = Document.objects.filter(
        source=source, kind="return", evidence__original_stock=str(line.stock.code)
    ).exclude(pk=doc.pk)
    for unit in ("net", "pieces"):
        if line.measurement.get(unit) is not None:
            already = sum(
                Decimal(str(x))
                for x in prior.values_list("evidence__returned__" + unit, flat=True)
            )
            check(
                getattr(s, unit) is not None
                and already + getattr(s, unit) <= Decimal(str(line.measurement[unit])),
                "Return exceeds the original physical quantity.",
            )
    check(
        row.get("consideration"),
        "Allocate the agreed return to its original components.",
    )
    consideration = []
    for key, raw in row["consideration"].items():
        p = (
            Position.objects.select_for_update()
            .filter(
                line=line,
                pk=key,
                party=doc.party,
                nature="trade",
                document__day__lte=doc.day,
            )
            .first()
        )
        check(p, "Select the original or fixed portion.")
        qty = amount(raw, p.unit)
        # A converted quantity cannot also be returned as unfixed metal.
        used = (
            Allocation.objects.filter(position=p)
            .filter(Q(converted__isnull=False) | Q(document__kind="return"))
            .aggregate(n=Sum("amount"))["n"]
            or 0
        )
        past = (
            Position.objects.filter(
                nature="credit",
                line=line,
                document__evidence__contains={"from": str(p.document.key)},
                unit=p.unit,
            ).aggregate(n=Sum("original"))["n"]
            or 0
        )
        check(
            qty <= p.original - used - past,
            "Return exceeds the original consideration after fixings and earlier returns.",
        )
        check(
            not Allocation.objects.filter(
                position=p, document__day__gt=doc.day
            ).exists(),
            "Review subsequent allocations before backdating a return.",
        )
        applied = min(qty, p.remaining)
        consideration.append(
            dict(
                source=str(p.document.key),
                reference=p.document.reference,
                unit=p.unit,
                original=str(p.original),
                open_before=str(p.remaining),
                agreed_return=str(qty),
                reduction=str(applied),
                credit=str(qty - applied),
            )
        )
        if applied:
            use(doc, p, applied)
        if qty > applied:
            credit = Document.objects.create(
                actor=doc.actor,
                kind="credit",
                source=doc,
                day=doc.day,
                party=doc.party,
                name=doc.name,
                side=opposite(doc.side),
                evidence={"from": str(p.document.key)},
            )
            add(credit, p.unit, qty - applied, line, "credit")
    change(
        doc,
        s,
        "return",
        owner="other" if purchase else "ours",
        here=not purchase,
        holder=doc.party if purchase else None,
        place="" if purchase else row.get("place", ""),
    )
    doc.evidence = {
        "returned": {k: v for k, v in snapshot(s).items() if k != "code"},
        "source": str(source.key),
        "original_stock": str(line.stock.code),
        "components": consideration,
    }
    doc.save(update_fields=["evidence"])


def freeze(doc, row):
    scope = {k: row[k] for k in ("metal", "place", "tracking", "group") if row.get(k)}
    stock = (
        Stock.objects.filter(workspace=doc.workspace, **scope)
        .filter(Q(here=True) | Q(owner="ours"))
        .select_related("holder", "pending")
    )
    if row.get("custody") == "here":
        stock = stock.filter(here=True)
    if row.get("custody") == "away":
        stock = stock.filter(here=False)
    check(
        not stock.filter(day__gt=doc.day).exists(),
        "A live count cannot precede the latest stock change.",
    )
    # bulk_create materializes its input. Bound each batch for large counts.
    from itertools import batched

    for batch in batched(stock.order_by("pk").iterator(chunk_size=200), 200):
        Observation.objects.bulk_create(
            [
                Observation(
                    workspace=doc.workspace, document=doc, stock=s, expected=snapshot(s)
                )
                for s in batch
            ]
        )
    doc.evidence = dict(scope=scope, custody=row.get("custody", "all"))
    doc.save(update_fields=["evidence"])


def count(doc, row):
    check(doc.source.kind == "count", "Select the frozen count.")
    if doc.kind == "observe" and row.get("unexpected"):
        new_values = {
            k: str(v) if v is not None else None for k, v in measure(row).items()
        }
        new_values["observed_day"] = str(doc.day)
        for k in ("metal", "description", "place", "tag", "group"):
            new_values[k] = row.get(k, "")
        doc.evidence = {"unexpected": new_values}
        doc.save(update_fields=["evidence"])
        Observation.objects.create(document=doc.source, observed=new_values)
        return
    obs = (
        Observation.objects.select_for_update()
        .filter(document=doc.source, pk=row["observation"], resolution=None)
        .first()
    )
    check(obs, "Count already resolved or outside this scope.")
    s = (
        Stock.objects.select_for_update().get(pk=obs.stock_id, workspace=doc.workspace)
        if obs.stock_id
        else None
    )
    if doc.kind == "observe":
        check(not obs.observed, "Observation already recorded.")
        observed = {"observed_day": str(doc.day)}
        for k in ("pieces", "net"):
            n = number(
                row.get(k),
                k,
                places=0 if k == "pieces" else 6,
                optional=obs.expected[k] is None,
                zero=True,
            )
            observed[k] = str(n) if n is not None else None
        observed["place"] = row.get("place", s.place)
        observed["changed"] = s.version != obs.expected["version"]
        obs.observed = observed
        doc.evidence = {"expected": obs.expected, "observed": observed}
        doc.save(update_fields=["evidence"])
        if (
            not observed["changed"]
            and observed["place"] == s.place
            and all(
                number(observed[k], optional=True, zero=True) == getattr(s, k)
                for k in ("pieces", "net")
            )
        ):
            obs.resolution = doc
    else:
        check(obs.observed, "Record the actual count first.")
        check(
            obs.observed.get("observed_day", str(doc.source.day)) <= str(doc.day),
            "Resolve after observation.",
        )
        action = row["resolution"]
        check(action in ("reviewed", "adjust", "place"), "Choose a resolution.")
        if action != "reviewed":
            if not s:
                check(action == "adjust", "Choose the confirmed addition.")
                new(doc, obs.observed, action="count addition")
            else:
                check(
                    s.version == obs.expected["version"] and s.available,
                    "Stock changed or is held for another party. Review and recount.",
                )
                changes = dict(place=obs.observed["place"])
                if action == "adjust":
                    pcs = obs.observed["pieces"]
                    net = obs.observed["net"]
                    missing_pieces = pcs is not None and Decimal(pcs) == 0
                    missing_weight = net is not None and Decimal(net) == 0
                    if missing_pieces or missing_weight:
                        check(
                            (pcs is None or missing_pieces)
                            and (net is None or missing_weight),
                            "Reconcile the count and weight.",
                        )
                        changes.update(here=False, owner="missing", place="")
                    else:
                        values = measure(
                            dict(
                                tracking=s.tracking,
                                pieces=pcs,
                                net=net,
                                purity=s.purity,
                            )
                        )
                        if s.net != values["net"]:
                            changes.update(gross=None, deduction=None)
                        changes.update(net=values["net"], pieces=values["pieces"])
                change(doc, s, "count " + action, **changes)
        obs.resolution = doc
        doc.evidence = {
            "resolution": action,
            "note": row.get("note", ""),
            "observed": obs.observed,
            "expected": obs.expected,
        }
        doc.save(update_fields=["evidence"])
    obs.save()


def adjust_payment(doc, tender, revised):
    """Restate the original INR tender. There is no new receipt or refund."""
    check(
        tender.unit == "INR"
        and tender.value == tender.accepted
        and not tender.stock_id,
        "Correct physical metal through a reviewed stock movement.",
    )
    source = doc.source
    # Lock balances in the same order as settlement. The source lock serializes
    # corrections, and allocation PK order preserves the actual sequence used.
    rows = list(
        Allocation.objects.filter(tender=tender, document=source)
        .select_related("position__document")
        .select_for_update(of=("position",))
        .order_by("position__document__day", "position_id", "pk")
    )
    check(
        rows and sum(a.amount for a in rows) == tender.accepted,
        "This payment includes an advance. Review the advance and its use before correcting the amount.",
    )
    check(
        all(
            a.position.unit == "INR"
            and a.position.nature == "trade"
            and a.position.side == source.side
            and a.position.party_id == source.party_id
            for a in rows
        ),
        "Only allocations to this party’s INR trade bills can be corrected.",
    )
    lines = [a.position.line_id for a in rows if a.position.line_id]
    check(
        not Position.objects.filter(line_id__in=lines, nature="credit").exists()
        and not Allocation.objects.filter(
            position_id__in=[a.position_id for a in rows], document__kind="return"
        ).exists(),
        "Review the linked return or credit before changing this settlement.",
    )
    difference = revised - tender.accepted
    changes = []
    for a in sorted(rows, key=lambda item: item.pk, reverse=True):
        if not difference:
            break
        p = a.position
        delta = max(difference, -a.amount)
        check(
            delta <= p.remaining and p.remaining - delta <= p.original,
            "The increase exceeds the last bill’s open balance. Review the bills before correcting.",
        )
        changes.append(
            dict(
                source=str(p.document.key),
                bill=str(p.document),
                allocated_before=str(a.amount),
                allocated_after=str(a.amount + delta),
                open_before=str(p.remaining),
                open_after=str(p.remaining - delta),
            )
        )
        p.remaining -= delta
        p.save(update_fields=["remaining"])
        a.amount += delta
        if a.amount:
            a.save(update_fields=["amount"])
        else:
            # The correction preserves the removed share and source reference.
            a.delete()
        difference -= delta
    check(not difference, "The payment could not be fully reconciled.")
    return changes


def correct(doc, row):
    source = doc.source
    check(
        source.kind
        not in (
            "cutover",
            "return",
            "credit",
            "correct",
            "observe",
            "resolve",
            "count",
        ),
        "Review the original record for this action.",
    )
    check(
        not source.issued
        and (
            not source.source_id
            or not Document.objects.select_for_update().get(pk=source.source_id).issued
        ),
        "Issued evidence is protected. Review the issued slip and later transactions.",
    )
    if row.get("tender"):
        check(source.kind in ("pay", "receive"), "Select the original settlement.")
        tender = Tender.objects.select_for_update().get(
            document=source, pk=row["tender"]
        )
        method = row.get("payment_method", "").strip() or tender.method
        revised = amount(row["qty"], "INR") if row.get("qty") else tender.accepted
        note = row.get("note", "").strip()
        check(
            len(method) <= 80, "Use at most 80 characters for the method and reference."
        )
        check(
            method != tender.method or revised != tender.accepted,
            "Enter a different amount, method or reference.",
        )
        before = dict(method=tender.method, amount=str(tender.accepted))
        after = dict(method=method, amount=str(revised))
        changes = []
        if revised != tender.accepted:
            check(note, "Explain why the recorded amount needs correcting.")
            changes = adjust_payment(doc, tender, revised)
            tender.accepted = tender.value = revised
        doc.evidence = dict(
            before=before,
            after=after,
            unit=tender.unit,
            accepted=before["amount"],
            note=note,
            bills=changes,
        )
        tender.method = method
        tender.save(update_fields=["method", "accepted", "value"])
        doc.save(update_fields=["evidence"])
        return
    positions = Position.objects.select_for_update().filter(document=source)
    list(positions.order_by("pk").values_list("pk", flat=True))
    check(
        not Allocation.objects.filter(document=source).exists()
        and not Allocation.objects.filter(position__in=positions).exists()
        and not Document.objects.filter(source=source).exclude(kind="correct").exists(),
        "Review dependent fixes, settlements or returns before correction.",
    )
    before = {}
    after = {}
    if row.get("correct_day"):
        from .services import dated

        effective = dated(row["correct_day"])
        cutoff = Document.objects.filter(
            workspace=doc.workspace, kind="cutover"
        ).first()
        check(
            source.kind in ("purchase", "sale")
            and not source.source_id
            and (not cutoff or cutoff.day <= effective),
            "Choose a direct trade on or after opening.",
        )
        changes = StockChange.objects.filter(document=source)
        for event in changes.select_related("stock"):
            check(
                event.day == source.day
                and event.action in ("receipt", "issue")
                and not event.stock.pending_id,
                "Separate custody dates need review.",
            )
            stock = Stock.objects.select_for_update().get(pk=event.stock_id)
            history = StockChange.objects.filter(stock=stock)
            check(
                not history.filter(pk__gt=event.pk).exists()
                and not history.exclude(document=source)
                .filter(day__gt=effective)
                .exists(),
                "The revised day conflicts with other use of this stock.",
            )
            stock.day = effective
            stock.version += 1
            stock.save(update_fields=["day", "version"])
            event.after = snapshot(stock)
            event.day = effective
            event.save(update_fields=["day", "after"])
        before = {"day": str(source.day)}
        after = {"day": str(effective)}
        source.day = effective
        source.save(update_fields=["day"])
    elif row.get("stock"):
        s = locked(doc, row)
        check(
            s.origin_id == source.pk
            and not StockChange.objects.filter(stock=s)
            .exclude(document=source)
            .exclude(document__kind="correct")
            .exists(),
            "Review later stock use before correcting the source.",
        )
        line = TradeLine.objects.filter(document=source, stock=s).first()
        before = snapshot(s)
        values = {
            k: row[k]
            for k in ("description", "tag", "certificate", "category", "assay")
            if row.get(k)
        }
        if any(row.get(k) for k in ("pieces", "net", "purity", "gross", "deduction")):
            check(
                not line
                or (line.method == "direct" and not line.terms["charges"])
                and s.group != "old",
                "Weight affects saved pricing. Review commercial terms first.",
            )
            measurements = {**before, **row, "tracking": s.tracking}
            if (
                (row.get("gross") or row.get("deduction"))
                and not row.get("net")
                and measurements.get("deduction") is not None
            ):
                measurements.pop("net", None)
            values.update(measure(measurements))
        change(doc, s, "correct", **values)
        after = snapshot(s)
        if line:
            line.measurement = after
            line.save(update_fields=["measurement"])
    elif row.get("position"):
        p = positions.get(pk=row["position"])
        check(
            source.kind in ("detail", "residual", "advance")
            or (
                p.line_id
                and p.line.method == "direct"
                and not p.line.terms["charges"]
                and not p.line.stock.pending_id
                and not StockChange.objects.filter(stock=p.line.stock)
                .exclude(document=source)
                .exists()
            ),
            "Only unused opening or simple agreed amounts can be corrected here.",
        )
        original = source.evidence.get("originals", {}).get(p.unit)
        if not original and source.evidence.get("unit") == p.unit:
            original = source.evidence.get("original")
        if source.kind == "detail" and original:
            check(
                amount(row["qty"], p.unit) <= amount(original, p.unit),
                "Outstanding exceeds the original bill.",
            )
        before = {"amount": str(p.original), "unit": p.unit, "direction": p.side}
        p.original = p.remaining = amount(row["qty"], p.unit)
        p.save()
        after = {"amount": str(p.original), "unit": p.unit, "direction": p.side}
        if p.line_id:
            line = p.line
            line.money = p.original
            line.terms["base"] = str(p.original)
            line.terms["adjustment"] = "0"
            line.save()
    else:
        check(row.get("reference"), "Enter the corrected reference.")
        before = {"reference": source.reference}
        if source.kind in ("purchase", "sale", "detail", "bill"):
            from .services import unique_reference

            unique_reference(
                doc.workspace, source.party, source.side, row["reference"], source.pk
            )
        source.reference = row["reference"]
        source.save(update_fields=["reference"])
        after = {"reference": source.reference}
    doc.evidence = dict(before=before, after=after, note=row.get("note", ""))
    doc.save(update_fields=["evidence"])


def exceptional(doc, row):
    if doc.kind == "return":
        returned(doc, row)
    elif doc.kind == "count":
        freeze(doc, row)
    elif doc.kind in ("observe", "resolve"):
        count(doc, row)
    elif doc.kind == "correct":
        correct(doc, row)
    else:
        check(False, "Choose a supported action.")
