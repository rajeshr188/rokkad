from pathlib import Path

from django.test import SimpleTestCase

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_UI_ROOT = PROJECT_ROOT / "docs" / "ui"


def _read(relative_path):
    return (PROJECT_ROOT / relative_path).read_text(encoding="utf-8-sig")


class CustomerPortalPhase12ReviewIntentTests(SimpleTestCase):
    def test_phase12_review_records_superseded_live_route_decision(self):
        review_path = DOCS_UI_ROOT / "customer_portal_phase12_review.md"

        self.assertTrue(review_path.exists())
        content = review_path.read_text(encoding="utf-8-sig")

        for expected in (
            "Customer Portal Phase 12 Review",
            "read-only portal MVP",
            "Superseded Route Decision",
            "do not add live `/portal/...` routes",
            "placeholder views",
            "PartyPortalAccess",
            "Public URLConf still does not expose `/portal/...`",
            "Customer-facing portal mutation routes remain out of scope",
        ):
            self.assertIn(expected, content)

    def test_phase12_project_docs_point_to_closeout_and_phase13(self):
        status = _read("docs/archive/context/2026-09-09/STATUS.md")
        memory = _read("docs/archive/context/2026-09-09/AGENT_MEMORY.md")
        audit = _read("docs/ui/saas_information_architecture_audit.md")
        portal_plan = _read("docs/ui/customer_portal_phase12_plan.md")

        for content in (status, memory, audit, portal_plan):
            with self.subTest():
                self.assertIn("customer_portal_phase12_review.md", content)
                self.assertIn("PartyPortalAccess", content)
                self.assertIn("/portal/...", content)
