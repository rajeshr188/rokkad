"""Weights in grams, fineness in parts per thousand and commercial touch in percent."""

from decimal import Decimal as D, InvalidOperation, ROUND_HALF_UP, localcontext
from django.core.exceptions import ValidationError


def check(ok, message):
    if not ok:
        raise ValidationError(message)


def number(
    raw, label="Quantity", *, places=6, optional=False, zero=False, signed=False
):
    if optional and raw in (None, ""):
        return None
    try:
        if (
            isinstance(raw, (float, bool))
            or len(str(raw)) > 60
            or ("e" in str(raw).lower() and not isinstance(raw, D))
        ):
            raise ValueError
        value = D(str(raw))
        if (
            not value.is_finite()
            or abs(value) >= 10**16
            or value.as_tuple().exponent < -32
            or value != value.quantize(D(1).scaleb(-places))
        ):
            raise ValueError
    except ValueError, InvalidOperation:
        raise ValidationError(f"{label} needs a decimal with at most {places} places.")
    check(
        signed or value > 0 or (zero and value == 0),
        f"Check the sign or zero value of {label}.",
    )
    return value


def money(value):
    return number(
        value.quantize(D(".01"), rounding=ROUND_HALF_UP),
        "INR",
        places=2,
        zero=True,
        signed=True,
    )


def measure(row):
    mode = row.get("tracking", "article")
    check(mode in ("article", "weight", "lot"), "Choose article, lot or weight.")
    pieces = number(
        row.get("pieces", 1 if mode == "article" else None),
        "Pieces",
        places=0,
        optional=mode == "weight",
    )
    check(
        (mode != "article" or pieces == 1)
        and (mode != "weight" or pieces is None)
        and (not pieces or pieces < 2**31),
        "Use one piece per article and grams only for weight stock.",
    )
    gross, deduction, net, purity = [
        number(row.get(k), k, optional=True, zero=k == "deduction")
        for k in ("gross", "deduction", "net", "purity")
    ]
    if deduction is not None:
        check(
            gross and gross > deduction and net in (None, gross - deduction),
            "Check gross less non-metal weight against net.",
        )
        net = gross - deduction
    check(not (gross and net and gross < net), "Net cannot exceed gross.")
    check(not purity or purity <= 1000, "Physical fineness cannot exceed 1000.")
    check(mode != "weight" or net, "Weight stock needs net grams.")
    return dict(
        tracking=mode,
        pieces=int(pieces) if pieces else None,
        gross=gross,
        deduction=deduction,
        net=net,
        purity=purity,
    )


def quote(row, grade=False):
    rate = number(row.get("rate"), "Quoted INR")
    grams = number(row.get("per"), "Quoted grams")
    basis = row.get("basis")
    check(
        basis in (("grade",) if grade else ("fine", "convert")),
        "Select the agreed quote basis.",
    )
    fineness = number(row.get("grade"), "Quote grade", optional=basis == "fine")
    check(
        (basis == "fine" and fineness is None)
        or (basis != "fine" and fineness <= 1000),
        "Use an explicit conversion for non-pure quotes.",
    )
    return dict(
        rate=str(rate),
        per=str(grams),
        basis=basis,
        grade=str(fineness) if fineness else None,
    )


def value(weight, q):
    with localcontext() as ctx:
        ctx.prec = 64
        divisor = D(q["per"])
        if q["basis"] == "convert":
            divisor *= D(q["grade"]) / 1000
        return money(weight * D(q["rate"]) / divisor)


def price(s, row):
    with localcontext() as ctx:
        ctx.prec = 64
        method = row.get("method", "direct")
        terms = {"method": method, "metal": s.metal}
        unfixed = D(0)
        amount = D(0)
        chargeable = None
        if method == "direct":
            amount = number(row.get("amount"), "Agreed INR", places=2)
        else:
            check(
                s.net and method in ("touch", "grade"),
                "Weight pricing needs known net grams and a method.",
            )
            if method == "touch":
                touch = number(
                    (
                        row.get("touch")
                        if row.get("touch") not in (None, "")
                        else s.purity / 10 if s.purity else None
                    ),
                    "Touch %",
                )
                terms["touch_from_fineness"] = row.get("touch") in (None, "")
                terms["touch"] = str(touch)
                chargeable = s.net * touch / 100
            else:
                va = number(row.get("va", 0), "VA %", zero=True)
                terms["va"] = str(va)
                chargeable = s.net * (1 + va / 100)
            terms["chargeable"] = format(chargeable.normalize(), "f")
            if row.get("unfixed"):
                check(
                    method == "touch" and not row.get("rate"),
                    "Use unfixed touch without a fixed rate.",
                )
                unfixed = number(chargeable, places=15)
            else:
                terms["quote"] = quote(row, method == "grade")
                amount = value(chargeable, terms["quote"])
        check(method == "touch" or not row.get("unfixed"), "Only touch can be unfixed.")
        check(
            not (method != "grade" and row.get("va"))
            and not (method != "touch" and row.get("touch")),
            "Use just the selected price method.",
        )
        if s.group == "old" and row.get("old_purchase"):
            check(
                s.gross
                and s.deduction is not None
                and s.purity
                and not unfixed
                and (
                    (method == "touch" and touch == s.purity / 10)
                    or (
                        method == "grade"
                        and va == 0
                        and D(terms["quote"]["grade"]) == s.purity
                    )
                ),
                "Old gold requires gross, explicit stone deduction, assay and its agreed grade or fine valuation.",
            )
        terms["base"] = str(amount)
        terms["charges"] = []
        used = set()
        for charge in row.get("charges", []):
            label = charge["label"].strip().lower()
            check(
                label in ("hallmark", "stone", "making", "other") and label not in used,
                "Use a distinct charge once.",
            )
            check(
                label != "making" or method == "direct" or charge.get("additional"),
                "Confirm making is additional to touch or VA.",
            )
            used.add(label)
            basis = charge["basis"]
            factor = {
                "fixed": 1,
                "piece": s.pieces,
                "net": s.net,
                "chargeable": chargeable,
                "percent": D(terms["base"]) / 100,
            }.get(basis)
            check(factor, "The selected charge basis is unknown.")
            rate = number(charge["rate"], "Charge")
            extra = money(rate * factor)
            terms["charges"].append(
                dict(
                    label=label,
                    basis=basis,
                    rate=str(rate),
                    factor=str(factor),
                    additional=bool(charge.get("additional")),
                    amount=str(extra),
                )
            )
            amount += extra
        adjustment = number(
            row.get("adjustment", 0), "Adjustment", places=2, signed=True
        )
        terms["adjustment"] = str(adjustment)
        amount = money(amount + adjustment)
        check(
            amount >= 0 and (amount or unfixed),
            "Check the agreed total after adjustment.",
        )
        return dict(method=method, terms=terms, money=amount, unfixed=unfixed)
