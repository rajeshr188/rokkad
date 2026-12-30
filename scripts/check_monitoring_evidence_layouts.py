"""Fictional local Django responses; all browser network requests are intercepted.

Run only MonitoringEvidenceLayouts.test_browser with the test settings.
"""

import re
from pathlib import Path
from urllib.parse import urlparse

from django.contrib.staticfiles import finders
from django.template.loader import render_to_string
from django.test import RequestFactory
from playwright.sync_api import sync_playwright

from scripts.browser_fixtures import bootstrap_assets

from apps.tenant_apps.loans.tests.test_monitoring_presentation import (
    MonitoringPresentationTests,
)
from apps.tenant_apps.loans.selectors.dashboard_health import get_dashboard_risk_context
from apps.tenant_apps.loans.services.risk_snapshots import (
    refresh_loan_risk_snapshot,
    RiskSnapshotRefreshError,
)
from apps.tenant_apps.loans.web.operations import pawn_risk_portfolio
from apps.tenant_apps.loans.web.transaction_reviews import review_transactions


class MonitoringEvidenceLayouts(MonitoringPresentationTests):
    get_test_schema_name = classmethod(lambda cls: "monitoring-evidence-layouts")

    def test_browser(self):
        self.amend(valuation_basis="CALCULATED_METAL_VALUE")
        pages = {"live": self.detail().content.decode()}
        refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        legacy, _item = self.legacy_loan()
        pages["independent"] = self.detail(legacy).content.decode()
        try:
            refresh_loan_risk_snapshot(legacy.pk, as_of_date=self.today)
        except RiskSnapshotRefreshError:
            pass
        from apps.tenant_apps.loans.tests.test_monitoring_operations import (
            MonitoringOperationsTests,
        )
        from apps.tenant_apps.loans.web.rate_impact import live_rate_impact
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
        from datetime import timedelta
        from decimal import Decimal

        loan = MonitoringOperationsTests.current_monitoring_loan(self, "COUNTER-42")
        loan.loan_date = add_calendar_months(self.today - timedelta(days=45), -6)
        overdue_days = (self.today - add_calendar_months(loan.loan_date, 6)).days
        loan.save(update_fields=["loan_date"])
        item = loan.collateral_items.get()
        item.net_weight = Decimal("0.25")
        item.save(update_fields=["net_weight"])
        shock = RequestFactory().get("/", {"decline": "20", "metal": "GOLD"})
        shock.user, shock.workspace = self.actor, self.tenant
        pages["shock"] = live_rate_impact(shock).content.decode()
        request = RequestFactory().get("/")
        request.user, request.workspace = self.actor, self.tenant
        pages["portfolio"] = pawn_risk_portfolio(request).content.decode()
        pages["review"] = review_transactions(request, self.loan.pk).content.decode()
        health = get_dashboard_risk_context(workspace=self.tenant, work="shortfall")
        fragment = render_to_string(
            "company/_dashboard_health.html",
            dict(
                health,
                workspace=self.tenant,
                can_manage_health=True,
                dashboard_risk_url="/?view=risk",
                dashboard_url="/",
                dashboard_query="view=risk",
            ),
            request=request,
        )
        pages["dashboard"] = (
            '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link rel="stylesheet" href="https://layout.test/bootstrap.min.css"></head>'
            '<body><main class="container py-4">' + fragment + "</main></body></html>"
        )
        from apps.tenant_apps.rates.models import Rate

        silver = MonitoringOperationsTests.current_monitoring_loan(self, "SILVER-43")
        item = silver.collateral_items.get()
        item.metal = "SILVER"
        item.save(update_fields=["metal"])
        Rate.objects.create(
            rate_source=self.source,
            metal=Rate.Metal.SILVER,
            buying_rate=110,
            selling_rate=120,
        )
        shock = RequestFactory().get("/", {"decline": "20", "metal": "SILVER"})
        shock.user, shock.workspace = self.actor, self.tenant
        pages["silver"] = live_rate_impact(shock).content.decode()
        assets = {}
        for html in pages.values():
            for asset in re.findall(r'["\'](/static/[^"\']+)', html):
                found = finders.find(asset.removeprefix("/static/"))
                if found:
                    assets[asset] = Path(found)
        bootstrap = bootstrap_assets()
        output = Path("outputs/loan-boundary-ls05")
        output.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()

            def respond(route):
                url = urlparse(route.request.url)
                name = url.path.rsplit("/", 1)[-1]
                if url.hostname == "layout.test" and name in pages:
                    route.fulfill(body=pages[name], content_type="text/html")
                elif url.path in assets:
                    route.fulfill(path=str(assets[url.path]))
                elif url.path.startswith(
                    "/static/vendor/bootstrap-icons-1.13.2/fonts/"
                ):
                    route.fulfill(path=finders.find(url.path.removeprefix("/static/")))
                elif name in bootstrap:
                    route.fulfill(
                        path=str(bootstrap[name]),
                        headers={"Access-Control-Allow-Origin": "*"},
                    )
                else:
                    route.abort()

            page.route("**/*", respond)
            for width, height in ((1365, 900), (390, 844)):
                page.set_viewport_size({"width": width, "height": height})
                for state in pages:
                    page.goto("https://layout.test/" + state)
                    if state == "independent":
                        page.locator('[data-loan-tab="money"]').click()
                    if state == "live":
                        page.locator("[data-monitoring-evidence] > summary").click()
                    page.locator('details[data-loan-block="money"]').evaluate_all(
                        "rows => rows.forEach(e => e.open = true)"
                    )
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"), width
                    )
                    expected = {
                        "live": "Live calculation shown",
                        "independent": "Independent current collateral observation",
                        "portfolio": "Loan health",
                        "review": "Current recording practice",
                        "dashboard": "Independent completeness checks",
                    }
                    if state in ("shock", "silver"):
                        metal, ticket = (
                            ("GOLD", "COUNTER-42")
                            if state == "shock"
                            else ("SILVER", "SILVER-43")
                        )
                        self.assertTrue(
                            page.get_by_text(
                                f"Trial {metal}", exact=False
                            ).first.is_visible()
                        )
                        self.assertTrue(
                            page.get_by_role(
                                "heading", name="Live rate impact", exact=True
                            ).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(ticket, exact=False).first.is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "Trial Shortfall", exact=False
                            ).first.is_visible()
                        )
                    elif state == "portfolio":
                        self.assertTrue(
                            page.get_by_role(
                                "heading", name="Loan health", exact=True
                            ).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text("Known exposure", exact=True).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text("1 undercovered", exact=False).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "1 without a valuation", exact=False
                            ).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "COUNTER-42", exact=False
                            ).first.is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "Known collateral value", exact=True
                            ).is_visible()
                        )
                    elif state == "dashboard":
                        page.get_by_text(
                            "How complete are these figures?", exact=True
                        ).click()
                        self.assertTrue(page.get_by_label(expected[state]).is_visible())
                        self.assertTrue(
                            page.get_by_role(
                                "cell", name="Live", exact=True
                            ).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "COUNTER-42", exact=False
                            ).first.is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(
                                "Test a gold or silver price fall", exact=True
                            ).is_visible()
                        )
                        self.assertTrue(
                            page.get_by_text(str(overdue_days), exact=True).is_visible()
                        )
                        self.assertGreater(
                            page.get_by_text("₹", exact=False).count(), 0
                        )
                    else:
                        page.screenshot(
                            path=str(output / f"{state}-{width}.png"), full_page=True
                        )
                        self.assertTrue(
                            page.get_by_text(
                                expected[state], exact=False
                            ).first.is_visible(),
                            f"{state} at {width}",
                        )
                    if state == "live":
                        self.assertTrue(
                            page.locator("[data-monitoring-evidence]")
                            .get_by_text("UNASSESSED", exact=True)
                            .is_visible()
                        )
                    page.screenshot(
                        path=str(output / f"{state}-{width}.png"), full_page=True
                    )
            browser.close()
