"""Owner-only, borrower-scoped dialog. Only a deliberate POST starts a handover."""

import hashlib
import uuid
from datetime import timedelta

from django import forms
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connection, transaction
from django.db.models import F, Func, Q, Value
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.tenant_apps.loans.models import PawnLoan
from apps.tenant_apps.loans.selectors.borrower_maturity import summarize
from .access import party_action_required
from .models import Communication, Party, PartyContactMethod
from .services import communications as comm


class OutcomeForm(forms.Form):
    follow_up = forms.DateField(required=False, input_formats=["%Y-%m-%d"])
    note = forms.CharField(required=False, max_length=300)

    def clean_follow_up(self):
        day = self.cleaned_data["follow_up"]
        if day and day < timezone.localdate():
            raise ValidationError("Choose today or a future date.")
        return day


def owner(request):
    return (
        request.user.pk == request.workspace.owner_id
        and request.party_workspace_access.can("data.view")
    )


def history(party):
    return Communication.objects.filter(workspace_id=party.workspace_id, party=party)


def timeline(party):
    events = list(history(party).select_related("actor", "loan"))
    for event in events:
        event.label = comm.OUTCOMES[event.outcome]
        event.medium = comm.CHANNELS[event.channel]
        event.topic = comm.PURPOSES.get(event.purpose)
    return events


def _digits(field):
    return Func(
        F(field), Value("[^0-9]"), Value(""), Value("g"), function="regexp_replace"
    )


def _context(request, party, lock):
    data = request.POST if request.method == "POST" else request.GET
    workspace = request.workspace
    events = history(party)
    task = events.filter(outcome__in=["schedule", "done"]).first()
    recent = events.filter(outcome__in=comm.REACHED).first()
    pending = events.filter(outcome="pending", resolution__isnull=True).first()
    mode = data.get("mode", "wa")
    if mode not in comm.METHODS:
        mode = "wa"
    numbers = comm.phones(party, lock)
    selected = data.get("contact", next(iter(numbers), ""))
    contact, phone = numbers.get(selected, (None, ""))
    key = comm.number_key(workspace, phone) if phone else ""
    if key and lock:
        # Serialize concurrent starts even for different parties sharing a phone.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [int(key[:15], 16)])
    shared = False
    other = None
    if key:
        others = Communication.objects.filter(
            workspace=workspace, number_key=key
        ).exclude(party=party)
        other = others.filter(
            Q(outcome="pending", resolution__isnull=True)
            | Q(
                outcome__in=comm.REACHED,
                recorded_at__gte=timezone.now() - timedelta(days=3),
            )
        ).first()
        shared = bool(
            other
            or PartyContactMethod.objects.filter(
                workspace=workspace, contact_type__in=["PHONE", "MOBILE", "WHATSAPP"]
            )
            .exclude(party=party)
            .alias(digits=_digits("value"))
            .filter(digits__endswith=phone[-10:])
            .exists()
            or Party.objects.filter(workspace=workspace)
            .exclude(pk=party.pk)
            .alias(digits=_digits("primary_phone"))
            .filter(digits__endswith=phone[-10:])
            .exists()
        )
    allowed = bool(key and comm.granted(contact, phone, key))
    loans = PawnLoan.objects.filter(
        workspace=workspace, borrower=party, state="ACTIVE"
    ).order_by("-loan_date", "-pk")
    if lock:
        loans = loans.select_for_update()
    loans = {str(loan.pk): loan for loan in loans}
    loan = loans.get(data.get("loan", next(iter(loans), "") if len(loans) == 1 else ""))
    if not loans and "mode" not in data:
        mode = "record"
    summary = summarize(loans.values()).get(party.pk)
    purpose = data.get("purpose", "summary")
    if purpose not in ("due", "status"):
        purpose = "summary"
    lang = "ta" if data.get("language") == "ta" else "en"
    draft = problem = ""
    if mode == "wa":
        if not loans or party.status != "ACTIVE":
            problem = "Messaging requires an active borrower with an active loan."
        elif shared and purpose == "status":
            problem = "Financial details cannot be shared on a shared number."
        else:
            try:
                draft = comm.message(
                    workspace, loan, purpose, lang, summary=summary, loans=loans
                )
            except ValidationError as exc:
                problem = exc.messages[0]
    last_attempt = events.filter(outcome__in=(*comm.REACHED, "missed")).first()
    warn = bool(
        last_attempt and last_attempt.recorded_at >= timezone.now() - timedelta(days=1)
    )
    warn = warn or bool(
        other and other.recorded_at >= timezone.now() - timedelta(days=1)
    )
    state = [
        workspace.pk,
        request.user.pk,
        party.pk,
        events.values_list("pk", flat=True).first(),
        mode,
        selected,
        contact.phone_revision if contact else None,
        key,
        allowed,
        shared,
        other.pk if other else None,
        loan.pk if loan else None,
        purpose,
        lang,
        draft,
        problem,
        warn,
    ]
    digest = hashlib.sha256(repr(state).encode()).hexdigest()
    token = signing.dumps([str(uuid.uuid4()), digest], salt="communication")
    choices = comm.CALL if pending and pending.channel == "call" else ("sent", "cancel")
    return dict(
        party=party,
        methods=comm.METHODS,
        mode=mode,
        numbers=numbers,
        selected=selected,
        phone=phone,
        contact=contact,
        key=key,
        shared=shared,
        other=other,
        allowed=allowed,
        loans=loans,
        loan=loan,
        summary=summary,
        purposes={k: v for k, v in comm.PURPOSES.items() if k != "review"},
        purpose=purpose,
        language=lang,
        draft=draft,
        problem=problem,
        task=task,
        recent=recent,
        recent_label=comm.OUTCOMES[recent.outcome] if recent else "",
        recent_channel=comm.CHANNELS[recent.channel] if recent else "",
        pending=pending,
        warn=warn,
        last_attempt=last_attempt,
        missed_recently=last_attempt
        and last_attempt.outcome == "missed"
        and last_attempt.recorded_at >= timezone.now() - timedelta(days=3),
        token=token,
        digest=digest,
        today=timezone.localdate(),
        outcomes={k: comm.OUTCOMES[k] for k in choices},
        manual={k: comm.OUTCOMES[k] for k in comm.CALL[:-1]},
    )


