"""Guidance is source-backed and read-only, never a substitute for command guards."""

import uuid
from datetime import date
from decimal import Decimal

from django.test import RequestFactory, TestCase, override_settings

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.selectors.khata_summary import (
    summary_accounts,
    account_summary,
)
from apps.tenant_apps.loans.selectors.khata_workflow import (
    workflow_state,
    activation_approvals,
)
from apps.tenant_apps.loans.services import khata_accounts
from apps.tenant_apps.loans.web import khata_workflows, khata_views
from apps.tenant_apps.loans.web.khata_forms import ActionForm
from .test_khata_corrections import CorrectionFixture
from .test_khata_foundation import draft_args
from .test_khata_opening import STORAGES


@override_settings(STORAGES=STORAGES)
class KhataGuidanceTests(CorrectionFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.account.refresh_from_db()

    def request(self, data=None, actor=None, method="get"):
        request = getattr(RequestFactory(), method)("/", data or {})
        request.user, request.workspace = actor or self.actor, self.workspace
        return request

    def state(self, account=None):
        account = summary_accounts(workspace=self.workspace, balances_only=True).get(
            pk=(account or self.account).pk
        )
        return workflow_state(
            account, summary=account_summary(account), actor=self.actor
        )

    def test_empty_draft_guides_receiving_and_does_not_offer_impossible_opening(self):
        draft = khata_accounts.create_draft(
            **draft_args(self.workspace, self.actor, self.borrower, self.series)
        )
        with workspace_context(self.workspace.pk):
            state = self.state(draft)
            self.assertEqual(state["suggested"], ["deposit"])
            self.assertFalse(state["ready"]["approve"])
            self.assertFalse(state["ready"]["photo"])
            self.assertTrue(state["ready"]["cancel"])
            self.assertFalse(state["ready"]["handover"])
            response = khata_views.detail(
                self.request({"section": "actions"}), draft.pk
            )
            self.assertContains(
                response,
                (
                    "Opening proposal saved"
                    if not state["pending"]
                    else "Proposal awaiting approval"
                ),
            )
            self.assertNotContains(response, f"/khata/{draft.pk}/actions/approve/")

    def test_pending_changes_approval_and_activation_are_distinct_and_used_choice_disappears(
        self,
    ):
        with workspace_context(self.workspace.pk):
            self.assertFalse(self.state()["ready"]["activate-change"])
        self.proposal("15000000")
        with workspace_context(self.workspace.pk):
            self.assertTrue(self.state()["ready"]["approve-change"])
            self.assertEqual(self.state()["current"].agreed_limit, Decimal("10000000"))
        approval = self.approve_change()
        with workspace_context(self.workspace.pk):
            state = self.state()
            self.assertEqual(state["status"], "Approved change awaiting activation")
            self.assertEqual(
                activation_approvals(self.account, self.actor).get().pk, approval.pk
            )
            self.assertEqual(state["suggested"], ["activate-change"])
        self.activate(approval)
        with workspace_context(self.workspace.pk):
            self.assertFalse(activation_approvals(self.account, self.actor))
            self.assertEqual(self.state()["status"], "Current agreement active")
            self.assertEqual(self.state()["current"].agreed_limit, Decimal("15000000"))
            self.assertFalse(
                ActionForm(
                    account=self.account, action="activate-change", actor=self.actor
                )
                .fields["approval"]
                .queryset
            )
            self.assertTrue(
                ActionForm(
                    account=self.account,
                    action="activate-change",
                    actor=self.actor,
                    replaying=True,
                )
                .fields["approval"]
                .queryset.filter(pk=approval.pk)
                .exists()
            )

    def test_intervening_source_new_proposal_and_day_boundary_exclude_stale_approvals(
        self,
    ):
        self.proposal("15000000")
        approval = self.approve_change()
        self.deposit(description="New evidence")
        with workspace_context(self.workspace.pk):
            self.assertFalse(activation_approvals(self.account, self.actor))
            self.assertTrue(self.state()["ready"]["approve-change"])
        approval = self.approve_change()
        with self.later(0, 1), workspace_context(self.workspace.pk):
            self.assertFalse(activation_approvals(self.account, self.actor))
            self.assertEqual(self.state()["suggested"], ["proposal"])
        self.proposal("16000000")
        with workspace_context(self.workspace.pk):
            self.assertFalse(activation_approvals(self.account, self.actor))

    def test_strict_choice_reuses_live_evidence_validation(self):
        self.proposal("15000000")
        self.approve_change()
        # Inactive lending series invalidates an increase without adding an operation.
        from apps.tenant_apps.loans.services import khata_series

        preview = khata_series.preview(
            workspace=self.workspace, actor=self.actor, series_id=self.series.pk
        )
        khata_series.change_status(
            workspace=self.workspace,
            actor=self.actor,
            series_id=self.series.pk,
            to_status="PAUSED",
            reason="Pause lending",
            request_key=uuid.uuid4(),
            review_hash=preview["review_hash"],
        )
        with workspace_context(self.workspace.pk):
            self.assertFalse(activation_approvals(self.account, self.actor))

    def test_finalization_and_receipt_follow_actual_periods_and_due_clearance(self):
        with workspace_context(self.workspace.pk):
            self.assertFalse(self.state()["ready"]["finalize"])
            self.assertFalse(self.state()["ready"]["interest"])
        with self.later(1), workspace_context(self.workspace.pk):
            state = self.state()
            self.assertTrue(state["ready"]["finalize"])
            self.assertTrue(state["ready"]["interest"])
            self.assertEqual(state["next_due"], date(2026, 11, 10))
            self.pay("100000")
            self.assertFalse(self.state()["ready"]["finalize"])
            self.assertFalse(self.state()["ready"]["interest"])
            self.assertEqual(self.state()["next_due"], date(2026, 12, 10))

    def test_return_reservation_and_actual_completion_control_handover(self):
        with workspace_context(self.workspace.pk):
            self.assertFalse(self.state()["ready"]["handover"])
        incoming = self.replacement()
        source = self.exchange([self.first], [incoming])
        with workspace_context(self.workspace.pk):
            self.assertTrue(self.state()["ready"]["handover"])
        self.handover(self.first, source)
        with workspace_context(self.workspace.pk):
            self.assertFalse(self.state()["ready"]["handover"])

    def test_cashier_cannot_gain_noncash_activation_from_guidance(self):
        self.proposal("15000000")
        self.approve_change()
        cashier = self.staff("loan_repay")
        with workspace_context(self.workspace.pk):
            request = self.request({"section": "actions"}, actor=cashier)
            response = khata_views.detail(request, self.account.pk)
            self.assertNotContains(
                response, f"/khata/{self.account.pk}/actions/activate-change/"
            )
            self.assertFalse(self.state()["ready"]["finalize"])

    def test_new_entry_and_estimate_are_retired_even_for_existing_account(self):
        from django.http import Http404
        from django.urls import NoReverseMatch, reverse

        for name in ("khata_new", "khata_draft_estimate"):
            with self.assertRaises(NoReverseMatch):
                reverse(f"workspace_loans:{name}", args=[self.workspace.slug])
        with workspace_context(self.workspace.pk):
            with self.assertRaises(Http404):
                khata_workflows.operate(
                    self.request({"review_token": "old"}, method="post"),
                    self.account.pk,
                    "new",
                )
        with self.assertRaisesMessage(ValueError, "matching Workspace"):
            activation_approvals(self.account)
