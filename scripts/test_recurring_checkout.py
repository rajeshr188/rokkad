"""Browser-only payment UI checks with a fake Razorpay and intercepted requests."""

from pathlib import Path
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

SCRIPT = Path("static/js/recurring-checkout.js").read_text(encoding="utf-8")


class RecurringCheckoutBrowserTests(unittest.TestCase):
    def setUp(self):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch()
        self.page = self.browser.new_page()
        self.calls = []
        self.confirmations = 0
        self.state = "ready"
        self.failed_status = False
        self.page.add_init_script("""window.Razorpay = class {
            constructor(options) {window.checkoutOptions = options;}
            open() {window.checkoutOpens = (window.checkoutOpens || 0) + 1;}
        };""")
        self.page.route("**/*", self.respond)

    def tearDown(self):
        self.browser.close()
        self.playwright.stop()

    def respond(self, route):
        path = urlsplit(route.request.url).path
        self.calls.append((route.request.method, path))
        if path == "/review":
            html = f"""<h1>Subscription</h1>
              <p id="recurring-progress" data-state="{self.state}" data-status-url="/status">{self.state}</p>
              <button id="recurring-check-status">Check payment status</button>
              <input name="csrfmiddlewaretoken" value="fictional-token">
              <input id="recurring-consent" type="checkbox">
              <button id="recurring-authorize" data-start-url="/authorize" data-confirm-url="/confirm" disabled>Continue to Razorpay</button>
              <p id="recurring-result"></p><script>{SCRIPT}</script>"""
            route.fulfill(body=html, content_type="text/html")
        elif path == "/authorize":
            route.fulfill(
                json={"subscription_id": "sub_fictional", "key": "rzp_test_fixture"}
            )
        elif path == "/confirm":
            self.confirmations += 1
            if self.confirmations == 1:
                route.fulfill(
                    status=503,
                    json={"error": "Confirmation delayed. Retry confirmation."},
                )
            else:
                self.state = "pending"
                route.fulfill(json={"success": True})
        elif path == "/status":
            if self.failed_status:
                route.fulfill(status=503, json={"error": "Unavailable"})
            else:
                route.fulfill(
                    json={
                        "state": self.state,
                        "message": "Confirming your payment. Please do not pay again.",
                    }
                )
        else:
            raise AssertionError(f"Unexpected browser request: {path}")

    def test_failed_callback_retries_confirmation_without_reopening_checkout(self):
        self.page.goto("https://review.test/review?setup_step=terms&setup_path=paper")
        self.assertTrue(self.page.locator("#recurring-authorize").is_disabled())
        self.page.locator("#recurring-consent").check()
        self.page.locator("#recurring-authorize").click()
        self.page.wait_for_function("window.checkoutOptions !== undefined")
        self.page.evaluate(
            "window.checkoutOptions.handler({razorpay_payment_id:'pay_fictional', razorpay_signature:'fictional-signature'})"
        )
        self.assertEqual(
            self.page.locator("#recurring-authorize").inner_text(),
            "Retry authorization confirmation",
        )
        self.assertEqual(self.page.evaluate("window.checkoutOpens"), 1)
        self.page.locator("#recurring-authorize").click()
        self.page.wait_for_function(
            "document.querySelector('#recurring-progress').dataset.state === 'pending'"
        )
        self.assertEqual(self.calls.count(("POST", "/authorize")), 1)
        self.assertEqual(self.calls.count(("POST", "/confirm")), 2)
        self.assertIn("setup_step=terms&setup_path=paper", self.page.url)

    def test_pending_polling_stops_after_twelve_reads_and_manual_check_resumes(self):
        self.state = "pending"
        self.page.clock.install()
        self.page.goto("https://review.test/review")
        for expected in range(1, 13):
            self.page.clock.run_for(5000)
            self.page.wait_for_function(
                "!document.querySelector('#recurring-check-status').disabled"
            )
        self.assertEqual(self.calls.count(("GET", "/status")), 12)
        self.page.clock.run_for(60000)
        self.assertEqual(self.calls.count(("GET", "/status")), 12)
        self.assertIn(
            "taking longer than usual",
            self.page.locator("#recurring-progress").inner_text(),
        )
        self.page.locator("#recurring-check-status").click()
        self.page.wait_for_function(
            "!document.querySelector('#recurring-check-status').disabled"
        )
        self.assertEqual(self.calls.count(("GET", "/status")), 13)
        self.assertFalse(any(method == "POST" for method, _ in self.calls))

    def test_network_failure_is_explicit_and_does_not_open_checkout(self):
        self.state = "pending"
        self.failed_status = True
        self.page.goto("https://review.test/review")
        self.page.locator("#recurring-check-status").click()
        self.page.wait_for_function(
            "document.querySelector('#recurring-progress').textContent.includes('could not check')"
        )
        self.assertFalse(any(method == "POST" for method, _ in self.calls))
        self.assertFalse(self.page.locator("#recurring-check-status").is_disabled())


if __name__ == "__main__":
    unittest.main()
