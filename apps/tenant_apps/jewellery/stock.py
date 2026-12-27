from copy import copy
from uuid import uuid4
from .models import Stock, StockChange
from .pricing import check, measure, number


def snapshot(stock):
    fields = "description category tracking metal group pieces gross deduction net purity assay owner here place tag certificate version".split()
    data = {k: getattr(stock, k) for k in fields}
    for k in ("gross", "net", "deduction", "purity"):
        if data[k] is not None:
            data[k] = (
                format(data[k], "f").rstrip("0").rstrip(".")
                if "." in format(data[k], "f")
                else str(data[k])
            )
    data.update(
        code=str(stock.code),
        pending=str(stock.pending.key) if stock.pending_id else None,
        holder=stock.holder.party_code if stock.holder_id else None,
    )
    return data


def change(doc, s, action, day=None, **updates):
    day = day or doc.day
    check(
        not s.pk or day >= s.day,
        "Stock changed later. Check the actual date and dependencies.",
    )
    before = snapshot(s) if s.pk else None
    for key, val in updates.items():
        setattr(s, key, val)
    s.day = day
    s.version += 1
    if s.tag:
        check(
            not Stock.objects.filter(workspace=doc.workspace, tag=s.tag)
            .exclude(pk=s.pk)
            .exists(),
            "Tag already in use.",
        )
    s.save()
    StockChange.objects.create(
        document=doc, stock=s, day=day, action=action, before=before, after=snapshot(s)
    )
    return s


def prepare_stock(doc, row, owner, here, pending):
    check(owner in ("ours", "other", "unknown"), "Choose known title or unknown.")
    check(here or doc.party_id, "Identify the off-site custodian.")
    s = Stock(
        workspace=doc.workspace,
        origin=doc,
        description=row.get("description", "").strip(),
        metal=row.get("metal"),
        group=row.get("group", "finished"),
        category=row.get("category", ""),
        tag=row.get("tag", "").strip(),
        certificate=row.get("certificate", ""),
        place=row.get("place", "") if here else "",
        assay=row.get("assay", "declared") if row.get("purity") else "",
        owner=owner,
        here=here,
        holder=doc.party if not here or owner == "other" else None,
        pending=pending,
        **measure(row),
    )
    check(
        s.description
        and s.metal in ("gold", "silver")
        and s.group in ("loose", "old", "finished"),
        "Enter description, metal and stock group.",
    )
    check(s.group != "old" or s.metal == "gold", "Old gold requires gold.")
    return s


def new(doc, row, owner="ours", here=True, pending=None, action="receipt", day=None):
    return change(doc, prepare_stock(doc, row, owner, here, pending), action, day)


def locked(doc, row):
    s = (
        Stock.objects.select_for_update()
        .filter(workspace=doc.workspace, pk=row["stock"])
        .first()
    )
    check(
        s and (not row.get("version") or s.version == int(row["version"])),
        "Stock changed or unavailable. Review the stock register.",
    )
    return s


def portion(doc, s, row, day=None):
    """Detach the actual weighed subset, preserving the parent balance."""
    pcs = number(row.get("pieces"), "Issued pieces", places=0, optional=True)
    grams = number(row.get("net"), "Issued grams", optional=True)
    if pcs is None and grams is None:
        return s
    check(
        (pcs is None) == (s.pieces is None),
        "Supply the actual piece count for articles and lots.",
    )
    if pcs is not None:
        check(pcs <= s.pieces, "Too many pieces.")
    full = pcs == s.pieces if pcs else grams == s.net
    if full:
        check(
            grams is None or grams == s.net, "Full issue must match the recorded net."
        )
        return s
    check(
        s.tracking != "article"
        and (grams is None and s.net is None or grams and s.net and grams < s.net),
        "Enter actual partial net grams within the available balance.",
    )
    child = copy(s)
    child.pk = None
    child._state.adding = True
    child.code = uuid4()
    child.parent = s
    child.tag = row.get("new_tag", "")
    child.version = 0
    child.pieces = int(pcs) if pcs else None
    if pcs == 1:
        child.tracking = "article"
    child.net = grams
    balances = {
        "pieces": s.pieces - child.pieces if pcs else None,
        "net": s.net - grams if grams else None,
    }
    if s.gross:
        gross = number(row.get("issued_gross"), "Actual gross", optional=True)
        if not gross and s.net == s.gross:
            gross = grams
        check(
            gross
            and gross < s.gross
            and (not grams or grams <= gross and s.net - grams <= s.gross - gross),
            "Supply actual gross for this partial issue.",
        )
        child.gross = gross
        balances["gross"] = s.gross - gross
        if s.deduction is not None:
            child.deduction = gross - grams
            balances["deduction"] = s.deduction - child.deduction
    change(doc, s, "split", day, **balances)
    return change(doc, child, "split from lot", day)


def take(doc, row, day=None):
    s = locked(doc, row)
    check(s.available, "Stock must be owned, here and uncommitted.")
    return portion(doc, s, row, day)
