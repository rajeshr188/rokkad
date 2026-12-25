"""Shared pending-submit feedback stays scoped to ordinary POST forms."""

import re
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[4]


class SharedFormSubmissionGuardTests(SimpleTestCase):
    def source(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_shared_layout_loads_guard_once_after_htmx(self):
        layout = self.source("templates/layouts/base.html")
        self.assertEqual(layout.count("js/form-submit-guard.js"), 1)
        self.assertLess(
            layout.index("js/htmx.min.js"),
            layout.index("js/form-submit-guard.js"),
        )

    def test_loan_draft_keeps_its_preflight_controller_and_paper_uses_shared_guard(
        self,
    ):
        form = self.source("templates/loans/pawn/routine_entry.html")
        self.assertIn(
            "{% if entry_purpose == 'paper' %}data-paper-entry{% else %}"
            'data-submit-guard="off" data-draft-save-form',
            form,
        )

    def test_direct_download_forms_and_only_download_actions_opt_out(self):
        excluded = (
            "templates/data_portability/archive_detail.html",
            "templates/data_portability/export.html",
            "templates/data_portability/loan_history_review.html",
            "templates/loans/pawn/closed_position_detail.html",
            "templates/loans/pawn/detail.html",
            "templates/loans/pawn/recovery_backup.html",
            "templates/loans/statutory/pledge_book.html",
        )
        for path in excluded:
            with self.subTest(path=path):
                self.assertIn('data-submit-guard="off"', self.source(path))

        pledge_book = self.source("templates/loans/statutory/pledge_book.html")
        filters = pledge_book.split('<form id="pledge-book-filters"', 1)[1].split(
            "</form>", 1
        )[0]
        self.assertNotIn("data-submit-guard", filters.split(">", 1)[0])
        buttons = re.findall(r'<button\b[^>]*type="submit"[^>]*>', filters)
        self.assertEqual(len(buttons), 3)
        for button in buttons:
            if 'name="format"' in button:
                self.assertIn('data-submit-guard="off"', button)
            else:
                self.assertNotIn("data-submit-guard", button)
        self.assertCountEqual(
            re.findall(r'name="format" value="(\w+)"', filters), ["pdf", "xlsx"]
        )

    def test_guided_import_uses_shared_guard_without_the_retired_controller(self):
        for path in (
            "templates/data_portability/guided_upload.html",
            "templates/data_portability/guided_review.html",
        ):
            with self.subTest(path=path):
                self.assertNotIn("guided-import-submit.js", self.source(path))
                self.assertNotIn("data-import-submit", self.source(path))
        self.assertFalse((ROOT / "static/js/guided-import-submit.js").exists())
