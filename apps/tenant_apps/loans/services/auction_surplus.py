"""Retain actual follow-up evidence for a completed current-state auction."""

from datetime import date, timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.domain import PawnLoanEventKind

from .pawn_auctions import (
    PawnAuctionError,
    _audit,
    _locked_auction,
    _require_administrator,
    _sale_amount,
)

SURPLUS_ACTIONS = {
    "NOTICE_POSTED": "Surplus notice posted",
    "MONEY_ORDER_SENT": "Money order sent to borrower",
    "MONEY_ORDER_PAID": "Money order paid to borrower",
    "MONEY_ORDER_RETURNED": "Money order returned undelivered",
    "DEMAND_RECEIVED": "Payment demanded",
    "CLAIM_PAID": "Payment to pawn-ticket holder",
    "DEPOSITED": "Unclaimed surplus deposited with State Government",
    "AUTHORITY_NOTIFIED": "Licensing authority informed of deposit",
}

AMOUNT_ACTIONS = {
    "MONEY_ORDER_SENT",
    "MONEY_ORDER_PAID",
    "MONEY_ORDER_RETURNED",
    "CLAIM_PAID",
    "DEPOSITED",
}


def auction_surplus_position(auction):
    sale = auction.current_state_sale or {}
    amount = Decimal(sale.get("surplus", "0"))
    if auction.state != "COMPLETED" or not amount:
        return None
    sale_date = date.fromisoformat(sale["effective_date"])
    rows = auction.loan.change_log.filter(
        event_kind=PawnLoanEventKind.AUCTION_SURPLUS_RECORDED.value,
        metadata__auction_id=auction.pk,
    )
    events = {row.metadata["action"]: row for row in rows}
    settled = bool(events.keys() & {"MONEY_ORDER_PAID", "CLAIM_PAID", "DEPOSITED"})
    return {
        "amount": amount,
        "outstanding": Decimal("0.00") if settled else amount,
        "sale_date": sale_date,
        "money_order_due_on": sale_date + timedelta(days=30),
        "demand_through": sale_date + relativedelta(months=6),
        "events": events,
        "history": [
            {
                **row.metadata,
                "label": SURPLUS_ACTIONS[action],
                "date": date.fromisoformat(row.metadata["occurred_on"]),
            }
            for action, row in events.items()
        ],
    }


def allowed_surplus_actions(position, *, as_of_date):
    events = position["events"]
    choices = []
    if "NOTICE_POSTED" not in events:
        choices.append("NOTICE_POSTED")
    if "DEPOSITED" in events and "AUTHORITY_NOTIFIED" not in events:
        choices.append("AUTHORITY_NOTIFIED")
    if not position["outstanding"]:
        return choices
    sent = "MONEY_ORDER_SENT" in events
    returned = "MONEY_ORDER_RETURNED" in events
    demand = "DEMAND_RECEIVED" in events
    if not sent:
        choices.append("MONEY_ORDER_SENT")
    elif not returned:
        choices.extend(("MONEY_ORDER_PAID", "MONEY_ORDER_RETURNED"))
    if not demand:
        choices.append("DEMAND_RECEIVED")
    if demand and returned:
        choices.append("CLAIM_PAID")
    if (
        as_of_date > position["demand_through"]
        and not demand
        and (not sent or returned)
    ):
        choices.append("DEPOSITED")
    return choices


@transaction.atomic
def record_auction_surplus(
    auction_id,
    *,
    action,
    occurred_on,
    reference,
    amount=None,
    recipient="",
    no_demand_confirmed=False,
    actor,
):
    auction = _locked_auction(auction_id)
    _require_administrator(actor, auction.workspace)
    position = auction_surplus_position(auction)
    if position is None:
        raise PawnAuctionError("This auction has no recorded surplus.")
    if action not in SURPLUS_ACTIONS:
        raise PawnAuctionError("Choose a surplus outcome to record.")
    if (
        type(occurred_on) is not date
        or not position["sale_date"] <= occurred_on <= timezone.localdate()
    ):
        raise PawnAuctionError("Enter an actual date between the sale date and today.")
    reference = str(reference or "").strip()
    if not reference or len(reference) > 255:
        raise PawnAuctionError("Enter the evidence reference, up to 255 characters.")
    recipient = str(recipient or "").strip()
    if action in {"DEMAND_RECEIVED", "CLAIM_PAID"}:
        if not recipient or len(recipient) > 255:
            raise PawnAuctionError("Enter the verified pawn-ticket holder’s name.")
    elif recipient:
        raise PawnAuctionError(
            "Enter a pawn-ticket holder only for a demand or their payment."
        )
    if action in AMOUNT_ACTIONS:
        if _sale_amount(amount, "Actual amount") != position["amount"]:
            raise PawnAuctionError("The actual amount must match the recorded surplus.")
        amount = str(position["amount"])
    elif amount is not None:
        raise PawnAuctionError("Leave the amount blank for this evidence step.")
    details = {
        "action": action,
        "occurred_on": occurred_on.isoformat(),
        "reference": reference,
        "amount": amount,
        "recipient": recipient,
    }
    if action == "DEPOSITED":
        if no_demand_confirmed is not True:
            raise PawnAuctionError(
                "Confirm the surplus is unpaid and no timely demand was received."
            )
        details["no_demand_confirmed"] = True
    events = position["events"]
    if existing := events.get(action):
        if any(existing.metadata[key] != value for key, value in details.items()):
            raise PawnAuctionError("This outcome already has recorded evidence.")
        return existing
    if action == "DEPOSITED":
        if occurred_on <= position["demand_through"]:
            raise PawnAuctionError(
                "The full six-month demand period must elapse before deposit."
            )
        if "DEMAND_RECEIVED" in events:
            raise PawnAuctionError("A recorded demand blocks unclaimed deposit.")
    if action == "DEMAND_RECEIVED" and occurred_on > position["demand_through"]:
        raise PawnAuctionError(
            "This demand falls after the six-month period. Review it separately."
        )
    if action not in allowed_surplus_actions(position, as_of_date=occurred_on):
        raise PawnAuctionError(
            "Record the preceding evidence or resolve the existing surplus outcome first."
        )
    if (
        action == "CLAIM_PAID"
        and recipient != events["DEMAND_RECEIVED"].metadata["recipient"]
    ):
        raise PawnAuctionError(
            "The recipient must match the recorded pawn-ticket holder."
        )
    predecessors = {
        "MONEY_ORDER_PAID": ("MONEY_ORDER_SENT",),
        "MONEY_ORDER_RETURNED": ("MONEY_ORDER_SENT",),
        "CLAIM_PAID": ("MONEY_ORDER_RETURNED", "DEMAND_RECEIVED"),
        "DEPOSITED": ("MONEY_ORDER_RETURNED",),
        "AUTHORITY_NOTIFIED": ("DEPOSITED",),
    }
    if any(
        occurred_on < date.fromisoformat(events[key].metadata["occurred_on"])
        for key in predecessors.get(action, ())
        if key in events
    ):
        raise PawnAuctionError(
            "The recorded date cannot precede the evidence for the earlier step."
        )
    return _audit(
        auction,
        PawnLoanEventKind.AUCTION_SURPLUS_RECORDED,
        actor,
        metadata=details,
    )
