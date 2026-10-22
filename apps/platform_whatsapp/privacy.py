"""Operator-only minimisation; no provider IO, no source deletion or cap refunds."""

from datetime import timedelta
import json
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id, workspace_context
from .models import (
    Attempt,
    Contact,
    ContactEvent,
    ConsentEvent,
    Delivery,
    PrivacyAction,
    PrivacyEvent,
    PrivacyIdentity,
    Suppression,
)
from .privacy_journal import digest, JournalError
from .services import digest as phone_digest

MAINTENANCE_ROLE = "rokkad_whatsapp_privacy"


def _plain(value):
    return json.loads(json.dumps(value, cls=DjangoJSONEncoder))


def _operator(actor):
    if (
        current_workspace_id() is not None
        or not actor
        or not actor.is_active
        or not actor.is_superuser
    ):
        raise PermissionDenied("Active platform operator in global context required")
    if (
        not get_user_model()
        .objects.filter(pk=actor.pk, is_active=True, is_superuser=True)
        .exists()
    ):
        raise PermissionDenied("Operator authority changed")


def _maintenance():
    if connection.in_atomic_block or current_workspace_id() is not None:
        raise PermissionDenied(
            "Maintenance must start outside a caller transaction or Workspace context"
        )
    if (
        settings.PLATFORM_WHATSAPP_DISPATCH_ENABLED
        or settings.PLATFORM_WHATSAPP_INTENTS_ENABLED
    ):
        raise PermissionDenied("Disable outbound creation/dispatch before maintenance")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT current_user, rolsuper, rolbypassrls FROM pg_roles WHERE rolname=current_user"
        )
        role, superuser, bypass = cursor.fetchone()
        cursor.execute(
            "SELECT pg_get_userbyid(relowner) FROM pg_class WHERE oid='platform_whatsapp_delivery'::regclass"
        )
        owner = cursor.fetchone()[0]
    if role != MAINTENANCE_ROLE or superuser or bypass or owner == role:
        raise PermissionDenied(
            "Separate non-owner, restricted privacy credential required"
        )


def _isolated_recovery():
    if (
        settings.PLATFORM_WHATSAPP_INBOUND_ENABLED
        or settings.PLATFORM_WHATSAPP_ACCESS_TOKEN
    ):
        raise PermissionDenied(
            "Isolate callbacks and withhold outbound credential before recovery"
        )


def lineage():
    return str(PrivacyIdentity.objects.get(pk=1).lineage)


def _principal(user):
    return digest(
        _plain(
            {"id": user.pk, "username": user.get_username(), "joined": user.date_joined}
        )
    )


def _delivery_facts(row):
    return _plain(
        {
            field.attname: getattr(row, field.attname)
            for field in row._meta.concrete_fields
        }
    )


def _snapshot(workspace, subject, rows):
    contacts = list(Contact.objects.filter(user=subject).values())
    ids = [row.pk for row in rows]
    return digest(
        _plain(
            {
                "workspace": [
                    workspace.pk,
                    workspace.slug,
                    workspace.owner_id,
                    workspace.lifecycle_state,
                ],
                "subject": _principal(subject),
                "contacts": contacts,
                "deliveries": [_delivery_facts(row) for row in rows],
                "attempts": list(
                    Attempt.objects.filter(delivery_id__in=ids).order_by("pk").values()
                ),
                "links": list(
                    Attempt.objects.filter(delivery_id__in=ids)
                    .order_by("pk")
                    .values_list("pk", "receipt_links__receipt_id")
                ),
                "consent": list(
                    ConsentEvent.objects.filter(contact__user=subject)
                    .order_by("pk")
                    .values()
                ),
            }
        )
    )


