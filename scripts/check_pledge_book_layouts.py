"""Offline desktop/tablet/phone checks for the current Form E download screen."""

from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from django.urls import reverse

from apps.tenant_apps.loans.tests import test_pledge_book_compact as fixtures
from scripts import check_counter_workflow_layouts as layouts


class PledgeBookLayouts(fixtures.CompactPledgeBookTests):
    def test_browser(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/form-e-compact-20261019"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        self.client = self.make_workspace_client()
        self.client.force_login(self.actor)
        url = reverse("workspace_loans:pledge_book_preview", args=[self.tenant.slug])
        pages, records = {}, {}
        layouts.read(self, self.client, url, "form-e-download", pages, records)
        query = urlencode(
            dict(
                license=self.license.pk,
                series=self.series.pk,
                start=self.day,
                end=self.today,
                cutoff=self.today,
                layout="compact_a4",
            )
        )
        layouts.read(
            self, self.client, url + "?" + query, "form-e-entries", pages, records
        )
        layouts.browser(pages, records, "form-e", after_capture=self.exercise)

    def exercise(self, page, width, label, record):
        self.assertEqual(page.locator("#id_layout").input_value(), "compact_a4")
        self.assertTrue(
            page.get_by_role("button", name="Download PDF", exact=True).is_visible()
        )
        disclosure = (
            page.locator("details")
            .filter(
                has=page.get_by_text(
                    "Permanent physical books and exact reprints", exact=True
                )
            )
            .first
        )
        self.assertFalse(disclosure.evaluate("element => element.open"))
        disclosure.locator("summary").click()
        self.assertTrue(
            page.get_by_role(
                "link", name="Open saved books, pending pledges and daily activity"
            ).is_visible()
        )
        self.assertLessEqual(
            page.evaluate("document.documentElement.scrollWidth"), width
        )
        record["direct_download_and_preserved_book_navigation"] = True
