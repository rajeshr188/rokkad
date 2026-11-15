"""Original facts select validation without a Workspace path or cached form."""

from types import SimpleNamespace

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, SimpleTestCase

from apps.tenant_apps.loans.web.entry_presentation import entry_presentation


class EntryPresentationTests(SimpleTestCase):
    def request(self, method="get", **data):
        request = getattr(RequestFactory(), method)("/loans/new/", data)
        request.loans_workspace = SimpleNamespace(pk=1)
        return request

    def test_new_loan_does_not_read_workspace_preferences(self):
        # SimpleTestCase forbids database access: no otherwise-unused series read.
        purpose, context = entry_presentation(self.request())
        self.assertEqual(purpose, "direct")
        self.assertTrue(context["direct_new_entry"])
        self.assertNotIn("entry_values", context)

    def test_refresh_preserves_paper_facts_and_files_without_trusting_old_cache(self):
        request = self.request(
            "post",
            action="layout_change",
            entry_mode="direct",
            entry_values='{"paper":{"borrower_id":"forged"}}',
            borrower_id="42",
            number="MANUAL-7",
            review_token="obsolete",
            confirm_review="on",
            **{
                "collateral-TOTAL_FORMS": "2",
                "collateral-0-description": "Synthetic ring",
                "collateral-0-latest_appraised_value": "585900.00",
                "collateral-1-DELETE": "on",
                "collateral-0-photograph": SimpleUploadedFile("ring.png", b"synthetic"),
            },
        )
        original_file = request.FILES["collateral-0-photograph"]
        purpose, context = entry_presentation(request)
        self.assertEqual(purpose, "paper")
        self.assertTrue(context["entry_changing"])
        self.assertEqual(request.POST["borrower_id"], "42")
        self.assertEqual(request.POST["number"], "MANUAL-7")
        self.assertEqual(
            request.POST["collateral-0-latest_appraised_value"], "585900.00"
        )
        self.assertEqual(request.POST["collateral-1-DELETE"], "on")
        self.assertEqual(request.POST.getlist("action"), ["entry_change"])
        self.assertIs(request.FILES["collateral-0-photograph"], original_file)
        self.assertNotIn("entry_values", request.POST)
        self.assertNotIn("review_token", request.POST)
        self.assertNotIn("confirm_review", request.POST)

    def test_archive_and_old_register_escape_routes_remain_paper(self):
        for data in (
            {"archive_evidence_id": "synthetic"},
            {"include_old_series": "on"},
        ):
            with self.subTest(data=data):
                purpose, context = entry_presentation(
                    self.request("post", action="entry_change", **data)
                )
                self.assertEqual(purpose, "paper")
                self.assertTrue(context["entry_changing"])

    def test_original_number_translates_only_shared_submitted_fields(self):
        request = self.request(
            "post",
            action="entry_change",
            number="OLD-42",
            borrower="7",
            series="8",
            product_version="9",
            loan_date="2026-09-10",
            tenure_months="3",
        )
        purpose, context = entry_presentation(request)
        self.assertEqual(purpose, "paper")
        self.assertEqual(request.POST["borrower_id"], "7")
        self.assertEqual(request.POST["series_id"], "8")
        self.assertEqual(request.POST["date"], "2026-09-10")
        self.assertEqual(request.POST["tenure"], "3")
        self.assertEqual(request.POST["routine_entry"], "on")
        self.assertNotIn("entry_values", request.POST)

    def test_issued_original_record_forms_keep_explicit_terms_and_review_shape(self):
        for action in ("preview", "confirm"):
            with self.subTest(action=action):
                request = self.request(
                    "post",
                    action=action,
                    number="OLD-42",
                    borrower_id="7",
                    rate="2",
                    tenure="3",
                    advance_months="0",
                    confirmed_rule="on",
                    review_token="issued-source-review",
                    **{"events-TOTAL_FORMS": "2"},
                )
                submitted = list(request.POST.lists())
                purpose, _ = entry_presentation(request)
                self.assertEqual(purpose, "paper")
                self.assertEqual(list(request.POST.lists()), submitted)
                self.assertNotIn("routine_entry", request.POST)

    def test_clearing_required_original_number_does_not_become_new_lending(self):
        purpose, _ = entry_presentation(
            self.request("post", action="record", routine_entry="on", number="")
        )
        self.assertEqual(purpose, "paper")
