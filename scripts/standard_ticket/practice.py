"""Explicit local-only acceptance server. Never included in test discovery."""

import os
import secrets
import time

from django.db import connection
from django.test import override_settings
from django_project.browser_acceptance import BrowserAcceptanceTests
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.services.chronological_issuance import (
    enable_chronological_tickets,
)


class Practice(BrowserAcceptanceTests):
    host = "127.0.0.1"
    port = 8786

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
        ALLOWED_HOSTS=["127.0.0.1", "localhost", "testserver"],
    )
    def test_local_tickets(self):
        if connection.settings_dict[
            "HOST"
        ] != "127.0.0.1" or not connection.settings_dict["NAME"].startswith(
            "test_rokkad_standard_practice_"
        ):
            self.fail("Use the dedicated disposable practice database.")
        with workspace_context(self.workspace.pk):
            licence = self.series.license
            licence.business_name = "Malar Finance"
            licence.business_address = "Sample Street, Vellore"
            licence.save()
            enable_chronological_tickets(self.series, minimum=1, actor=self.owner)
        password = secrets.token_urlsafe(20)
        self.owner.set_password(password)
        self.owner.save(update_fields=["password"])
        url = self.live_server_url + self._loan_url("ticket_setup")
        if os.environ.get("ROKKAD_TICKET_SMOKE") == "1":
            from playwright.sync_api import sync_playwright
            from django_project.browser_acceptance import _use_offline_bootstrap

            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                page = browser.new_page()
                _use_offline_bootstrap(page.context)
                page.goto(self.live_server_url + "/accounts/login/")
                page.locator('[name="login"]').fill(self.owner.email)
                page.locator('[name="password"]').fill(password)
                page.locator('[name="password"]').press("Enter")
                page.wait_for_url(lambda u: "/accounts/login" not in u, timeout=12000)
                page.goto(url)
                page.locator("#standard-options").wait_for(timeout=8000)
                self.assertTrue(page.locator("#sample-art img").is_visible())
                print("Verified login and preview", url, flush=True)
                browser.close()
            return
        print(
            f"\nFictional loans only. Use {self.live_server_url}/accounts/login/\n"
            f"Email {self.owner.email}\nOne-session password {password}\n"
            f"After signing in open {url}\n"
            "Leave this window open. The session ends after two hours or Ctrl+C.",
            flush=True,
        )
        time.sleep(7200)