def plan_redaction(
    *, actor, subject_id, workspace_id, delivery_ids, case_id, review_at
):
    """Read-only manifest for explicit recorded-subject deliveries, including former owners."""
    _operator(actor)
    ids = sorted(set(delivery_ids))
    if (
        not ids
        or len(ids) > 100
        or any(type(value) is not int or value < 1 for value in ids)
    ):
        raise ValidationError("Select 1-100 explicit delivery IDs")
    now = timezone.now()
    if review_at <= now:
        raise ValidationError("Retained evidence needs a future review date")
    workspace = Company.all_objects.get(pk=workspace_id)
    subject = get_user_model().objects.get(pk=subject_id)
    with workspace_context(workspace.pk):
        rows = list(Delivery.objects.filter(pk__in=ids, owner=subject).order_by("pk"))
        if [row.pk for row in rows] != ids or any(row.redacted_at for row in rows):
            raise ValidationError(
                "Exact subject/Workspace scope unavailable or already removed"
            )
        blocked = list(
            Attempt.objects.filter(
                delivery_id__in=ids, outcome__in=("claimed", "unknown")
            ).values_list("delivery_id", flat=True)
        )
        manifest = {
            "version": 1,
            "lineage": lineage(),
            "case_id": str(uuid.UUID(str(case_id))),
            "actor_id": actor.pk,
            "subject_id": subject.pk,
            "principal": _principal(subject),
            "workspace_id": workspace.pk,
            "workspace_slug": workspace.slug,
            "created_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=15)).isoformat(),
            "review_at": review_at.isoformat(),
            "snapshot": _snapshot(workspace, subject, rows),
            "rows": [
                {"id": row.pk, "immutable": digest(_delivery_facts(row))}
                for row in rows
            ],
            "blocked_delivery_ids": sorted(set(blocked)),
            "retained": [
                "source_and_consent_identity",
                "provider_ids_and_recipient_hash",
                "capacity_and_cost_evidence",
                "backups_and_provider_copies",
            ],
        }
    return manifest


def prepare_redaction(*, actor, manifest, journal, confirmed_digest):
    _operator(actor)
    _maintenance()
    if manifest["actor_id"] != actor.pk or confirmed_digest != digest(manifest):
        raise ValidationError("Reviewed manifest digest/actor required")
    if manifest["blocked_delivery_ids"]:
        raise ValidationError("Unsettled attempts require investigation")
    _check_journal(journal, manifest)
    _fresh(manifest)
    # Durable independently verified intent precedes every irreversible change.
    journal.append("prepared", manifest)
    return digest(manifest)


def _check_journal(journal, manifest=None):
    if journal.lineage != lineage() or (
        manifest and manifest["lineage"] != journal.lineage
    ):
        raise JournalError("Wrong database lineage")
    return journal.read()


def _fresh(manifest):
    if timezone.datetime.fromisoformat(manifest["expires_at"]) <= timezone.now():
        raise ValidationError("Manifest expired; review again")
    workspace = Company.all_objects.get(pk=manifest["workspace_id"])
    subject = get_user_model().objects.get(pk=manifest["subject_id"])
    with workspace_context(workspace.pk):
        rows = list(
            Delivery.objects.filter(
                pk__in=[item["id"] for item in manifest["rows"]]
            ).order_by("pk")
        )
        if _snapshot(workspace, subject, rows) != manifest["snapshot"]:
            raise ValidationError("Privacy scope changed; review again")


def cancel_redaction(*, actor, manifest, journal):
    """Serialize cancellation with apply; completed removal cannot be cancelled."""
    _operator(actor)
    _maintenance()
    marker = digest(manifest)
    with transaction.atomic(), workspace_context(manifest["workspace_id"]):
        Company.all_objects.select_for_update().get(pk=manifest["workspace_id"])
        list(Contact.objects.select_for_update().filter(user_id=manifest["subject_id"]))
        list(
            Delivery.objects.select_for_update()
            .filter(pk__in=[row["id"] for row in manifest["rows"]])
            .order_by("pk")
        )
        # Apply commits the action before publishing its journal completion.
        # Reject this terminal state before reading that two-file publication.
        if PrivacyAction.objects.filter(case_id=manifest["case_id"]).exists():
            raise ValidationError("Committed removal cannot be cancelled")
        entries = _check_journal(journal, manifest)
        if not any(
            entry["kind"] == "prepared" and entry["payload"] == manifest
            for entry in entries
        ):
            raise JournalError("No prepared decision to cancel")
        if not any(
            entry["kind"] == "cancelled" and entry["payload"] == marker
            for entry in entries
        ):
            journal.append("cancelled", marker)


