"""Fictional one-owner pilot through native source/dispatch gates; no live IO."""

from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.tenancy.context import workspace_context
from .configuration import template_mapping, transport_blockers
from .controls import ZONE, pilot
from .intents import TEMPLATE_REVISION, confirm_setup, review_setup
from .models import Attempt, BudgetDay, Reservation, Suppression
from .services import digest
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from .test_transport import SEND
from .transport import TransportFailure


@override_settings(**SEND, STORAGES=STORAGE)
class JclPilotTests(DispatchFixture, TransactionTestCase):
    def setUp(self):
        super().setUp()
        # Unlike the broad transport fixture, exercise the actual release gates.
        self.gate.stop()
        self.quiet_gate.stop()
        day = timezone.now().astimezone(ZONE).date() + timedelta(days=1)
        self.now = datetime.combine(day, time(10), tzinfo=ZONE)
        fixture = self

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return (
                    fixture.now.astimezone(tz)
                    if tz
                    else fixture.now.replace(tzinfo=None)
                )

        # Field defaults keep the original timezone.now callable. Freeze its clock
        # too, so native source timestamps and policy time use the same day.
        clock = patch("django.utils.timezone.datetime", Clock)
        clock.start()
        self.addCleanup(clock.stop)
        self.consent(self.contact, subscription=False, service=False)
        policy = {
            "version": "fictional-one-owner-setup-pilot",
            "starts_at": datetime.combine(day, time(9), tzinfo=ZONE).isoformat(),
            "ends_at": datetime.combine(day, time(18), tzinfo=ZONE).isoformat(),
            "cohort": [{"workspace_id": self.ws.pk, "owner_id": self.owner.pk}],
            "purposes": ["setup"],
            "platform_limit": 1,
            "contact_limit": 1,
            "daily_spend_inr": "10.000000",
            "tariff": {
                "revision": "fictional-pilot-planning-values-not-provider-acceptance",
                "effective_from": day.isoformat(),
                "effective_until": day.isoformat(),
                "source_url": "https://whatsappbusiness.com/products/platform-pricing/",
                "currency": "INR",
                "market": "IN",
                "rates": {
                    "utility": "0.115000",
                    "marketing": "0.863100",
                    "authentication": "0.115000",
                    "authentication_international": "2.497100",
                    "service": "0.115000",
                },
            },
        }
        selected = override_settings(
            PLATFORM_WHATSAPP_INTENTS_ENABLED=True,
            PLATFORM_WHATSAPP_PILOT=policy,
            PLATFORM_WHATSAPP_TEMPLATES={
                "setup": {
                    "name": "rokkad_setup_help",
                    "language": "en",
                    "revision": TEMPLATE_REVISION,
                    "approved": True,
                }
            },
        )
        selected.enable()
        self.addCleanup(selected.disable)

    def native_source(self, workspace=None):
        reviewed = review_setup(
            actor=self.owner, workspace_slug=(workspace or self.ws).slug
        )
        return confirm_setup(actor=self.owner, token=reviewed["token"])

    def test_native_owner_review_maps_two_parameters_and_reserves_one_slot(self):
        self.assertEqual(transport_blockers(), [])
        row = self.native_source()
        self.assertFalse(row.capture_only)
        self.assertEqual(self.dispatch(row), "accepted")
        self.assertEqual(self.dispatch(row), "accepted")
        self.send.assert_called_once()
        template = self.send.call_args.args[0]["template"]
        self.assertEqual(template["name"], "rokkad_setup_help")
        self.assertEqual(template["language"], {"code": "en"})
        parameters = template["components"][0]["parameters"]
        self.assertEqual(
            parameters,
            [
                {"type": "text", "text": self.ws.name},
                {
                    "type": "text",
                    "text": "https://example.test"
                    + reverse(
                        "workspace_slug_settings_setup",
                        kwargs={"workspace_slug": self.ws.slug},
                    ),
                },
            ],
        )
        budget = BudgetDay.objects.get()
        self.assertEqual(budget.reserved_count, 1)
        self.assertEqual(budget.reserved_amount, Decimal("2.497100"))
        self.assertEqual(budget.spend_limit, Decimal("10"))
        with workspace_context(self.ws.pk):
            self.assertEqual(Reservation.objects.count(), 1)

    def test_stop_before_dispatch_blocks_native_intent_without_provider_call(self):
        row = self.native_source()
        self.assertEqual(self.post_payload(self.payload("STOP")).status_code, 200)
        self.assertTrue(
            Suppression.objects.filter(phone_hash=digest(self.contact.phone)).exists()
        )
        with self.assertRaises(ValidationError):
            self.dispatch(row)
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))
        self.assertFalse(BudgetDay.objects.exists())

    def test_unknown_acceptance_keeps_the_only_slot_and_cannot_resend(self):
        row = self.native_source()
        self.send.side_effect = TransportFailure("provider_connection_uncertain")
        self.assertEqual(self.dispatch(row), "unknown")
        self.assertEqual(self.dispatch(row), "unknown")
        self.assertEqual(BudgetDay.objects.get().reserved_count, 1)
        self.assertEqual(len(self.attempts(row)), 1)
        self.send.assert_called_once()

    def test_retryable_rejection_cannot_consume_a_second_attempt(self):
        row = self.native_source()
        self.send.side_effect = TransportFailure(
            "provider_rejected",
            outcome=Attempt.Outcome.REJECTED,
            retryable=True,
            http_status=429,
        )
        self.assertEqual(self.dispatch(row), "rejected")
        self.now += timedelta(minutes=30)
        self.assertIn(self.dispatch(row), {"deferred", "expired"})
        self.send.assert_called_once()
        self.assertEqual(BudgetDay.objects.get().reserved_count, 1)
        self.assertEqual(len(self.attempts(row)), 1)

    def test_other_owned_workspace_stays_capture_only(self):
        extra = self.make_workspace("fictional-outside-jcl-pilot", self.owner)
        self.consent(self.contact, workspace=extra, subscription=False, service=False)
        row = self.native_source(extra)
        self.assertTrue(row.capture_only)
        self.dispatch(row)
        self.send.assert_not_called()
        self.assertFalse(BudgetDay.objects.exists())

    def test_hold_flags_do_not_promote_an_existing_capture(self):
        with override_settings(PLATFORM_WHATSAPP_INTENTS_ENABLED=False):
            captured = self.native_source()
        replayed = self.native_source()
        self.assertEqual(replayed.pk, captured.pk)
        self.assertTrue(replayed.capture_only)
        self.dispatch(replayed)
        self.send.assert_not_called()
        with override_settings(PLATFORM_WHATSAPP_DISPATCH_ENABLED=False):
            with self.assertRaises(ValidationError):
                self.dispatch(replayed)

    def test_window_and_unapproved_template_fail_closed(self):
        row = self.native_source()
        with override_settings(PLATFORM_WHATSAPP_TEMPLATES={}):
            with self.assertRaises(ValidationError):
                template_mapping("setup", TEMPLATE_REVISION)
            with self.assertRaises(ValidationError):
                self.dispatch(row)
        self.now = self.now.replace(hour=18)
        with self.assertRaises(ValidationError):
            pilot()
        with self.assertRaises(ValidationError):
            self.dispatch(row)
        self.send.assert_not_called()
