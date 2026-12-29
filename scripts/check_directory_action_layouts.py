"""Fictional list selection, real HTMX pagination and scoped browser persistence."""

from pathlib import Path
from urllib.parse import parse_qs
from unittest.mock import patch

import fitz
from django.urls import reverse

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services import approve_pawn_loan
from apps.tenant_apps.loans.tests import test_directory_actions as fixtures
from scripts import check_counter_workflow_layouts as layouts


class DirectorySelectionLayouts(fixtures.DirectoryActionTests):
    def test_browser(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/directory-actions-20261019"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        labels = self.action("labels")
        self.assertEqual(labels.status_code, 200)
        (layouts.OUT / "fictional-selected-labels.pdf").write_bytes(labels.content)
        with fitz.open(stream=labels.content, filetype="pdf") as document:
            for index, page in enumerate(document, 1):
                page.get_pixmap(matrix=fitz.Matrix(3, 3)).save(
                    str(layouts.OUT / f"fictional-label-{index}.png")
                )
        sample = self.loans[0]
        for index in range(24):
            loan = m.PawnLoan.objects.create(
                workspace=self.tenant,
                borrower=sample.borrower,
                license=sample.license,
                series=sample.series,
                product_version=sample.product_version,
                loan_number=f"UI-{index:04d}",
                state="ACTIVE",
                principal_amount=1000,
                monthly_interest_rate=2,
                loan_date=sample.loan_date,
                tenure_months=3,
            )
            m.PawnCollateralItem.objects.create(
                workspace=self.tenant,
                loan=loan,
                description="Fictional gold chain",
                metal="GOLD",
                quantity=1,
                gross_weight=2,
                net_weight=1.8,
                purity_percentage=91.6,
            )
        url = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        pages, records = {}, {}
        # Exercise All statuses explicitly. A bare register defaults to Active.
        layouts.read(
            self, self.client, url + "?state=", "loan-selection", pages, records
        )
        # Resolve query-only links from the offline alias to the real list path.
        pages["loan-selection"] = (
            pages["loan-selection"]
            .replace('href="?', f'href="{url}?')
            .replace('hx-get="?', f'hx-get="{url}?')
        )
        fragments = {}
        for label, query in (
            ("next", {"page": 2}),
            ("first", {}),
            ("filtered", {"q": "Borrower"}),
            ("amounts", {"amounts": "1"}),
        ):
            response = self.client.get(
                url,
                {"state": "", **query},
                HTTP_HX_REQUEST="true",
                HTTP_HX_TARGET="loan-results",
            )
            self.assertEqual(response.status_code, 200)
            fragments[label] = response.content.decode()

        def results(query):
            data = parse_qs(query)
            label = (
                "filtered"
                if data.get("q")
                else (
                    "next"
                    if data.get("page") == ["2"]
                    else "amounts" if data.get("amounts", ["0"])[-1] == "1" else "first"
                )
            )
            return {
                "body": fragments[label],
                "content_type": "text/html",
                "headers": {"X-Rokkad-Fragment": "loan-results"},
            }

        responses = {url: results}
        approved = self.draft()
        approve_pawn_loan(approved.pk, actor=self.owner)
        self.draft()
        for label, state in (("loan-approved", "APPROVED"), ("loan-drafts", "DRAFT")):
            layouts.read(
                self, self.client, url + "?state=" + state, label, pages, records
            )
        layouts.browser(
            pages,
            records,
            "selection",
            responses=responses,
            after_capture=self.exercise,
        )

    def exercise(self, page, width, label, record):
        self.assertTrue(
            page.evaluate(
                """async () => (await document.fonts.load('16px "bootstrap-icons"')).length > 0"""
            )
        )
        current = page.locator('[aria-label="Loan quick views"] [aria-current="page"]')
        self.assertEqual(current.count(), 1)
        self.assertFalse(page.locator("#loan-selection-form").is_visible())
        if label == "loan-drafts":
            self.assertEqual(current.inner_text(), "Drafts")
            self.assertEqual(page.locator("[data-loan-select]").count(), 0)
            self.assertFalse(page.locator("[data-selection-page-control]").is_visible())
            return
        if label == "loan-approved":
            self.assertEqual(current.inner_text(), "Awaiting payout")
            self.assertIn(
                "Awaiting payout",
                page.locator('[data-loan-state="APPROVED"]').inner_text(),
            )
            page.locator("[data-loan-select]").check()
            self.assertTrue(
                page.locator('[data-selected-action][value="close"]').is_disabled()
            )
            self.assertTrue(
                page.locator('[data-selected-action][value="labels"]').is_enabled()
            )
            self.assertIn(
                "Closing needs active loans",
                page.locator("#loan-selection-eligibility").inner_text(),
            )
            page.locator("[data-selection-clear]").click()
            return
        self.assertEqual(current.inner_text(), "All statuses")
        record["first_loan_top"] = page.locator(
            ".directory-records > li"
        ).first.evaluate("node=>Math.round(node.getBoundingClientRect().top)")
        record["ordinary_row_height"] = page.locator(
            ".directory-records > li"
        ).first.evaluate("node=>Math.round(node.getBoundingClientRect().height)")
        items = page.locator("[data-loan-select]")
        self.assertEqual(items.count(), 25)
        items.nth(0).check()
        items.nth(1).check()
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "2 loans selected"
        )
        selected = items.evaluate_all(
            "nodes => nodes.filter(n=>n.checked).map(n=>n.value)"
        )
        self.assertTrue(
            page.locator('[data-selected-action][value="close"]').is_enabled()
        )
        page.locator(".directory-records > li").last.scroll_into_view_if_needed()
        toolbar = page.locator("#loan-selection-form").bounding_box()
        self.assertGreaterEqual(toolbar["y"], 0)
        self.assertLess(toolbar["y"], 20)
        self.assertLess(toolbar["y"] + toolbar["height"], page.viewport_size["height"])
        page.screenshot(path=str(layouts.OUT / f"selection-toolbar-{width}.png"))
        record["selected_toolbar_stays_reachable"] = True
        # The balance toggle is outside the GET form and survives HTMX replacement.
        page.locator("#directory-amounts").check()
        page.wait_for_function(
            "document.querySelectorAll('[data-directory-amounts]').length > 0"
        )
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "2 loans selected"
        )
        page.locator("#directory-amounts").uncheck()
        page.wait_for_function(
            "document.querySelectorAll('[data-directory-amounts]').length === 0"
        )
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "2 loans selected"
        )
        page.get_by_role("link", name="Next", exact=True).first.click()
        page.wait_for_function(
            "document.querySelectorAll('[data-loan-select]').length === 1"
        )
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "2 loans selected"
        )
        self.assertEqual(
            set(
                page.locator("[data-selection-inputs] input").evaluate_all(
                    "nodes=>nodes.map(n=>n.value)"
                )
            ),
            set(selected),
        )
        page.locator("[data-loan-select]").check()
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "3 loans selected"
        )
        page.get_by_role("link", name="Previous", exact=True).first.click()
        page.wait_for_function(
            "document.querySelectorAll('[data-loan-select]').length === 25"
        )
        self.assertEqual(page.locator("[data-loan-select]:checked").count(), 2)
        # Full-page navigation/reload retains IDs, without borrower data in storage.
        page.goto("https://review.test/loan-selection", wait_until="networkidle")
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "3 loans selected"
        )
        payload = page.locator("#loan-selection-form").evaluate(
            "form => new FormData(form).getAll('loans')"
        )
        self.assertEqual(len(payload), 3)
        self.assertEqual(len(set(payload)), 3)
        page.locator("[data-selection-clear]").click()
        page.locator("[data-selection-page]").click()
        # Bulk settlement accepts a whole page. Group actions retain the 20-loan cap.
        self.assertEqual(page.locator("[data-loan-select]:checked").count(), 25)
        self.assertTrue(
            page.locator('[data-selected-action][value="settle"]').is_enabled()
        )
        self.assertTrue(
            page.locator('[data-selected-action][value="labels"]').is_disabled()
        )
        self.assertTrue(
            page.locator('[data-selected-action][value="close"]').is_disabled()
        )
        page.locator("[data-selection-clear]").click()
        # Exercise the lower selection limit as well, using the rendered group limit.
        page.locator("#loan-results").evaluate(
            "el => el.dataset.selectionMax = el.dataset.groupMax"
        )
        page.locator("[data-selection-page]").click()
        self.assertEqual(page.locator("[data-loan-select]:checked").count(), 20)
        self.assertIn(
            "limited to 20", page.locator("#loan-selection-notice").inner_text()
        )
        self.assertTrue(
            page.locator("[data-selection-page]").evaluate("node => node.indeterminate")
        )
        page.locator("#id_q").fill("Borrower")
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "0 loans selected"
        )
        page.wait_for_timeout(650)
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "0 loans selected"
        )
        self.assertTrue(page.locator("[data-selected-action]").first.is_disabled())
        # A new workspace/user key cannot recover the previous selection.
        page.locator("[data-loan-select]").first.check()
        page.evaluate(
            """() => { const root = document.getElementById('loan-results'); root.dataset.selectionKey += ':other'; document.dispatchEvent(new CustomEvent('htmx:afterSwap', {detail:{target:root}})); }"""
        )
        self.assertEqual(
            page.locator("#loan-selection-count").inner_text(), "0 loans selected"
        )
        self.assertLessEqual(
            page.evaluate("document.documentElement.scrollWidth"), width
        )
        page.screenshot(
            path=str(layouts.OUT / f"selection-exercised-{width}.png"), full_page=True
        )
        record["pagination_selection_filter_reset_limit_and_scope_checked"] = True
