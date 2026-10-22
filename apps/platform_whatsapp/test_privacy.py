"""Restricted-role boundary tests; every provider request remains mocked."""

from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from io import StringIO
import json
from importlib import import_module
import secrets
from threading import Event
import time
from tempfile import TemporaryDirectory
from unittest.mock import patch
import uuid

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command, CommandError
from django.apps import apps as django_apps
from django.db import connection, DatabaseError, transaction
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone

from apps.orgs.models import Company
from apps.orgs.services.control_plane import transfer_workspace_ownership
from apps.tenancy.context import workspace_context
from scripts.provision_whatsapp_privacy_role import grant_tables
from . import privacy
from .intents import preview_delivery
from .models import (
    Attempt,
    Contact,
    Delivery,
    PrivacyAction,
    PrivacyEvent,
    PrivacyIdentity,
    Reservation,
    Suppression,
)
from .privacy_journal import Journal, JournalError, digest
from .receipts import record_receipt, reconcile_attempt, parse_status
from .services import change_contact, receive_message
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from .test_receipts import status_fact
from .test_transport import SEND

OFF = dict(
    PLATFORM_WHATSAPP_DISPATCH_ENABLED=False, PLATFORM_WHATSAPP_INTENTS_ENABLED=False
)
RECOVERY = dict(
    **OFF, PLATFORM_WHATSAPP_INBOUND_ENABLED=False, PLATFORM_WHATSAPP_ACCESS_TOKEN=""
)


