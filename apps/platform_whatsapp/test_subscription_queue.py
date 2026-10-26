"""Fictional billing sources and mocked transport under actual restricted RLS."""

import json
import uuid
from datetime import timedelta, time as clock_time
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import CommandError, call_command
from django.db import transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from apps.platform_mail.models import Delivery as EmailDelivery
from apps.subscriptions.billing import start_trial
from apps.subscriptions.checkout import _apply_capture
from apps.subscriptions.models import Payment, Plan, Subscription, SubscriptionEvent
from apps.subscriptions.notifications import send_checkout_receipt
from apps.subscriptions import test_checkout as checkout_tests
from apps.tenancy.context import current_workspace_id, workspace_context

from .dispatch import dispatch_one
from .models import BudgetDay, Delivery, TrialReminder
from .services import change_contact
from .subscription_queue import process_subscription_queue
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from .test_release_controls import SEND4, fixture_pilot
from .transport import TransportFailure


@override_settings(**SEND4, STORAGES=STORAGE, PLATFORM_WHATSAPP_INTENTS_ENABLED=True)
class SubscriptionQueueTests(DispatchFixture, TransactionTestCase):
    def setUp(self):
        super().setUp()
        self.at = timezone.now()
        subscription_policy = override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(
                self, purposes=["trial", "paid", "ending"]
            )
        )
        subscription_policy.enable()
        self.addCleanup(subscription_policy.disable)
        self.queue_gate = patch(
            "apps.platform_whatsapp.subscription_queue.time",
            side_effect=lambda hour: clock_time(0) if hour == 9 else clock_time(23, 59),
        )
        self.queue_gate.start()
        self.gate.stop()
        self.send.side_effect = lambda payload: "wamid.subscription_" + uuid.uuid4().hex
        self.owner.email = "subscription-owner@example.test"
        self.owner.save(update_fields=["email"])
        self.workspace = self.ws
        self.plan = Plan.objects.create(
            name="Fictional subscription",
            tier="starter",
            price=Decimal("100.00"),
            trial_days=2,
            max_users=6,
        )
        self.order_mock = patch(
            "apps.subscriptions.razorpay_service.RazorpayService.create_order",
            side_effect=lambda **kw: {
                "id": "order_" + kw["receipt"],
                "amount": kw["amount"],
                "currency": "INR",
            },
        ).start()

    order = checkout_tests.CheckoutTests.order
    payment = checkout_tests.CheckoutTests.payment

    def trial(self):
        sub = start_trial(workspace=self.ws, plan=self.plan, actor=self.owner)
        return sub, SubscriptionEvent.objects.get(
            subscription=sub, event_type="trial.started"
        )

    def paid(self, *, mode="live"):
        with override_settings(
            BILLING_PROVIDER_MODE=mode,
            RAZORPAY_KEY_ID=f"rzp_{mode}_fixture",
            BILLING_TAX_RATE="0",
            BILLING_SELLER_NAME="Fictional Seller",
            BILLING_SELLER_ADDRESS="1 Example Street",
            BILLING_SELLER_TAX_STATUS="unregistered",
        ):
            invoice = self.order()
            with workspace_context(self.ws.pk):
                _apply_capture(invoice_id=invoice.pk, payment=self.payment(invoice))
        return invoice

    def rows(self):
        with workspace_context(self.ws.pk):
            return list(Delivery.objects.order_by("pk"))

    def turn(self, **values):
        report = process_subscription_queue(workspace_id=self.ws.pk, **values)
        self.assertIsNone(current_workspace_id())
        return report

    def test_new_trial_confirmation_and_one_reminder_dispatch_once(self):
        sub, event = self.trial()
        before = (sub.status, sub.trial_end_date)
        report = self.turn()
        self.assertEqual([v["status"] for v in report["results"]], ["accepted"])
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(self.turn()["results"][0]["status"], "accepted")
        self.assertEqual({r.purpose for r in self.rows()}, {"trial", "ending"})
        self.assertEqual(self.send.call_count, 2)
        self.assertFalse(self.turn()["results"])
        self.assertEqual(self.send.call_count, 2)
        sub.refresh_from_db()
        self.assertEqual((sub.status, sub.trial_end_date), before)
        self.assertFalse(Payment.objects.exists())
        self.assertFalse(EmailDelivery.objects.exists())
        with workspace_context(self.ws.pk):
            self.assertEqual(TrialReminder.objects.get().trial_event_id, event.pk)
            self.assertTrue(all(len(self.attempts(r)) == 1 for r in self.rows()))

    def test_paid_capture_keeps_email_and_money_independent(self):
        invoice = self.paid()
        self.assertEqual(len(self.rows()), 1)
        report = self.turn()
        self.assertEqual(report["results"][0]["status"], "accepted")
        self.assertEqual(self.rows()[0].invoice_id, invoice.pk)
        self.send.assert_called_once()
        self.assertEqual(EmailDelivery.objects.filter(invoice=invoice).count(), 1)
        send_checkout_receipt(invoice.pk)
        self.assertFalse(self.turn()["results"])
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "paid")
        self.assertEqual(Payment.objects.get(invoice=invoice).status, "captured")

    def test_test_payment_cannot_use_live_sender(self):
        self.paid(mode="test")
        self.assertEqual(self.turn()["results"][0]["status"], "blocked")
        self.send.assert_not_called()
        self.assertFalse(self.attempts(self.rows()[0]))

    def test_no_subscription_consent_means_no_confirmation_or_reminder(self):
        self.consent(self.contact, subscription=False)
        self.trial()
        self.assertFalse(self.turn()["results"])
        self.assertFalse(self.rows())
        self.send.assert_not_called()

    def test_late_consent_does_not_backfill_trial_confirmation(self):
        self.consent(self.contact, subscription=False)
        sub, _ = self.trial()
        with patch(
            "django.utils.timezone.now", return_value=self.at + timedelta(seconds=1)
        ):
            self.consent(self.contact)
            report = self.turn()
        self.assertEqual([r.purpose for r in self.rows()], ["ending"])
        self.assertEqual(len(report["results"]), 1)
        self.assertEqual(
            Subscription.objects.get(pk=sub.pk).trial_end_date, sub.trial_end_date
        )

    def test_captured_history_never_promotes_including_existing_reminder(self):
        from .reminders import queue_trial_reminder

        with override_settings(PLATFORM_WHATSAPP_INTENTS_ENABLED=False):
            self.trial()
            queue_trial_reminder(workspace_id=self.ws.pk)
        self.assertEqual(len(self.rows()), 2)
        self.assertFalse(self.turn()["results"])
        self.assertTrue(all(row.capture_only for row in self.rows()))
        self.send.assert_not_called()

    def test_old_confirmation_is_not_backfilled_by_new_window(self):
        self.trial()
        future = self.at + timedelta(seconds=1)
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, starts_at=future.isoformat())
        ):
            with patch("django.utils.timezone.now", return_value=future):
                self.assertEqual(len(self.turn()["results"]), 1)
        sent = self.send.call_args.args[0]["template"]["name"]
        self.assertEqual(sent, "fictional_ending")

    def test_stale_trial_does_not_block_current_paid_confirmation(self):
        self.trial()
        self.paid()
        report = self.turn()
        self.assertEqual(
            [r["status"] for r in report["results"]], ["blocked", "accepted"]
        )
        self.send.assert_called_once()
        self.assertEqual(
            self.send.call_args.args[0]["template"]["name"], "fictional_paid"
        )

    def test_only_named_subscription_purposes_are_selected(self):
        setup = self.source()
        self.trial()
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, purposes=["trial"])
        ):
            self.assertEqual(len(self.turn()["results"]), 1)
        self.assertFalse(self.attempts(setup))
        self.assertEqual([r.purpose for r in self.rows()], ["setup", "trial"])
        self.assertEqual(
            self.send.call_args.args[0]["template"]["name"], "fictional_trial"
        )

    def test_missing_ending_permission_does_not_create_reminder(self):
        self.trial()
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, purposes=["paid"])
        ):
            self.assertFalse(self.turn()["results"])
        with workspace_context(self.ws.pk):
            self.assertFalse(TrialReminder.objects.exists())
        self.send.assert_not_called()

    def test_unavailable_controls_fail_before_creating_reminder(self):
        self.trial()
        for changes in (
            {"PLATFORM_WHATSAPP_INTENTS_ENABLED": False},
            {"PLATFORM_WHATSAPP_DISPATCH_ENABLED": False},
            {"PLATFORM_WHATSAPP_TEMPLATES": {}},
            {"PLATFORM_WHATSAPP_PILOT": fixture_pilot(self, purposes=["setup"])},
            {
                "PLATFORM_WHATSAPP_PILOT": fixture_pilot(
                    self,
                    cohort=[{"workspace_id": self.ws.pk, "owner_id": self.other.pk}],
                )
            },
            {
                "PLATFORM_WHATSAPP_PILOT": fixture_pilot(
                    self, ends_at=self.at.isoformat()
                )
            },
        ):
            with (
                self.subTest(changes=changes),
                override_settings(**changes),
                self.assertRaises(ValidationError),
            ):
                self.turn()
        with workspace_context(self.ws.pk):
            self.assertFalse(TrialReminder.objects.exists())
        self.send.assert_not_called()

    def test_quiet_hours_create_neither_source_nor_attempt(self):
        self.trial()
        self.queue_gate.stop()
        for hour in (8, 18):
            with patch(
                "django.utils.timezone.now",
                return_value=timezone.localtime(self.at).replace(hour=hour),
            ):
                report = self.turn()
            self.assertFalse(report["window_open"])
            self.assertIsNone(report["reminder_delivery_id"])
            self.assertFalse(report["results"])
        self.send.assert_not_called()

    def test_budget_defers_without_retrying_or_releasing_reservations(self):
        self.trial()
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, platform_limit=1)
        ):
            self.assertEqual(self.turn()["results"][0]["status"], "accepted")
            report = self.turn()
        self.assertIn(report["results"][0]["status"], {"deferred", "expired"})
        self.assertEqual(BudgetDay.objects.get().reserved_count, 1)
        self.send.assert_called_once()

    def test_retryable_rejection_is_never_automatically_retried(self):
        self.paid()
        self.send.side_effect = TransportFailure(
            "provider_rejected", outcome="rejected", retryable=True, http_status=429
        )
        self.assertEqual(self.turn()["results"][0]["status"], "rejected")
        with patch(
            "django.utils.timezone.now", return_value=self.at + timedelta(minutes=3)
        ):
            self.assertFalse(self.turn()["results"])
        self.send.assert_called_once()

    def test_unknown_acceptance_preserves_reservation_without_retry(self):
        self.paid()
        self.send.side_effect = TransportFailure("provider_connection_uncertain")
        self.assertEqual(self.turn()["results"][0]["status"], "unknown")
        self.assertFalse(self.turn()["results"])
        self.assertEqual(BudgetDay.objects.get().reserved_count, 1)
        self.send.assert_called_once()

    def test_concurrent_runs_make_one_attempt_per_source(self):
        self.trial()
        self.concurrent(self.turn)
        self.assertEqual(self.send.call_count, 2)
        self.assertTrue(all(len(self.attempts(row)) == 1 for row in self.rows()))

    def test_stop_after_selection_blocks_dispatch(self):
        self.paid()

        def stop(**values):
            change_contact(actor=self.owner, action="pause")
            return dispatch_one(**values)

        with patch(
            "apps.platform_whatsapp.subscription_queue.dispatch_one", side_effect=stop
        ):
            self.assertEqual(self.turn()["results"][0]["status"], "blocked")
        self.send.assert_not_called()

    def test_expired_and_foreign_rows_are_not_selected(self):
        self.paid()
        with patch(
            "django.utils.timezone.now", return_value=self.at + timedelta(days=8)
        ):
            self.assertFalse(self.turn()["results"])
        report = process_subscription_queue(workspace_id=self.foreign.pk)
        self.assertFalse(report["results"])
        self.send.assert_not_called()

    def test_queue_requires_standalone_scoped_restricted_role(self):
        with transaction.atomic(), self.assertRaises(PermissionDenied):
            self.turn()
        with workspace_context(self.ws.pk), self.assertRaises(PermissionDenied):
            self.turn()
        with (
            patch(
                "apps.platform_whatsapp.dispatch.check_restricted_runtime_role",
                return_value=["unsafe"],
            ),
            self.assertRaises(PermissionDenied),
        ):
            self.turn()
        self.send.assert_not_called()

    def test_command_output_is_structured_and_limits_are_validated(self):
        output = StringIO()
        call_command(
            "process_subscription_whatsapp", workspace_id=self.ws.pk, stdout=output
        )
        self.assertEqual(json.loads(output.getvalue())["results"], [])
        for workspace_id, limit in ((0, 1), (self.ws.pk, 0), (self.ws.pk, 101)):
            with self.assertRaises(CommandError):
                call_command(
                    "process_subscription_whatsapp",
                    workspace_id=workspace_id,
                    limit=limit,
                    stdout=StringIO(),
                )
        self.send.assert_not_called()
