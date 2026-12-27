"""A submitted counter action owns its dependent facts and retry identity."""

import hashlib
import json
from datetime import date
from decimal import localcontext
from uuid import UUID
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db import connection, transaction
from django.utils import timezone
from apps.orgs.access import resolve_workspace_access
from apps.subscriptions.access_policy import workspace_activity
from apps.subscriptions import entitlements
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.party.models import Party
from .models import Document, Stock, TradeLine, Position
from .pricing import check, price
from .stock import change, locked, new, take, portion, snapshot
from .balances import add, child, fix_rate, settle, offset

SIDES = {
    "purchase": "pay",
    "sale": "receive",
    "inward": "pay",
    "outward": "receive",
    "pay": "pay",
    "receive": "receive",
}


def authorize(workspace, actor, write=False):
    if current_workspace_id() != workspace.pk or not actor.is_active:
        raise PermissionDenied
    access = resolve_workspace_access(workspace=workspace, actor=actor)
    access.require("data.view")
    entitlements.require(workspace, "jewellery.core")
    if write:
        access.require("data.create")
        if not workspace_activity(workspace).can_write:
            raise PermissionDenied
    return access


def dated(raw):
    day = date.fromisoformat(str(raw))
    check(day <= timezone.localdate(), "Use an actual date through today.")
    return day


def agreement(doc, s, row):
    line = TradeLine.objects.create(
        document=doc,
        stock=s,
        measurement=snapshot(s),
        **price(s, {**row, "old_purchase": doc.side == "pay"}),
    )
    if line.money:
        add(doc, "INR", line.money, line)
    if line.unfixed:
        add(doc, s.metal, line.unfixed, line)
    return line


def trade(doc, row):
    purchase = doc.side == "pay"
    status = row.get("status", "complete")
    check(
        status in ("complete", "pending", "unbilled", "approval"),
        "Unknown trade state.",
    )
    actual = dated(row.get("physical") or doc.day)
    if actual != doc.day:
        check(
            actual > doc.day,
            "Record earlier custody through Goods before bill, then bill the existing goods.",
        )
    if status != "complete":
        check(actual == doc.day, "Enter a separate movement only when it occurred.")
    pending = doc if status != "complete" else None
    if purchase:
        owner = {"approval": "other", "complete": "ours"}.get(
            status, row.get("owner", "unknown")
        )
        if actual > doc.day:
            s = new(doc, row, row.get("owner", "unknown"), False, doc, "await receipt")
            change(
                doc,
                s,
                "receipt",
                actual,
                owner="ours",
                here=True,
                pending=None,
                holder=None,
                place=row.get("place", ""),
            )
        else:
            s = new(
                doc,
                row,
                owner,
                status != "pending",
                pending,
                "await receipt" if status == "pending" else "receipt",
                actual,
            )
    else:
        s = take(doc, row, min(doc.day, actual))
        owner = {"approval": "ours", "complete": "other"}.get(
            status, row.get("owner", "unknown")
        )
        check(owner in ("ours", "other", "unknown"), "Check title.")
        if actual > doc.day:
            change(
                doc,
                s,
                "commit",
                owner=row.get("owner", "unknown"),
                pending=doc,
                holder=doc.party,
            )
        change(
            doc,
            s,
            "commit" if status == "pending" else "issue",
            actual,
            owner=owner,
            here=status == "pending",
            holder=doc.party,
            pending=pending,
            place=s.place if status == "pending" else "",
        )
    if status not in ("unbilled", "approval"):
        agreement(doc, s, row)


