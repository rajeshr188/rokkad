from datetime import timedelta
from decimal import Decimal
import hashlib
import hmac
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import DatabaseError, IntegrityError
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from apps.orgs.models import Company, Membership, Role
from apps.subscriptions import entitlements
from apps.subscriptions.billing import effective_billing_state, transition_subscription
from apps.subscriptions.models import (
    Plan,
    ProviderWebhookEvent,
    Subscription,
    SubscriptionEntitlement,
    SubscriptionEvent,
)
from apps.subscriptions.services import ensure_entitlements_for_subscription
from apps.subscriptions import views


class Phase4BillingTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="billing-owner")
        self.workspace = Company.all_objects.create(
            name="Billing Workspace",
            schema_name="billing-workspace",
            owner=self.owner,
            creator=self.owner,
        )
        self.plan = Plan.objects.create(
            name="Pilot",
            tier=Plan.PlanTierChoices.STARTER,
            price=Decimal("1000.00"),
            description="Pilot plan",
            max_users=7,
            has_api_access=True,
        )
        self.subscription = Subscription.objects.create(
            company=self.workspace,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
        )

    def test_expired_trial_is_derived_without_mutating_stored_status(self):
        self.subscription.trial_end_date = timezone.now() - timedelta(seconds=1)
        self.subscription.save(update_fields=["trial_end_date"])

        decision = effective_billing_state(self.subscription)
        self.subscription.refresh_from_db()

        self.assertEqual(decision.status, Subscription.StatusChoices.PAST_DUE)
        self.assertFalse(decision.commercially_available)
        self.assertEqual(self.subscription.status, Subscription.StatusChoices.TRIAL)

    def test_paid_access_expires_at_exact_end_without_mutating_evidence(self):
        Subscription.objects.filter(pk=self.subscription.pk).update(status="active")
        self.subscription.refresh_from_db()
        end = self.subscription.end_date
        revision = self.subscription.updated_at
        self.assertTrue(
            effective_billing_state(
                self.subscription, at=end - timedelta(microseconds=1)
            ).commercially_available
        )
        for at in (end, end + timedelta(seconds=1)):
            decision = effective_billing_state(self.subscription, at=at)
            self.assertEqual(decision.status, "expired")
            self.assertEqual(decision.reason, "SUBSCRIPTION_EXPIRED")
            self.assertFalse(decision.commercially_available)
            self.assertTrue(decision.recovery_only)
        self.subscription.refresh_from_db()
        self.assertEqual(self.subscription.status, "active")
        self.assertEqual(self.subscription.updated_at, revision)
        self.assertFalse(SubscriptionEvent.objects.exists())

    def test_missing_paid_end_fails_closed_and_future_end_does_not_override_status(
        self,
    ):
        from types import SimpleNamespace

        self.assertFalse(
            effective_billing_state(
                SimpleNamespace(status="active", end_date=None)
            ).commercially_available
        )
        for status in ("cancelled", "expired", "past_due"):
            decision = effective_billing_state(
                SimpleNamespace(
                    status=status, end_date=timezone.now() + timedelta(days=30)
                )
            )
            self.assertFalse(decision.commercially_available)
            self.assertEqual(decision.status, status)

    def test_expired_paid_term_denies_features_and_limits_even_with_override(self):
        ensure_entitlements_for_subscription(self.subscription)
        row = self.subscription.entitlements.get(feature_code="workspace.max_members")
        row.source = "override"
        row.override_reason = "Test capacity override"
        row.override_actor = self.owner
        row.save()
        Subscription.objects.filter(pk=self.subscription.pk).update(
            status="active", end_date=timezone.now() - timedelta(days=8)
        )
        self.assertFalse(entitlements.enabled(self.workspace, "api.access"))
        self.assertIsNone(entitlements.limit(self.workspace, "workspace.max_members"))
        row.refresh_from_db()
        self.assertEqual(row.source, "override")

    def test_transition_is_locked_event_backed_and_idempotent(self):
        activated, changed = transition_subscription(
            subscription=self.subscription,
            target_status=Subscription.StatusChoices.ACTIVE,
            event_type="payment.captured",
            payload={"provider_event_id": "evt-1"},
        )
        repeated, repeated_changed = transition_subscription(
            subscription=activated,
            target_status=Subscription.StatusChoices.ACTIVE,
            event_type="payment.captured",
            payload={"provider_event_id": "evt-1"},
        )

        self.assertTrue(changed)
        self.assertFalse(repeated_changed)
        self.assertEqual(repeated.status, Subscription.StatusChoices.ACTIVE)
        self.assertEqual(SubscriptionEvent.objects.count(), 1)

    def test_invalid_transition_fails_closed(self):
        with self.assertRaises(ValidationError):
            transition_subscription(
                subscription=self.subscription,
                target_status=Subscription.StatusChoices.EXPIRED,
                event_type="invalid",
            )

    def test_entitlements_are_namespaced_typed_and_missing_fails_closed(self):
        transition_subscription(
            subscription=self.subscription,
            target_status=Subscription.StatusChoices.ACTIVE,
            event_type="payment.captured",
        )
        ensure_entitlements_for_subscription(self.subscription)

        self.assertTrue(entitlements.enabled(self.workspace, "api.access"))
        self.assertEqual(entitlements.limit(self.workspace, "workspace.max_members"), 7)
        self.assertFalse(entitlements.enabled(self.workspace, "unknown.feature"))
        self.assertIsNone(entitlements.limit(self.workspace, "unknown.limit"))

    def test_plan_projection_preserves_explicit_override(self):
        row = SubscriptionEntitlement.objects.create(
            subscription=self.subscription,
            feature_code="workspace.max_members",
            enabled=True,
            value="99",
            source="override",
            override_actor=self.owner,
            override_reason="Contracted pilot capacity",
        )

        ensure_entitlements_for_subscription(self.subscription)
        row.refresh_from_db()

        self.assertEqual(row.value, "99")
        self.assertEqual(row.source, "override")

    def test_provider_event_identity_is_unique_per_provider(self):
        ProviderWebhookEvent.objects.create(
            provider="razorpay", provider_event_id="evt-1"
        )
        with self.assertRaises(IntegrityError):
            ProviderWebhookEvent.objects.create(
                provider="razorpay", provider_event_id="evt-1"
            )

    def test_default_plan_catalog_is_idempotent_and_contains_no_retired_capacity(self):
        Plan.objects.all().delete()

        call_command("create_default_plans", verbosity=0)
        call_command("create_default_plans", verbosity=0)

        self.assertEqual(Plan.objects.count(), 3)
        self.assertEqual(
            set(Plan.objects.values_list("tier", flat=True)),
            set(Plan.PlanTierChoices.values),
        )
        self.assertFalse(
            Plan.objects.filter(
                max_products__gt=0,
            ).exists()
        )
        self.assertFalse(Plan.objects.filter(max_warehouses__gt=0).exists())
        self.assertFalse(Plan.objects.filter(has_multi_warehouse=True).exists())

    @override_settings(RAZORPAY_WEBHOOK_SECRET="phase4-secret")
    def test_webhook_replay_is_acknowledged_without_reprocessing(self):
        body = json.dumps({"event": "payment.authorized", "payload": {}}).encode()
        signature = hmac.new(b"phase4-secret", body, hashlib.sha256).hexdigest()
        factory = RequestFactory()

        with patch.object(
            views.RazorpayService, "handle_payment_webhook", return_value=True
        ) as handler:
            first = views.razorpay_webhook(
                factory.post(
                    "/subscriptions/webhook/razorpay/",
                    data=body,
                    content_type="application/json",
                    HTTP_X_RAZORPAY_SIGNATURE=signature,
                    HTTP_X_RAZORPAY_EVENT_ID="evt-replay",
                )
            )
            second = views.razorpay_webhook(
                factory.post(
                    "/subscriptions/webhook/razorpay/",
                    data=body,
                    content_type="application/json",
                    HTTP_X_RAZORPAY_SIGNATURE=signature,
                    HTTP_X_RAZORPAY_EVENT_ID="evt-replay",
                )
            )

        self.assertEqual((first.status_code, second.status_code), (200, 200))
        handler.assert_called_once()
        self.assertEqual(ProviderWebhookEvent.objects.count(), 1)


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class BillingMiddlewareAcceptanceTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            username="no-billing-owner", password="test"
        )
        self.workspace = Company.all_objects.create(
            name="No Billing Workspace",
            schema_name="no-billing-workspace",
            owner=self.owner,
            creator=self.owner,
        )
        owner_role, _ = Role.objects.get_or_create(name="Owner")
        Membership.objects.create(
            user=self.owner,
            company=self.workspace,
            role=owner_role,
        )
        self.client.force_login(self.owner)

    def create_subscription(self, *, status, trial_end_date=None):
        plan = Plan.objects.create(
            name=f"{status} plan",
            tier=Plan.PlanTierChoices.STARTER,
            price=Decimal("100.00"),
            description="Middleware acceptance plan",
        )
        subscription = Subscription.objects.create(
            company=self.workspace,
            plan=plan,
            end_date=timezone.now() + timedelta(days=30),
        )
        subscription.status = status
        subscription.trial_end_date = trial_end_date
        subscription.save(update_fields=["status", "trial_end_date"])
        return subscription

    def test_business_app_is_blocked_when_workspace_has_no_subscription(self):
        response = self.client.get("/w/no-billing-workspace/parties/")

        self.assertRedirects(
            response,
            "/w/no-billing-workspace/settings/billing/plans/",
            fetch_redirect_response=False,
        )

    @override_settings(
        BILLING_ALLOW_TRIAL_START=True,
        BILLING_PUBLIC_TRIAL_PLAN_ID=0,
        BILLING_CHECKOUT_ENABLED=False,
        BILLING_RECURRING_ENABLED=False,
    )
    def test_plan_page_shows_setup_when_no_self_service_offer_is_available(self):
        response = self.client.get("/w/no-billing-workspace/settings/billing/plans/")
        self.assertContains(
            response,
            "Self-service trial and subscription signup are currently unavailable.",
        )
        self.assertContains(response, "Continue business setup")
        self.assertContains(response, "/w/no-billing-workspace/settings/setup/")
        self.assertNotContains(response, "Start 30-day free trial")

    def test_billing_evaluation_error_fails_closed(self):
        with patch(
            "django_project.middleware.Subscription.objects.filter",
            side_effect=DatabaseError("billing unavailable"),
        ):
            response = self.client.get("/w/no-billing-workspace/parties/")

        self.assertEqual(response.status_code, 503)

    def test_active_subscription_allows_business_app(self):
        self.create_subscription(status=Subscription.StatusChoices.ACTIVE)

        response = self.client.get("/w/no-billing-workspace/parties/")

        self.assertEqual(response.status_code, 200)

    def test_current_trial_allows_business_app(self):
        self.create_subscription(
            status=Subscription.StatusChoices.TRIAL,
            trial_end_date=timezone.now() + timedelta(days=1),
        )

        response = self.client.get("/w/no-billing-workspace/parties/")

        self.assertEqual(response.status_code, 200)

    def test_billing_dashboard_uses_workspace_member_count(self):
        subscription = self.create_subscription(
            status=Subscription.StatusChoices.ACTIVE
        )

        unprovisioned = self.client.get(
            "/w/no-billing-workspace/settings/billing/dashboard/"
        )
        self.assertIsNone(unprovisioned.context["member_limit"])
        self.assertContains(
            unprovisioned,
            "Invitations are unavailable under the current access policy.",
        )
        ensure_entitlements_for_subscription(subscription)

        response = self.client.get(
            "/w/no-billing-workspace/settings/billing/dashboard/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["current_user_count"], 1)
        self.assertEqual(response.context["user_overage"], 0)
        self.assertEqual(response.context["reserved_user_count"], 1)
        self.assertEqual(response.context["member_limit"], 5)
        self.assertContains(response, "1 of 5 seats")

    def test_expired_trial_enters_grace_without_blocking_reads(self):
        self.create_subscription(
            status=Subscription.StatusChoices.TRIAL,
            trial_end_date=timezone.now() - timedelta(seconds=1),
        )

        response = self.client.get("/w/no-billing-workspace/parties/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Subscription grace period")

    def test_expired_paid_term_allows_readonly_and_preserves_owner_recovery(self):
        self.create_subscription(status=Subscription.StatusChoices.ACTIVE)
        Subscription.objects.filter(company=self.workspace).update(
            end_date=timezone.now() - timedelta(days=8)
        )
        response = self.client.get("/w/no-billing-workspace/parties/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Read-only workspace")
        dashboard = self.client.get(
            "/w/no-billing-workspace/settings/billing/dashboard/"
        )
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "Expired")
        self.assertContains(dashboard, "Choose access")
        self.assertContains(
            dashboard, "/w/no-billing-workspace/settings/billing/plans/"
        )
        self.assertEqual(
            self.client.get(
                "/w/no-billing-workspace/settings/billing/plans/"
            ).status_code,
            200,
        )
        self.workspace.refresh_from_db()
        self.assertEqual(self.workspace.lifecycle_state, Company.LifecycleState.ACTIVE)

    def public_trial(self):
        from allauth.account.models import EmailAddress

        self.owner.email = "trial-owner@example.com"
        self.owner.save(update_fields=["email"])
        EmailAddress.objects.create(
            user=self.owner, email=self.owner.email, verified=True
        )
        plan = Plan.objects.create(
            name="Public trial", tier="starter", price=0, max_users=6, trial_days=30
        )
        self.enable = override_settings(
            BILLING_ALLOW_TRIAL_START=True, BILLING_PUBLIC_TRIAL_PLAN_ID=plan.pk
        )
        self.enable.enable()
        self.addCleanup(self.enable.disable)
        return plan

    def test_owner_can_explicitly_start_trial_with_projected_entitlements(self):
        from .public_trial import PUBLIC_TRIAL_TERMS

        plan = self.public_trial()
        response = self.client.post(
            f"/w/no-billing-workspace/settings/billing/plans/{plan.pk}/start-trial/",
            {"accepted_terms": PUBLIC_TRIAL_TERMS},
        )
        self.assertEqual(response.status_code, 302)
        subscription = Subscription.objects.get(company=self.workspace)
        self.assertEqual(subscription.status, Subscription.StatusChoices.TRIAL)
        self.assertGreater(subscription.trial_end_date, timezone.now())
        self.assertFalse(subscription.auto_renew)
        self.assertTrue(subscription.events.filter(event_type="trial.started").exists())
        self.assertEqual(entitlements.limit(self.workspace, "workspace.max_members"), 6)

    def test_trial_start_is_post_only_and_duplicate_safe(self):
        from .public_trial import PUBLIC_TRIAL_TERMS

        plan = self.public_trial()
        url = f"/w/no-billing-workspace/settings/billing/plans/{plan.pk}/start-trial/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(
            self.client.post(url, {"accepted_terms": PUBLIC_TRIAL_TERMS}).status_code,
            302,
        )
        before = Subscription.objects.values().get(company=self.workspace)
        self.assertEqual(
            self.client.post(url, {"accepted_terms": PUBLIC_TRIAL_TERMS}).status_code,
            302,
        )
        self.assertEqual(
            Subscription.objects.values().get(company=self.workspace), before
        )

    @override_settings(BILLING_ALLOW_TRIAL_START=True)
    def test_non_owner_cannot_start_trial(self):
        member = get_user_model().objects.create_user(
            username="trial-member", password="test"
        )
        member_role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(
            user=member,
            company=self.workspace,
            role=member_role,
        )
        plan = Plan.objects.create(
            name="Trial Starter",
            tier=Plan.PlanTierChoices.STARTER,
            price=Decimal("100.00"),
            description="Trial plan",
        )
        self.client.force_login(member)

        response = self.client.post(
            f"/w/no-billing-workspace/settings/billing/plans/{plan.pk}/start-trial/"
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Subscription.objects.filter(company=self.workspace).exists())