def apply_redaction(*, actor, manifest, journal, recovery=False):
    _operator(actor)
    _maintenance()
    if recovery:
        _isolated_recovery()
    elif actor.pk != manifest["actor_id"]:
        raise PermissionDenied("Apply requires the reviewed operator")
    entries = _check_journal(journal, manifest)
    marker = digest(manifest)
    if not any(
        entry["kind"] == "prepared" and entry["payload"] == manifest
        for entry in entries
    ):
        raise JournalError("No independently acknowledged prepared decision")
    if any(
        entry["kind"] == "cancelled" and entry["payload"] == marker for entry in entries
    ):
        raise JournalError("Prepared decision was cancelled")
    subject = get_user_model().objects.get(pk=manifest["subject_id"])
    if _principal(subject) != manifest["principal"]:
        raise ValidationError("Subject identity changed")
    workspace_id = manifest["workspace_id"]
    count = 0
    with transaction.atomic(), workspace_context(workspace_id):
        workspace = Company.all_objects.select_for_update().get(pk=workspace_id)
        if workspace.slug != manifest["workspace_slug"]:
            raise ValidationError("Workspace identity changed")
        list(Contact.objects.select_for_update().filter(user=subject))
        rows = list(
            Delivery.objects.select_for_update()
            .filter(pk__in=[item["id"] for item in manifest["rows"]])
            .order_by("pk")
        )
        if [row.pk for row in rows] != [item["id"] for item in manifest["rows"]]:
            raise ValidationError("Missing restored source; reconcile privately")
        # Cancellation takes these same scope locks. The earlier journal read
        # cannot authorize removal after a cancellation committed while we waited.
        if any(
            entry["kind"] == "cancelled" and entry["payload"] == marker
            for entry in _check_journal(journal, manifest)
        ):
            raise JournalError("Prepared decision was cancelled")
        pending = [row for row in rows if not row.redacted_at]
        if pending and not recovery:
            _fresh(manifest)
        for row, recorded in zip(rows, manifest["rows"], strict=True):
            action_id = uuid.uuid5(
                uuid.UUID(manifest["case_id"]), f"{workspace_id}/{row.pk}"
            )
            if row.redacted_at:
                if not PrivacyAction.objects.filter(
                    pk=action_id, delivery=row, manifest_digest=marker
                ).exists():
                    raise ValidationError("Conflicting prior removal")
                continue
            if (
                row.owner_id != subject.pk
                or digest(_delivery_facts(row)) != recorded["immutable"]
            ):
                raise ValidationError("Restored delivery identity changed")
            # Stable decision time also permits replay after its review target passed.
            at = timezone.datetime.fromisoformat(manifest["created_at"])
            PrivacyAction.objects.create(
                id=action_id,
                workspace=workspace,
                delivery=row,
                case_id=manifest["case_id"],
                actor=actor,
                subject=subject,
                manifest_digest=marker,
                recipient_hash=phone_digest(row.recipient_phone),
                review_at=timezone.datetime.fromisoformat(manifest["review_at"]),
                created_at=at,
            )
            Delivery.objects.filter(pk=row.pk).update(
                recipient_phone="", workspace_name="", redacted_at=at
            )
            count += 1
    # Failure here leaves the prepared decision available for idempotent recovery.
    if not any(
        entry["kind"] == "completed" and entry["payload"] == marker for entry in entries
    ):
        journal.append("completed", marker)
    return count


def export_withdrawals(*, actor, journal, workspace_ids):
    """Existing immutable ConsentEvents plus account outbox form durable publication input."""
    _operator(actor)
    _maintenance()
    entries = _check_journal(journal)
    published = {
        digest(entry["payload"]) for entry in entries if entry["kind"] == "withdrawal"
    }
    facts = []
    # Baseline STOP markers from the receive-only deployment predate this outbox.
    # Include them without fabricating an account/contact association.
    for suppression in Suppression.objects.order_by("pk").iterator():
        facts.append(
            {
                "event_id": "suppression/" + suppression.phone_hash,
                "kind": "stop",
                "contact_id": None,
                "revision": 0,
                "phone_hash": suppression.phone_hash,
            }
        )
    for event in PrivacyEvent.objects.order_by("created_at", "pk").iterator():
        facts.append(
            {
                "event_id": str(event.pk),
                "kind": event.kind,
                "contact_id": event.contact_id,
                "revision": event.revision,
                "phone_hash": event.phone_hash,
            }
        )
    for workspace_id in sorted(set(workspace_ids)):
        with workspace_context(workspace_id):
            for event in ConsentEvent.objects.order_by("pk").iterator():
                facts.append(
                    {
                        "event_id": f"consent/{event.pk}",
                        "kind": "choice_revision",
                        "workspace_id": workspace_id,
                        "contact_id": event.contact_id,
                        "revision": event.contact_revision,
                    }
                )
    count = 0
    for fact in facts:
        if digest(fact) not in published:
            journal.append("withdrawal", fact)
            published.add(digest(fact))
            count += 1
    return count