class JournalTests(SimpleTestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.key = secrets.token_bytes(32)
        self.journal = Journal(
            path=root / "journal.enc",
            checkpoint=root / "latest.json",
            key=self.key,
            lineage=str(uuid.uuid4()),
        )
        self.journal.initialize()

    def test_authenticated_encryption_roundtrip_and_no_plaintext(self):
        self.journal.append("prepared", {"subject": "fictional-sensitive-subject"})
        self.assertEqual(self.journal.read()[0]["sequence"], 1)
        self.assertNotIn(b"fictional-sensitive-subject", self.journal.path.read_bytes())

    def test_wrong_key_lineage_and_modified_ciphertext_fail_closed(self):
        for key, lineage in (
            (secrets.token_bytes(32), self.journal.lineage),
            (self.key, str(uuid.uuid4())),
        ):
            other = Journal(
                path=self.journal.path,
                checkpoint=self.journal.checkpoint,
                key=key,
                lineage=lineage,
            )
            with self.assertRaises(JournalError):
                other.read()
        self.journal.path.write_bytes(self.journal.path.read_bytes()[:-1])
        with self.assertRaises(JournalError):
            self.journal.read()

    def test_stale_or_missing_checkpoint_and_initializer_refusal(self):
        old = self.journal.checkpoint.read_bytes()
        self.journal.append("withdrawal", {"kind": "stop"})
        self.journal.checkpoint.write_bytes(old)
        with self.assertRaises(JournalError):
            self.journal.read()
        with self.assertRaises(JournalError):
            self.journal.initialize()
        self.journal.checkpoint.unlink()
        with self.assertRaises(JournalError):
            self.journal.read()

    def test_partial_publication_cannot_claim_a_valid_latest_checkpoint(self):
        from .privacy_journal import _write

        def fail_checkpoint(path, data):
            if path == self.journal.checkpoint:
                raise OSError("fictional checkpoint failure")
            return _write(path, data)

        with patch(
            "apps.platform_whatsapp.privacy_journal._write", side_effect=fail_checkpoint
        ):
            with self.assertRaises(OSError):
                self.journal.append("prepared", {"case": "fictional"})
        with self.assertRaises(JournalError):
            self.journal.read()
        self.assertFalse(self.journal.path.with_name("journal.enc.lock").exists())

    def test_exclusive_writer_lock_and_hash_chain(self):
        with self.journal.locked(), self.assertRaises(JournalError):
            self.journal.append("prepared", {})
        self.journal.append("prepared", {"case": "one"})
        self.journal.append("completed", {"case": "one"})
        entries = self.journal.read()
        self.assertEqual(entries[1]["previous"], digest(entries[0]))


@override_settings(**SEND, STORAGES=STORAGE)
class PrivacyTests(DispatchFixture, TransactionTestCase):
    def setUp(self):
        super().setUp()
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            cursor.execute(
                "SELECT 1 FROM pg_roles WHERE rolname=%s", [privacy.MAINTENANCE_ROLE]
            )
            if not cursor.fetchone():
                cursor.execute(
                    "CREATE ROLE rokkad_whatsapp_privacy LOGIN NOINHERIT NOSUPERUSER NOBYPASSRLS"
                )
            grant_tables(cursor)
        if not PrivacyIdentity.objects.exists():
            PrivacyIdentity.objects.create()
        with connection.cursor() as cursor:
            cursor.execute("SET ROLE " + connection.ops.quote_name(self.runtime_role))
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.journal = Journal(
            path=root / "private.enc",
            checkpoint=root / "checkpoint.json",
            key=secrets.token_bytes(32),
            lineage=privacy.lineage(),
        )
        self.journal.initialize()
        self.row = self.source()

    @contextmanager
    def maintenance(self, recovery=False):
        with connection.cursor() as cursor:
            cursor.execute("SET ROLE rokkad_whatsapp_privacy")
        try:
            with override_settings(**(RECOVERY if recovery else OFF)):
                yield
        finally:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET ROLE " + connection.ops.quote_name(self.runtime_role)
                )

    def plan(self, **kw):
        return privacy.plan_redaction(
            actor=kw.pop("actor", self.admin),
            subject_id=self.owner.pk,
            workspace_id=self.ws.pk,
            delivery_ids=[self.row.pk],
            case_id=uuid.uuid4(),
            review_at=timezone.now() + timedelta(days=365),
            **kw,
        )

    def prepare(self, manifest=None):
        manifest = manifest or self.plan()
        with self.maintenance():
            privacy.prepare_redaction(
                actor=self.admin,
                manifest=manifest,
                journal=self.journal,
                confirmed_digest=digest(manifest),
            )
        return manifest

    def apply(self, manifest):
        with self.maintenance():
            return privacy.apply_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )

    def test_plan_is_read_only_and_does_not_export_personal_payload(self):
        before = Delivery.objects.none()
        with workspace_context(self.ws.pk):
            before = list(Delivery.objects.values())
        manifest = self.plan()
        self.assertNotIn(self.row.recipient_phone, str(manifest))
        self.assertNotIn("workspace_name", str(manifest))
        with workspace_context(self.ws.pk):
            self.assertEqual(before, list(Delivery.objects.values()))
            self.assertFalse(PrivacyAction.objects.exists())
        self.assertEqual(self.journal.read(), [])
        self.send.assert_not_called()

    def test_cancellation_after_initial_apply_review_prevents_removal(self):
        manifest = self.prepare()
        principal = privacy._principal
        root = Path(self.directory.name)
        manifest_path = root / "cancel-review.json"
        key_path = root / "cancel.key"
        manifest_path.write_text(json.dumps(manifest))
        key_path.write_bytes(self.journal.key)
        cancelled = False

        def cancel_between_review_and_lock(subject):
            nonlocal cancelled
            if not cancelled:
                cancelled = True
                call_command(
                    "platform_whatsapp_privacy",
                    "cancel",
                    actor_id=self.admin.pk,
                    manifest=str(manifest_path),
                    confirm_digest=digest(manifest),
                    authority_verified=True,
                    journal=str(self.journal.path),
                    checkpoint=str(self.journal.checkpoint),
                    key_file=str(key_path),
                    stdout=StringIO(),
                )
            return principal(subject)

        with (
            patch.object(
                privacy, "_principal", side_effect=cancel_between_review_and_lock
            ),
            self.assertRaises(JournalError),
        ):
            self.apply(manifest)
        with workspace_context(self.ws.pk):
            self.assertIsNone(Delivery.objects.get(pk=self.row.pk).redacted_at)
            self.assertFalse(PrivacyAction.objects.exists())
        self.assertNotIn("completed", [e["kind"] for e in self.journal.read()])
        self.send.assert_not_called()

    def test_non_operator_and_runtime_maintenance_are_denied(self):
        for actor in (self.owner, self.staff, self.other):
            with self.assertRaises(PermissionDenied):
                self.plan(actor=actor)
        manifest = self.plan()
        with override_settings(**OFF), self.assertRaises(PermissionDenied):
            privacy.prepare_redaction(
                actor=self.admin,
                manifest=manifest,
                journal=self.journal,
                confirmed_digest=digest(manifest),
            )

    def test_cancel_is_idempotent_and_denied_to_runtime(self):
        manifest = self.prepare()
        with self.maintenance():
            privacy.cancel_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )
            privacy.cancel_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )
        self.assertEqual(
            [entry["kind"] for entry in self.journal.read()], ["prepared", "cancelled"]
        )
        with self.assertRaises(JournalError):
            self.apply(manifest)
        with self.assertRaises(PermissionDenied):
            privacy.cancel_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )

    def test_cancel_requires_prepared_scope_and_preserves_completed_evidence(self):
        manifest = self.plan()
        with self.maintenance(), self.assertRaises(JournalError):
            privacy.cancel_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )
        self.assertEqual(self.journal.read(), [])
        self.prepare(manifest)
        self.apply(manifest)
        before = self.journal.read()
        with self.maintenance(), self.assertRaises(ValidationError):
            privacy.cancel_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )
        self.assertEqual(self.journal.read(), before)
        self.send.assert_not_called()

    def test_concurrent_cancel_waits_for_apply_and_cannot_cancel_committed_removal(
        self,
    ):
        manifest = self.prepare()
        started = Event()
        backend = {}
        fresh = privacy._fresh
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_backend_pid()")
            applying_pid = cursor.fetchone()[0]

        def cancel():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SET ROLE rokkad_whatsapp_privacy")
                    cursor.execute("SELECT pg_backend_pid()")
                    backend["pid"] = cursor.fetchone()[0]
                started.set()
                privacy.cancel_redaction(
                    actor=self.admin, manifest=manifest, journal=self.journal
                )
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = []

            def cancel_after_apply_locks(review):
                pending.append(pool.submit(cancel))
                self.assertTrue(started.wait(10))
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_blocking_pids(%s)", [backend["pid"]])
                        if applying_pid in cursor.fetchone()[0]:
                            break
                    self.assertFalse(pending[0].done(), "Cancellation did not wait")
                    time.sleep(0.02)
                else:
                    self.fail("Cancellation did not lock the applying scope")
                return fresh(review)

            with patch.object(privacy, "_fresh", side_effect=cancel_after_apply_locks):
                self.assertEqual(self.apply(manifest), 1)
            with self.assertRaises(ValidationError):
                pending[0].result(timeout=10)
        self.assertEqual(
            [entry["kind"] for entry in self.journal.read()], ["prepared", "completed"]
        )
        self.send.assert_not_called()

    def test_committed_removal_cannot_cancel_during_checkpoint_publication(self):
        from .privacy_journal import _write

        manifest = self.prepare()
        checkpoints = []

        def finish_checkpoint(path, data):
            if path == self.journal.checkpoint:
                checkpoints.append(path)
                # The encrypted journal is replaced before its new checkpoint.
                with self.assertRaises(JournalError):
                    self.journal.read()
                with self.assertRaisesMessage(
                    ValidationError, "Committed removal cannot be cancelled"
                ):
                    privacy.cancel_redaction(
                        actor=self.admin, manifest=manifest, journal=self.journal
                    )
            return _write(path, data)

        with patch(
            "apps.platform_whatsapp.privacy_journal._write",
            side_effect=finish_checkpoint,
        ):
            self.assertEqual(self.apply(manifest), 1)
        self.assertEqual(len(checkpoints), 1)
        self.assertEqual(
            [entry["kind"] for entry in self.journal.read()], ["prepared", "completed"]
        )
        self.send.assert_not_called()

    def test_runtime_cannot_forge_redaction_or_action(self):
        with workspace_context(self.ws.pk):
            for values in ({"recipient_phone": ""}, {"redacted_at": timezone.now()}):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    Delivery.objects.filter(pk=self.row.pk).update(**values)
            with self.assertRaises(DatabaseError), transaction.atomic():
                PrivacyAction.objects.create(
                    workspace=self.ws,
                    delivery=self.row,
                    case_id=uuid.uuid4(),
                    actor=self.admin,
                    subject=self.owner,
                    manifest_digest="a" * 64,
                    recipient_hash="b" * 64,
                    review_at=timezone.now() + timedelta(days=10),
                )

    def test_success_is_idempotent_preserves_source_and_permanently_blocks_send(self):
        manifest = self.prepare()
        self.assertEqual(self.apply(manifest), 1)
        self.assertEqual(self.apply(manifest), 0)
        with workspace_context(self.ws.pk):
            row = Delivery.objects.get(pk=self.row.pk)
            self.assertEqual((row.recipient_phone, row.workspace_name), ("", ""))
            self.assertIsNotNone(row.redacted_at)
            self.assertEqual(row.source_fingerprint, self.row.source_fingerprint)
            self.assertEqual(row.setup_request_id, self.row.setup_request_id)
            self.assertEqual(PrivacyAction.objects.count(), 1)
        result = preview_delivery(
            actor=self.owner, workspace_slug=self.ws.slug, delivery_id=self.row.pk
        )
        self.assertFalse(result["eligible"])
        self.assertEqual(result["link"], "")
        self.assertEqual(self.dispatch(self.row), "redacted")
        self.send.assert_not_called()

    def test_stale_review_rejects_without_mutation(self):
        manifest = self.prepare()
        change_contact(actor=self.owner, action="pause")
        with self.assertRaises(ValidationError):
            self.apply(manifest)
        with workspace_context(self.ws.pk):
            self.assertFalse(PrivacyAction.objects.exists())
            self.assertIsNone(Delivery.objects.get(pk=self.row.pk).redacted_at)

    def test_no_apply_without_independent_prepared_decision_or_exact_digest(self):
        manifest = self.plan()
        with self.assertRaises(JournalError):
            self.apply(manifest)
        with self.maintenance(), self.assertRaises(ValidationError):
            privacy.prepare_redaction(
                actor=self.admin,
                manifest=manifest,
                journal=self.journal,
                confirmed_digest="wrong",
            )

    def test_wrong_scope_and_cross_workspace_rls(self):
        with self.assertRaises(ValidationError):
            privacy.plan_redaction(
                actor=self.admin,
                subject_id=self.other.pk,
                workspace_id=self.ws.pk,
                delivery_ids=[self.row.pk],
                case_id=uuid.uuid4(),
                review_at=timezone.now() + timedelta(days=5),
            )
        self.apply(self.prepare())
        with self.maintenance(), workspace_context(self.foreign.pk):
            self.assertFalse(PrivacyAction.objects.exists())
            self.assertFalse(Delivery.objects.filter(pk=self.row.pk).exists())

    def test_marker_cannot_be_reset_or_personal_fields_repopulated(self):
        self.apply(self.prepare())
        for maintenance in (False, True):
            scope = self.maintenance() if maintenance else override_settings(**OFF)
            with scope, workspace_context(self.ws.pk):
                for values in (
                    {"redacted_at": None},
                    {"recipient_phone": self.row.recipient_phone},
                    {"workspace_name": "restored"},
                ):
                    with self.assertRaises(DatabaseError), transaction.atomic():
                        Delivery.objects.filter(pk=self.row.pk).update(**values)
                for operation in (
                    lambda: PrivacyAction.objects.all().delete(),
                    lambda: PrivacyAction.objects.all().update(
                        manifest_digest="c" * 64
                    ),
                ):
                    with self.assertRaises(DatabaseError), transaction.atomic():
                        operation()

    def test_unsettled_claim_or_unknown_acceptance_blocks_redaction(self):
        from .dispatch import _claim, _finish

        attempt_id, _ = _claim(self.ws.pk, self.row.pk)
        manifest = self.plan()
        self.assertEqual(manifest["blocked_delivery_ids"], [self.row.pk])
        with self.assertRaises(ValidationError):
            self.prepare(manifest)
        _finish(
            self.ws.pk,
            attempt_id,
            outcome=Attempt.Outcome.UNKNOWN,
            diagnostic="fictional_unknown",
        )
        with self.assertRaises(ValidationError):
            self.prepare()
        self.send.assert_not_called()

    def test_late_receipt_and_consumed_capacity_survive_redaction(self):
        self.assertEqual(self.dispatch(self.row), "accepted")
        attempt = self.attempts(self.row)[0]
        with workspace_context(self.ws.pk):
            reservation = list(Reservation.objects.values())
        self.apply(self.prepare())
        fact = parse_status(
            status_fact("delivered", attempt.provider_message_id),
            phone_id=attempt.phone_id,
            waba_id=attempt.waba_id,
        )
        receipt = record_receipt(fact)
        with workspace_context(self.ws.pk):
            attempt = Attempt.objects.select_related("delivery").get(pk=attempt.pk)
            self.assertEqual(reconcile_attempt(attempt), 1)
            self.assertEqual(attempt.receipt_links.get().receipt_id, receipt.pk)
            self.assertEqual(reservation, list(Reservation.objects.values()))
        failure = parse_status(
            status_fact("failed", attempt.provider_message_id),
            phone_id=attempt.phone_id,
            waba_id=attempt.waba_id,
        )
        record_receipt(failure)
        with workspace_context(self.ws.pk):
            self.assertEqual(reconcile_attempt(attempt), 1)
        preview = preview_delivery(
            actor=self.owner, workspace_slug=self.ws.slug, delivery_id=self.row.pk
        )
        self.assertTrue(preview["receipt_conflict"])
        self.assertEqual(preview["link"], "")

    def test_post_commit_journal_failure_retains_prepared_recovery(self):
        manifest = self.prepare()
        with patch.object(
            self.journal, "append", side_effect=OSError("fictional publication failure")
        ):
            with self.assertRaises(OSError):
                self.apply(manifest)
        with workspace_context(self.ws.pk):
            self.assertIsNotNone(Delivery.objects.get(pk=self.row.pk).redacted_at)
        self.assertEqual(self.apply(manifest), 0)
        self.assertEqual(
            [entry["kind"] for entry in self.journal.read()], ["prepared", "completed"]
        )

    def test_account_stop_outbox_is_atomic_and_provider_replay_deduplicated(self):
        args = dict(
            message_id="wamid.stop_fixture",
            phone=self.contact.phone,
            body="STOP",
            message_at=timezone.now(),
        )
        with self.assertRaises(RuntimeError), transaction.atomic():
            receive_message(**args)
            raise RuntimeError("rollback")
        self.assertFalse(PrivacyEvent.objects.exists())
        self.assertEqual(receive_message(**args), "stopped")
        self.assertEqual(receive_message(**args), "duplicate")
        self.assertEqual(PrivacyEvent.objects.count(), 1)
        with self.maintenance():
            count = privacy.export_withdrawals(
                actor=self.admin, journal=self.journal, workspace_ids=[self.ws.pk]
            )
            self.assertGreater(count, 0)
            self.assertEqual(
                privacy.export_withdrawals(
                    actor=self.admin, journal=self.journal, workspace_ids=[self.ws.pk]
                ),
                0,
            )
        self.assertNotIn(self.contact.phone, str(self.journal.read()))

    def test_recovery_invalidates_every_contact_and_replays_idempotently(self):
        manifest = self.prepare()
        with self.maintenance(recovery=True):
            self.assertEqual(
                privacy.replay_journal(actor=self.admin, journal=self.journal), 1
            )
            self.assertEqual(
                privacy.replay_journal(actor=self.admin, journal=self.journal), 0
            )
        contact = Contact.objects.get(pk=self.contact.pk)
        self.assertEqual(contact.state, "disconnected")
        self.assertEqual(contact.phone, "")
        self.assertGreater(contact.revision, self.contact.revision)
        self.assertFalse(privacy._check_journal(self.journal, manifest) is None)

    def test_recovery_requires_isolated_callbacks_and_no_outbound_token(self):
        with self.maintenance(), self.assertRaises(PermissionDenied):
            privacy.replay_journal(actor=self.admin, journal=self.journal)

    def test_maintenance_cannot_change_workspace_or_database_lineage(self):
        with self.maintenance():
            with self.assertRaises(DatabaseError), transaction.atomic():
                Company.all_objects.filter(pk=self.ws.pk).update(id=self.ws.pk)
            with self.assertRaises(DatabaseError), transaction.atomic():
                PrivacyIdentity.objects.update(lineage=uuid.uuid4())

    def test_expired_pairing_cleanup_has_read_only_preview_and_exact_age_boundary(self):
        Contact.objects.filter(pk=self.contact.pk).update(
            challenge_issued_at=timezone.now() - timedelta(minutes=2)
        )
        contact, _ = self.enroll()
        Contact.objects.filter(pk=contact.pk).update(
            challenge_expires_at=timezone.now() - timedelta(hours=25)
        )
        before = Contact.objects.get(pk=contact.pk).challenge_hash
        self.assertEqual(privacy.expired_pairings(actor=self.admin), [contact.pk])
        self.assertEqual(Contact.objects.get(pk=contact.pk).challenge_hash, before)
        with self.maintenance():
            self.assertEqual(
                privacy.expired_pairings(actor=self.admin, apply=True), [contact.pk]
            )
            self.assertEqual(privacy.expired_pairings(actor=self.admin, apply=True), [])
        self.assertEqual(Contact.objects.get(pk=contact.pk).challenge_hash, "")

    def test_tampered_prepared_scope_is_not_authorised(self):
        manifest = self.prepare()
        tampered = deepcopy(manifest)
        tampered["subject_id"] = self.other.pk
        with self.assertRaises(JournalError):
            self.apply(tampered)

    def test_pairing_cleanup_never_waits_an_extra_day_or_clears_unexpired_code(self):
        Contact.objects.filter(pk=self.contact.pk).update(
            challenge_issued_at=timezone.now() - timedelta(minutes=2)
        )
        contact, _ = self.enroll()
        self.assertEqual(privacy.expired_pairings(actor=self.admin), [])
        Contact.objects.filter(pk=contact.pk).update(
            challenge_expires_at=timezone.now() - timedelta(seconds=1)
        )
        self.assertEqual(privacy.expired_pairings(actor=self.admin), [contact.pk])
        with self.maintenance():
            self.assertEqual(
                privacy.expired_pairings(actor=self.admin, apply=True), [contact.pk]
            )

    def test_operator_command_roundtrip_requires_verified_case_and_exact_digest(self):
        root = Path(self.directory.name)
        manifest_path = root / "review.json"
        key_path = root / "operator.key"
        key_path.write_bytes(self.journal.key)
        output = StringIO()
        call_command(
            "platform_whatsapp_privacy",
            "plan",
            actor_id=self.admin.pk,
            subject_id=self.owner.pk,
            workspace_id=[self.ws.pk],
            delivery_id=[self.row.pk],
            case_id=str(uuid.uuid4()),
            review_at=(timezone.now() + timedelta(days=365)).isoformat(),
            manifest=str(manifest_path),
            stdout=output,
        )
        marker = json.loads(output.getvalue())["manifest_digest"]
        options = dict(
            actor_id=self.admin.pk,
            manifest=str(manifest_path),
            confirm_digest=marker,
            journal=str(self.journal.path),
            checkpoint=str(self.journal.checkpoint),
            key_file=str(key_path),
            stdout=StringIO(),
        )
        with self.maintenance():
            with self.assertRaises(CommandError):
                call_command("platform_whatsapp_privacy", "prepare", **options)
            options["authority_verified"] = True
            call_command("platform_whatsapp_privacy", "prepare", **options)
            call_command("platform_whatsapp_privacy", "apply", **options)
        with workspace_context(self.ws.pk):
            self.assertIsNotNone(Delivery.objects.get(pk=self.row.pk).redacted_at)
        self.send.assert_not_called()

    def test_forced_rls_and_populated_reverse_gate_under_restricted_role(self):
        self.apply(self.prepare())
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid='platform_whatsapp_privacyaction'::regclass"
            )
            self.assertEqual(cursor.fetchone(), (True, True))
        self.assertFalse(
            PrivacyAction.objects.exists()
        )  # Global context never exposes scoped evidence.
        with self.maintenance(), workspace_context(self.foreign.pk):
            self.assertEqual(
                Delivery.objects.filter(pk=self.row.pk).update(recipient_phone=""), 0
            )
        migration = import_module(
            "apps.platform_whatsapp.migrations.0005_privacy_recovery"
        )
        with self.assertRaises(RuntimeError):
            migration.prevent_populated_reverse(django_apps, None)

    def test_temporary_table_cannot_forge_removal_evidence(self):
        from .services import digest as recipient_digest

        at = timezone.now()
        with (
            self.maintenance(),
            workspace_context(self.ws.pk),
            connection.cursor() as cursor,
        ):
            cursor.execute(
                "CREATE TEMP TABLE platform_whatsapp_privacyaction (delivery_id bigint,workspace_id bigint,created_at timestamptz,subject_id bigint,recipient_hash text)"
            )
            try:
                cursor.execute(
                    "INSERT INTO pg_temp.platform_whatsapp_privacyaction VALUES (%s,%s,%s,%s,%s)",
                    [
                        self.row.pk,
                        self.ws.pk,
                        at,
                        self.owner.pk,
                        recipient_digest(self.row.recipient_phone),
                    ],
                )
                with self.assertRaises(DatabaseError), transaction.atomic():
                    Delivery.objects.filter(pk=self.row.pk).update(
                        recipient_phone="", workspace_name="", redacted_at=at
                    )
            finally:
                cursor.execute("DROP TABLE pg_temp.platform_whatsapp_privacyaction")

    def test_legacy_stop_marker_without_new_outbox_event_survives_restore(self):
        phone_hash = privacy.phone_digest("+919876543219")
        Suppression.objects.create(phone_hash=phone_hash)
        self.assertFalse(PrivacyEvent.objects.exists())
        with self.maintenance():
            privacy.export_withdrawals(
                actor=self.admin, journal=self.journal, workspace_ids=[]
            )
        # Simulate the earlier snapshot lacking a post-snapshot legacy STOP marker.
        Suppression.objects.filter(phone_hash=phone_hash).delete()
        with self.maintenance(recovery=True):
            privacy.replay_journal(actor=self.admin, journal=self.journal)
        self.assertTrue(Suppression.objects.filter(phone_hash=phone_hash).exists())

    def test_expired_review_and_outer_transaction_do_not_publish_completion(self):
        manifest = self.prepare()
        future = timezone.now() + timedelta(minutes=16)
        with patch("apps.platform_whatsapp.privacy.timezone.now", return_value=future):
            with self.assertRaises(ValidationError):
                self.apply(manifest)
        with (
            self.maintenance(),
            transaction.atomic(),
            self.assertRaises(PermissionDenied),
        ):
            privacy.apply_redaction(
                actor=self.admin, manifest=manifest, journal=self.journal
            )
        self.assertEqual([entry["kind"] for entry in self.journal.read()], ["prepared"])

    def test_former_owner_removal_needs_new_review_and_leaves_successor_choices_alone(
        self,
    ):
        from apps.orgs.models import Membership

        manifest = self.prepare()
        Membership.objects.create(
            user=self.other, company=self.ws, role=self.member_role
        )
        transfer_workspace_ownership(
            workspace=self.ws,
            new_owner=self.other,
            actor=self.owner,
            previous_owner_role=self.member_role,
            reason="Fictional privacy-boundary test",
        )
        with self.assertRaises(ValidationError):
            self.apply(manifest)
        with workspace_context(self.ws.pk):
            self.journal.append("cancelled", digest(manifest))
        new_manifest = self.prepare()
        self.assertEqual(self.apply(new_manifest), 1)
        self.ws.refresh_from_db()
        self.assertEqual(self.ws.owner_id, self.other.pk)

    def test_new_pairing_cannot_revive_redacted_source_or_rewrite_capture_mode(self):
        self.apply(self.prepare())
        Contact.objects.filter(pk=self.contact.pk).update(
            challenge_issued_at=timezone.now() - timedelta(minutes=2)
        )
        self.contact = self.paired()
        self.assertEqual(self.dispatch(self.row), "redacted")
        with (
            workspace_context(self.ws.pk),
            self.assertRaises(DatabaseError),
            transaction.atomic(),
        ):
            Delivery.objects.filter(pk=self.row.pk).update(capture_only=True)
        self.send.assert_not_called()
