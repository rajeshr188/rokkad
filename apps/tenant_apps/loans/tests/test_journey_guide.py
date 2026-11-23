from types import SimpleNamespace
from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.urls import reverse


class DraftSplitDiscoveryTests(SimpleTestCase):
    def render(self, state, count, permission=True):
        return render_to_string(
            "loans/pawn/_draft_split_discovery.html",
            {
                "loan": SimpleNamespace(
                    pk=7, state=state, collateral_items=SimpleNamespace(count=count)
                ),
                "can_split_draft": permission,
                "request": SimpleNamespace(workspace=SimpleNamespace(slug="example")),
            },
        )

    def test_eligible_draft_exposes_working_split_link(self):
        body = self.render("DRAFT", 2)
        self.assertIn(
            reverse("workspace_loans:pawn_loan_split", args=["example", 7]), body
        )
        self.assertIn("Split into another draft", body)

    def test_single_row_explains_quantity_does_not_enable_split(self):
        body = self.render("DRAFT", 1)
        self.assertIn("Quantity within a single row", body)
        self.assertNotIn("/split/", body)
        self.assertIn("Edit this draft", body)

    def test_finalized_or_unauthorized_records_never_offer_split(self):
        for state in ("APPROVED", "ACTIVE", "CLOSED", "CANCELLED"):
            with self.subTest(state=state):
                self.assertNotIn("data-draft-split-discovery", self.render(state, 2))
        self.assertNotIn("data-draft-split-discovery", self.render("DRAFT", 2, False))
