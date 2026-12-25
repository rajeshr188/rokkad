"""Owner-assisted contact only. Never enqueue, post or certify delivery."""

import re
from datetime import timedelta
from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.db.models import OuterRef, Q, Subquery
from django.utils import timezone
from django.utils.crypto import salted_hmac

from apps.tenant_apps.loans.models import PawnLoanCurrentBalance
from apps.tenant_apps.loans.selectors.balances import get_pawn_loan_balance
from apps.tenant_apps.loans.selectors.current_position import (
    position_from_accepted_balance,
)
from helpers.phone_numbers import normalize_phone
from ..models import Communication, PartyContactConsent

OUTCOMES = {
    "pending": "Handover started",
    "sent": "Sent · owner confirmed",
    "cancel": "Not sent",
    "not_called": "Not called",
    "spoke": "Spoke to customer",
    "visit": "Customer will visit",
    "callback": "Call again later",
    "missed": "No response",
    "grant": "Routine updates authorised",
    "withdraw": "Routine updates withdrawn",
    "schedule": "Follow-up scheduled",
    "done": "Follow-up completed",
}
REACHED = ("sent", "spoke", "visit", "callback")
PURPOSES = {
    "review": "Loan review reminder",
    "summary": "Loan account update",
    "due": "Upcoming due date",
    "status": "Requested loan status",
}
METHODS = {"wa": "WhatsApp", "call": "Call borrower", "record": "Record conversation"}
CHANNELS = {
    "wa": "WhatsApp",
    "call": "Phone",
    "visit": "In person",
    "task": "Follow-up",
}
CALL = ("spoke", "visit", "callback", "missed", "not_called")


def directory(parties, workspace, key):
    events = Communication.objects.filter(workspace=workspace, party_id=OuterRef("pk"))
    parties = parties.annotate(
        last_contact=Subquery(
            events.filter(outcome__in=REACHED).values("recorded_at")[:1]
        ),
        next_contact=Subquery(
            events.filter(outcome__in=("schedule", "done")).values("follow_up")[:1]
        ),
    )
    if key == "due":
        return parties.filter(next_contact__lte=timezone.localdate())
    if key == "never":
        return parties.filter(last_contact__isnull=True)
    if key == "quiet":
        return parties.filter(
            Q(last_contact__isnull=True)
            | Q(last_contact__lte=timezone.now() - timedelta(days=30))
        )
    return parties


def number_key(workspace, phone):
    return salted_hmac(
        "borrower-contact-v1", f"{workspace.pk}:{phone}", algorithm="sha256"
    ).hexdigest()


def phones(party, lock=False):
    rows = party.contact_methods.filter(
        workspace=party.workspace, contact_type__in=["PHONE", "MOBILE", "WHATSAPP"]
    ).order_by("-is_primary", "pk")
    result = {}
    for contact in rows.select_for_update() if lock else rows:
        try:
            phone = normalize_phone(contact.value)
        except ValidationError:
            continue
        if phone:
            result[str(contact.pk)] = (contact, phone)
    return result


def granted(contact, phone, key):
    choice = Communication.objects.filter(
        workspace_id=contact.workspace_id,
        number_key=key,
        contact=contact,
        party_id=contact.party_id,
        phone_revision=contact.phone_revision,
        outcome__in=["grant", "withdraw"],
    ).first()
    if not choice or choice.outcome != "grant":
        return False
    return not (
        Communication.objects.filter(
            workspace_id=contact.workspace_id,
            number_key=key,
            outcome="withdraw",
            pk__gt=choice.pk,
        ).exists()
        or PartyContactConsent.objects.filter(
            workspace_id=contact.workspace_id,
            phone=phone,
            channel="WHATSAPP",
            source="customer_whatsapp",
            granted=False,
            recorded_at__gte=choice.recorded_at,
        ).exists()
    )


