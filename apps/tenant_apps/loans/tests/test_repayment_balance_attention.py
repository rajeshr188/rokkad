"""Unavailable servicing balances are displayed without weakening payment guards."""

from datetime import date

from django.test import override_settings
from django.urls import reverse

from .test_opening_release import OpeningReleaseFixture


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class RepaymentBalanceAttentionTests(OpeningReleaseFixture):
    def client_and_path(self):
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        return client, reverse(
            "workspace_loans:pawn_loan_repay", args=[self.tenant.slug, self.loan.pk]
        )

    def test_cutover_date_get_displays_the_restriction_without_posting(self):
        self.day = date(2021, 1, 20)
        client, path = self.client_and_path()
        before = list(self.loan.loan_events.values())
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["form"].is_bound)
        self.assertIsNone(response.context["balance"])
        self.assertContains(response, "Opening servicing must be after cutover")
        self.assertContains(response, "Do not assume the amount due is zero")
        self.assertContains(response, 'value="confirm" disabled')
        self.assertEqual(list(self.loan.loan_events.values()), before)

    def test_cutover_date_post_still_rejects_payment_without_creating_events(self):
        self.day = date(2021, 1, 20)
        client, path = self.client_and_path()
        before = list(self.loan.loan_events.values())
        response = client.post(
            path,
            {"amount": "100", "request_key": "blocked-cutover", "action": "confirm"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertIsNone(response.context["balance"])
        self.assertEqual(list(self.loan.loan_events.values()), before)

    def test_after_cutover_get_keeps_normal_balance_and_payment_controls(self):
        self.day = date(2021, 1, 21)
        client, path = self.client_and_path()
        response = client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["balance_error"])
        self.assertEqual(response.context["balance"].total_due, 1000)
        self.assertNotContains(response, 'value="confirm" disabled')
