"""Offline browser regression for the direct New Loan workflow.
Run scripts.check_new_loan_counter.NewLoanCounter.test_counter with Django test settings.
"""

from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.tests import test_current_state_origination as fixtures
from scripts import check_counter_workflow_layouts as layouts


class NewLoanCounter(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "current-state-origination")
    setup_tenant = classmethod(
        fixtures.CurrentStateOriginationTests.setup_tenant.__func__
    )
    setUp = fixtures.CurrentStateOriginationTests.setUp

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["current-state-origination"],
    )
    def test_counter(self):
        self.enterContext(
            patch.object(layouts, "OUT", Path("outputs/phase1a-closeout"))
        )
        layouts.OUT.mkdir(parents=True, exist_ok=True)
        self.start_active_trial()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse("workspace_loans:current_state_create", args=[self.tenant.slug])
        entry = client.get(url)
        self.assertContains(entry, "Save Loan")
        bad = client.post(
            url,
            dict(
                action="complete",
                submission_token=entry.context["submission_token"],
                entry_mode="direct",
                series=self.loan.series_id,
                **{
                    "collateral-TOTAL_FORMS": "1",
                    "collateral-INITIAL_FORMS": "0",
                    "collateral-0-description": "Chain",
                },
            ),
        )
        self.assertContains(bad, "data-form-errors")
        pages = {"direct-entry": entry.content.decode(), "errors": bad.content.decode()}
        records = {k: {} for k in pages}
        responses = {}

        def add(name, params, post=False):
            path = reverse("workspace_loans:" + name, args=[self.tenant.slug])
            response = (client.post if post else client.get)(
                path, dict(request_key="1", **params)
            )
            self.assertEqual(response.status_code, 200)
            if post:
                self.assertContains(response, 'name="payout_review"')

            def replay(data):
                key = parse_qs(data).get("request_key", ["1"])[0]
                return response.content.decode().replace(
                    'data-request-key="1"', f'data-request-key="{key}"'
                )

            responses[path] = replay

        day = self.today.isoformat()
        add(
            "pawn_valuation_readiness",
            dict(series=self.loan.series_id, as_of=day, metals="GOLD"),
        )
        facts = {
            "description": "Gold chain",
            "quantity": "1",
            "metal": "GOLD",
            "gross_weight": "10",
            "net_weight": "9",
            "purity_percentage": "91.6",
            "latest_appraised_value": "1000",
            "allocated_principal": "500",
        }
        add(
            "pawn_draft_amounts",
            dict(
                series=self.loan.series_id,
                loan_date=day,
                submission_token=entry.context["submission_token"],
                **{"collateral-TOTAL_FORMS": "1", "collateral-INITIAL_FORMS": "0"},
                **{"collateral-0-" + k: v for k, v in facts.items()},
            ),
            True,
        )

        def check(page, width, label, record):
            if label == "direct-entry":
                self.assertTrue(page.locator("[data-payout-strip]").is_visible())
            if label == "errors":
                self.assertEqual(
                    page.evaluate("document.activeElement.id"), "draft-errors"
                )
                page.locator(
                    '#draft-errors a[href="#id_collateral-0-gross_weight"]'
                ).click(timeout=3000)
                self.assertEqual(
                    page.evaluate("document.activeElement.id"),
                    "id_collateral-0-gross_weight",
                )
                page.screenshot(path=str(layouts.OUT / f"invalid-{width}.png"))
                return
            page.screenshot(path=str(layouts.OUT / f"start-{width}.png"))
            page.locator("#collateral-formset").scroll_into_view_if_needed()
            page.screenshot(path=str(layouts.OUT / f"items-{width}.png"))
            for name, v in facts.items():
                field = page.locator('[name="collateral-0-' + name + '"]')
                if name != "metal" and field.is_visible():
                    field.fill(v)
            page.locator("[data-amounts-result][data-state=calculated]").wait_for(
                timeout=5000
            )
            amount = page.locator("[data-net-payout]").inner_text()
            self.assertEqual(page.locator("[data-payout-amount]").inner_text(), amount)
            page.locator('[data-payout-strip] a[href="#loan-amounts-heading"]').click()
            page.wait_for_function(
                "document.querySelector('#loan-amounts-heading').getBoundingClientRect().top < innerHeight",
                timeout=3000,
            )
            page.locator("#loan-review-actions").scroll_into_view_if_needed()
            page.screenshot(path=str(layouts.OUT / f"save-{width}.png"))
            page.locator('[name="collateral-0-allocated_principal"]').fill("")
            self.assertNotEqual(
                page.locator("[data-payout-amount]").inner_text(), amount
            )
            self.assertEqual(page.locator('[name="payout_review"]').count(), 0)
            page.locator("#add-collateral").click()
            self.assertEqual(page.locator("[data-collateral-form]").count(), 2)
            self.assertEqual(
                page.locator('[name="collateral-1-net_weight"]').get_attribute(
                    "inputmode"
                ),
                "decimal",
            )

        layouts.browser(
            pages, records, "review", responses=responses, after_capture=check
        )
