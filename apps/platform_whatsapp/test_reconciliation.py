"""Routine receipt matching uses restricted scopes and never calls the provider."""

from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from apps.tenancy.context import current_workspace_id, workspace_context
from .dispatch import _claim
from .models import Attempt, ReceiptLink, Reservation
from .services import change_contact
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from .test_receipts import status_fact, status_payload
from .test_transport import SEND


@override_settings(**SEND, STORAGES=STORAGE)
class ReceiptReconciliationTests(DispatchFixture, TransactionTestCase):
    def run_queue(self, workspace_id=None, limit=100):
        output = StringIO()
        call_command(
            "reconcile_platform_whatsapp_receipts",
            workspace_id=workspace_id or self.ws.pk,
            limit=limit,
            stdout=output,
        )
        self.assertIsNone(current_workspace_id())
        return output.getvalue()

    def receipt(self, status="delivered", **changes):
        response = self.post_payload(
            status_payload(
                status_fact(status, message_id="wamid.accepted_fixture", **changes)
            )
        )
        self.assertEqual(response.status_code, 200)

    def test_late_receipts_match_without_live_flags_credentials_or_window_and_replay_is_empty(
        self,
    ):
        row = self.source()
        self.dispatch(row)
        self.send.reset_mock()
        self.receipt("sent")
        self.receipt("delivered")
        self.receipt("read")
        with override_settings(
            PLATFORM_WHATSAPP_INTENTS_ENABLED=False,
            PLATFORM_WHATSAPP_DISPATCH_ENABLED=False,
            PLATFORM_WHATSAPP_ACCESS_TOKEN="",
            PLATFORM_WHATSAPP_PILOT={},
            PLATFORM_WHATSAPP_TEMPLATES={},
        ):
            self.assertIn(f"Delivery {row.pk}: read", self.run_queue())
            self.assertIn("Reconciled 0", self.run_queue())
        self.send.assert_not_called()
        with workspace_context(self.ws.pk):
            self.assertEqual(ReceiptLink.objects.count(), 3)
            self.assertEqual(Attempt.objects.count(), 1)
            self.assertEqual(Reservation.objects.count(), 1)

    def test_unrelated_or_stale_receipts_do_not_fill_a_batch(self):
        row = self.source()
        self.dispatch(row)
        self.send.reset_mock()
        self.receipt(recipient_id="919876543211")
        self.receipt(
            timestamp=str(int((timezone.now() - timedelta(minutes=6)).timestamp()))
        )
        self.assertIn("Reconciled 0", self.run_queue(limit=1))
        self.receipt("read")
        self.assertIn(f"Delivery {row.pk}: read", self.run_queue(limit=1))
        self.send.assert_not_called()
        with workspace_context(self.ws.pk):
            self.assertEqual(ReceiptLink.objects.count(), 1)

    def test_other_workspace_cannot_match_or_inspect_the_source(self):
        row = self.source()
        self.dispatch(row)
        self.receipt()
        self.send.reset_mock()
        self.assertIn("Reconciled 0", self.run_queue(workspace_id=self.foreign.pk))
        self.assertIn(f"Delivery {row.pk}: delivered", self.run_queue())
        self.send.assert_not_called()

    def test_stop_and_changed_contact_revision_do_not_discard_late_delivery_evidence(
        self,
    ):
        row = self.source()
        self.dispatch(row)
        change_contact(actor=self.owner, action="pause")
        self.receipt()
        self.send.reset_mock()
        self.assertIn(f"Delivery {row.pk}: delivered", self.run_queue())
        self.send.assert_not_called()

    def test_overlapping_workers_link_each_receipt_once(self):
        self.dispatch(self.source())
        self.receipt()
        self.send.reset_mock()
        self.concurrent(self.run_queue)
        with workspace_context(self.ws.pk):
            self.assertEqual(ReceiptLink.objects.count(), 1)
            self.assertEqual(Attempt.objects.count(), 1)
        self.send.assert_not_called()

    def test_limit_bounds_deliveries_and_next_run_drains_the_remainder(self):
        first = self.source()
        self.send.return_value = "wamid.first_bounded"
        self.dispatch(first)
        # Only the fictional fixture's mutable challenge timestamp is advanced
        # past its cooldown; the original delivery and attempt remain unchanged.
        self.contact.challenge_issued_at = timezone.now() - timedelta(minutes=2)
        self.contact.save(update_fields=["challenge_issued_at"])
        self.contact = self.paired()
        second = self.source()
        self.send.return_value = "wamid.second_bounded"
        self.dispatch(second)
        response = self.post_payload(
            status_payload(
                status_fact(message_id="wamid.first_bounded"),
                status_fact(message_id="wamid.second_bounded"),
            )
        )
        self.assertEqual(response.status_code, 200)
        self.send.reset_mock()
        self.assertIn(f"Delivery {first.pk}: delivered", self.run_queue(limit=1))
        with workspace_context(self.ws.pk):
            self.assertEqual(ReceiptLink.objects.count(), 1)
        self.assertIn(f"Delivery {second.pk}: delivered", self.run_queue(limit=1))
        self.assertIn("Reconciled 0", self.run_queue(limit=1))
        self.send.assert_not_called()

    def test_unresolved_claim_is_not_recovered_or_retried(self):
        row = self.source()
        _claim(self.ws.pk, row.pk)
        self.send.reset_mock()
        with patch(
            "apps.platform_whatsapp.dispatch.timezone.now",
            return_value=timezone.now() + timedelta(hours=1),
        ):
            self.assertIn("Reconciled 0", self.run_queue())
        self.assertEqual(self.attempts(row)[0].outcome, "claimed")
        self.send.assert_not_called()

    def test_invalid_limits_unknown_workspace_and_inherited_scope_fail_closed(self):
        for limit in (0, 101):
            with self.assertRaises(CommandError):
                self.run_queue(limit=limit)
        with self.assertRaises(CommandError):
            self.run_queue(workspace_id=999999)
        with workspace_context(self.ws.pk), self.assertRaises(CommandError):
            self.run_queue()
        self.send.assert_not_called()
