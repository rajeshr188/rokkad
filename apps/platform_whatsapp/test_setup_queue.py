"""Restricted-role queue boundaries; provider calls are fictional and mocked."""

from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from apps.tenancy.context import current_workspace_id, workspace_context
from .dispatch import dispatch_one
from .models import SetupRequest
from .services import change_contact
from .test_dispatch import DispatchFixture
from .test_intents import STORAGE
from .test_release_controls import fixture_pilot
from .test_transport import SEND
from .transport import TransportFailure


@override_settings(**SEND, STORAGES=STORAGE)
class SetupQueueTests(DispatchFixture, TransactionTestCase):
    def test_owner_confirmation_shows_recorded_status_and_repeating_does_not_send(self):
        with override_settings(
            PLATFORM_WHATSAPP_INTENTS_ENABLED=True,
            PLATFORM_WHATSAPP_DISPATCH_ENABLED=False,
            PLATFORM_WHATSAPP_ACCESS_TOKEN="",
        ):
            review = self.client.post(
                self.url, {"action": "review_setup", "workspace_slug": self.ws.slug}
            )
            token = review.context["setup_review"]["token"]
            html = review.content.decode()
            self.assertIn(self.url + "#whatsapp-feedback", html)
            self.assertLess(
                html.index("Review setup guidance"),
                html.index('<h2 class="h5">Your connection</h2>'),
            )
            confirmed = self.client.post(
                self.url, {"action": "confirm_setup", "token": token}
            )
            self.assertContains(confirmed, "Setup request recorded")
            self.assertContains(
                confirmed, "Confirming again does not send another copy."
            )
            self.assertContains(confirmed, "Queued")
            html = confirmed.content.decode()
            self.assertLess(
                html.index("Setup request recorded"),
                html.index('<h2 class="h5">Your connection</h2>'),
            )
            self.client.post(self.url, {"action": "confirm_setup", "token": token})
        with workspace_context(self.ws.pk):
            self.assertEqual(SetupRequest.objects.count(), 1)
        self.send.assert_not_called()

    def test_confirmation_of_capture_only_source_clearly_says_it_will_not_send(self):
        with override_settings(PLATFORM_WHATSAPP_INTENTS_ENABLED=False):
            review = self.client.post(
                self.url, {"action": "review_setup", "workspace_slug": self.ws.slug}
            )
            confirmed = self.client.post(
                self.url,
                {
                    "action": "confirm_setup",
                    "token": review.context["setup_review"]["token"],
                },
            )
        self.assertContains(confirmed, "Setup preview saved")
        self.assertContains(
            confirmed, "This request is saved as a preview and will not be sent."
        )
        self.send.assert_not_called()

    def test_owner_page_uses_source_scope_without_needing_worker_credentials(self):
        with override_settings(
            PLATFORM_WHATSAPP_INTENTS_ENABLED=True,
            PLATFORM_WHATSAPP_DISPATCH_ENABLED=False,
            PLATFORM_WHATSAPP_ACCESS_TOKEN="",
        ):
            response = self.client.get(self.url)
            self.assertContains(response, "can enter the current WhatsApp rollout")
            self.assertTrue(
                response.context["workspace_rows"][0]["setup_requests_enabled"]
            )
        with override_settings(PLATFORM_WHATSAPP_INTENTS_ENABLED=False):
            self.assertContains(self.client.get(self.url), "currently preview-only")
        self.send.assert_not_called()

    def queue(self, workspace_id=None, **options):
        output = StringIO()
        call_command(
            "dispatch_requested_whatsapp_setup",
            workspace_id=workspace_id or self.ws.pk,
            stdout=output,
            **options,
        )
        self.assertIsNone(current_workspace_id())
        return output.getvalue()

    def test_new_request_dispatches_once_and_preserves_source(self):
        row = self.source()
        self.assertIn("accepted", self.queue())
        self.assertIn("Reviewed 0", self.queue())
        self.send.assert_called_once()
        self.assertEqual(len(self.attempts(row)), 1)
        with workspace_context(self.ws.pk):
            self.assertEqual(SetupRequest.objects.count(), 1)

    def test_capture_and_expired_requests_are_not_promoted(self):
        row = self.source(capture=True)
        self.assertIn("Reviewed 0", self.queue())
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_expired_request_is_not_attempted(self):
        row = self.source()
        with patch(
            "apps.platform_whatsapp.management.commands.dispatch_requested_whatsapp_setup.timezone.now",
            return_value=row.expires_at + timedelta(seconds=1),
        ):
            self.assertIn("Reviewed 0", self.queue())
        self.send.assert_not_called()

    def test_source_from_before_window_is_not_backfilled(self):
        row = self.source()
        at = timezone.now()
        with override_settings(
            PLATFORM_WHATSAPP_PILOT=fixture_pilot(self, starts_at=at.isoformat())
        ):
            self.assertIn("Reviewed 0", self.queue())
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_unknown_acceptance_is_never_retried(self):
        row = self.source()
        self.send.side_effect = TransportFailure("provider_connection_uncertain")
        self.assertIn("unknown", self.queue())
        self.assertIn("Reviewed 0", self.queue())
        self.send.assert_called_once()
        self.assertEqual(len(self.attempts(row)), 1)

    def test_locked_first_attempt_guard_stops_racing_retryable_rejection(self):
        row = self.source()
        self.send.side_effect = TransportFailure(
            "provider_rejected", outcome="rejected", retryable=True, http_status=429
        )
        at = timezone.now()
        self.assertEqual(self.dispatch(row), "rejected")
        with patch(
            "apps.platform_whatsapp.dispatch.timezone.now",
            return_value=at + timedelta(minutes=2),
        ):
            self.assertEqual(
                dispatch_one(
                    workspace_id=self.ws.pk, delivery_id=row.pk, first_attempt_only=True
                ),
                "already_attempted",
            )
        self.send.assert_called_once()
        self.assertEqual(len(self.attempts(row)), 1)

    def test_concurrent_queue_runs_make_one_provider_request(self):
        row = self.source()
        self.concurrent(self.queue)
        self.send.assert_called_once()
        self.assertEqual(len(self.attempts(row)), 1)

    def test_stop_between_selection_and_dispatch_blocks_send(self):
        row = self.source()
        command = "apps.platform_whatsapp.management.commands.dispatch_requested_whatsapp_setup"

        def pause(**values):
            change_contact(actor=self.owner, action="pause")
            return dispatch_one(**values)

        with (
            patch(command + ".dispatch_one", side_effect=pause),
            self.assertRaises(CommandError),
        ):
            self.queue()
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))
        self.assertIsNone(current_workspace_id())

    def test_wrong_cohort_or_disabled_transport_fail_without_claim(self):
        row = self.source()
        for values in (
            {"PLATFORM_WHATSAPP_DISPATCH_ENABLED": False},
            {
                "PLATFORM_WHATSAPP_PILOT": fixture_pilot(
                    self,
                    cohort=[{"workspace_id": self.ws.pk, "owner_id": self.other.pk}],
                )
            },
            {"PLATFORM_WHATSAPP_PILOT": fixture_pilot(self, purposes=["paid"])},
        ):
            with (
                self.subTest(values=values),
                override_settings(**values),
                self.assertRaises(CommandError),
            ):
                self.queue()
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_scoped_queue_does_not_inspect_other_workspaces(self):
        row = self.source()
        self.assertIn("Reviewed 0", self.queue(self.foreign.pk))
        self.send.assert_not_called()
        self.assertFalse(self.attempts(row))

    def test_invalid_limits_fail_without_provider_io(self):
        self.source()
        for limit in (0, 101):
            with self.subTest(limit=limit), self.assertRaises(CommandError):
                self.queue(limit=limit)
        self.send.assert_not_called()
