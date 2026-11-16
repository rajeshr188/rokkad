"""Delegated combined completion and flexible staged handoffs, using real grants."""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.test import override_settings
from django.urls import reverse

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company, Membership, Role
from apps.tenancy.testing import (
    WorkspaceTestCase,
    expire_workspace_trial,
    workspace_role_permissions,
)
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.loan_workflow import (
    make_review,
    review_and_disburse,
    set_loan_workflow,
)
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from apps.tenant_apps.party.models import Party
from . import test_pawn_draft_ui as fixtures
from . import test_origination_review as reviews


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class StaffCompletionTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.PawnDraftUiTests.setup_tenant.__func__)
    _configured_setup = fixtures.PawnDraftUiTests._configured_setup
    start_review = reviews.OriginationReviewTests.start_review
    confirm = reviews.OriginationReviewTests.confirm
    full_grants = (
        "data_view",
        "data_create",
        "data_edit",
        "loan_approve",
        "loan_disburse",
    )

    @classmethod
    def get_test_schema_name(cls):
        return "staff-loan-completion"

    def setUp(self):
        super().setUp()
        self.enterContext(
            patch("django.utils.timezone.localdate", return_value=date(2026, 7, 18))
        )
        self.owner = self.tenant.owner
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.party = Party.objects.create(display_name="Fictional staff-flow borrower")
        self.product_version = _seed_default_loan_products()[0]
        type(self.product_version).objects.filter(pk=self.product_version.pk).update(
            status="ACTIVE"
        )
        self.license, self.series = self._configured_setup()
        set_loan_workflow(actor=self.owner, mode="SIMPLE")

    def staff(self, name, codes=None):
        actor = get_user_model().objects.create_user(username=name)
        role = Role.objects.create(name="Fixture " + name)
        content_type = ContentType.objects.get_for_model(Company)
        grants = workspace_role_permissions(role, self.tenant)
        for code in self.full_grants if codes is None else codes:
            permission, _ = Permission.objects.get_or_create(
                content_type=content_type, codename=code, defaults={"name": code}
            )
            grants.add(permission)
        Membership.objects.create(user=actor, company=self.tenant, role=role)
        return actor, grants

    def _payload(self, license, series):
        from apps.tenant_apps.loans.services.draft_submissions import (
            new_draft_submission,
        )

        facts = fixtures.PawnDraftUiTests._payload(self, license, series)
        actor = get_user_model().objects.get(pk=self.client.session["_auth_user_id"])
        facts["submission_token"] = new_draft_submission(
            workspace=self.tenant, actor=actor
        )
        return facts

    def assert_unposted(self, loan):
        loan.refresh_from_db()
        self.assertEqual(loan.state, "DRAFT")
        self.assertIsNone(loan.loan_number)
        self.assertFalse(loan.loan_events.exists())
        self.assertFalse(loan.approval_snapshots.exists())
        self.assertFalse(loan.disbursal_snapshots.exists())

    def command(self, loan, actor, token):
        return review_and_disburse(
            loan.pk, actor=actor, effective_date=date(2026, 7, 18), token=token
        )

    def detail(self, loan):
        return self.client.get(
            reverse(
                "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
            )
        )

    def test_staff_enters_reviews_and_completes_once_without_ownership(self):
        actor, _ = self.staff("combined-counter")
        self.client.force_login(actor)
        loan, path, _, page = self.start_review()
        self.assertFalse(
            resolve_workspace_access(actor=actor, workspace=self.tenant).can(
                "workspace.transfer"
            )
        )
        self.assert_unposted(loan)
        draft = self.detail(loan)
        self.assertContains(draft, "Draft — not yet recorded")
        self.assertTrue(draft.context["can_complete_payout"])
        self.assertContains(page, "Record loan")
        for _ in range(2):
            self.assertEqual(self.confirm(path, page).status_code, 302)
        loan.refresh_from_db()
        number = loan.loan_number
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.created_by_id, actor.pk)
        approval = loan.approval_snapshots.get()
        self.assertEqual(approval.approved_by_id, actor.pk)
        self.assertEqual(approval.payload["combined_review"]["actor"], actor.pk)
        event = loan.loan_events.get(event_kind="DISBURSAL")
        self.assertEqual(event.created_by_id, actor.pk)
        self.assertEqual(loan.disbursal_snapshots.count(), 1)
        self.assertEqual(loan.disbursal_snapshot.net_disbursed, Decimal("9800"))
        self.assertEqual(self.confirm(path, page).status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.loan_number, number)
        self.assertNotContains(self.detail(loan), "awaiting payout")

    def test_each_required_grant_is_checked_on_http_and_direct_command(self):
        loan, path, _, _ = self.start_review()
        sequence = list(m.LoanNumberSequence.objects.values())
        for missing in ("data_view", "loan_approve", "loan_disburse"):
            with self.subTest(missing=missing):
                actor, _ = self.staff(
                    "missing-" + missing, [c for c in self.full_grants if c != missing]
                )
                self.client.force_login(actor)
                _, token = make_review(loan, actor=actor)
                self.assertEqual(
                    self.client.post(
                        path,
                        {
                            "effective_date": "2026-07-18",
                            "confirmed": "on",
                            "review_token": token,
                        },
                    ).status_code,
                    403,
                )
                with self.assertRaises(PermissionDenied):
                    self.command(loan, actor, token)
                self.assert_unposted(loan)
                self.assertEqual(list(m.LoanNumberSequence.objects.values()), sequence)

    def test_revocation_blocks_pending_confirmation_and_active_retry(self):
        actor, grants = self.staff("revoked-cashier")
        loan, path, _, _ = self.start_review()
        self.client.force_login(actor)
        page = self.client.get(path)
        permission = Permission.objects.get(
            content_type=ContentType.objects.get_for_model(Company),
            codename="loan_disburse",
        )
        grants.remove(permission)
        self.assertEqual(self.confirm(path, page).status_code, 403)
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])
        self.assert_unposted(loan)
        grants.add(permission)
        self.assertEqual(self.confirm(path, page).status_code, 302)
        before = list(loan.loan_events.values())
        grants.remove(permission)
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])
        self.assertEqual(self.confirm(path, page).status_code, 403)
        self.assertEqual(list(loan.loan_events.values()), before)

    def test_staff_cannot_change_workflow_or_reuse_another_actors_review(self):
        actor, _ = self.staff("counter-not-owner")
        loan, path, _, owner_page = self.start_review()
        self.client.force_login(actor)
        settings_url = reverse(
            "workspace_loans:loan_workflow_settings", args=[self.tenant.slug]
        )
        self.assertEqual(self.client.get(settings_url).status_code, 403)
        self.assertEqual(
            self.client.post(settings_url, {"mode": "EXTENDED"}).status_code, 403
        )
        with self.assertRaises(PermissionDenied):
            set_loan_workflow(actor=actor, mode="EXTENDED")
        self.assertContains(
            self.confirm(path, owner_page), "another payout date or signed-in user"
        )
        self.assert_unposted(loan)

    def test_retained_workflow_does_not_reintroduce_separate_stages(self):
        actor, _ = self.staff("changed-workflow")
        loan, path, _, _ = self.start_review()
        self.client.force_login(actor)
        page = self.client.get(path)
        Company.objects.filter(pk=self.tenant.pk).update(loan_workflow="EXTENDED")
        self.assertEqual(self.confirm(path, page).status_code, 302)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_events.filter(event_kind="DISBURSAL").count(), 1)

    def test_staff_payout_failure_rolls_back_approval_numbering_and_events(self):
        actor, _ = self.staff("rollback-counter")
        self.client.force_login(actor)
        loan, path, _, page = self.start_review()
        sequence = list(m.LoanNumberSequence.objects.values())
        with patch(
            "apps.tenant_apps.loans.services.loan_workflow._record_pawn_disbursal",
            side_effect=ValueError("Fixture payout failed"),
        ):
            self.assertContains(self.confirm(path, page), "Fixture payout failed")
        self.assert_unposted(loan)
        self.assertEqual(list(m.LoanNumberSequence.objects.values()), sequence)

    def test_membership_removal_blocks_direct_service_and_http(self):
        actor, _ = self.staff("removed-counter")
        loan, path, _, _ = self.start_review()
        self.client.force_login(actor)
        page = self.client.get(path)
        Membership.objects.get(user=actor, company=self.tenant).delete()
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])
        response = self.confirm(path, page)
        self.assertIn(response.status_code, (302, 403))
        if response.status_code == 302:
            self.assertNotEqual(
                response.url,
                reverse(
                    "workspace_loans:pawn_loan_detail", args=[self.tenant.slug, loan.pk]
                ),
            )
        self.assert_unposted(loan)

    def test_expired_workspace_blocks_staff_completion(self):
        actor, _ = self.staff("expired-counter")
        loan, path, _, _ = self.start_review()
        self.client.force_login(actor)
        page = self.client.get(path)
        expire_workspace_trial(self.tenant)
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])
        self.assert_unposted(loan)

    def test_ltv_exception_needs_its_separate_grant_even_for_combined_staff(self):
        loan, path, _, _ = self.start_review(
            **{
                "collateral-0-latest_appraised_value": "10000",
                "collateral-0-allocated_principal": "9000",
                "ltv_override_ratio": "0.90",
                "ltv_override_reason": "Fictional approved additional exposure",
            }
        )
        actor, grants = self.staff("exception-counter")
        self.client.force_login(actor)
        page = self.client.get(path)
        self.assertNotContains(page, "Record loan")
        self.assertEqual(self.confirm(path, page).status_code, 403)
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])
        self.assert_unposted(loan)
        permission = Permission.objects.get(
            content_type=ContentType.objects.get_for_model(Company),
            codename="loan_ltv_override",
        )
        grants.add(permission)
        page = self.client.get(path)
        self.assertContains(page, "Record loan")
        self.assertEqual(self.confirm(path, page).status_code, 302)
        self.assertEqual(
            loan.approval_snapshots.get().payload["ltv_exception_authorization"][
                "actor_id"
            ],
            actor.pk,
        )
        grants.remove(permission)
        with self.assertRaises(PermissionDenied):
            self.command(loan, actor, page.context["form"].initial["review_token"])

    def test_three_staff_can_handoff_with_only_their_stage_permissions(self):
        Company.objects.filter(pk=self.tenant.pk).update(loan_workflow="EXTENDED")
        preparer, _ = self.staff("preparer", ("data_view", "data_create", "data_edit"))
        approver, _ = self.staff("approver", ("data_view", "loan_approve"))
        cashier, _ = self.staff("cashier", ("data_view", "loan_disburse"))
        self.client.force_login(preparer)
        loan, path, _, page = self.start_review()
        self.assertNotContains(page, "Record loan")
        self.assertNotContains(page, ">Approve loan<")
        self.assertContains(self.detail(loan), "Draft — not yet recorded")
        approve = reverse(
            "workspace_loans:pawn_loan_approve", args=[self.tenant.slug, loan.pk]
        )
        payout = reverse(
            "workspace_loans:pawn_loan_disburse", args=[self.tenant.slug, loan.pk]
        )
        self.assertEqual(self.client.post(approve).status_code, 403)
        self.client.force_login(cashier)
        self.assertEqual(self.client.post(approve).status_code, 403)
        self.client.force_login(approver)
        self.assertNotContains(self.client.get(path), ">Approve loan<")
        self.assertEqual(self.client.post(approve).status_code, 302)
        self.assert_unposted(loan)
        from apps.tenant_apps.loans.services.pawn_lifecycle import approve_pawn_loan

        approve_pawn_loan(loan.pk, actor=approver)
        self.assertContains(self.detail(loan), "Approved — awaiting payout")
        self.assertIsNone(self.detail(loan).context["primary_action"])
        self.assertEqual(
            self.client.post(
                payout, {"effective_date": "2026-07-18", "confirmed": "on"}
            ).status_code,
            403,
        )
        self.client.force_login(cashier)
        self.assertEqual(
            self.detail(loan).context["primary_action"]["label"], "Disburse loan"
        )
        self.assertEqual(
            self.client.post(
                payout, {"effective_date": "2026-07-18", "confirmed": "on"}
            ).status_code,
            302,
        )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.created_by_id, preparer.pk)
        self.assertEqual(loan.approval_snapshots.get().approved_by_id, approver.pk)
        self.assertEqual(
            loan.loan_events.get(event_kind="DISBURSAL").created_by_id, cashier.pk
        )

    def test_same_authorized_staff_can_perform_both_separate_stages(self):
        Company.objects.filter(pk=self.tenant.pk).update(loan_workflow="EXTENDED")
        actor, _ = self.staff("flexible-counter")
        self.client.force_login(actor)
        loan, path, _, page = self.start_review()
        self.assertNotContains(page, ">Approve loan<")
        self.assertContains(page, 'value="record"')
        self.assertContains(self.detail(loan), "Draft — not yet recorded")
        self.assertEqual(
            self.client.post(
                reverse(
                    "workspace_loans:pawn_loan_approve",
                    args=[self.tenant.slug, loan.pk],
                )
            ).status_code,
            302,
        )
        self.assert_unposted(loan)
        from apps.tenant_apps.loans.services.pawn_lifecycle import approve_pawn_loan

        approve_pawn_loan(loan.pk, actor=actor)
        number = m.PawnLoan.objects.get(pk=loan.pk).loan_number
        # An approved loan remains payable after a workflow switch.
        set_loan_workflow(actor=self.owner, mode="SIMPLE")
        payout = reverse(
            "workspace_loans:pawn_loan_disburse", args=[self.tenant.slug, loan.pk]
        )
        self.assertEqual(
            self.client.post(
                payout, {"effective_date": "2026-07-18", "confirmed": "on"}
            ).status_code,
            302,
        )
        loan.refresh_from_db()
        self.assertEqual(loan.state, "ACTIVE")
        self.assertEqual(loan.loan_number, number)
