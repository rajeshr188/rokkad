"""Offline review of fictional staff recording and retained approval screens."""

from pathlib import Path
from unittest.mock import patch

from django.urls import reverse

from apps.tenant_apps.loans.services import approve_pawn_loan
from apps.tenant_apps.loans.tests import test_staff_completion as fixtures
from scripts import check_counter_workflow_layouts as layouts


class StaffCompletionLayouts(fixtures.StaffCompletionTests):
    @classmethod
    def get_test_schema_name(cls):
        return "staff-completion-layouts"

    def test_browser(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/staff-loan-completion-20261023"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        pages, records = {}, {}

        def capture(name, label, loan=None):
            args = [self.tenant.slug] + ([loan.pk] if loan else [])
            return layouts.read(
                self,
                self.client,
                reverse("workspace_loans:" + name, args=args),
                label,
                pages,
                records,
            )

        capture("loan_workflow_settings", "workflow-settings")
        actor, _ = self.staff("browser-completer")
        self.client.force_login(actor)
        capture("pawn_loan_create", "combined-entry")
        loan, path, _, _ = self.start_review()
        capture("pawn_loan_review_disburse", "combined-review", loan)
        capture("pawn_loan_detail", "combined-draft", loan)
        preparer, _ = self.staff(
            "browser-preparer", ("data_view", "data_create", "data_edit")
        )
        approver, _ = self.staff("browser-approver", ("data_view", "loan_approve"))
        cashier, _ = self.staff("browser-cashier", ("data_view", "loan_disburse"))
        self.client.force_login(preparer)
        capture("pawn_loan_review_disburse", "preparer-review", loan)
        capture("pawn_loan_detail", "preparer-handoff", loan)
        self.client.force_login(approver)
        capture("pawn_loan_review_disburse", "approver-review", loan)
        # Only the compatibility fixture uses a standalone service approval;
        # the ordinary editor never exposes a separate approval stage.
        approve_pawn_loan(loan.pk, actor=approver)
        loan.refresh_from_db()
        self.assertEqual(loan.state, "APPROVED")
        capture("pawn_loan_detail", "approver-handoff", loan)
        self.client.force_login(cashier)
        capture("pawn_loan_disburse", "cashier-payout", loan)

        def check(page, width, label, record):
            if label == "combined-review":
                self.assertTrue(
                    page.get_by_role(
                        "button", name="Record loan", exact=True
                    ).is_visible()
                )
                self.assertIn("9,800", page.locator("body").inner_text())
            elif label == "preparer-review":
                self.assertEqual(
                    page.get_by_role("button", name="Record loan", exact=True).count(),
                    0,
                )
                self.assertEqual(
                    page.get_by_role("button", name="Approve loan", exact=True).count(),
                    0,
                )
            elif label == "approver-review":
                self.assertEqual(
                    page.get_by_role("button", name="Approve loan", exact=True).count(),
                    0,
                )
                self.assertEqual(
                    page.get_by_role("button", name="Record loan", exact=True).count(),
                    0,
                )
            elif label == "approver-handoff":
                self.assertTrue(
                    page.get_by_role(
                        "heading", name="Approved — awaiting payout", exact=True
                    ).is_visible()
                )
                self.assertEqual(
                    page.get_by_role("link", name="Disburse loan", exact=True).count(),
                    0,
                )
            if label in {"combined-draft", "preparer-handoff"}:
                self.assertTrue(
                    page.get_by_role(
                        "heading", name="Draft — not yet recorded", exact=True
                    ).is_visible()
                )

        layouts.browser(pages, records, "staff-completion", after_capture=check)