def complete(doc, row):
    s = locked(doc, row)
    source = s.pending
    check(
        source
        and source.pk == doc.source_id
        and source.party_id == doc.party_id
        and source.side == doc.side,
        "Choose the original pending record and party.",
    )
    s = portion(doc, s, row)
    purchase = doc.side == "pay"
    approval = source.kind in ("inward", "outward")
    if doc.kind == "handover":
        check(
            source.kind in ("purchase", "sale", "awaiting"),
            "Choose goods awaiting receipt or dispatch.",
        )
        here = purchase
        action = "receipt" if here else "issue"
    elif doc.kind == "send_back":
        check(approval, "Only unaccepted approval stock can be sent back.")
        here = not purchase
        action = "approval return"
    else:
        check(
            approval or source.kind == "unbilled", "Select approval or unbilled goods."
        )
        here = purchase
        action = "title"
    change(
        doc,
        s,
        action,
        here=here,
        owner="ours" if here else "other",
        holder=None if here else doc.party,
        pending=None,
        place=row.get("place", s.place) if here else "",
    )
    if doc.kind == "bill":
        agreement(doc, s, row)


def perform(doc, data):
    kind = doc.kind
    rows = data.get("lines") or [data]
    check(1 <= len(rows) <= 100, "Use up to 100 lines per trade.")
    if kind in (
        "purchase",
        "sale",
        "unbilled",
        "inward",
        "outward",
        "bill",
        "send_back",
        "handover",
    ):
        for row in rows:
            if kind in ("purchase", "sale"):
                check(
                    row.get("status", "complete") in ("complete", "pending"),
                    "Select a confirmed trade or start pending billing separately.",
                )
            if kind in ("bill", "send_back", "handover"):
                complete(doc, row)
            else:
                trade(
                    doc,
                    {
                        **row,
                        "status": (
                            "approval"
                            if kind in ("inward", "outward")
                            else (
                                "unbilled"
                                if kind == "unbilled"
                                else row.get("status", "complete")
                            )
                        ),
                    },
                )
        if data.get("exchange"):
            check(
                kind == "sale"
                and Position.objects.filter(document=doc, unit="INR").exists(),
                "Exchange needs a fixed sale.",
            )
            old = Document.objects.create(
                actor=doc.actor,
                kind="purchase",
                source=doc,
                party=doc.party,
                name=doc.name,
                day=doc.day,
                side="pay",
                reference=data["exchange"].get("reference", ""),
            )
            trade(
                old,
                {
                    **data["exchange"],
                    "status": "complete",
                    "metal": "gold",
                    "group": "old",
                    "tracking": "weight",
                },
            )
            credit = Position.objects.get(document=old)
            for target in Position.objects.filter(document=doc, unit="INR").order_by(
                "pk"
            ):
                credit.refresh_from_db()
                if credit.remaining:
                    offset(
                        child(doc, "offset"),
                        dict(
                            credit=credit.pk,
                            target=target.pk,
                            qty=min(credit.remaining, target.remaining),
                        ),
                    )
        if data.get("tenders"):
            check(kind in ("purchase", "sale", "bill"), "Settle only confirmed terms.")
            settle(
                child(doc, doc.side),
                [dict(row, bill_id=doc.pk) for row in data["tenders"]],
            )
    elif kind in ("pay", "receive", "fix"):
        check(doc.side in ("pay", "receive"), "Choose receive or pay.")
        if kind == "fix":
            fix_rate(doc, data)
        else:
            if data.get("fix"):
                fix_rate(child(doc, "fix"), data["fix"])
            settle(doc, data["tenders"])
    elif kind == "offset":
        offset(doc, data)
    elif kind in ("place", "split"):
        s = take(doc, data)
        if kind == "split":
            check(s.pk != int(data["stock"]), "Specify a smaller measured part.")
        if data.get("place") or kind == "place":
            change(doc, s, "place", place=data.get("place", ""))
    elif kind == "cutover":
        from .opening import admit

        admit(doc, data)
    else:
        from .exceptions import exceptional

        exceptional(doc, data)


