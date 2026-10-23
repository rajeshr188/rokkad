"""Real fictional lifecycle pages, with intercepted browser requests only."""

import re
from pathlib import Path
from unittest.mock import patch

from django.urls import reverse

from apps.tenant_apps.loans.models import PawnLoanEvent
from apps.tenant_apps.loans.tests.test_paper_closures import PaperClosureTests
from scripts import check_counter_workflow_layouts as layouts


class LifecycleDensityLayouts(PaperClosureTests):
    @classmethod
    def get_test_schema_name(cls):
        return "application-density-lifecycle"

    def test_browser(self):
        self.enterContext(
            patch.object(
                layouts, "OUT", Path("outputs/application-density-lifecycle-20261023")
            )
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        pages, records = {}, {}
        active = self.loans[0]
        for name, label in (
            ("pawn_loan_repay", "repayment"),
            ("pawn_loan_close", "full-release"),
            ("pawn_loan_correct_borrower", "borrower-correction"),
        ):
            layouts.read(
                self,
                self.client,
                reverse("workspace_loans:" + name, args=[self.tenant.slug, active.pk])
                + ("?purpose=CURRENT" if label == "full-release" else ""),
                label,
                pages,
                records,
            )

        _, release, loan, facts = self.mistaken_case(handover=True)
        url = reverse(
            "workspace_loans:pawn_loan_correct_mistaken_closure",
            args=[self.tenant.slug, loan.pk],
        )
        layouts.read(self, self.client, url, "mistaken-closure", pages, records)
        response = self.client.post(
            url,
            dict(
                cash_received="no",
                collateral_never_left="never",
                item_ids=facts["item_ids"],
                reason=facts["reason"],
                reference=facts["reference"],
                request_key=facts["request_key"],
                action="preview",
            ),
        )
        self.assertIsNotNone(
            response.context["review"], response.context["form"].errors
        )
        pages["correction-review"] = response.content.decode()
        records["correction-review"] = {"url": url}
        layouts.read(
            self,
            self.client,
            reverse(
                "workspace_loans:pawn_release_detail",
                args=[self.tenant.slug, release.pk],
            ),
            "release-evidence",
            pages,
            records,
        )

        other = next(row for row in self.loans if row.pk != loan.pk)
        handover = reverse(
            "workspace_loans:pawn_loan_confirm_paper_handover",
            args=[self.tenant.slug, other.pk],
        )
        handover_page = layouts.read(
            self, self.client, handover, "handover", pages, records
        )
        response = self.client.post(
            handover,
            dict(
                date="2026-07-18",
                recipient="Fictional recipient",
                reference="Fictional checked paper",
                request_key=handover_page.context["form"]["request_key"].value(),
                action="preview",
            ),
        )
        self.assertIsNotNone(
            response.context["review"], response.context["form"].errors
        )
        pages["handover-review"] = response.content.decode()
        records["handover-review"] = {"url": handover}
        layouts.read(
            self,
            self.client,
            reverse("account_settings"),
            "account-settings",
            pages,
            records,
        )

        before = list(PawnLoanEvent.objects.values_list("pk", "payload_fingerprint"))
        snapshots = {}
        for mode in ("compact", "guided"):
            response = self.client.post(
                reverse("set_ui_density"),
                {"ui_density": mode},
                HTTP_ACCEPT="application/json",
            )
            self.assertEqual(response.status_code, 200)
            snapshots[mode] = response.content.decode()
            page = self.client.get(url)
            self.assertContains(page, f'data-ui-density="{mode}"')
        self.assertEqual(
            before, list(PawnLoanEvent.objects.values_list("pk", "payload_fingerprint"))
        )
        self.fail_next_density_save = False

        def density_response(body):
            match = re.search(r'name="ui_density"\r\n\r\n(guided|compact)', body)
            self.assertIsNotNone(match)
            if self.fail_next_density_save:
                self.fail_next_density_save = False
                return {
                    "status": 503,
                    "body": "Unavailable",
                    "content_type": "text/plain",
                }
            return {"body": snapshots[match[1]], "content_type": "application/json"}

        layouts.browser(
            pages,
            records,
            "lifecycle",
            responses={reverse("set_ui_density"): density_response},
            after_capture=self.exercise,
        )

    def exercise(self, page, width, label, record):
        self.assertTrue(page.locator("[data-density-quick]").is_visible())
        # A guidance disclosure may contain explanatory text, never controls/errors.
        self.assertEqual(
            page.locator(
                "details[data-guidance-disclosure] input, details[data-guidance-disclosure] select, details[data-guidance-disclosure] textarea, details[data-guidance-disclosure] .alert, details[data-guidance-disclosure] .errorlist"
            ).count(),
            0,
        )
        text = page.locator("textarea").first
        if text.count():
            text.fill("Fictional unsaved reason kept between views")
        before = self.form_facts(page)
        self.change_mode(page, "compact")
        self.assertEqual(self.form_facts(page), before)
        self.assertEqual(
            page.locator("details[data-guidance-disclosure][open]").count(), 0
        )
        if label == "correction-review":
            self.assertTrue(
                page.get_by_role("heading", name="Review restored loan").is_visible()
            )
            self.assertTrue(
                page.get_by_role(
                    "button", name="Confirm correction", exact=True
                ).is_visible()
            )
            self.assertIn("Principal owed", page.locator("body").inner_text())
            self.assertIn(
                "New money received or paid", page.locator("body").inner_text()
            )
        if label == "handover-review":
            self.assertIn("Fictional recipient", page.locator("body").inner_text())
            self.assertTrue(page.locator("#confirmed").is_visible())
        if label == "full-release":
            self.assertIn("Exact settlement", page.locator("body").inner_text())
            self.assertTrue(
                page.locator('[name="confirm_collateral_handoff"]').is_visible()
            )
        self.assertLessEqual(
            page.evaluate("document.documentElement.scrollWidth"), width
        )
        page.screenshot(
            path=str(layouts.OUT / f"compact-{label}-{width}.png"), full_page=True
        )
        # Keyboard users can reopen individual explanations without changing view.
        disclosure = page.locator("details[data-guidance-disclosure]").first
        if disclosure.count():
            disclosure.locator("summary").focus()
            page.keyboard.press("Enter")
            self.assertTrue(disclosure.evaluate("e=>e.open"))
        self.fail_next_density_save = True
        page.locator('[data-density-mode="guided"]').click()
        page.wait_for_function(
            "document.querySelector('[data-density-status]').textContent.includes('Could not save')"
        )
        self.assertEqual(
            page.locator("html").get_attribute("data-ui-density"), "compact"
        )
        self.assertEqual(self.form_facts(page), before)
        self.change_mode(page, "guided")
        self.assertEqual(self.form_facts(page), before)
        record["density_checks"] = [
            "same business inputs",
            "compact facts visible",
            "keyboard disclosure",
            "failed save retains view",
            "guided retry",
        ]

    def change_mode(self, page, mode):
        page.locator(f'[data-density-mode="{mode}"]').click()
        page.wait_for_function(
            "mode=>document.documentElement.dataset.uiDensity===mode", arg=mode
        )
        page.wait_for_selector("[data-density-quick]:not([aria-busy])")

    def form_facts(self, page):
        return page.evaluate(
            """() => [...document.querySelectorAll('form:not([data-density-control])')].map(form => ({
          action:form.action, fields:[...form.querySelectorAll('input,select,textarea')].map(e=>({name:e.name,value:e.value,checked:e.checked,disabled:e.disabled})),
          buttons:[...form.querySelectorAll('button')].map(e=>({name:e.name,value:e.value,disabled:e.disabled}))
        }))"""
        )
