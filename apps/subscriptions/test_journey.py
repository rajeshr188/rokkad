"""Customer-visible states must follow paid evidence and Workspace authority."""

from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from apps.orgs.models import Company, Membership, Role
from .access_policy import record_access_decision
from .models import Payment, RecurringAgreement, RecurringAgreementEvent, Subscription
from .test_recurring_cycles import CycleFixture
from .razorpay_service import RazorpayService


@override_settings(
    RAZORPAY_KEY_ID="rzp_test_fixture",
    RAZORPAY_KEY_SECRET="fixture",
    RAZORPAY_WEBHOOK_SECRET="webhook-fixture",
    BILLING_RECURRING_ENABLED=True,
    BILLING_TAX_RATE="18",
    BILLING_PUBLIC_PREPAID_PLAN_ID=0,
    BILLING_PUBLIC_RECURRING_BINDING_ID=0,
)
class SubscriptionJourneyTests(CycleFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def url(self, name, **kwargs):
        return reverse(
            "workspace_subscriptions:" + name,
            kwargs={"workspace_slug": self.workspace.slug, **kwargs},
        )

    def status(self):
        return self.client.get(
            self.url("recurring-status", agreement_id=self.agreement.pk)
        )

    def test_invoice_history_paginates_and_never_crosses_workspace(self):
        self.record("one")
        self.record("two")
        with patch("apps.subscriptions.views.InvoiceListView.paginate_by", 1):
            first = self.client.get(self.url("invoice-list"))
            second = self.client.get(self.url("invoice-list") + "?page=2")
        self.assertContains(first, "RCY-inv_two")
        self.assertNotContains(first, "RCY-inv_one")
        self.assertContains(second, "RCY-inv_one")
        other = Company.all_objects.create(
            name="Other invoices",
            schema_name="other-invoices",
            owner=self.owner,
            creator=self.owner,
        )
        Membership.objects.create(
            company=other, user=self.owner, role=Role.objects.get(name="Owner")
        )
        page = self.client.get(
            reverse("workspace_subscriptions:invoice-list", args=[other.slug])
        )
        self.assertContains(page, "No invoices yet")
        self.assertNotContains(page, "RCY-inv_two")

    def test_extension_deadline_is_current_and_trial_dates_are_history(self):
        Subscription.objects.create(
            company=self.workspace,
            plan=self.plan,
            status="trial",
            trial_end_date=self.now - timedelta(days=12),
        )
        self.other.is_superuser = True
        self.other.save(update_fields=["is_superuser"])
        grant = record_access_decision(
            workspace=self.workspace,
            actor=self.other,
            mode="full",
            expires_at=self.now + timedelta(days=4),
            reason="Fictional access extension",
        )
        page = self.client.get(self.url("dashboard"))
        self.assertEqual(page.context["current_access"].until, grant.expires_at)
        self.assertContains(page, "Original grace-period end")
        self.assertNotContains(page, "Read-only access begins")

    def test_paid_summary_uses_frozen_price_and_entitlements(self):
        self.record()
        from .models import Plan

        Plan.objects.filter(pk=self.plan.pk).update(price=9999, max_users=99)
        page = self.client.get(self.url("dashboard"))
        self.assertContains(page, "₹1768.82")
        self.assertContains(page, "1 of 6 seats")
        self.assertNotContains(page, "9999")
        self.assertNotContains(page, "of 99 seats")

    def test_next_payment_uses_latest_verified_provider_schedule_not_paid_end(self):
        self.record()
        scheduled = self.now + timedelta(days=20)
        self.provider_agreement.update(
            charge_at=int(scheduled.timestamp()), remaining_count=11
        )
        response = self.client.post(
            self.url("recurring-refresh", agreement_id=self.agreement.pk), follow=True
        )
        self.assertEqual(response.context["next_payment_at"], scheduled)
        self.assertContains(response, "Next scheduled payment")
        self.assertNotEqual(
            response.context["next_payment_at"], Subscription.objects.get().end_date
        )
        # A newer webhook/status observation without schedule invalidates the old display.
        RecurringAgreement.objects.filter(pk=self.agreement.pk).update(
            verified_at=self.now + timedelta(minutes=1)
        )
        self.assertNotContains(
            self.client.get(self.url("dashboard")), "Next scheduled payment"
        )

    def test_invalid_or_cancelled_schedule_is_not_presented(self):
        self.record()
        url = self.url("recurring-refresh", agreement_id=self.agreement.pk)
        for value in (
            None,
            True,
            "1770000000",
            -1,
            10**30,
            int(self.now.timestamp()) - 1,
        ):
            with self.subTest(value=value):
                self.provider_agreement.update(charge_at=value, remaining_count=11)
                self.assertNotContains(
                    self.client.post(url, follow=True), "Next scheduled payment"
                )
        self.provider_agreement.update(
            charge_at=int((self.now + timedelta(days=20)).timestamp()),
            remaining_count=11,
        )
        self.assertContains(
            self.client.post(url, follow=True), "Next scheduled payment"
        )
        RecurringAgreementEvent.objects.create(
            agreement=self.agreement, event_type="cancel.requested"
        )
        self.assertNotContains(
            self.client.get(self.url("dashboard")), "Next scheduled payment"
        )

    def test_authorization_and_provider_active_status_do_not_claim_payment(self):
        RecurringAgreementEvent.objects.create(
            agreement=self.agreement,
            event_type="authorization.verified",
            detail={"payment_id": "pay_auth"},
        )
        before = (
            Subscription.objects.count(),
            Payment.objects.count(),
            self.agreement.events.count(),
        )
        with patch.object(RazorpayService, "get_subscription") as provider:
            response = self.status()
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["state"], "pending")
            self.assertIn("no-store", response["Cache-Control"])
            provider.assert_not_called()
        self.assertEqual(
            before,
            (
                Subscription.objects.count(),
                Payment.objects.count(),
                self.agreement.events.count(),
            ),
        )

    def test_capture_applied_once_shows_active_and_no_repurchase_prompt(self):
        cycle = self.record()
        before = Subscription.objects.values().get()
        with patch.object(RazorpayService, "get_subscription") as provider:
            for _ in range(2):
                self.assertEqual(self.status().json()["state"], "active")
            provider.assert_not_called()
        self.assertEqual(
            self.status().json()["paid_until"], cycle.period_end.isoformat()
        )
        page = self.client.get(self.url("dashboard"))
        self.assertContains(page, "Manage subscription")
        self.assertContains(page, "Invoices and receipts")
        self.assertContains(page, "check the next payment date")
        self.assertNotContains(page, "Renew or View Plans")
        self.assertNotContains(page, "Update Billing Details")
        self.assertNotContains(page, "Prefer to pay once")
        self.assertEqual(before, Subscription.objects.values().get())

    def test_held_future_payment_never_claims_active(self):
        self.add_cycle(
            "future", self.now + timedelta(days=1), self.now + timedelta(days=31)
        )
        self.record("future")
        result = self.status().json()
        self.assertEqual(result["state"], "review")
        self.assertIsNone(result["paid_until"])

    def test_expired_paid_time_and_explicit_restriction_do_not_claim_active(self):
        self.record("one")
        self.assertEqual(self.status().json()["state"], "recorded")
        self.record()
        self.other.is_superuser = True
        self.other.save(update_fields=["is_superuser"])
        record_access_decision(
            workspace=self.workspace,
            actor=self.other,
            mode="read_only",
            expires_at=self.now + timedelta(days=2),
            reason="Fictional restriction",
        )
        self.assertEqual(self.status().json()["state"], "recorded")

    def test_refunded_payment_cannot_produce_success(self):
        self.record()
        # Use the existing signed refund service instead of bypassing immutable payment guards.
        from .recovery import process_refund_webhook

        refund = {
            "id": "rfnd_journey",
            "payment_id": "pay_two",
            "amount": 176882,
            "status": "processed",
            "currency": "INR",
        }
        self.payments["pay_two"].update(status="refunded", amount_refunded=176882)
        with patch.object(RazorpayService, "get_refund", return_value=refund):
            process_refund_webhook({"payload": {"refund": {"entity": refund}}})
        self.assertNotEqual(self.status().json()["state"], "active")

    def test_status_is_owner_and_workspace_scoped(self):
        other_workspace = Company.all_objects.create(
            name="Other journey",
            schema_name="other-journey",
            owner=self.owner,
            creator=self.owner,
        )
        Membership.objects.create(
            company=other_workspace,
            user=self.owner,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        url = reverse(
            "workspace_subscriptions:recurring-status",
            kwargs={
                "workspace_slug": other_workspace.slug,
                "agreement_id": self.agreement.pk,
            },
        )
        self.assertEqual(self.client.get(url).status_code, 404)
        Membership.objects.create(
            company=self.workspace,
            user=self.other,
            role=Role.objects.get_or_create(name="Member")[0],
        )
        self.client.force_login(self.other)
        self.assertEqual(self.status().status_code, 403)

    def test_cancellation_request_and_confirmation_keep_paid_time(self):
        self.record()
        before = Subscription.objects.values().get()
        RecurringAgreementEvent.objects.create(
            agreement=self.agreement, event_type="cancel.requested"
        )
        page = self.client.get(self.url("recurring"))
        self.assertContains(page, "Cancellation requested")
        self.assertContains(page, "future charges may still occur")
        self.assertNotContains(page, 'name="confirm_cancel"')
        RecurringAgreement.objects.filter(pk=self.agreement.pk).update(
            provider_status="cancelled"
        )
        page = self.client.get(self.url("recurring"))
        self.assertContains(page, "Automatic renewals have stopped")
        self.assertEqual(self.status().json()["state"], "active")
        self.assertEqual(before, Subscription.objects.values().get())

    def test_failed_renewal_keeps_paid_access_and_explains_attention(self):
        self.record()
        RecurringAgreement.objects.filter(pk=self.agreement.pk).update(
            provider_status="pending"
        )
        page = self.client.get(self.url("recurring"))
        self.assertContains(page, "A payment needs attention")
        self.assertContains(page, "Razorpay may retry")
        self.assertNotContains(page, 'id="recurring-authorize"')

    def test_setup_context_survives_monthly_screen_and_status_refresh(self):
        page = self.client.get(
            self.url("recurring") + "?setup_step=terms&setup_path=paper"
        )
        self.assertContains(page, "Continue business setup")
        self.assertContains(page, 'name="setup_step" value="terms"')
        response = self.client.post(
            self.url("recurring-refresh", agreement_id=self.agreement.pk),
            {"setup_step": "terms", "setup_path": "paper"},
        )
        self.assertEqual(
            response.url, self.url("recurring") + "?setup_step=terms&setup_path=paper"
        )
        response = self.client.post(
            self.url("recurring-refresh", agreement_id=self.agreement.pk),
            {"setup_step": "https://evil.invalid", "setup_path": "paper"},
        )
        self.assertEqual(response.url, self.url("recurring"))