def unique_reference(w, party, side, ref, exclude=None):
    if not ref:
        return
    # The unique index protects exact duplicates. Also serialize case variants.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(4213,hashtext(lower(%s)))", [ref])
    used = Document.objects.filter(
        workspace=w,
        party=party,
        side=side,
        reference__iexact=ref,
        kind__in=["purchase", "sale", "bill", "detail"],
    )
    check(
        not used.exclude(pk=exclude).exists(),
        "Bill already recorded, including opening. Review the source.",
    )


def digest(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, default=str).encode()
    ).hexdigest()


@transaction.atomic
def record(workspace, actor, key, data):
    access = authorize(workspace, actor, True)
    with localcontext() as ctx:
        ctx.prec = 64
        try:
            return _record(workspace, actor, UUID(str(key)), data, access)
        except (
            ObjectDoesNotExist,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            ArithmeticError,
            AttributeError,
        ) as exc:
            raise ValidationError(
                "Check the required values, dates and document references."
            ) from exc


def _record(w, actor, key, data, access):
    kind = data["kind"]
    if kind in ("correct", "resolve", "cutover"):
        access.require("data.edit")
    if kind == "cutover":
        access.require("data.import")
    # Serialize repeat submissions. Opening takes an exclusive boundary lock
    # while ordinary counter actions share it and lock individual rows.
    with connection.cursor() as cursor:
        lock = (
            "pg_advisory_xact_lock"
            if kind == "cutover"
            else "pg_advisory_xact_lock_shared"
        )
        cursor.execute(f"SELECT {lock}(4211,%s)", [w.pk])
        cursor.execute("SELECT pg_advisory_xact_lock(4212,%s)", [key.int % 2147483647])
    prior = Document.objects.filter(workspace=w, key=key).first()
    if prior:
        check(
            prior.actor_id == actor.pk and prior.fingerprint == digest(data),
            "This submission was already used with different terms.",
        )
        return prior
    day = dated(data["day"])
    cutoff = Document.objects.filter(workspace=w, kind="cutover").first()
    check(
        not cutoff or (kind != "cutover" and day >= cutoff.day),
        "Review the existing opening boundary.",
    )
    for row in data.get("lines") or [data]:
        if row.get("physical"):
            check(
                not cutoff or dated(row["physical"]) >= cutoff.day,
                "Movement precedes opening.",
            )
    party = None
    side = SIDES.get(kind, data.get("side", ""))
    source = None
    if kind in (
        "bill",
        "handover",
        "send_back",
        "return",
        "correct",
        "resolve",
        "observe",
    ):
        source = (
            Document.objects.select_for_update()
            .filter(workspace=w, pk=data["source"])
            .first()
        )
        check(source and source.day <= day, "Review the source and its date.")
        party = source.party
        side = source.side
    elif kind in (*SIDES, "unbilled", "fix", "offset"):
        party = Party.objects.filter(
            workspace=w, pk=data["party"], status="ACTIVE"
        ).first()
        check(
            party and (kind == "offset" or side in ("pay", "receive")),
            "Choose an active party and direction.",
        )
    ref = data.get("reference", "").strip()
    if kind in ("purchase", "sale", "bill"):
        unique_reference(w, party, side, ref)
    doc = Document.objects.create(
        workspace=w,
        actor=actor,
        key=key,
        fingerprint=digest(data),
        day=day,
        kind=kind,
        side=side,
        source=source,
        party=party,
        name=party.display_name if party else "",
        reference=ref,
        due=date.fromisoformat(str(data["due"])) if data.get("due") else None,
    )
    # Lock selected stock in stable order, including the physical tender.
    selected = [*data.get("lines", [data]), *data.get("tenders", [])]
    stock_ids = sorted({int(r["stock"]) for r in selected if r.get("stock")})
    if stock_ids:
        check(
            len(
                list(
                    Stock.objects.select_for_update()
                    .filter(workspace=w, pk__in=stock_ids)
                    .order_by("pk")
                    .values_list("pk", flat=True)
                )
            )
            == len(stock_ids),
            "Stock unavailable.",
        )
    perform(doc, data)
    return doc
