"""Offline, fictional subscription walkthrough; intercept every browser request.

Run the two test_browser methods explicitly with Django test settings.
No Razorpay checkout, email, or live customer data is used.
"""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from django.contrib.staticfiles import finders
from django.test import override_settings
from django.urls import reverse
from playwright.sync_api import sync_playwright

from apps.subscriptions.models import Plan, RecurringAgreement, RecurringAgreementEvent
from apps.subscriptions.test_journey import SubscriptionJourneyTests
from apps.subscriptions.test_public_recurring import PublicRecurringTests
from scripts.browser_fixtures import bootstrap_assets

OUT = Path("outputs/subscription-journey-20261025")


def capture(case, url, pages):
    response = case.client.get(url)
    case.assertEqual(response.status_code, 200)
    pages[url] = response.content.decode()
    return response


def walk(pages, *, prefix, manage_url=None, invoice_url=None):
    OUT.mkdir(parents=True, exist_ok=True)
    assets = {}
    for html in pages.values():
        for url in re.findall(r'["\'](/static/[^"\']+)', html):
            found = finders.find(urlsplit(url).path.removeprefix("/static/"))
            if found:
                assets[urlsplit(url).path] = Path(found)
    bootstrap = bootstrap_assets()
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (1365, 390, 360):
            context = browser.new_context(viewport={"width": width, "height": 900})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def route_request(route):
                parts = urlsplit(route.request.url)
                target = parts.path + ("?" + parts.query if parts.query else "")
                if route.request.method != "GET":
                    raise AssertionError("This walkthrough must never submit a form")
                if parts.hostname == "review.test" and target in pages:
                    route.fulfill(body=pages[target], content_type="text/html")
                elif parts.path in assets:
                    route.fulfill(path=str(assets[parts.path]))
                elif parts.path.rsplit("/", 1)[-1] in bootstrap:
                    route.fulfill(
                        path=str(bootstrap[parts.path.rsplit("/", 1)[-1]]),
                        headers={"Access-Control-Allow-Origin": "*"},
                    )
                elif parts.path.endswith("/status/"):
                    route.fulfill(
                        json={
                            "state": "pending",
                            "message": "Confirming your payment. Please do not pay again.",
                        }
                    )
                else:
                    route.abort()

            page.route("**/*", route_request)
            for number, (url, html) in enumerate(pages.items()):
                errors.clear()
                page.goto("https://review.test" + url)
                page.wait_for_timeout(200)
                metrics = page.evaluate(
                    """() => ({width: innerWidth,
                    documentWidth: document.documentElement.scrollWidth,
                    duplicateIds: [...document.querySelectorAll('[id]')].map(e=>e.id).filter((id,i,a)=>a.indexOf(id)!==i),
                    headings: [...document.querySelectorAll('h1,h2')].map(e=>e.innerText)})"""
                )
                assert metrics["documentWidth"] <= width, (url, metrics)
                assert not metrics["duplicateIds"], (url, metrics)
                assert not errors, (url, errors)
                assert (
                    page.get_by_role("link", name="Update Billing Details").count() == 0
                )
                if "setup_step=" in url:
                    assert (
                        page.get_by_role(
                            "link", name="Continue business setup", exact=True
                        ).count()
                        or page.get_by_role(
                            "link", name="Set up first", exact=False
                        ).count()
                    )
                if url == manage_url:
                    stop = page.locator("details").filter(
                        has=page.locator("summary", has_text="Stop future renewals")
                    )
                    if stop.count():
                        stop.locator("summary").click()
                        assert stop.locator('[name="confirm_cancel"]').is_visible()
                        assert not stop.locator('[name="confirm_cancel"]').is_checked()
                    assert page.get_by_role(
                        "link", name="View invoices and current access"
                    ).count()
                if url == invoice_url:
                    assert page.get_by_role("link", name="Download PDF").is_visible()
                    assert (
                        page.get_by_text("Resolve billing review", exact=True).count()
                        == 0
                    )
                page.screenshot(
                    path=str(OUT / f"{prefix}-{number}-{width}.png"), full_page=True
                )
                results.append({"url": url, **metrics})
                (OUT / f"{prefix}-{number}.html").write_text(html, encoding="utf-8")
            if manage_url:
                home = next(url for url in pages if url.endswith("/dashboard/"))
                page.goto("https://review.test" + home)
                page.get_by_role("link", name="Manage subscription", exact=True).click()
                assert urlsplit(page.url).path == manage_url
                page.locator(".app-section-nav").get_by_role(
                    "link", name="Subscription", exact=True
                ).click()
                page.get_by_role("link", name="View all invoices").click()
                page.get_by_role("link", name="RCY-inv_two", exact=True).click()
                assert urlsplit(page.url).path == invoice_url
            context.close()
        browser.close()
    (OUT / f"{prefix}-metrics.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )


class SubscribedWalkthrough(SubscriptionJourneyTests):
    def test_browser(self):
        cycle = self.record()
        pages = {}
        capture(self, self.url("dashboard"), pages)
        manage = self.url("recurring")
        capture(self, manage, pages)
        invoices = self.url("invoice-list")
        capture(self, invoices, pages)
        invoice = self.url("invoice-detail", pk=cycle.invoice_id)
        capture(self, invoice, pages)
        walk(pages, prefix="subscribed", manage_url=manage, invoice_url=invoice)


class NewOwnerWalkthrough(PublicRecurringTests):
    def test_browser(self):
        trial = Plan.objects.create(
            name="Fictional public trial",
            price=0,
            yearly_price=0,
            max_users=6,
            trial_days=30,
        )
        pages = {}
        setup = "?setup_step=business&setup_path=new"
        with override_settings(
            BILLING_ALLOW_TRIAL_START=True, BILLING_PUBLIC_TRIAL_PLAN_ID=trial.pk
        ):
            capture(
                self,
                reverse("workspace_subscriptions:plan-list", args=[self.workspace.slug])
                + setup,
                pages,
            )
        capture(self, self.url + setup + "&preview=terms", pages)
        response = self.submit(setup_step="business", setup_path="new")
        capture(self, response.url, pages)
        RecurringAgreement.objects.update(provider_status="authenticated")
        agreement = RecurringAgreement.objects.get()
        RecurringAgreementEvent.objects.create(
            agreement=agreement, event_type="authorization.verified"
        )
        capture(self, self.url + setup + "&preview=confirmation", pages)
        walk(pages, prefix="new-owner")
