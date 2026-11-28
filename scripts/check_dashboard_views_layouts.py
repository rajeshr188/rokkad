"""Fictional dashboard browser acceptance; every request is intercepted offline."""

import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from django.contrib.staticfiles import finders
from django.test import override_settings
from playwright.sync_api import sync_playwright

from apps.tenant_apps.loans.tests.test_dashboard_views import DashboardHttpTests
from scripts.browser_fixtures import bootstrap_assets


class DashboardViewsLayoutTests(DashboardHttpTests):
    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["dashboard-task-views"],
    )
    def test_review_views(self):
        output = Path("outputs/dashboard-task-views-20261021")
        output.mkdir(parents=True, exist_ok=True)
        from apps.tenant_apps.loans.tests import test_business_overview as fixtures

        snapshot = self.snapshot(days_past_due=35, flags=["PAYMENT_OVERDUE"])
        fixtures.BusinessOverviewTests.event(
            self, snapshot.loan, "DISBURSAL", {"principal": 1000, "net_cash": 980}
        )
        # The fictional event invalidates derived assessments as in production.
        # Restore the supplied current assessment for the populated UI case.
        snapshot.status = "CURRENT"
        snapshot.save(update_fields=["status"])
        pages, shells, fragments = {}, {}, {}
        for view, section in (
            ("today", "queues"),
            ("business", "overview"),
            ("risk", "health"),
        ):
            for mode, target in (("full", pages), ("", shells)):
                response = self.client.get(self.url, {"view": view, "section": mode})
                self.assertEqual(response.status_code, 200)
                target[view] = response.content.decode()
            response = self.client.get(self.url, {"view": view, "section": section})
            self.assertEqual(response.status_code, 200)
            fragments[section] = response.content.decode()
        assets = {}
        for html in (*pages.values(), *shells.values()):
            for path in re.findall(r'["\'](/static/[^"\']+)', html):
                source = finders.find(path.removeprefix("/static/"))
                if source:
                    assets[path] = Path(source)
        bootstrap = bootstrap_assets()
        records = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width in (1365, 1024, 390):
                context = browser.new_context(viewport={"width": width, "height": 900})
                page = context.new_page()
                errors, requested = [], []
                page.on("pageerror", lambda error: errors.append(str(error)))
                fail_next = [False]

                def route_request(route):
                    url = urlsplit(route.request.url)
                    query = parse_qs(url.query)
                    view = query.get("view", ["business"])[0]
                    section = query.get("section", [""])[0]
                    name = url.path.rsplit("/", 1)[-1]
                    if url.hostname == "review.test" and url.path == self.url:
                        if section in fragments:
                            requested.append(section)
                            if fail_next[0]:
                                fail_next[0] = False
                                route.fulfill(status=503, body="Temporary test failure")
                            else:
                                route.fulfill(
                                    body=fragments[section],
                                    content_type="text/html",
                                    headers={
                                        "X-Rokkad-Fragment": "dashboard-" + section
                                    },
                                )
                        else:
                            route.fulfill(
                                body=(pages if section == "full" else shells)[view],
                                content_type="text/html",
                            )
                    elif url.path in assets:
                        route.fulfill(path=str(assets[url.path]))
                    elif name in bootstrap:
                        route.fulfill(
                            path=str(bootstrap[name]),
                            headers={"Access-Control-Allow-Origin": "*"},
                        )
                    else:
                        route.abort()

                page.route("**/*", route_request)
                for view, section in (
                    ("today", "queues"),
                    ("business", "overview"),
                    ("risk", "health"),
                ):
                    errors.clear()
                    page.goto(
                        "https://review.test"
                        + self.url
                        + "?view="
                        + view
                        + "&section=full"
                    )
                    self.assertEqual(
                        page.locator(
                            'nav[aria-label="Dashboard views"] [aria-current="page"]'
                        ).count(),
                        1,
                    )
                    result = page.evaluate(
                        """() => ({width:innerWidth,documentWidth:document.documentElement.scrollWidth,
                        duplicateIds:[...new Set([...document.querySelectorAll('[id]')].map(e=>e.id).filter((id,i,a)=>a.indexOf(id)!==i))]})"""
                    )
                    self.assertLessEqual(result["documentWidth"], width)
                    self.assertFalse(result["duplicateIds"])
                    self.assertFalse(errors)
                    if view == "today":
                        if width < 992:
                            page.locator('[aria-controls="sidebarOffcanvas"]').click()
                        nav = page.locator(
                            'nav[aria-label="Workspace navigation"]:visible'
                        )
                        self.assertEqual(
                            nav.locator(
                                ":scope > a, :scope > details > summary"
                            ).all_inner_texts(),
                            [
                                "Home",
                                "Loans",
                                "Borrowers",
                                "Monitoring",
                                "Cashbook",
                                "Reports",
                                "Settings",
                            ],
                        )
                        self.assertEqual(
                            nav.get_by_role("link", name="Home").get_attribute(
                                "aria-current"
                            ),
                            "page",
                        )
                        if width < 992:
                            page.locator(
                                '#sidebarOffcanvas [data-bs-dismiss="offcanvas"]'
                            ).click()
                            nav.wait_for(state="hidden")
                        self.assertTrue(
                            page.get_by_role("link", name="Release pledge").is_visible()
                        )
                        self.assertTrue(
                            page.get_by_role(
                                "link", name="Print pledge book"
                            ).is_visible()
                        )
                    page.screenshot(
                        path=str(output / f"{view}-{width}.png"), full_page=True
                    )
                    records.append(dict(view=view, mode="full", **result))
                    requested.clear()
                    page.goto("https://review.test" + self.url + "?view=" + view)
                    page.locator(
                        "#dashboard-" + section + '[aria-busy="false"]'
                    ).wait_for()
                    self.assertEqual(requested, [section])
                    self.assertTrue(
                        page.locator("#dashboard-" + section + "-error").is_hidden()
                    )
                    self.assertFalse(errors)
                    records.append(
                        dict(
                            view=view,
                            mode="deferred",
                            width=width,
                            requests=requested[:],
                        )
                    )
                requested.clear()
                fail_next[0] = True
                page.goto("https://review.test" + self.url + "?view=risk")
                page.locator("#dashboard-health-error").wait_for(state="visible")
                page.locator('[data-dashboard-retry="dashboard-health"]').click()
                page.locator("#dashboard-health-error").wait_for(state="hidden")
                self.assertEqual(requested, ["health", "health"])
                records.append(dict(view="risk", mode="retry", width=width))
                context.close()
            browser.close()
        (output / "acceptance.json").write_text(
            json.dumps(records, indent=2), encoding="utf-8"
        )