def invalidate_restored_enrollment(*, actor, journal):
    """Conservative global recovery; never trust restored permission to send."""
    _operator(actor)
    _maintenance()
    _isolated_recovery()
    entries = _check_journal(journal)
    floors = {}
    for entry in entries:
        if entry["kind"] == "withdrawal":
            fact = entry["payload"]
            if fact.get("contact_id") is not None:
                floors[fact["contact_id"]] = max(
                    floors.get(fact["contact_id"], 0), fact["revision"]
                )
    count = 0
    with transaction.atomic():
        for contact in Contact.objects.select_for_update().order_by("pk"):
            floor = floors.get(contact.pk, 0)
            if (
                contact.state == Contact.State.DISCONNECTED
                and not contact.phone
                and not contact.challenge_hash
                and contact.revision > floor
            ):
                continue
            old_hash = phone_digest(contact.phone) if contact.phone else ""
            contact.state, contact.phone = Contact.State.DISCONNECTED, ""
            contact.revision = max(contact.revision, floor) + 1
            contact.challenge_hash, contact.sender_fingerprint = "", ""
            contact.challenge_expires_at = contact.challenge_issued_at = (
                contact.verified_at
            ) = None
            contact.save(
                update_fields=[
                    "state",
                    "phone",
                    "revision",
                    "challenge_hash",
                    "sender_fingerprint",
                    "challenge_expires_at",
                    "challenge_issued_at",
                    "verified_at",
                ]
            )
            ContactEvent.objects.create(
                contact=contact, kind="privacy_recovery", revision=contact.revision
            )
            PrivacyEvent.objects.create(
                contact=contact,
                revision=contact.revision,
                kind="recovery",
                phone_hash=old_hash,
            )
            count += 1
    return count


def replay_journal(*, actor, journal):
    _operator(actor)
    _maintenance()
    _isolated_recovery()
    entries = _check_journal(journal)
    invalidate_restored_enrollment(actor=actor, journal=journal)
    cancelled = {entry["payload"] for entry in entries if entry["kind"] == "cancelled"}
    count = 0
    for entry in entries:
        if entry["kind"] == "prepared" and digest(entry["payload"]) not in cancelled:
            count += apply_redaction(
                actor=actor, manifest=entry["payload"], journal=journal, recovery=True
            )
        elif entry["kind"] == "withdrawal" and entry["payload"].get("phone_hash"):
            fact = entry["payload"]
            # Never invent affirmative consent or clear a suppression during restore.
            if fact["kind"] == "stop":
                Suppression.objects.get_or_create(phone_hash=fact["phone_hash"])
    return count


def expired_pairings(*, actor, apply=False):
    _operator(actor)
    cutoff = timezone.now()
    rows = Contact.objects.filter(
        state=Contact.State.PENDING, challenge_expires_at__lte=cutoff
    ).exclude(challenge_hash="")
    if not apply:
        return list(rows.values_list("pk", flat=True))
    _maintenance()
    with transaction.atomic():
        contacts = list(rows.select_for_update())
        for contact in contacts:
            contact.challenge_hash = ""
            contact.challenge_expires_at = contact.challenge_issued_at = None
            contact.state = Contact.State.PAUSED
            contact.revision += 1
            contact.save(
                update_fields=[
                    "challenge_hash",
                    "challenge_expires_at",
                    "challenge_issued_at",
                    "state",
                    "revision",
                ]
            )
            ContactEvent.objects.create(
                contact=contact, kind="expired_pairing", revision=contact.revision
            )
            PrivacyEvent.objects.create(
                contact=contact, kind="pause", revision=contact.revision
            )
        return [contact.pk for contact in contacts]
