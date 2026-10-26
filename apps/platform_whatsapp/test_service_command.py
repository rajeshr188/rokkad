"""Reviewed fictional notices, restricted RLS, and mocked Cloud transport only."""

from io import StringIO
import json
from pathlib import Path

from django.core.management import call_command, CommandError
from django.db import transaction
from django.test import TransactionTestCase, override_settings

from apps.tenancy.context import current_workspace_id, workspace_context

from .models import Attempt, Delivery, Reservation
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from . import test_release_controls as controls_tests
from .test_release_controls import SEND4, fixture_pilot
from .transport import TransportFailure


@override_settings(**SEND4, STORAGES=STORAGE, PLATFORM_WHATSAPP_INTENTS_ENABLED=True)
class ServiceCommandTests(DispatchFixture, TransactionTestCase):
    spec = controls_tests.ControlTests.spec
    notice = controls_tests.ControlTests.notice

    def invoke(self, source, row, **changes):
        output = StringIO()
        call_command(
            "dispatch_reviewed_whatsapp_service",
            **{
                "workspace_id": row.workspace_id,
                "announcement_id": source.pk,
                "delivery_id": row.pk,
                "stdout": output,
                **changes,
            },
        )
        self.assertIsNone(current_workspace_id())
        return json.loads(output.getvalue())

    def test_reviewed_service_uses_exact_native_parameters_and_reserves_once(self):
        source, row = self.notice()
        self.assertEqual(
            self.invoke(source, row), {"status": "accepted", "first_attempt_only": True}
        )
        self.send.assert_called_once()
        parameters = self.send.call_args.args[0]["template"]["components"][0][
            "parameters"
        ]
        self.assertEqual(len(parameters), 4)
        self.assertEqual(parameters[0]["text"], source.text)
        self.assertTrue(parameters[3]["text"].endswith("/contact/"))
        self.invoke(source, row)
        self.send.assert_called_once()
        with workspace_context(row.workspace_id):
            self.assertEqual(Attempt.objects.filter(delivery=row).count(), 1)
            self.assertEqual(Reservation.objects.filter(delivery=row).count(), 1)

    def test_definite_transient_rejection_is_never_retried_by_this_command(self):
        source, row = self.notice()
        self.send.side_effect = TransportFailure(
            "fixture", outcome=Attempt.Outcome.REJECTED, retryable=True
        )
        self.invoke(source, row)
        self.invoke(source, row)
        self.send.assert_called_once()
        self.assertEqual(len(self.attempts(row)), 1)

    def test_wrong_workspace_or_reviewed_announcement_fails_closed(self):
        source, row = self.notice()
        for changes in (
            {"workspace_id": self.foreign.pk},
            {"announcement_id": source.pk + 1000},
        ):
            with self.subTest(changes=changes), self.assertRaises(CommandError):
                self.invoke(source, row, **changes)
            self.assertIsNone(current_workspace_id())
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_setup_source_is_never_dispatched_as_a_service_notice(self):
        source, _ = self.notice()
        row = self.source()
        with self.assertRaises(CommandError):
            self.invoke(source, row)
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_captured_notice_cannot_promote_after_enabling_intake(self):
        with override_settings(PLATFORM_WHATSAPP_INTENTS_ENABLED=False):
            source, row = self.notice()
        self.assertTrue(row.capture_only)
        with self.assertRaises(CommandError):
            self.invoke(source, row)
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_current_consent_and_service_policy_are_rechecked(self):
        source, row = self.notice()
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, purposes=["setup"])
        ):
            with self.assertRaises(CommandError):
                self.invoke(source, row)
        self.consent(self.contact, service=False)
        with self.assertRaises(CommandError):
            self.invoke(source, row)
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_nested_transaction_is_rejected_before_provider_access(self):
        source, row = self.notice()
        with transaction.atomic(), self.assertRaises(CommandError):
            self.invoke(source, row)
        self.send.assert_not_called()

    def test_invalid_identifiers_do_not_dispatch(self):
        source, row = self.notice()
        for name in ("workspace_id", "announcement_id", "delivery_id"):
            with self.subTest(name=name), self.assertRaises(CommandError):
                self.invoke(source, row, **{name: 0})
        self.send.assert_not_called()

    def test_service_template_draft_matches_four_native_parameters_without_approval(
        self,
    ):
        path = (
            Path(__file__).resolve().parents[2]
            / "deploy/whatsapp/service-template.json"
        )
        draft = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(draft["status"], "draft-not-submitted")
        self.assertEqual(len(draft["templates"]), 1)
        template = draft["templates"][0]
        self.assertEqual(template["purpose"], "service")
        self.assertFalse(template["approved"])
        self.assertEqual(template["submission"]["category"], "UTILITY")
        self.assertEqual(template["submission"]["language"], "en")
        body = template["submission"]["components"][0]
        self.assertEqual(len(body["example"]["body_text"][0]), 4)
        self.assertTrue(
            all(body["text"].count("{{" + str(i) + "}}") == 1 for i in (1, 2, 3, 4))
        )