def _save(request, c):
    data = request.POST
    try:
        uid, digest = signing.loads(
            data.get("token", ""), salt="communication", max_age=900
        )
    except signing.BadSignature:
        raise ValidationError("This preview expired. Review it again.")
    if (
        digest != c["digest"]
        or Communication.objects.filter(
            workspace=request.workspace, request_id=uid
        ).exists()
    ):
        raise ValidationError(
            "Contact details or history changed. Review before continuing."
        )
    action = data.get("action")
    common = dict(workspace=request.workspace, party=c["party"], actor=request.user)

    def add(**values):
        return Communication.objects.create(**common, request_id=uid, **values)

    target = dict(
        contact=c["contact"],
        phone_revision=getattr(c["contact"], "phone_revision", None),
        number_key=c["key"],
    )
    if action in ("grant", "withdraw", "start"):
        if action == "start" and c["party"].status != "ACTIVE":
            raise ValidationError("Contact is available only for active borrowers.")
        if not c["phone"] or c["mode"] == "record":
            raise ValidationError("Choose a saved phone number.")
        if action != "start":
            if c["mode"] != "wa" or (action == "grant" and not data.get("permission")):
                raise ValidationError("Confirm the customer’s permission first.")
            add(channel="wa", outcome=action, version="updates-v1", **target)
            return {"permission_saved": True}
        if c["pending"] or (c["other"] and c["other"].outcome == "pending"):
            raise ValidationError(
                "Resolve the previous handover for this number first."
            )
        if (c["warn"] or c["shared"]) and not data.get("confirm"):
            raise ValidationError("Review the contact warning before continuing.")
        wa = c["mode"] == "wa"
        if wa and (not c["allowed"] or not c["draft"] or not data.get("recipient")):
            raise ValidationError("Check permission, the recipient and the preview.")
        add(
            channel=c["mode"],
            outcome="pending",
            loan=(
                None
                if wa and c["purpose"] == "summary" and len(c["loans"]) > 1
                else c["loan"]
            ),
            purpose=c["purpose"] if wa else "",
            language=c["language"] if wa else "",
            version="v2" if wa else "",
            **target,
        )
        return {"launch": comm.handover_url(c["mode"], c["phone"], c["draft"])}
    form = OutcomeForm(data)
    if not form.is_valid():
        raise ValidationError(list(form.errors.values())[0][0])
    date = form.cleaned_data["follow_up"]
    if action == "schedule" and data.get("days") in ("1", "3", "7"):
        date = timezone.localdate() + timedelta(days=int(data["days"]))
    note = form.cleaned_data["note"]
    if action == "done" and c["task"] and c["task"].follow_up:
        add(channel="task", outcome="done")
    elif action == "schedule" and date:
        add(channel="task", outcome="schedule", follow_up=date)
    else:
        outcome = data.get("outcome")
        pending = c["pending"]
        if action == "resolve" and pending and outcome in c["outcomes"]:
            add(
                channel=pending.channel,
                outcome=outcome,
                resolves=pending,
                loan=pending.loan,
                note=note,
                purpose=pending.purpose,
                language=pending.language,
                version=pending.version,
                contact=pending.contact,
                phone_revision=pending.phone_revision,
                number_key=pending.number_key,
            )
        elif (
            action == "record"
            and c["mode"] == "record"
            and outcome in c["manual"]
            and data.get("channel") in ("call", "visit")
        ):
            if data["channel"] == "visit" and outcome == "missed":
                raise ValidationError(
                    "Choose an outcome for an in-person conversation."
                )
            add(
                channel=data["channel"],
                outcome=outcome,
                note=note,
                loan=c["loan"],
                **(target if data["channel"] == "call" else {}),
            )
        else:
            raise ValidationError("Choose a valid outcome or follow-up date.")
        if date:
            Communication.objects.create(
                **common,
                request_id=uuid.uuid4(),
                channel="task",
                outcome="schedule",
                follow_up=date,
            )
    return {
        "saved": True,
        "result_label": (
            comm.OUTCOMES.get(data.get("outcome"))
            if action in ("record", "resolve")
            else "Follow-up updated"
        ),
    }


@never_cache
@require_http_methods(["GET", "POST"])
@party_action_required("view")
@transaction.atomic
def conversation(request, pk):
    if not owner(request):
        raise PermissionDenied
    post = request.method == "POST"
    parties = Party.objects.filter(workspace=request.workspace)
    party = get_object_or_404(parties.select_for_update() if post else parties, pk=pk)
    context = _context(request, party, post)
    if post:
        request.party_workspace_access.require("data.edit")
        try:
            result = _save(request, context)
        except ValidationError as exc:
            result = {"error": exc.messages[0]}
        context = _context(request, party, False)
        context.update(result)
    fragment = request.headers.get("HX-Target") == "contact-body"
    response = render(
        request,
        "party/_conversation.html" if fragment else "party/conversation.html",
        context,
    )
    response["X-Rokkad-Fragment"] = "contact-body"
    response["Referrer-Policy"] = "no-referrer"
    return response
