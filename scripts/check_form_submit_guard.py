"""Real Chromium/HTMX checks. Every request is intercepted; no application writes."""

from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright


class FormSubmitGuardBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.errors, self.posts, self.held = [], [], []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.html = """<!doctype html><html><head><title>Fictional submission check</title></head><body>
          <form id="ordinary" method="post" action="/saved" enctype="multipart/form-data">
            <input name="csrfmiddlewaretoken" value="fictional-csrf">
            <input name="request_key" value="same-original-request">
            <input name="amount" value="100" required><input type="file" name="photo">
            <button name="action" value="preview">Review</button>
            <button name="action" value="confirm">Confirm</button>
            <button disabled>Unavailable</button>
          </form>
          <button form="ordinary" name="action" value="external" formaction="/alternate">External save</button>
          <form id="fragment" method="post" action="/fragment" hx-post="/fragment" hx-target="#result">
            <input name="request_key" value="same-fragment-request">
            <button name="action" value="confirm">Confirm fragment</button>
          </form><div id="result"></div>
          <form id="custom" method="post"><button>Custom save</button></form>
          <form id="download" method="post" action="/download" data-submit-guard="off"><button>Download</button></form>
          <iframe name="sink" hidden></iframe>
          <script src="/static/js/htmx.min.js"></script>
          <script src="/static/js/form-submit-guard.js"></script>
          <script>document.querySelector('#custom').addEventListener('submit', e => e.preventDefault());</script>
          <script>window.addEventListener('submit', e => {
            // Inspect a real native request without navigating the test's parent
            // page. The guard observes the original ordinary target first.
            if (['ordinary','download'].includes(e.target.id)) e.target.target = 'sink';
          });</script>
          </body></html>"""

        def respond(route):
            path = route.request.url.removeprefix("https://submit.test")
            if route.request.method == "POST":
                self.posts.append(route.request)
                self.held.append(route)
            elif path == "/start":
                route.fulfill(body=self.html, content_type="text/html")
            elif path.startswith("/static/js/"):
                route.fulfill(path=str(Path(path[1:]).resolve()))
            else:
                route.abort()

        self.page.route("**/*", respond)
        self.page.goto("https://submit.test/start")

    def tearDown(self):
        while self.held:
            self.held.pop().abort()
        self.assertEqual(self.errors, [])

    def submit(self, form, button=None):
        if form == "#fragment":
            self.page.locator(button).click()
            self.page.wait_for_timeout(100)
            return
        self.page.evaluate(
            """([form,button]) => document.querySelector(form).requestSubmit(
                button ? document.querySelector(button) : undefined)""",
            [form, button],
        )
        self.page.wait_for_timeout(100)

    def repeat(self, form, button):
        return self.page.evaluate(
            """([form,button]) => document.querySelector(form).dispatchEvent(
              new SubmitEvent('submit', {bubbles:true,cancelable:true,submitter:document.querySelector(button)}))""",
            [form, button],
        )

    def test_native_post_preserves_action_token_file_and_blocks_repeats(self):
        self.page.locator('[name="photo"]').set_input_files(
            {
                "name": "fictional-ring.jpg",
                "mimeType": "image/jpeg",
                "buffer": b"fictional-photo",
            }
        )
        self.submit("#ordinary", '#ordinary [value="confirm"]')
        self.assertEqual(len(self.posts), 1)
        self.assertTrue(
            self.page.evaluate(
                "document.querySelector('#ordinary button[value=confirm]').disabled"
            )
        )
        self.assertFalse(
            self.page.evaluate("document.querySelector('[name=photo]').disabled")
        )
        self.assertFalse(self.repeat("#ordinary", '#ordinary [value="confirm"]'))
        body = self.posts[0].post_data_buffer
        self.assertIn(b'name="action"\r\n\r\nconfirm', body)
        self.assertEqual(body.count(b'name="action"'), 1)
        self.assertIn(b"same-original-request", body)
        self.assertIn(b'filename="fictional-ring.jpg"', body)
        self.assertIn(b"fictional-photo", body)
        self.held.pop().fulfill(body="<h1>Saved once</h1>", content_type="text/html")
        self.page.frame(name="sink").locator("h1").wait_for(state="attached")
        self.assertEqual(len(self.posts), 1)

    def test_native_validation_and_custom_ajax_do_not_get_locked(self):
        self.page.locator('[name="amount"]').fill("")
        self.submit("#ordinary", '#ordinary [value="confirm"]')
        self.submit("#custom", "#custom button")
        expect(self.page.locator('#ordinary [value="confirm"]')).to_be_enabled()
        expect(self.page.locator("#custom button")).to_be_enabled()
        self.assertEqual(self.posts, [])
        self.assertEqual(self.page.locator("[data-submit-status]").count(), 0)

    def test_external_submitter_keeps_its_action_and_formaction(self):
        self.submit("#ordinary", '[form="ordinary"]')
        self.assertTrue(self.posts[0].url.endswith("/alternate"))
        self.assertIn(b'name="action"\r\n\r\nexternal', self.posts[0].post_data_buffer)
        self.assertTrue(
            self.page.evaluate(
                "document.querySelector('button[form=ordinary]').disabled"
            )
        )
        self.held.pop().fulfill(body="<p>Saved</p>")
        self.page.frame(name="sink").get_by_text("Saved", exact=True).wait_for(
            state="attached"
        )

    def test_pageshow_restores_controls_and_original_submission_identity(self):
        # Cancel navigation after the real submit event has reached the window.
        self.page.evaluate("window.addEventListener('submit', e => e.preventDefault())")
        self.submit("#ordinary", '#ordinary [value="preview"]')
        expect(self.page.locator('#ordinary button[value="preview"]')).to_be_disabled()
        self.page.evaluate(
            "window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted:true}))"
        )
        expect(self.page.locator('#ordinary button[value="preview"]')).to_be_enabled()
        expect(
            self.page.get_by_role("button", name="Unavailable", exact=True)
        ).to_be_disabled()
        self.assertEqual(self.page.locator('#ordinary input[name="action"]').count(), 0)
        self.assertEqual(
            self.page.locator('#ordinary [name="request_key"]').input_value(),
            "same-original-request",
        )

    def test_real_htmx_drops_duplicate_and_unlocks_after_validation_response(self):
        self.submit("#fragment", "#fragment button")
        expect(self.page.locator("#fragment button")).to_be_disabled()
        self.assertFalse(self.repeat("#fragment", "#fragment button"))
        self.held.pop().fulfill(
            body="<p>Check this value</p>", content_type="text/html"
        )
        expect(self.page.locator("#result")).to_have_text("Check this value")
        expect(self.page.locator("#fragment button")).to_be_enabled()
        self.page.wait_for_timeout(100)
        self.assertEqual(
            len(self.posts), 1, "HTMX must not replay a queued second click"
        )
        self.assertEqual(
            self.posts[0].post_data, "request_key=same-fragment-request&action=confirm"
        )

    def test_real_htmx_network_failure_allows_retry_with_the_same_key(self):
        self.submit("#fragment", "#fragment button")
        self.held.pop().abort()
        expect(self.page.locator("#fragment button")).to_be_enabled()
        self.submit("#fragment", "#fragment button")
        self.assertEqual(self.posts[0].post_data, self.posts[1].post_data)
        self.held.pop().fulfill(body="<p>Recorded once</p>", content_type="text/html")
        expect(self.page.locator("#result")).to_have_text("Recorded once")

    def test_real_htmx_http_failure_restores_controls(self):
        self.submit("#fragment", "#fragment button")
        self.held.pop().fulfill(status=500, body="Fictional failed response")
        expect(self.page.locator("#fragment button")).to_be_enabled()
        self.assertEqual(self.page.locator("[data-submit-status]").count(), 0)

    def test_download_does_not_leave_the_form_locked(self):
        self.submit("#download", "#download button")
        self.assertFalse(
            self.page.evaluate("document.querySelector('#download button').disabled")
        )
        with self.page.expect_download():
            self.held.pop().fulfill(
                body="fictional",
                content_type="application/octet-stream",
                headers={"Content-Disposition": 'attachment; filename="fictional.txt"'},
            )
        expect(self.page.locator("#download button")).to_be_enabled()


if __name__ == "__main__":
    unittest.main()