def account_update(summary, loans, ta):
    today = timezone.localdate().strftime("%d/%m/%Y")
    if summary.active == 1 and not summary.unknown:
        ref = masked_reference(next(iter(loans.values())))
        if summary.overdue:
            return (
                f"{today} நிலவரப்படி உங்கள் கடன் {ref} முதிர்வு தேதியைக் கடந்துள்ளது."
                if ta
                else f"As of {today}, your active loan {ref} is past its due date."
            )
        due = summary.nearest.strftime("%d/%m/%Y")
        return (
            f"உங்கள் கடன் {ref} நடப்பில் உள்ளது. முதிர்வு தேதி {due}."
            if ta
            else f"Your loan {ref} is active. Due date: {due}."
        )
    lines = [
        (
            f"{today} நிலவரப்படி உங்கள் கடன் விவரங்கள்"
            if ta
            else f"Your loan account as of {today}"
        )
    ]
    lines.append(("நடப்புக் கடன்கள்" if ta else "Active loans") + f": {summary.active}")
    if not summary.unknown:
        for n, en, tamil in [
            (summary.overdue, "Past due", "முதிர்வு தேதி கடந்தவை"),
            (
                summary.upcoming,
                "Due today or within 30 days",
                "இன்று முதல் 30 நாட்களுக்குள் முதிர்பவை",
            ),
            (summary.other, "Due later", "பின்னர் முதிர்பவை"),
        ]:
            if n:
                lines.append(f"• {tamil if ta else en}: {n}")
        if summary.nearest:
            lines.append(
                ("அடுத்த முதிர்வு தேதி" if ta else "Next due date")
                + ": "
                + summary.nearest.strftime("%d/%m/%Y")
            )
    return "\n".join(lines)


def masked_reference(loan):
    ref = str(loan.display_reference)
    return "••••" + re.sub("[^0-9]", "", ref)[-4:] if len(ref) > 4 else "••••"


def message(workspace, loan, purpose, language, *, summary=None, loans=None):
    # No free text, contact notes, risk data or full identifiers enter the draft.
    name = " ".join(workspace.name.split())
    if not name or re.search(r"interest|\brates?\b|வட்டி|விகித|[%％]", name, re.I):
        raise ValidationError("Review the business name before messaging.")
    ta = language == "ta"
    if purpose == "summary":
        body = account_update(summary, loans, ta)
        body += "\n\n" + (
            "விவரங்களுக்கு எங்களைத் தொடர்பு கொள்ளவும்."
            if ta
            else "Please contact us with any questions."
        )
    elif purpose == "review":
        body = (
            "உங்கள் கடன் விவரங்களைப் பரிசீலிக்க வசதியான நேரத்தில் எங்களைத் தொடர்பு கொள்ளவும்."
            if ta
            else "Please contact us at your convenience to review your loan details."
        )
    else:
        if not loan or loan.state != "ACTIVE":
            raise ValidationError("Choose an active loan.")
        ref = masked_reference(loan)
        today = timezone.localdate()
        current = PawnLoanCurrentBalance.accepted_for(loan)
        if not loan.loan_date or (purpose == "due" and not loan.tenure_months):
            raise ValidationError("No confirmed loan date or term available.")
        try:
            balance = current or get_pawn_loan_balance(loan, as_of_date=today)
            if purpose == "due":
                due = (
                    position_from_accepted_balance(
                        current, as_of_date=today
                    ).maturity_date
                    if current
                    else balance.due_date
                )
        except (ValidationError, ValueError):
            raise ValidationError(
                "Loan details are unavailable. Check the loan before continuing."
            )
        if purpose == "due":
            if not due or due <= today:
                raise ValidationError("A confirmed future due date is required.")
            date = due.strftime("%d/%m/%Y")
            body = (
                f"உங்கள் கடன் {ref} தவணை தேதி {date}. விவரங்களுக்கு எங்களைத் தொடர்பு கொள்ளவும்."
                if ta
                else f"The due date for your loan {ref} is {date}. Please contact us with any questions."
            )
        else:
            if current and current.position_date > today:
                raise ValidationError("The recorded balance is not current.")
            date = loan.loan_date.strftime("%d/%m/%Y")
            value = f"₹{balance.principal_outstanding:,.2f}"
            body = (
                f"நீங்கள் கேட்ட கடன் விவரங்கள்\nகடன் எண் {ref}\nதேதி {date}\nமீதமுள்ள அசல் {value}\nநிலை: நடப்பில் உள்ளது"
                if ta
                else f"As requested, your loan {ref} is active.\nLoan date: {date}\nPrincipal remaining: {value}"
            )
    if workspace.business_phone:
        try:
            number = normalize_phone(workspace.business_phone)
        except ValidationError:
            number = ""
        if number:
            name += "\n" + number
    return ("வணக்கம்," if ta else "Dear Customer,") + "\n\n" + body + "\n\n" + name


def handover_url(channel, phone, body):
    return (
        "tel:" + phone
        if channel == "call"
        else "https://wa.me/" + phone[1:] + "?text=" + quote(body, safe="")
    )
