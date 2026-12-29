"""Opt-in Chromium acceptance; run this class explicitly, never against live data."""

import json
import re
import gc
import traceback
import os
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import gettempdir

from PIL import Image
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.db import connection
from django.db.backends.signals import connection_created
from django.test import override_settings
from django.urls import reverse

from django_project.test_mvp_operator_journey import MVPOperatorJourneyTests


def _use_offline_bootstrap(context):
    from scripts.browser_fixtures import bootstrap_assets

    bootstrap = bootstrap_assets()
    context.route(
        "https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/**",
        lambda route: route.fulfill(
            path=bootstrap[route.request.url.rsplit("/", 1)[-1]],
            headers={"Access-Control-Allow-Origin": "*"},
        ),
    )


@override_settings(
    BILLING_ALLOW_TRIAL_START=True,
    ALLOWED_HOSTS=["testserver", "localhost"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class BrowserAcceptanceTests(StaticLiveServerTestCase):
    _drop_runtime_role = MVPOperatorJourneyTests._drop_runtime_role
    _get = MVPOperatorJourneyTests._get
    _post = MVPOperatorJourneyTests._post
    _workspace = MVPOperatorJourneyTests._workspace
    _loan_url = MVPOperatorJourneyTests._loan_url
    _setup_loans = MVPOperatorJourneyTests._setup_loans

    def setUp(self):
        MVPOperatorJourneyTests.setUp(self)
        self.addCleanup(gc.collect)
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_user")
            role = connection.ops.quote_name(cursor.fetchone()[0])

        def restrict_browser_connection(sender, connection, **kwargs):
            with connection.cursor() as cursor:
                cursor.execute(f"SET ROLE {role}")

        connection_created.connect(restrict_browser_connection, weak=False)
        self.addCleanup(connection_created.disconnect, restrict_browser_connection)
        self.workspace = self._workspace("Browser Counter")
        self._setup_loans()

    def test_ticket_setup_uses_current_paper_with_and_without_script(self):
        """Keyboard changes and retry never require an owner to save a draft."""
        import fitz
        from playwright.sync_api import expect, sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                for width, scripted in ((1280, True), (390, True), (390, False)):
                    with self.subTest(width=width, scripted=scripted):
                        context = browser.new_context(
                            viewport={"width": width, "height": 820},
                            java_script_enabled=scripted,
                        )
                        _use_offline_bootstrap(context)
                        context.add_cookies(
                            [
                                {
                                    "name": "sessionid",
                                    "value": self.client.cookies["sessionid"].value,
                                    "url": self.live_server_url,
                                }
                            ]
                        )
                        page = context.new_page()
                        home = self.live_server_url + self._loan_url(
                            "document_layout_list"
                        )
                        page.goto(home)
                        expect(page.locator("#current-ticket")).to_have_text(
                            "Classic A4"
                        )
                        page.get_by_text("Change setup", exact=True).click()
                        page.get_by_text(
                            "Other ticket designs and advanced configuration"
                        ).click()
                        page.get_by_text(
                            "Classic A4 and Compact A5", exact=True
                        ).click()
                        name = page.locator("#id_name")
                        name.fill("Fictional counter")
                        paper = page.locator("#id_preset")
                        for key in ("End", "Home", "End"):
                            paper.press(key)
                        expect(paper).to_have_value("A5_BOTH_SIMPLEX")
                        if scripted:
                            expect(page.locator("#paper-result")).to_contain_text(
                                "Two A5"
                            )
                        sample = page.locator('button[value="sample"]')
                        endpoint = page.url
                        context.route(
                            endpoint, lambda route: route.fulfill(status=503), times=1
                        )
                        with context.expect_event(
                            "response",
                            predicate=lambda r: r.status == 503,
                            timeout=10000,
                        ):
                            sample.press("Enter")
                        expect(name).to_have_value("Fictional counter")
                        with context.expect_event(
                            "response",
                            predicate=lambda r: "sample.pdf?" in r.url
                            and r.status == 200,
                            timeout=10000,
                        ) as response:
                            sample.press("Enter")
                        self.assertIn("preset=A5_BOTH_SIMPLEX", response.value.url)
                        pdf = page.request.get(response.value.url)
                        with fitz.open(stream=pdf.body(), filetype="pdf") as doc:
                            self.assertEqual(len(doc), 2)
                            self.assertAlmostEqual(
                                doc[0].rect.width * 25.4 / 72, 148, places=1
                            )
                        page.get_by_text("Cancel", exact=True).click()
                        expect(page.locator("#current-ticket")).to_have_text(
                            "Classic A4"
                        )
                        context.close()
            finally:
                browser.close()

    def test_first_time_lending_setup_and_ticket(self):
        self._first_time_lending_setup_and_ticket(1440, 1000)

    def test_first_time_lending_setup_and_ticket_on_mobile(self):
        self._first_time_lending_setup_and_ticket(390, 844)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def _first_time_lending_setup_and_ticket(self, width, height):
        from playwright.sync_api import expect, sync_playwright

        from apps.orgs.models import Company
        from apps.subscriptions.models import Subscription
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import PawnLoan

        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            context = browser.new_context(viewport={"width": width, "height": height})
            _use_offline_bootstrap(context)
            context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page = context.new_page()

            def visit(path):
                response = page.goto(self.live_server_url + path)
                self.assertEqual(response.status, 200, path)

            def fill(values):
                for name, value in values.items():
                    page.locator(f'[name="{name}"]').fill(value)

            def capture(step):
                self.assertTrue(
                    page.evaluate(
                        "document.documentElement.scrollWidth <= window.innerWidth + 1"
                    ),
                    step,
                )
                if destination := os.environ.get("ROKKAD_BROWSER_ARTIFACTS"):
                    artifacts = Path(destination)
                    artifacts.mkdir(parents=True, exist_ok=True)
                    page.screenshot(
                        path=artifacts / f"first-setup-{width}-{step}.png",
                        full_page=True,
                    )

            visit(reverse("app_workspace_create"))
            fill({"name": "Browser First Lending"})
            page.get_by_role("button", name="Create workspace and continue").click()
            trial = page.get_by_role("button", name="Start 30-day free trial")
            expect(trial).to_be_visible()
            workspace_slug = re.search(r"/w/([^/]+)/", page.url).group(1)
            page.locator("#accept-public-trial").check()
            trial.click()
            expect(trial).to_have_count(0)

            visit(
                reverse("workspace_slug_settings_setup", args=[workspace_slug])
                + "?step=business"
            )
            steps = page.get_by_role("navigation", name="Setup steps")
            expect(steps.get_by_role("link")).to_have_count(4)
            capture("01-business")
            page.get_by_role("link", name="Continue: Licence and series").click()
            capture("02-licence")
            page.get_by_role("link", name="Add license", exact=True).click()
            fill(
                {
                    "name": "Browser licence",
                    "business_name": "Malar Finance",
                    "business_address": "Fictional Street, Vellore",
                    "license_number": "BROWSER-MVP-01",
                    "issuing_authority": "Fictional acceptance authority",
                    "issued_on": (self.today - timedelta(days=30)).isoformat(),
                    "expires_on": (self.today + timedelta(days=365)).isoformat(),
                }
            )
            expect(page.locator('[name="supporting_document"]')).to_have_count(0)
            page.get_by_role("button", name="Save and continue", exact=True).click()
            expect(page.locator('[name="supporting_document"]')).to_have_count(0)

            page.get_by_role("link", name="Add a series", exact=True).click()
            fill(
                {
                    "name": "First browser register",
                    "code": "B",
                    "pawn_loan_prefix": "FIRST-",
                    "number_width": "5",
                    "minimum_number": "1",
                    "maximum_number": "10000",
                    "release_prefix": "FIRST-R-",
                    "release_number_width": "5",
                    "release_maximum_number": "10000",
                }
            )
            page.locator('[name="is_active"]').check()
            page.get_by_role("button", name="Save and continue", exact=True).click()
            expect(page.locator('[name="pawn_loan_prefix"]')).to_have_count(0)

            lending_tab = steps.get_by_role("link", name="Lending rules")
            expect(lending_tab).to_have_attribute("aria-current", "step")
            capture("03-lending")
            lending_defaults = page.get_by_role(
                "link", name="Set lending defaults", exact=True
            )
            lending_defaults.click()
            more_defaults = page.locator("summary", has_text="More lending defaults")
            gold_rate = page.locator('[name="gold_monthly_interest_rate"]')
            partial_cutoff = page.locator('[name="partial_month_cutoff_days"]')
            capitalization = page.locator('[name="capitalization_interval_periods"]')
            expect(gold_rate).to_be_visible()
            expect(partial_cutoff).to_be_hidden()
            capture("03a-defaults")
            more_defaults.click()
            for name, value in {
                "valuation_method": "LATEST_APPRAISAL",
                "minimum_first_month": "no",
                "interest_method": "SIMPLE",
                "partial_month_method": "FULL_MONTH",
                "rounding_method": "PER_ACCRUAL_PERIOD",
            }.items():
                page.locator(f'[name="{name}"]').select_option(value)
            fill(
                {
                    "maximum_ltv_ratio": "0.80",
                    "advance_interest_periods": "0",
                    "partial_month_cutoff_days": "15",
                    "partial_month_lower_fraction": "0.5",
                    "capitalization_interval_periods": "12",
                    "currency_quantum": "0.01",
                    "gold_monthly_interest_rate": "2",
                    "silver_monthly_interest_rate": "4",
                    "default_tenure_months": "3",
                }
            )
            defaults = page.get_by_role("button", name="Save defaults", exact=True)
            defaults.click()
            expect(lending_tab).to_have_attribute("aria-current", "step")
            lending_defaults.click()
            more_defaults.click()
            expect(partial_cutoff).to_be_hidden()
            expect(capitalization).to_be_hidden()
            page.locator('[name="partial_month_method"]').select_option("SLAB")
            expect(partial_cutoff).to_have_value("15")
            expect(partial_cutoff).to_be_visible()
            page.locator('[name="interest_method"]').select_option("COMPOUND")
            expect(capitalization).to_have_value("12")
            expect(capitalization).to_be_visible()

            page.locator('[name="series"]').select_option(index=1)
            page.get_by_role("button", name="View scope", exact=True).click()
            register_defaults = page.get_by_role(
                "heading", name="Defaults for new loans · Register"
            )
            expect(register_defaults).to_be_visible()
            reset_gold = page.get_by_role(
                "button", name=re.compile("Use parent default for Gold")
            )
            expect(gold_rate).to_have_value("")
            expect(reset_gold).to_be_hidden()
            gold_rate.fill("0")
            expect(reset_gold).to_be_visible()
            reset_gold.click()
            expect(gold_rate).to_have_value("")
            expect(gold_rate).to_be_focused()
            capture("03b-register-defaults")
            register_id = page.locator('[name="series"]').input_value()
            page.get_by_role(
                "link", name="Existing loan monitoring", exact=True
            ).click()
            expect(page.locator('[name="series"]')).to_have_value(register_id)
            expect(
                page.get_by_role("heading", name=re.compile(r"Rules in effect today"))
            ).to_be_visible()
            capture("03b-register-monitoring")
            page.get_by_role("link", name="New loan defaults", exact=True).click()
            expect(register_defaults).to_be_visible()
            defaults.click()
            expect(lending_tab).to_have_attribute("aria-current", "step")
            page.get_by_text(
                "Optional fees and collateral settings", exact=True
            ).click()
            page.get_by_role("link", name="Review loan fees", exact=True).click()
            expect(
                page.get_by_role("heading", name="Loan fees", exact=True)
            ).to_be_visible()
            expect(page.get_by_text("No fees configured.", exact=True)).to_be_visible()
            capture("03c-fees")
            page.get_by_role("link", name="Back to guided setup", exact=True).click()
            expect(lending_tab).to_have_attribute("aria-current", "step")
            expect(
                page.get_by_role("link", name="Review repayment type")
            ).to_have_count(0)
            page.get_by_role("link", name="Continue: Ticket and first loan").click()
            capture("04-first-loan")
            page.get_by_role(
                "link", name="Review pawn ticket and print a sample", exact=True
            ).click()
            expect(page.locator("#standard-options")).to_be_visible()
            expect(
                page.get_by_role("link", name="Back to first loan setup")
            ).to_be_visible()
            capture("04a-standard")
            page.get_by_role("button", name="Review & print sample").click()
            with page.expect_download() as download:
                page.get_by_role("link", name="Download sample PDF").click()
            self.assertTrue(
                Path(download.value.path()).read_bytes().startswith(b"%PDF")
            )
            page.get_by_role("button", name="Use for B in practice").click()
            expect(
                steps.get_by_role("link", name="Ticket and first loan")
            ).to_have_attribute("aria-current", "step")
            expect(
                page.get_by_role("link", name="Create your first loan")
            ).to_be_visible()
            page.get_by_role("link", name="Review or add borrowers").click()
            page.get_by_role("link", name="Add borrower", exact=True).click()
            fill({"display_name": "Fictional first borrower"})
            page.locator('[name="party_type"]').select_option("INDIVIDUAL")
            expect(page.locator('[name="status"]')).to_have_value("ACTIVE")
            page.locator(
                'form:has([name="display_name"]) button[type="submit"]'
            ).click()
            expect(page.locator('[name="display_name"]')).to_have_count(0)
            page.get_by_role("link", name="New loan", exact=True).click()
            expect(page.locator('[name="sequence_number"]')).to_have_value("1")
            fill(
                {
                    f"collateral-0-{name}": value
                    for name, value in {
                        "description": "Fictional first ring",
                        "gross_weight": "10",
                        "net_weight": "9",
                        "purity_percentage": "91.6",
                        "latest_appraised_value": "1000",
                        "allocated_principal": "500",
                    }.items()
                }
            )
            expect(page.locator('[name="payout_review"]')).not_to_have_value("")
            expect(page.locator('[name="confirmed"]')).to_have_count(0)
            page.get_by_role(
                "button", name="Save Loan & record payout", exact=True
            ).click()
            ticket = page.get_by_role("link", name="Print loan ticket")
            expect(ticket).to_be_visible()
            capture("05-first-issued-loan")
            pdf = page.request.get(self.live_server_url + ticket.get_attribute("href"))
            self.assertEqual(pdf.status, 200)
            self.assertTrue(pdf.body().startswith(b"%PDF"))
            import fitz

            with fitz.open(stream=pdf.body(), filetype="pdf") as doc:
                self.assertIn("PRACTICE", doc[0].get_text())
                self.assertIn("FIRST-00001", doc[0].get_text())
        workspace = Company.objects.get(slug=workspace_slug)
        subscription = Subscription.objects.get(company=workspace)
        self.assertTrue(subscription.events.filter(event_type="trial.started").exists())
        with workspace_context(workspace.pk):
            loan = PawnLoan.objects.get()
            self.assertEqual(
                (loan.loan_number, loan.sequence_number), ("FIRST-00001", 1)
            )
            self.assertEqual(loan.current_balance.principal_outstanding, 500)
            self.assertEqual(loan.monthly_interest_rate, 2)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_populated_pawn_register_conversion(self):
        from dataclasses import replace
        from datetime import timedelta
        from decimal import Decimal
        from io import StringIO

        import fitz
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from django.db import IntegrityError, transaction
        from playwright.sync_api import expect, sync_playwright

        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.documents.layouts import starter_layout
        from apps.tenant_apps.loans.models import (
            LoanNumberSequence,
            PawnCollateralItem,
            PawnLoan,
            PawnLoanCurrentBalance,
            PawnLoanPayment,
            PawnLoanRelease,
        )
        from apps.tenant_apps.loans.services.current_state_closure import (
            close_current_state_loan,
        )
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )
        from apps.tenant_apps.loans.services.document_layouts import (
            LoanDocumentLayoutService,
        )
        from apps.tenant_apps.loans.services.license_series import (
            reserve_sequence_through,
        )
        from apps.tenant_apps.loans.services.pawn_drafts import (
            CollateralDraftInput,
            CreatePawnDraftCommand,
        )
        from apps.tenant_apps.party.models import Party

        def reconcile(*arguments):
            output = StringIO()
            call_command(
                "reconcile_pawn_ticket_register",
                "--workspace-id",
                str(self.workspace.pk),
                "--series-id",
                str(self.series.pk),
                "--minimum",
                "1",
                *arguments,
                stdout=output,
            )
            return json.loads(output.getvalue())

        def read_pdf(url):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, response.content[:300])
            return response.content

        def servicing_rows():
            return {
                model.__name__: list(model.objects.order_by("pk").values())
                for model in (
                    PawnLoanCurrentBalance,
                    PawnLoanPayment,
                    PawnLoanRelease,
                    PawnCollateralItem,
                )
            }

        with workspace_context(self.workspace.pk):
            borrower = Party.objects.create(display_name="Rehearsal borrower")
            command = CreatePawnDraftCommand(
                workspace_id=self.workspace.pk,
                borrower_id=borrower.pk,
                license_id=self.series.license_id,
                series_id=self.series.pk,
                product_version_id=self.product.pk,
                loan_date=self.today,
                principal_amount=Decimal("10000"),
                monthly_interest_rate=Decimal("2"),
                tenure_months=6,
                collateral=(
                    CollateralDraftInput(
                        description="Fictional gold chain",
                        metal="GOLD",
                        gross_weight=Decimal("10"),
                        net_weight=Decimal("9"),
                        purity_percentage=Decimal("90"),
                        latest_appraised_value=Decimal("50000"),
                        allocated_principal=Decimal("10000"),
                    ),
                ),
            )
            first = originate_current_state_loan(command, actor=self.owner)
            released = originate_current_state_loan(command, actor=self.owner)
            record_current_state_payment(
                released.pk,
                actor=self.owner,
                payment_date=self.today,
                principal_paid=10000,
                expected_revision=released.current_balance.revision,
            )
            balance = PawnLoanCurrentBalance.objects.get(loan=released)
            release = close_current_state_loan(
                released.pk,
                actor=self.owner,
                effective_date=self.today,
                request_key="rehearsal-release",
                expected_revision=balance.revision,
            ).release
            reserve_sequence_through(
                series=self.series,
                document_kind="PAWN_LOAN",
                last_used_number=6,
                evidence_reference="Fictional retained paper register",
                actor=self.owner,
            )
            later = originate_current_state_loan(command, actor=self.owner)

            definition = starter_layout(
                "loan_ticket", schema_version=4, layout_mode="ABSOLUTE_OVERLAY"
            ).canonical_dict()
            definition["blocks"][0]["text"] = "Sample pawn ticket - fictional"
            definition["blocks"].append(
                {
                    "type": "field",
                    "binding": "loan.register",
                    "field_label": "Register",
                    "x_mm": 10,
                    "y_mm": 75,
                    "width_mm": 90,
                    "height_mm": 8,
                    "font_size_pt": 9,
                }
            )
            layout = LoanDocumentLayoutService.create_layout(
                workspace=self.workspace,
                document_type="loan_ticket",
                name="Fictional register ticket",
                definition=definition,
                actor=self.owner,
            )
            layout = LoanDocumentLayoutService.publish(
                revision=layout, actor=self.owner
            )
            LoanDocumentLayoutService.assign(
                revision=layout,
                workspace=self.workspace,
                series=self.series,
                actor=self.owner,
            )

        ticket_url = self._loan_url("pawn_loan_ticket_pdf", released.pk)
        memo_url = self._loan_url("pawn_release_memo_pdf", release.pk)
        original_ticket = read_pdf(ticket_url)
        original_memo = read_pdf(memo_url)
        inverted_date = self.today - timedelta(days=1)
        with workspace_context(self.workspace.pk):
            PawnLoan.objects.filter(pk=later.pk).update(loan_date=inverted_date)
        with self.assertRaisesMessage(CommandError, "Reconcile tickets 2 and 7"):
            reconcile()
        with workspace_context(self.workspace.pk):
            self.assertEqual(PawnLoan.objects.get(pk=later.pk).loan_date, inverted_date)
            self.assertFalse(
                PawnLoan.objects.filter(sequence_number__isnull=False).exists()
            )
            PawnLoan.objects.filter(pk=later.pk).update(loan_date=self.today)
            before = servicing_rows()
        review = reconcile()
        self.assertEqual([row["number"] for row in review["tickets"]], [1, 2, 7])
        self.assertEqual(review["next_suggestion"], 8)
        result = reconcile(
            "--apply",
            "--expected-digest",
            review["digest"],
            "--actor-id",
            str(self.owner.pk),
        )
        self.assertEqual(result["mapped_count"], 3)
        with workspace_context(self.workspace.pk):
            self.assertEqual(servicing_rows(), before)
            self.assertEqual(
                list(
                    PawnLoan.objects.order_by("sequence_number").values_list(
                        "sequence_number", flat=True
                    )
                ),
                [1, 2, 7],
            )
            for loan in (first, released):
                with (
                    self.assertRaisesMessage(
                        IntegrityError, "identity cannot be changed"
                    ),
                    transaction.atomic(),
                ):
                    PawnLoan.objects.filter(pk=loan.pk).update(sequence_number=None)
                with (
                    self.assertRaisesMessage(IntegrityError, "cannot be deleted"),
                    transaction.atomic(),
                    connection.cursor() as cursor,
                ):
                    cursor.execute(
                        "DELETE FROM loans_pawnloan WHERE id = %s", [loan.pk]
                    )

        self.assertEqual(read_pdf(ticket_url), original_ticket)
        self.assertEqual(read_pdf(memo_url), original_memo)

        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            context = browser.new_context(
                viewport={"width": 390, "height": 844}, java_script_enabled=False
            )
            context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page = context.new_page()
            page.goto(
                self.live_server_url
                + self._loan_url("pawn_loan_create")
                + f"?series={self.series.pk}",
                wait_until="domcontentloaded",
            )
            ticket_number = page.get_by_role("spinbutton", name="Ticket number")
            expect(ticket_number).to_have_value("8")
            ticket_number.fill("4")
            page.get_by_role("button", name="Check ticket and date").click()
            expect(
                page.get_by_text("Issue-date range for PL-A-00004", exact=False)
            ).to_be_visible()
            expect(
                page.get_by_text("Suggested issue date:", exact=False)
            ).to_be_visible()
            expect(ticket_number).to_have_value("4")
            context.close()

        with workspace_context(self.workspace.pk):
            new = originate_current_state_loan(
                command, actor=self.owner, sequence_number=12
            )
            self.assertEqual(new.loan_number, "PL-A-00012")
            sequences = dict(
                LoanNumberSequence.objects.filter(series=self.series).values_list(
                    "document_kind", "next_number"
                )
            )
            self.assertEqual(sequences, {"PAWN_LOAN": 8, "PAWN_LOAN_RELEASE": 2})
        self.assertEqual(reconcile()["next_suggestion"], 13)
        new_ticket = read_pdf(self._loan_url("pawn_loan_ticket_pdf", new.pk))
        with fitz.open(stream=new_ticket, filetype="pdf") as pdf:
            text = " ".join(page.get_text() for page in pdf)
        self.assertIn("Counter A (A)", text)
        self.assertIn(new.loan_number, text)
        if destination := os.environ.get("ROKKAD_BROWSER_ARTIFACTS"):
            artifacts = Path(destination)
            artifacts.mkdir(parents=True, exist_ok=True)
            (artifacts / "converted-register-sample.pdf").write_bytes(new_ticket)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_older_loan_date_shows_actual_terms_in_new_loan(self):
        self._historical_entry_and_selected_release(390, 844)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_historical_entry_and_selected_release_on_desktop(self):
        self._historical_entry_and_selected_release(1440, 1000)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_independent_settlements_and_later_pickup(self):
        from decimal import Decimal

        from playwright.sync_api import expect, sync_playwright

        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import (
            LoanEntryPreference,
            PawnLoan,
        )
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.pawn_drafts import (
            CollateralDraftInput,
            CreatePawnDraftCommand,
        )
        from apps.tenant_apps.party.models import Party

        with workspace_context(self.workspace.pk):
            LoanEntryPreference.objects.update_or_create(
                workspace=self.workspace,
                license=None,
                series=None,
                defaults={"purpose": "DIRECT"},
            )
            enable_chronological_tickets(self.series, minimum=1, actor=self.owner)
            other = Party.objects.create(display_name="Second release customer")
            command = CreatePawnDraftCommand(
                workspace_id=self.workspace.pk,
                borrower_id=other.pk,
                license_id=self.series.license_id,
                series_id=self.series.pk,
                product_version_id=self.product.pk,
                loan_date=self.today,
                principal_amount=Decimal("500"),
                monthly_interest_rate=Decimal("2"),
                tenure_months=6,
                collateral=(
                    CollateralDraftInput(
                        description="Fictional bracelet",
                        metal="GOLD",
                        gross_weight=Decimal("10"),
                        net_weight=Decimal("9"),
                        purity_percentage=Decimal("90"),
                        latest_appraised_value=Decimal("1000"),
                        allocated_principal=Decimal("500"),
                    ),
                ),
            )
            numbers = []
            for _ in range(2):
                last = originate_current_state_loan(
                    command, actor=self.owner, initial_interest=20
                )
                numbers.append(last.loan_number)
        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            _use_offline_bootstrap(context)
            context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page = context.new_page()

            edit_url = reverse(
                "workspace_loans:current_state_edit",
                args=[self.workspace.slug, last.pk],
            )
            page.goto(self.live_server_url + edit_url)
            expect(page.locator("#loan-details")).not_to_contain_text("Product:")
            page.locator("#add-collateral").click()
            page.locator("#add-collateral").click()
            page.locator("[data-remove-article]").first.click()
            expect(page.locator("[data-new-article]")).to_have_count(1)
            for key, value in {
                "description": "Omitted coin",
                "quantity": "1",
                "gross_weight": "2",
                "net_weight": "2",
                "purity_percentage": "90",
                "allocated_principal": "100",
                "monthly_interest_rate": "3",
            }.items():
                page.locator(f'[name="collateral-1-{key}"]').fill(value)
            page.locator('[name="collateral-1-metal"]').select_option("SILVER")
            expect(page.locator('[name="principal_outstanding"]')).to_have_value(
                "600.00"
            )
            page.locator('[name="collateral-0-allocated_principal"]').fill("400")
            expect(page.locator('[name="principal_outstanding"]')).to_have_value(
                "500.00"
            )
            page.locator('[name="reason"]').fill(
                "Omitted from original ticket, no extra advance"
            )
            page.get_by_role("button", name="Save Changes").click()
            expect(page.locator("body")).to_contain_text(
                "Loan changes saved.", timeout=10000
            )
            page.goto(self.live_server_url + self._loan_url("settlements"))
            search = page.locator("#settlement-picker .select2-search__field")
            for number in numbers:
                search.fill("Second release")
                page.locator(".select2-results__option").filter(
                    has_text=number
                ).last.click()
            expect(
                page.locator("#settlement-picker .select2-selection__choice")
            ).to_have_count(2)
            page.get_by_role("button", name="Add and review").click()
            expect(page.locator(".actual")).to_have_count(2)
            page.goto(self.live_server_url + self._loan_url("pawn_loan_list"))
            page.locator("[data-loan-select]").first.check()
            page.locator("[data-loan-select]").nth(1).check()
            page.get_by_role("button", name="Bulk Settlement").click()
            page.locator("#select-page").check()
            page.locator("#mark-return").click()
            page.locator(".returned").last.uncheck()
            page.locator(".actual").first.fill("15")
            page.locator("#confirm-rows").check()
            expect(page.locator("#submit-rows")).to_be_disabled()
            page.locator(".actual").first.press("Enter")
            expect(page.locator(".actual").last).to_be_focused()
            page.locator(".adjust select").first.select_option("concession")
            page.locator("#confirm-rows").check()
            expect(page.locator("#totals")).to_contain_text("1035.00")
            page.locator("#submit-rows").click()
            result = page.locator("#settlement-result")
            expect(result).to_be_visible(timeout=15000)
            expect(result).to_contain_text("2 settlements saved")
            expect(result).to_contain_text("\u20b91,035.00 collected")
            expect(result).to_contain_text("1 paid and awaiting pickup")
            expect(page.locator("#settlements")).to_be_hidden()
            page.get_by_text("Review pending pickups").click()
            expect(page.locator(".outcome")).to_have_text("Paid, still held")
            page.locator("#select-page").check()
            page.locator("#mark-return").click()
            page.locator("#confirm-rows").check()
            page.locator("#submit-rows").click()
            expect(result).to_contain_text("1 settlement saved", timeout=15000)
            expect(result).to_contain_text("No additional payment collected")
            page.reload()
            expect(result).to_contain_text("closed")
            page.get_by_text("New bulk settlement").click()
            expect(page.locator("#settlement-picker")).to_be_visible()
            expect(page.locator("#settlements")).to_have_count(0)
        with workspace_context(self.workspace.pk):
            self.assertEqual(PawnLoan.objects.filter(state="CLOSED").count(), 2)

    def _historical_entry_and_selected_release(self, width, height):
        from decimal import Decimal

        import fitz
        from playwright.sync_api import expect, sync_playwright

        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import (
            LoanEntryPreference,
            PawnLoan,
            PawnReleaseBatch,
        )
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )
        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.services.pawn_drafts import (
            CollateralDraftInput,
            CreatePawnDraftCommand,
        )
        from apps.tenant_apps.party.models import Party

        with workspace_context(self.workspace.pk):
            LoanEntryPreference.objects.update_or_create(
                workspace=self.workspace,
                license=None,
                series=None,
                defaults={"purpose": "DIRECT"},
            )
            enable_chronological_tickets(self.series, minimum=1, actor=self.owner)
            borrower = Party.objects.create(display_name="Earlier loan customer")
            other = Party.objects.create(display_name="Second release customer")
            later = originate_current_state_loan(
                CreatePawnDraftCommand(
                    workspace_id=self.workspace.pk,
                    borrower_id=other.pk,
                    license_id=self.series.license_id,
                    series_id=self.series.pk,
                    product_version_id=self.product.pk,
                    loan_date=self.today,
                    principal_amount=Decimal("500"),
                    monthly_interest_rate=Decimal("2"),
                    tenure_months=6,
                    collateral=(
                        CollateralDraftInput(
                            description="Fictional bracelet",
                            metal="GOLD",
                            gross_weight=Decimal("10"),
                            net_weight=Decimal("9"),
                            purity_percentage=Decimal("90"),
                            latest_appraised_value=Decimal("1000"),
                            allocated_principal=Decimal("500"),
                        ),
                    ),
                ),
                actor=self.owner,
                sequence_number=9,
            )

        artifacts = (
            Path(os.environ.get("ROKKAD_BROWSER_ARTIFACTS", gettempdir()))
            / f"historical-bulk-{width}"
        )
        artifacts.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright, playwright.chromium.launch() as browser:
            context = browser.new_context(viewport={"width": width, "height": height})
            _use_offline_bootstrap(context)
            context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page = context.new_page()

            def capture(name):
                self.assertTrue(
                    page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth + 1"
                    ),
                    name,
                )
                page.screenshot(path=artifacts / f"{name}.png", full_page=True)

            def pdf_text(path):
                response = page.request.get(self.live_server_url + path)
                self.assertEqual(response.status, 200)
                with fitz.open(stream=response.body(), filetype="pdf") as doc:
                    return " ".join(sheet.get_text() for sheet in doc)

            borrower_url = self.live_server_url + reverse(
                "workspace_slug_party_detail", args=[self.workspace.slug, borrower.pk]
            )
            page.goto(borrower_url)
            quick_actions = page.get_by_role("button", name="Quick actions", exact=True)
            quick_actions.click()
            expect(
                page.get_by_role("link", name="New loan for this borrower")
            ).to_have_attribute("href", re.compile(rf"\?party={borrower.pk}$"))
            page.get_by_role("link", name="Add contact method").click()
            expect(page.locator("#borrower-contact-form")).to_be_visible()
            quick_actions.click()
            page.get_by_role("link", name="Add address").click()
            expect(page.locator("#borrower-address-form")).to_be_visible()

            create_url = self.live_server_url + self._loan_url("pawn_loan_create")
            page.goto(
                create_url + f"?series={self.series.pk}&party={borrower.pk}",
                wait_until="domcontentloaded",
            )
            borrower_balance = page.locator(f'[data-borrower-result="{borrower.pk}"]')
            expect(borrower_balance).to_be_visible()
            add_collateral = page.locator("#add-collateral")
            add_collateral.click()
            added_item = page.locator("[data-collateral-form]").last
            remove_collateral = added_item.get_by_role(
                "button", name="Remove collateral"
            )
            expect(remove_collateral.locator(".bi-trash")).to_be_attached()
            remove_collateral.press("Enter")
            expect(added_item).to_be_hidden()
            expect(add_collateral).to_be_focused()
            description = page.locator('[name="collateral-0-description"]')
            description.fill("Original ring")
            page.get_by_role("spinbutton", name="Ticket number").fill("7")
            earlier_date = self.today - timedelta(days=2)
            loan_date = page.locator('[name="loan_date"]')
            expect(loan_date).to_be_visible()
            loan_date.fill(earlier_date.isoformat())
            expect(page.locator("#new-loan-form")).not_to_have_attribute(
                "data-entry-changing", "true"
            )
            expect(page.locator('[name="accepted_principal"]')).to_have_count(0)
            expect(page.locator('[name="initial_interest"]')).to_have_count(0)
            expect(borrower_balance).to_be_visible()
            expect(description).to_have_value("Original ring")
            expect(page.locator('[name="loan_date"]')).to_have_value(
                earlier_date.isoformat()
            )
            for field, value in {
                "collateral-0-gross_weight": "10",
                "collateral-0-net_weight": "9",
                "collateral-0-purity_percentage": "90",
                "collateral-0-allocated_principal": "500",
                "collateral-0-latest_appraised_value": "1000",
            }.items():
                page.locator(f'[name="{field}"]').fill(value)
            capture("01-earlier-loan")
            expect(page.locator('[name="payout_review"]')).not_to_have_value("")
            expect(page.locator('[name="confirmed"]')).to_have_count(0)
            page.get_by_role("button", name="Save Loan").click()
            ticket = page.get_by_role("link", name="Print loan ticket")
            expect(ticket).to_be_visible()
            self.assertIn("PL-A-00007", pdf_text(ticket.get_attribute("href")))
            total_due = page.get_by_role("region", name="Total recorded due")
            expect(
                total_due.get_by_role("paragraph").filter(has_text="₹500")
            ).to_have_text("₹500")
            page.get_by_text("Original payout", exact=True).click()
            expect(
                page.get_by_text("Actual cash paid at issue", exact=True)
            ).to_be_visible()
            expect(
                page.get_by_role("definition").filter(has_text="₹490")
            ).to_be_visible()
            capture("02-saved-earlier-loan")
            directory_url = (
                self.live_server_url
                + self._loan_url("pawn_loan_list")
                + "?q=PL-A-00007"
            )
            page.goto(directory_url)
            quick_actions.click()
            expect(
                page.locator(".workspace-quick-actions").get_by_role(
                    "link", name="Add borrower"
                )
            ).to_be_visible()
            expect(
                page.locator(".workspace-quick-actions").get_by_role(
                    "link", name="Bulk Settlement"
                )
            ).to_be_visible()
            page.keyboard.press("Escape")
            page.get_by_role("button", name="Quick actions for loan PL-A-00007").click()
            item_actions = page.locator(".directory-loan-actions")
            expect(
                item_actions.get_by_role("link", name="Close / release loan")
            ).to_be_visible()
            expect(
                item_actions.get_by_role("link", name="Print loan ticket")
            ).to_be_visible()
            item_actions.get_by_role(
                "link", name="Record payment for PL-A-00007"
            ).click()
            expect(page.get_by_role("link", name="Back to results")).to_have_attribute(
                "href", re.compile(r"\?q=PL-A-00007")
            )
            page.locator('[name="payment-paid_by"]').fill(borrower.display_name)
            page.locator('[name="payment-principal_paid"]').fill("100")
            page.get_by_role("button", name="Record payment", exact=True).click()
            expect(page.get_by_role("link", name="Receipt", exact=True)).to_be_visible()

            page.goto(self.live_server_url + self._loan_url("pawn_loan_list"))
            page.get_by_role("checkbox", name="Select loan PL-A-00007").check()
            page.get_by_role(
                "checkbox", name=f"Select loan {later.loan_number}"
            ).check()
            page.get_by_role("button", name="Bulk Settlement").click()
            page.locator("#select-page").check()
            page.locator("#single-payment").check()
            page.locator("#confirm-rows").check()
            expect(page.locator("#submit-rows")).to_be_disabled()
            page.locator("#mark-return").click()
            page.locator("#group-reference").fill("Counter-900")
            page.locator("#group-payer").fill(borrower.display_name)
            expect(page.locator("#totals")).to_contain_text("900.00")
            capture("03-bulk-review")
            page.set_viewport_size({"width": 390, "height": 844})
            capture("03-bulk-phone")
            page.set_viewport_size({"width": width, "height": height})
            page.locator("#confirm-rows").check()
            page.get_by_role("button", name="Complete settlements").click()
            expect(page.locator("#result-amount")).to_contain_text("900.00 collected")
            page.get_by_text("View single payment and receipts").click()
            expect(
                page.get_by_role("heading", name="Recorded collection: INR 900")
            ).to_be_visible()
            capture("04-saved-batch")
            for number, amount in (("PL-A-00007", 400), (later.loan_number, 500)):
                line = page.get_by_role(
                    "region", name=re.compile(rf"^{re.escape(number)}")
                )
                form_h = line.get_by_role("link", name="Print Form H")
                receipt = line.get_by_role("link", name="Open payment receipt")
                self.assertIn(number, pdf_text(form_h.get_attribute("href")))
                receipt_text = pdf_text(receipt.get_attribute("href"))
                self.assertIn(number, receipt_text)
                self.assertIn(f"Amount received\nINR {amount}", receipt_text)
            page.get_by_role("link", name="New bulk settlement").click()
            expect(page.locator("#settlement-picker")).to_be_visible()
            expect(page.locator("#settlements")).to_have_count(0)
            release_results = (
                self.live_server_url
                + self._loan_url("pawn_release_list")
                + "?kind=full&status=recorded"
            )
            page.goto(release_results)
            release_links = page.locator("table a[href*='return_to=']")
            expect(release_links).to_have_count(2)
            first_release = release_links.first.get_attribute("href")
            second_release = release_links.last.get_attribute("href")
            release_links.first.click()
            navigation = page.get_by_role("navigation", name="Releases by date")
            expect(navigation.locator("a[rel=prev]")).to_have_count(0)
            expect(navigation.locator("a[rel=next]")).to_have_attribute(
                "href", second_release
            )
            navigation.locator("a[rel=next]").click()
            expect(navigation.locator("a[rel=prev]")).to_have_attribute(
                "href", first_release
            )
            expect(navigation.locator("a[rel=next]")).to_have_count(0)
            navigation.get_by_role("link", name="Back to releases").click()
            expect(page).to_have_url(release_results)
            context.close()

        with workspace_context(self.workspace.pk):
            historical = PawnLoan.objects.get(borrower=borrower)
            self.assertIsNone(historical.product_version_id)
            self.assertEqual(
                historical.agreed_interest_terms["interest_method"], "SIMPLE"
            )
            self.assertIsNone(historical.unknown_rules_recorded_on)
            self.assertEqual(
                (historical.loan_date, historical.principal_amount), (earlier_date, 500)
            )
            self.assertEqual(
                (
                    historical.advance_interest_deducted,
                    historical.fees_deducted_at_payout,
                ),
                (10, 0),
            )
            self.assertEqual(PawnReleaseBatch.objects.get().total_amount, 900)
            self.assertEqual(historical.state, "CLOSED")
            self.assertEqual(
                historical.collateral_items.get().custody_state, "WITH_CUSTOMER"
            )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_current_state_counter_records_pays_and_releases(self):
        self._current_state_counter_records_pays_and_releases(390, 844)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_current_state_counter_records_pays_and_releases_on_desktop(self):
        self._current_state_counter_records_pays_and_releases(1440, 1000)

    def _current_state_counter_records_pays_and_releases(self, width, height):
        import fitz
        from playwright.sync_api import expect, sync_playwright

        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import LoanEntryPreference, PawnLoan
        from apps.tenant_apps.party.models import Party

        with workspace_context(self.workspace.pk):
            LoanEntryPreference.objects.update_or_create(
                workspace=self.workspace,
                license=None,
                series=None,
                defaults={"purpose": "DIRECT"},
            )
            borrower = Party.objects.create(display_name="Counter journey borrower")

        artifacts = (
            Path(
                os.environ.get(
                    "ROKKAD_BROWSER_ARTIFACTS",
                    Path(gettempdir()) / "rokkad-browser-acceptance",
                )
            )
            / f"current-state-counter-{width}"
        )
        artifacts.mkdir(parents=True, exist_ok=True)
        with (
            sync_playwright() as playwright,
            playwright.chromium.launch(
                args=[
                    "--use-fake-device-for-media-stream",
                    "--use-fake-ui-for-media-stream",
                ]
            ) as browser,
        ):
            context = browser.new_context(viewport={"width": width, "height": height})
            _use_offline_bootstrap(context)
            context.add_cookies(
                [
                    {
                        "name": "sessionid",
                        "value": self.client.cookies["sessionid"].value,
                        "url": self.live_server_url,
                    }
                ]
            )
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))

            def capture(name, *, full_page=True):
                self.assertTrue(
                    page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth + 1"
                    ),
                    name,
                )
                page.screenshot(path=artifacts / f"{name}.png", full_page=full_page)

            def read_pdf(path, **kwargs):
                response = page.request.get(self.live_server_url + path, **kwargs)
                self.assertEqual(response.status, 200)
                content = response.body()
                self.assertTrue(content.startswith(b"%PDF"))
                return content

            try:
                url = self.live_server_url + reverse(
                    "workspace_slug_loan_create",
                    kwargs={"workspace_slug": self.workspace.slug},
                )
                page.goto(url + f"?series={self.series.pk}&party={borrower.pk}")
                if width >= 992:
                    original_url = page.url
                    language = page.locator("#navbar-language")
                    language.click()
                    page.locator('.app-language button[value="hi"]').click()
                    expect(page.locator("html")).to_have_attribute("lang", "hi")
                    expect(page).to_have_url(original_url)
                    language.click()
                    page.locator('.app-language button[value="en"]').click()
                    expect(page.locator("html")).to_have_attribute("lang", "en")
                expect(
                    page.get_by_role("navigation", name="Loan entry sections")
                ).to_have_count(0)
                expect(
                    page.get_by_role(
                        "button", name="Save Loan & record payout", exact=True
                    )
                ).to_be_visible()
                loans_link = page.locator(
                    "#sidebarOffcanvas a.workspace-nav-link"
                ).filter(has_text=re.compile(r"^\s*Loans\s*$"))
                expect(loans_link).to_have_class(re.compile(r"\bactive\b"))
                for field, value in {
                    "description": "Fictional gold chain",
                    "gross_weight": "10",
                    "net_weight": "9",
                    "purity_percentage": "91.6",
                    "latest_appraised_value": "1000",
                    "allocated_principal": "500",
                }.items():
                    page.locator(f'[name="collateral-0-{field}"]').fill(value)
                image = BytesIO()
                Image.new("RGB", (80, 60), "gold").save(image, format="JPEG")
                page.locator('[name="collateral-0-photograph"]').set_input_files(
                    {
                        "name": "fictional-chain.jpg",
                        "mimeType": "image/jpeg",
                        "buffer": image.getvalue(),
                    }
                )
                expect(page.locator('[name="payout_review"]')).not_to_have_value("")
                expect(page.locator('[name="confirmed"]')).to_have_count(0)
                capture("01-review-payout")
                page.get_by_role(
                    "button", name="Save Loan & record payout", exact=True
                ).click()
                ticket = page.get_by_role("link", name="Print loan ticket")
                expect(ticket).to_be_visible()
                identity = page.locator(".record-identity-title")
                expect(identity.get_by_role("heading", level=1)).to_be_visible()
                expect(
                    identity.get_by_role("link", name="Print loan ticket")
                ).to_be_visible()
                expect(
                    identity.get_by_role("link", name=borrower.display_name, exact=True)
                ).to_have_count(0)
                expect(
                    page.get_by_role("link", name="Preview loan ticket")
                ).to_have_count(0)
                second_reminder = page.get_by_role(
                    "button",
                    name="Print second reminder",
                    exact=True,
                    include_hidden=True,
                )
                expect(second_reminder).to_be_hidden()
                more_actions = page.locator("#loan-actions-toggle")
                payment_action = page.locator("header").get_by_role(
                    "link", name="Record payment", exact=True
                )
                release_action = page.locator("header").get_by_role(
                    "link", name="Collect and release", exact=True
                )
                if width < 768:
                    expect(payment_action).to_be_hidden()
                    expect(release_action).to_be_hidden()
                else:
                    expect(payment_action).to_be_visible()
                    expect(release_action).to_be_visible()
                more_actions.click()
                expect(second_reminder).to_be_visible()
                expect(payment_action).to_be_visible()
                expect(release_action).to_be_visible()
                more_actions.click()
                issued_ticket = read_pdf(ticket.get_attribute("href"))
                with fitz.open(stream=issued_ticket, filetype="pdf") as document:
                    self.assertEqual(len(document), 2)
                    for number, copy in enumerate(("Original", "Duplicate")):
                        printed = document[number].get_text().splitlines()
                        self.assertIn(f"{copy} copy", printed)
                        self.assertIn("Net weight", printed)
                        self.assertNotIn("Item ID", printed)
                        self.assertNotIn("Appraisal", printed)
                capture("02-active-loan")

                borrower_card = page.get_by_role("region", name="Borrower", exact=True)
                borrower_card.get_by_text("Add phone", exact=True).click()
                phone = page.locator('[name="phone-value"]')
                phone.fill("123")
                page.get_by_role("button", name="Save phone").click()
                expect(phone).to_be_visible()
                expect(phone).to_have_value("123")
                phone.fill("9000000002")
                page.get_by_role("button", name="Save phone").click()
                expect(page.locator('a[href="tel:+919000000002"]')).to_be_visible()

                borrower_card.get_by_text("Add address", exact=True).click()
                page.locator('[name="address-line1"]').fill("7 Sample Street")
                page.locator('[name="address-city"]').fill("Vellore")
                page.get_by_role("button", name="Save address").click()
                expect(
                    page.get_by_text("7 Sample Street, Vellore", exact=False)
                ).to_be_visible()

                borrower_card.get_by_text("Add borrower photo", exact=True).click()
                expect(
                    borrower_card.locator("[data-photo-controls]")
                ).not_to_have_attribute("hidden", "")
                page.get_by_role("button", name="Use camera", exact=True).click()
                take_photo = page.get_by_role("button", name="Take photo", exact=True)
                expect(take_photo).to_be_enabled()
                take_photo.click()
                expect(page.locator("[data-photo-preview]")).to_be_visible()
                page.get_by_role("button", name="Save borrower photo").click()
                expect(
                    borrower_card.get_by_role("img", name="Counter journey borrower")
                ).to_be_visible()
                expect(borrower_card.locator(".borrower-quick-details")).to_have_count(
                    0
                )
                capture("02-borrower-details")

                tabs = page.get_by_role("navigation", name="Loan detail sections")
                tabs.get_by_role("link", name="Collateral", exact=True).click()
                page.get_by_text("Add photograph", exact=True).click()
                expect(page.locator("#collateral-camera-dialog")).to_have_attribute(
                    "data-initialized", "true"
                )
                page.get_by_role("button", name="Use camera/webcam").click()
                camera = page.get_by_role(
                    "dialog", name="Capture collateral photograph"
                )
                expect(camera).to_be_visible()
                shutter = camera.get_by_role("button", name="Capture photograph")
                expect(shutter).to_be_enabled()
                shutter.click()
                expect(camera).to_be_hidden()
                expect(page.locator("[data-collateral-photo-preview]")).to_be_visible()
                page.get_by_role("button", name="Save photo").click()
                expect(page).to_have_url(re.compile(r"\?tab=collateral#collateral-"))
                expect(
                    page.get_by_role(
                        "link", name="Download photograph of Fictional gold chain"
                    )
                ).to_have_count(2)
                capture("02a-collateral-camera-photo")
                tabs.get_by_role("link", name="Overview", exact=True).click()

                more_actions.click()
                page.get_by_role("link", name="Cancel mistaken issuance").click()
                expect(
                    page.get_by_role("heading", name="After cancellation")
                ).to_be_visible()
                expect(
                    page.get_by_role(
                        "checkbox", name="No money was paid to the borrower"
                    )
                ).not_to_be_checked()
                capture("02a-review-issuance-cancellation")
                page.get_by_role("link", name="Keep loan", exact=True).click()

                more_actions.click()
                page.get_by_role("link", name="Edit Loan", exact=True).click()
                page.locator('[name="collateral-0-description"]').fill(
                    "Fictional gold bracelet"
                )
                page.locator('[name="reason"]').fill(
                    "Checked the item against the original record"
                )
                capture("02b-agreement-correction")
                page.get_by_role("button", name="Save Changes", exact=True).click()
                expect(ticket).to_be_visible()
                corrected_ticket = read_pdf(ticket.get_attribute("href"))
                self.assertNotEqual(corrected_ticket, issued_ticket)
                page.get_by_role("link", name="Documents & history", exact=True).click()
                page.locator("summary").filter(
                    has_text="Previously issued loan tickets"
                ).click()
                prior_tickets = page.get_by_role(
                    "link", name=re.compile(r"^Ticket issued ")
                )
                expect(prior_tickets).to_have_count(2)
                self.assertEqual(
                    read_pdf(prior_tickets.last.get_attribute("href")), issued_ticket
                )
                capture("02c-issued-ticket-history")

                number = page.get_by_role("heading", level=1).inner_text().split()[0]
                page.goto(self.live_server_url + self._loan_url("pawn_loan_list"))
                page.get_by_role("link", name="All statuses", exact=True).click()
                page.locator("#id_q").fill(number)
                page.get_by_role("button", name="Search", exact=True).click()
                result = page.locator("#loan-results").get_by_role(
                    "link", name=number, exact=True
                )
                expect(result).to_be_visible()
                expect(result).to_have_attribute(
                    "href", re.compile(r"return_to=.*q%3D")
                )
                capture("02-search-result")
                result.click()
                page.get_by_role(
                    "link", name="Check payoff for a date", exact=True
                ).click()
                page.locator('[name="payoff_date"]').fill(self.today.isoformat())
                page.get_by_role("button", name="Estimate payoff", exact=True).click()
                expect(
                    page.get_by_text(
                        "No suggestion available for this balance.", exact=False
                    )
                ).to_be_visible()
                back = page.get_by_role("link", name="Back to results")
                kept_search = number in back.get_attribute("href")
                self.assertTrue(kept_search)
                capture("02-payoff-result")

                if width < 768:
                    more_actions.click()
                payment_action.click()
                page.locator('[name="payment-paid_by"]').fill(
                    "Counter journey borrower"
                )
                page.locator('[name="payment-principal_paid"]').fill("900")
                page.get_by_role("button", name="Record payment", exact=True).click()
                failed_payment = page.get_by_text(
                    "Payment exceeds outstanding principal.", exact=False
                )
                expect(failed_payment.first).to_be_visible()
                expect(page.locator('[name="payment-paid_by"]')).to_have_value(
                    "Counter journey borrower"
                )
                principal_paid = page.locator('[name="payment-principal_paid"]')
                expect(principal_paid).to_have_value("900")
                expect(principal_paid).to_have_attribute("aria-invalid", "true")
                summary = page.locator("[data-form-errors]")
                expect(summary).to_be_focused()
                expect(summary).to_be_in_viewport(ratio=1)
                recovery = failed_payment.first.evaluate("""label => {
                    const bounds = label.getBoundingClientRect();
                    return {
                        error_in_viewport: bounds.top >= 0 && bounds.bottom <= innerHeight,
                        focused_control: document.activeElement?.id || document.activeElement?.tagName,
                    };
                }""")
                (artifacts / "payment-error.json").write_text(
                    json.dumps(recovery, indent=2), encoding="utf-8"
                )
                self.assertTrue(recovery["error_in_viewport"], recovery)
                capture("02d-payment-error", full_page=False)
                page.keyboard.press("Tab")
                expect(summary.get_by_role("link")).to_be_focused()
                page.keyboard.press("Enter")
                expect(principal_paid).to_be_focused()
                principal_paid.fill("110")
                page.get_by_role("button", name="Record payment", exact=True).click()
                receipt = page.get_by_role("link", name="Receipt", exact=True)
                expect(receipt).to_be_visible()
                self.assertTrue(receipt.evaluate("""link => {
                    const receipt = link.getBoundingClientRect();
                    const table = link.closest('.table-responsive').getBoundingClientRect();
                    return receipt.left >= table.left && receipt.right <= table.right;
                }"""))
                issued_receipt = read_pdf(receipt.get_attribute("href"))
                capture("03-payment-recorded")

                more_actions.click()
                page.get_by_role("link", name="Correct a payment", exact=True).click()
                page.get_by_role("link", name="Review correction", exact=True).click()
                expect(
                    page.get_by_role("heading", name="Correct payment")
                ).to_be_visible()
                expect(page.get_by_text("Recorded due after void")).to_be_visible()
                page.get_by_label("Reason").fill("Mistyped principal from the receipt")
                capture("03a-review-payment-correction")
                page.get_by_role("button", name="Confirm void payment").click()
                voided_receipt = page.get_by_role(
                    "link", name="Voided receipt", exact=True
                )
                void_receipt_pdf = read_pdf(voided_receipt.get_attribute("href"))
                with fitz.open(stream=void_receipt_pdf, filetype="pdf") as document:
                    self.assertIn("VOID", document[0].get_text())
                page.get_by_role(
                    "link", name="record the correct payment", exact=True
                ).click()
                page.locator('[name="payment-paid_by"]').fill(
                    "Counter journey borrower"
                )
                page.locator('[name="payment-principal_paid"]').fill("100")
                page.get_by_role("button", name="Record payment", exact=True).click()
                expect(receipt).to_be_visible()
                replacement_receipt = read_pdf(receipt.get_attribute("href"))
                self.assertNotEqual(replacement_receipt, issued_receipt)
                with fitz.open(stream=replacement_receipt, filetype="pdf") as document:
                    self.assertIn("Amount received\nINR 100", document[0].get_text())

                if width < 768:
                    more_actions.click()
                release_action.click()
                confirmation = page.locator(
                    '[name="close-borrower_handover_confirmed"]'
                )
                expect(confirmation).not_to_be_checked()
                confirmation.check()
                capture("04-release-review")
                page.get_by_role("button", name="Confirm payment and release").click()
                self.assertEqual(
                    read_pdf(ticket.get_attribute("href")), corrected_ticket
                )
                expect(
                    page.get_by_role("heading", name="Release recorded")
                ).to_be_visible()
                form_h = page.get_by_role("link", name="Print Form H", exact=True).first
                expect(form_h).to_be_in_viewport()
                settlement = page.get_by_role(
                    "link", name="Open payment receipt", exact=True
                )
                expect(settlement).to_be_in_viewport()
                expect(page.locator("#release-complete")).to_be_focused()
                page.keyboard.press("Tab")
                expect(form_h).to_be_focused()
                settlement_receipt = read_pdf(settlement.get_attribute("href"))
                with fitz.open(stream=settlement_receipt, filetype="pdf") as document:
                    receipt_text = document[0].get_text()
                    self.assertIn("Amount received\nINR 400", receipt_text)
                    self.assertIn(number, receipt_text)
                (artifacts / "02a-voided-payment-receipt.pdf").write_bytes(
                    void_receipt_pdf
                )
                (artifacts / "02b-replacement-payment-receipt.pdf").write_bytes(
                    replacement_receipt
                )
                (artifacts / "03a-release-payment-receipt.pdf").write_bytes(
                    settlement_receipt
                )
                self.assertIn(number, back.get_attribute("href"))
                capture("05-after-release-submit")
                (artifacts / "counter-navigation.json").write_text(
                    json.dumps(
                        {
                            "payoff_kept_ticket_search": kept_search,
                            "form_h_visible_after_submit": form_h.is_visible(),
                            "release_receipt_visible_after_submit": settlement.is_visible(),
                        },
                        indent=2,
                    ),
                    encoding="utf-8",
                )
                expect(
                    page.get_by_role("link", name=re.compile(r"^Release (?!memo )"))
                ).to_be_visible()
                form_h_url = form_h.get_attribute("href")
                release_form_h = read_pdf(form_h_url)
                with fitz.open(stream=release_form_h, filetype="pdf") as document:
                    self.assertEqual(len(document), 1)
                    text = document[0].get_text()
                    self.assertIn("Form H", text)
                    self.assertIn(number, text)
                    self.assertIn("Signature of pawnbroker or agent", text)
                completed_url = page.url
                back.click()
                expect(page.locator("#id_q")).to_have_value(number)
                expect(result).to_be_visible()
                page.goto(completed_url)
                page.get_by_role("link", name=re.compile(r"^Release (?!memo )")).click()
                expect(page.get_by_role("link", name="Print Form H")).to_have_attribute(
                    "href", form_h_url
                )
                page.get_by_role("link", name="Correct a mistaken release").click()
                expect(
                    page.get_by_role("heading", name="After correction")
                ).to_be_visible()
                expect(
                    page.get_by_role("checkbox", name=re.compile("^No payment"))
                ).not_to_be_checked()
                capture("06-mistaken-release-review")
                page.get_by_role("link", name="Back to release", exact=False).click()
                self.assertEqual(errors, [])
                register = read_pdf(
                    self._loan_url("pledge_book_preview"),
                    params={
                        "license": self.series.license_id,
                        "series": self.series.pk,
                        "start": self.today.isoformat(),
                        "end": self.today.isoformat(),
                        "cutoff": self.today.isoformat(),
                        "layout": "facing_a4",
                        "format": "pdf",
                    },
                )
                with fitz.open(stream=register, filetype="pdf") as document:
                    rates = document[0].get_text().splitlines()
                    self.assertIn("2% / month", rates)
                    self.assertNotIn("1. 2% / month", rates)
            except Exception:
                page.screenshot(path=artifacts / "failure.png", full_page=True)
                raise
            finally:
                context.close()

        with workspace_context(self.workspace.pk):
            loan = PawnLoan.objects.get(borrower=borrower)
            self.assertEqual(loan.state, "CLOSED")
            self.assertEqual(loan.current_balance.total_due, 0)
            self.assertEqual(
                list(
                    loan.current_state_payments.order_by("pk").values_list(
                        "principal_paid", "status"
                    )
                ),
                [(110, "VOID"), (100, "RECORDED"), (400, "RECORDED")],
            )
            self.assertEqual(loan.collateral_items.get().custody_state, "WITH_CUSTOMER")
            self.assertEqual(loan.releases.count(), 1)
        for name, content in (
            ("01-pawn-ticket.pdf", issued_ticket),
            ("01b-corrected-pawn-ticket.pdf", corrected_ticket),
            ("02-payment-receipt.pdf", issued_receipt),
            ("03-form-h.pdf", release_form_h),
            ("04-form-e.pdf", register),
        ):
            (artifacts / name).write_bytes(content)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_collateral_appraisal_prefill_and_manual_override(self):
        from playwright.sync_api import sync_playwright, expect
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.rates.models import Rate, RateSource

        MVPOperatorJourneyTests._party(self)
        with workspace_context(self.workspace.pk):
            source = RateSource.objects.create(
                name="Appraisal reference", location="Local"
            )
            Rate.objects.create(
                rate_source=source,
                metal="Gold",
                currency="INR",
                purity="24k",
                buying_rate="7000",
                selling_rate="7100",
            )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(viewport={"width": 390, "height": 844})
                context.add_cookies(
                    [
                        {
                            "name": "sessionid",
                            "value": self.client.cookies["sessionid"].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page = context.new_page()
                page.goto(
                    self.live_server_url
                    + reverse(
                        "workspace_slug_loan_create",
                        kwargs={"workspace_slug": self.workspace.slug},
                    )
                )
                expect(page.locator("[data-current-state-entry]")).to_have_count(1)
                first = page.locator("[data-collateral-form]").first
                first.locator('[name$="-gross_weight"]').fill("10")
                first.locator('[name$="-net_weight"]').fill("9")
                first.locator('[name$="-purity_percentage"]').fill("90")
                appraisal = first.locator('[name$="-latest_appraised_value"]')
                expect(appraisal).to_have_value("56700.00")
                appraisal.fill("50000")
                first.locator('[name$="-net_weight"]').fill("8")
                expect(first.locator("[data-appraisal-result]")).to_have_attribute(
                    "data-value", "50400.00"
                )
                expect(appraisal).to_have_value("50000")
                first.get_by_role("button", name="Use suggestion").click()
                expect(appraisal).to_have_value("50400.00")
                page.locator("#add-collateral").click()
                second = page.locator("[data-collateral-form]").nth(1)
                second.locator('[name$="-gross_weight"]').fill("20")
                second.locator('[name$="-net_weight"]').fill("18")
                second.locator('[name$="-purity_percentage"]').fill("50")
                expect(
                    second.locator('[name$="-latest_appraised_value"]')
                ).to_have_value("63000.00")
                second.locator('[name$="-metal"]').select_option("SILVER")
                expect(second.locator("[data-appraisal-result]")).to_contain_text(
                    "Enter a staff appraisal"
                )
                expect(
                    second.locator('[name$="-latest_appraised_value"]')
                ).to_have_value("")
                expect(appraisal).to_have_value("50400.00")
                first.locator('[name$="-net_weight"]').fill("11")
                expect(first.locator("[data-appraisal-result]")).to_contain_text(
                    "Enter valid"
                )
                expect(appraisal).to_have_value("")
                context.close()
            finally:
                browser.close()

    def test_public_landing_matches_current_product(self):
        from playwright.sync_api import sync_playwright, expect

        artifacts = Path(gettempdir()) / "rokkad-landing-ux"
        artifacts.mkdir(exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for width in (1440, 390):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    response = page.goto(self.live_server_url + reverse("home"))
                    self.assertEqual(response.status, 200)
                    expect(
                        page.get_by_role(
                            "heading",
                            name="Run your pawn register in one place.",
                        )
                    ).to_be_visible()
                    for heading in (
                        "Find or add a borrower",
                        "Record a loan",
                        "Record payments",
                        "Release collateral",
                        "Find the loans that need attention",
                        "Earlier loans",
                        "Set up your first register",
                    ):
                        expect(
                            page.get_by_role("heading", name=heading, exact=True)
                        ).to_be_visible()
                    expect(
                        page.get_by_role("link", name="See how it works")
                    ).to_have_attribute("href", "#journey")
                    expect(
                        page.get_by_role(
                            "link", name="Start your 30-day free trial"
                        ).first
                    ).to_have_attribute("href", reverse("account_signup"))
                    self.assertNotIn(
                        "Accounting core", page.locator("body").inner_text()
                    )
                    self.assertNotIn(
                        "Inventory purchase", page.locator("body").inner_text()
                    )
                    page.screenshot(
                        path=str(artifacts / f"{width}-landing.png"), full_page=True
                    )
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"), width + 1
                    )
                    page.close()
            finally:
                browser.close()

    def test_counter_dashboard_queues_and_search(self):
        from playwright.sync_api import sync_playwright, expect
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import PawnLoan

        party = MVPOperatorJourneyTests._party(self)
        with workspace_context(self.workspace.pk):
            for index in range(23):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"BROWSER-WORK-{index:03d}",
                    state="DRAFT",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )
        artifacts = Path(gettempdir()) / "rokkad-counter-dashboard"
        artifacts.mkdir(exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for width in (1440, 390):
                    context = browser.new_context(
                        viewport={"width": width, "height": 1000}
                    )
                    _use_offline_bootstrap(context)
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    page = context.new_page()
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    url = self.live_server_url + reverse(
                        "workspace_slug_dashboard",
                        kwargs={"workspace_slug": self.workspace.slug},
                    )
                    page.goto(url)
                    page.get_by_role("link", name="Today", exact=True).click()
                    page.get_by_role(
                        "link", name="Drafts to review 23", exact=True
                    ).click()
                    expect(page.locator("#queue-title")).to_have_text(
                        "Drafts to review"
                    )
                    expect(
                        page.get_by_role("link", name="BROWSER-WORK-000", exact=True)
                    ).to_be_visible()
                    page.get_by_role("link", name="Next", exact=True).click()
                    expect(
                        page.get_by_role("link", name="BROWSER-WORK-022", exact=True)
                    ).to_be_visible()
                    page.screenshot(
                        path=str(artifacts / f"{width}-drafts.png"), full_page=True
                    )
                    self.assertLessEqual(
                        page.evaluate("document.documentElement.scrollWidth"), width + 1
                    )
                    page.get_by_role(
                        "link", name="Payments due today 0", exact=True
                    ).click()
                    expect(page.locator("#queue-title")).to_have_text(
                        "Payments due today"
                    )
                    expect(
                        page.get_by_text("No items in this queue.", exact=True)
                    ).to_be_visible()
                    page.locator("#counter-search").fill("BROWSER-WORK-022")
                    page.get_by_role(
                        "button", name="Find loan / repayment", exact=True
                    ).click()
                    expect(page.locator("#loan-results")).to_contain_text(
                        "BROWSER-WORK-022"
                    )
                    expect(page.locator("#loan-results")).not_to_contain_text(
                        "BROWSER-WORK-021"
                    )
                    self.assertEqual(errors, [])
                    context.close()
            finally:
                browser.close()

    def test_workspace_navigation_scope_and_unsaved_switch(self):
        from playwright.sync_api import sync_playwright, expect

        other = self._workspace("Second Workspace")
        artifacts = Path(gettempdir()) / "rokkad-navigation"
        artifacts.mkdir(exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(viewport={"width": 1440, "height": 1000})
                context.add_cookies(
                    [
                        {
                            "name": "sessionid",
                            "value": self.client.cookies["sessionid"].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page = context.new_page()
                tab = context.new_page()
                first_url = self.live_server_url + reverse(
                    "workspace_slug_dashboard",
                    kwargs={"workspace_slug": self.workspace.slug},
                )
                second_url = self.live_server_url + reverse(
                    "workspace_slug_dashboard", kwargs={"workspace_slug": other.slug}
                )
                page.goto(first_url)
                tab.goto(second_url)
                expect(page.locator("#workspaceDropdown")).to_contain_text(
                    self.workspace.name
                )
                expect(tab.locator("#workspaceDropdown")).to_contain_text(other.name)
                page.reload()
                expect(page.locator("#workspaceDropdown")).to_contain_text(
                    self.workspace.name
                )
                page.goto(
                    self.live_server_url
                    + reverse(
                        "workspace_slug_settings_team",
                        kwargs={"workspace_slug": self.workspace.slug},
                    )
                )
                expect(
                    page.get_by_role(
                        "navigation", name="Workspace navigation"
                    ).first.get_by_role("link", name="Loans", exact=True)
                ).to_be_visible()
                sidebar = page.get_by_role(
                    "navigation", name="Workspace navigation"
                ).first
                sidebar.get_by_role("link", name="Loan Health", exact=True).click()
                expect(
                    sidebar.get_by_role("link", name="Loan Health", exact=True)
                ).to_have_attribute("aria-current", "page")
                expect(
                    sidebar.locator(".workspace-settings-nav")
                ).not_to_have_attribute("open", "")
                sidebar.get_by_role(
                    "link", name="Loan cash daybook", exact=True
                ).click()
                expect(
                    sidebar.get_by_role("link", name="Loan cash daybook", exact=True)
                ).to_have_attribute("aria-current", "page")
                expect(
                    sidebar.get_by_role("link", name="Reports", exact=True)
                ).not_to_have_attribute("aria-current", "page")
                page.screenshot(
                    path=str(artifacts / "team-desktop.png"), full_page=True
                )
                page.goto(self.live_server_url + reverse("account_settings"))
                expect(page.locator("#workspaceDropdown")).to_have_text("Workspaces")
                page.goto(
                    self.live_server_url
                    + reverse(
                        "workspace_slug_party_create",
                        kwargs={"workspace_slug": self.workspace.slug},
                    )
                )
                page.locator('[name="display_name"]').fill("Unsaved navigation check")
                dialogs = []

                def cancel_switch(dialog):
                    dialogs.append(dialog.message)
                    dialog.dismiss()

                page.on("dialog", cancel_switch)
                page.locator("#workspaceDropdown").click()
                page.locator("[data-workspace-switch]").filter(
                    has_text=other.name
                ).get_by_role("button").click()
                self.assertEqual(len(dialogs), 1)
                expect(page.locator('[name="display_name"]')).to_have_value(
                    "Unsaved navigation check"
                )
                expect(page.locator("#workspaceDropdown")).to_contain_text(
                    self.workspace.name
                )
                page.remove_listener("dialog", cancel_switch)
                page.on("dialog", lambda dialog: dialog.accept())
                if (
                    not page.locator("[data-workspace-switch]")
                    .filter(has_text=other.name)
                    .is_visible()
                ):
                    page.locator("#workspaceDropdown").click()
                page.locator("[data-workspace-switch]").filter(
                    has_text=other.name
                ).get_by_role("button").click()
                expect(page).to_have_url(second_url)
                page.wait_for_load_state("networkidle")
                page.set_viewport_size({"width": 320, "height": 800})
                page.goto(second_url)
                header = page.get_by_role("navigation", name="Main navigation")
                menu_toggle = header.get_by_role(
                    "button", name="Open Workspace navigation"
                )
                brand = header.get_by_role("link", name="Rokkad", exact=True)
                workspace_switcher = header.locator("#workspaceDropdown")
                expect(workspace_switcher).to_have_text(other.name)
                self.assertLess(
                    menu_toggle.bounding_box()["x"], brand.bounding_box()["x"]
                )
                self.assertLess(
                    brand.bounding_box()["x"], workspace_switcher.bounding_box()["x"]
                )
                workspace_menu = page.locator("#sidebarOffcanvas")
                expect(workspace_menu).to_be_hidden()
                workspace_switcher.click()
                choices = header.locator(".workspace-topbar-switcher .dropdown-menu")
                expect(
                    choices.get_by_role("button", name=other.name)
                ).to_have_attribute("aria-current", "true")
                self.assertLessEqual(
                    choices.bounding_box()["x"] + choices.bounding_box()["width"], 321
                )
                choices.get_by_role("button", name=self.workspace.name).click()
                expect(page).to_have_url(first_url)
                expect(workspace_switcher).to_have_text(self.workspace.name)
                page.goto(second_url)
                menu_toggle.click()
                expect(
                    workspace_menu.get_by_role("heading", name=other.name)
                ).to_be_visible()
                expect(
                    workspace_menu.get_by_role("link", name="Loans", exact=True)
                ).to_be_visible()
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 321
                )
                expect(workspace_menu).to_have_class(re.compile(r"\bshow\b"))
                workspace_menu.get_by_role("button", name="Close").press("Escape")
                expect(workspace_menu).to_be_hidden()
                expect(menu_toggle).to_be_focused()
                preferences_toggle = header.get_by_role(
                    "button", name="Account and preferences"
                )
                self.assertLess(
                    workspace_switcher.bounding_box()["x"],
                    preferences_toggle.bounding_box()["x"],
                )
                preferences = header.locator("#workspacePreferences")
                expect(preferences).to_be_hidden()
                preferences_toggle.click()
                expect(preferences.locator("#userDropdown")).to_be_visible()
                expect(
                    preferences.get_by_role(
                        "button", name="Language English", exact=True
                    )
                ).to_be_visible()
                expect(preferences.locator("#color-mode-toggle")).to_be_visible()
                expect(workspace_menu).to_be_hidden()
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 321
                )
                page.set_viewport_size({"width": 390, "height": 1000})
                page.goto(
                    self.live_server_url
                    + reverse(
                        "workspace_slug_settings_team",
                        kwargs={"workspace_slug": other.slug},
                    )
                )
                page.get_by_role("button", name="Navigation", exact=True).click()
                expect(
                    page.locator("#mgmtOffcanvas").get_by_role(
                        "link", name="Loans", exact=True
                    )
                ).to_be_visible()
                page.wait_for_function(
                    "document.querySelector('#mgmtOffcanvas').classList.contains('show')"
                )
                page.screenshot(
                    path=str(artifacts / "team-mobile-menu.png"), full_page=True
                )
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 391
                )
                page.wait_for_load_state("networkidle")
                context.close()
            finally:
                browser.close()

    def test_administration_screens(self):
        from playwright.sync_api import sync_playwright, expect

        artifacts = Path(gettempdir()) / "rokkad-admin-ux"
        artifacts.mkdir(exist_ok=True)
        routes = [
            ("workspace_slug_settings", True),
            ("workspace_slug_settings_team", True),
            ("workspace_slug_settings_invite", True),
            ("workspace_slug_settings_invitations", True),
            ("workspace_slug_settings_setup", True),
            ("workspace_slug_settings_preferences", True),
            ("workspace_slug_settings_modules", True),
            ("workspace_slug_settings_security", True),
            ("workspace_subscriptions:dashboard", True),
            ("workspace_subscriptions:plan-list", True),
            ("profile", False),
            ("account_settings", False),
            ("app_workspaces", False),
        ]
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for width in (1440, 390):
                    context = browser.new_context(
                        viewport={"width": width, "height": 1000}
                    )
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    try:
                        page = context.new_page()
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        for route, scoped in routes:
                            path = reverse(
                                route,
                                kwargs=(
                                    {"workspace_slug": self.workspace.slug}
                                    if scoped
                                    else {}
                                ),
                            )
                            if route == "app_workspaces":
                                path += "?show_all=1"
                            response = page.goto(self.live_server_url + path)
                            self.assertEqual(response.status, 200, route)
                            page.wait_for_load_state("networkidle")
                            page.screenshot(
                                path=str(
                                    artifacts / f"{width}-{route.replace(':', '-')}.png"
                                ),
                                full_page=True,
                            )
                            self.assertLessEqual(
                                page.evaluate("document.documentElement.scrollWidth"),
                                width + 1,
                                route,
                            )
                        if width == 390:
                            page.get_by_role(
                                "button", name="Navigation", exact=True
                            ).click()
                            expect(page.locator("#mgmtOffcanvas")).to_be_visible()
                            expect(
                                page.locator("#mgmtOffcanvas").get_by_role(
                                    "link", name="Account Settings"
                                )
                            ).to_be_visible()
                        for suffix in ("setup/", "setup/economics/"):
                            path = reverse(
                                "workspace_slug_loans_dispatch",
                                kwargs={
                                    "workspace_slug": self.workspace.slug,
                                    "loans_path": suffix,
                                },
                            )
                            response = page.goto(self.live_server_url + path)
                            self.assertEqual(response.status, 200, suffix)
                            page.wait_for_load_state("networkidle")
                            if suffix == "setup/":
                                page.get_by_text(
                                    "All setup and administration tools", exact=True
                                ).click()
                            expect(
                                page.get_by_role(
                                    "navigation", name="PawnLoan setup", exact=True
                                )
                            ).to_be_visible()
                            page.screenshot(
                                path=str(
                                    artifacts
                                    / f"{width}-{suffix.replace('/', '-')}.png"
                                ),
                                full_page=True,
                            )
                            self.assertLessEqual(
                                page.evaluate("document.documentElement.scrollWidth"),
                                width + 1,
                                suffix,
                            )
                        self.assertEqual(errors, [])
                    finally:
                        context.close()
            finally:
                browser.close()

    def test_party_rates_notify_screens(self):
        from playwright.sync_api import sync_playwright, expect
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.notify_v2.models import (
            NotificationBatch,
            NotificationEventType,
        )

        with workspace_context(self.workspace.pk):
            event = NotificationEventType.objects.create(
                workspace=self.workspace,
                key="ux_demo",
                name="Acceptance reminder",
            )
            batch = NotificationBatch.objects.create(
                event_type=event, name="Acceptance batch"
            )
        artifacts = Path(gettempdir()) / "rokkad-apps-ux"
        artifacts.mkdir(exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for width in (1440, 390):
                    context = browser.new_context(
                        viewport={"width": width, "height": 1000}
                    )
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    try:
                        page = context.new_page()
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))

                        def visit(name, **kwargs):
                            path = reverse(
                                name,
                                kwargs={
                                    "workspace_slug": self.workspace.slug,
                                    **kwargs,
                                },
                            )
                            response = page.goto(self.live_server_url + path)
                            self.assertEqual(response.status, 200, path)
                            page.wait_for_load_state("networkidle")

                        def capture(name):
                            page.screenshot(
                                path=str(artifacts / f"{width}-{name}.png"),
                                full_page=True,
                            )
                            self.assertLessEqual(
                                page.evaluate("document.documentElement.scrollWidth"),
                                width + 1,
                                name,
                            )

                        visit("workspace_slug_party_create")
                        name = page.locator('[name="display_name"]')
                        name.fill(f"UX Borrower {width}")
                        expect(name).to_have_value(f"UX Borrower {width}")
                        capture("party-entry")
                        page.locator('button[type="submit"]').last.click()
                        expect(page.locator("h1")).to_contain_text(
                            f"UX Borrower {width}"
                        )
                        expect(
                            page.locator("#party-photo-editor")
                        ).not_to_have_attribute("open", "")
                        page.locator("#tab-loans").click()
                        expect(page.locator("#loans")).to_be_visible()
                        expect(page.locator("#tab-loans")).to_have_attribute(
                            "aria-selected", "true"
                        )
                        page.locator("#tab-kyc").click()
                        expect(page.locator("#kyc")).to_be_visible()
                        expect(page.locator("#tab-kyc")).to_have_attribute(
                            "aria-selected", "true"
                        )
                        capture("party-kyc")
                        visit("workspace_rates:ratesource_create")
                        page.locator('[name="name"]').fill(f"UX Source {width}")
                        page.locator('[name="location"]').fill("Chennai")
                        page.get_by_role(
                            "button", name="Save Source", exact=True
                        ).click()
                        page.wait_for_load_state("networkidle")
                        visit("workspace_rates:rate_create")
                        expect(page.locator('[name="reason"]')).to_have_count(0)
                        page.locator('[name="rate_source"]').select_option(
                            label=f"UX Source {width}"
                        )
                        buying_rate = page.locator('[name="buying_rate"]')
                        buying_rate.fill("7000")
                        page.locator('[name="selling_rate"]').fill("7100")
                        page.locator('[name="effective_at"]').fill("")
                        expect(buying_rate).to_have_value("7000")
                        capture("rate-entry")
                        page.get_by_role("button", name="Save Rate", exact=True).click()
                        expect(page.locator("h1")).to_contain_text("Gold")
                        prices = page.get_by_role(
                            "region", name="Metal buying prices", exact=True
                        )
                        expect(prices).to_contain_text("₹7,000/g")
                        prices.get_by_role("link", name="Update prices").click()
                        expect(
                            page.get_by_role("heading", name="Daily buying prices")
                        ).to_be_visible()
                        page.get_by_role("link", name="Enter new Gold price").click()
                        expect(page.locator('[name="metal"]')).to_have_value("Gold")
                        expect(buying_rate).to_have_value("")
                        capture("rate-detail")
                        for route, label in (
                            ("workspace_rates:rate_list", "rates"),
                            ("workspace_rates:ratesource_list", "sources"),
                            ("workspace_notify:notify_v2_batch_list", "notify-batches"),
                            ("workspace_notify:notify_v2_settings", "notify-settings"),
                        ):
                            visit(route)
                            capture(label)
                        visit("workspace_notify:notify_v2_batch_detail", pk=batch.pk)
                        expect(page.locator("h1")).to_have_text("Acceptance batch")
                        capture("notify-detail")
                        self.assertEqual(errors, [])
                    finally:
                        context.close()
            finally:
                browser.close()

    def test_draft_validation_recovery(self):
        from playwright.sync_api import sync_playwright, expect

        borrower = MVPOperatorJourneyTests._party(self)
        photograph = BytesIO()
        Image.new("RGB", (20, 20), "gold").save(photograph, format="JPEG")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for width in (1440, 390):
                    context = browser.new_context(
                        viewport={"width": width, "height": 1000}
                    )
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    try:
                        page = context.new_page()
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(
                            self.live_server_url
                            + self._loan_url("pawn_loan_create")
                            + f"?series={self.series.pk}&party={borrower.pk}"
                        )
                        selected_series = page.locator(
                            "#select2-id_series-container"
                        ).inner_text()
                        expect(page.locator('[name="product_version"]')).to_have_value(
                            str(self.product.pk)
                        )
                        page.locator("#add-collateral").click()
                        page.locator("[data-remove-collateral]").last.click()
                        for name, value in {
                            "description": "Recovery chain",
                            "gross_weight": "10",
                            "net_weight": "11",
                            "purity_percentage": "91.6",
                            "latest_appraised_value": "50000",
                            "allocated_principal": "10000",
                        }.items():
                            page.locator(f'[name="collateral-0-{name}"]').fill(value)
                        page.locator('[name="collateral-0-metal"]').select_option(
                            "GOLD"
                        )
                        page.get_by_role(
                            "button", name="Save draft", exact=True
                        ).click()
                        expect(
                            page.locator("[data-pawn-draft-error-summary]")
                        ).to_be_visible()
                        expect(page.locator("#id_borrower")).to_have_value(
                            str(borrower.pk)
                        )
                        expect(page.locator("#id_series")).to_have_value(
                            str(self.series.pk)
                        )
                        expect(
                            page.locator("#select2-id_borrower-container")
                        ).to_contain_text("MVP Borrower")
                        expect(
                            page.locator("#select2-id_series-container")
                        ).to_have_text(selected_series)
                        expect(
                            page.locator("[data-collateral-form]").last
                        ).to_be_hidden()
                        invalid_weight = page.locator(
                            '[name="collateral-0-net_weight"]'
                        )
                        expect(invalid_weight).to_have_value("11")
                        expect(
                            page.locator('[name="collateral-0-description"]')
                        ).to_have_value("Recovery chain")
                        invalid_weight.fill("9")
                        page.locator(
                            '[name="collateral-0-photograph"]'
                        ).set_input_files(
                            {
                                "name": "chain.jpg",
                                "mimeType": "image/jpeg",
                                "buffer": photograph.getvalue(),
                            }
                        )
                        expect(page.locator("[data-summary-count]")).to_have_text(
                            "1 collateral item"
                        )
                        expect(
                            page.locator("#draft-loan-summary [data-summary-principal]")
                        ).to_have_text("10,000")
                        page.get_by_role(
                            "button", name="Save draft", exact=True
                        ).click()
                        expect(
                            page.locator("[data-pawn-draft-error-summary]")
                        ).to_have_count(0)
                        expect(page.locator("[data-draft-numbering]")).to_be_visible()
                        page.wait_for_load_state("networkidle")
                        self.assertNotIn("/create/", page.url)
                        self.assertFalse(errors, errors)
                    finally:
                        context.close()
            finally:
                browser.close()

    def test_desktop_and_mobile_lending(self):
        from playwright.sync_api import sync_playwright, expect
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.services.loan_workflow import set_loan_workflow
        from apps.tenant_apps.loans.services.origination_settings import (
            set_collateral_photo_requirement,
        )

        artifacts = Path(
            os.environ.get(
                "ROKKAD_BROWSER_ARTIFACTS",
                Path(gettempdir()) / "rokkad-browser-acceptance",
            )
        )
        artifacts.mkdir(parents=True, exist_ok=True)
        report = {
            "viewports": [],
            "page_errors": [],
            "failed_requests": [],
            "documents": [],
            "camera": [],
        }
        photograph = BytesIO()
        Image.new("RGB", (640, 480), "gold").save(photograph, format="JPEG")
        downloaded_urls = set()
        slug = self.workspace.slug
        readiness_url = self.live_server_url + self._loan_url(
            "pawn_valuation_readiness"
        )
        with workspace_context(self.workspace.pk):
            licence_number = self.series.license.license_number
            set_loan_workflow(actor=self.owner, mode="EXTENDED")
            set_collateral_photo_requirement(
                workspace=self.workspace, required=True, actor=self.owner
            )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            report["browser"] = browser.version
            try:
                for width, height in ((1440, 1000), (390, 844)):
                    context = browser.new_context(
                        viewport={"width": width, "height": height}
                    )
                    context.add_cookies(
                        [
                            {
                                "name": "sessionid",
                                "value": self.client.cookies["sessionid"].value,
                                "url": self.live_server_url,
                            }
                        ]
                    )
                    context.add_init_script("""if (navigator.mediaDevices) {
                        navigator.mediaDevices.getUserMedia = () => Promise.reject(
                            new DOMException('Acceptance permission denial', 'NotAllowedError'));
                    }""")
                    page = context.new_page()
                    page.on(
                        "pageerror",
                        lambda error: report["page_errors"].append(str(error)),
                    )
                    page.on(
                        "requestfailed",
                        lambda request: report["failed_requests"].append(
                            {"url": request.url, "error": request.failure}
                        ),
                    )
                    page.set_default_timeout(15000)

                    def visit(path):
                        response = page.goto(self.live_server_url + path)
                        self.assertEqual(response.status, 200, path)

                    def capture(name):
                        page.screenshot(
                            path=str(artifacts / f"{width}-{name}.png"), full_page=True
                        )
                        dimensions = page.evaluate(
                            "({width: innerWidth, scroll: document.documentElement.scrollWidth})"
                        )
                        report["viewports"].append(
                            {"width": width, "page": name, **dimensions}
                        )
                        self.assertLessEqual(
                            dimensions["scroll"],
                            width + 1,
                            f"Overflow: {name} at {width}px",
                        )

                    try:
                        visit(
                            reverse(
                                "workspace_slug_party_create",
                                kwargs={"workspace_slug": slug},
                            )
                        )
                        page.locator('[name="display_name"]').fill(
                            f"Browser Borrower {width}"
                        )
                        if width == 1440:
                            page.locator('[name="profile_photo"]').set_input_files(
                                {
                                    "name": "borrower.jpg",
                                    "mimeType": "image/jpeg",
                                    "buffer": photograph.getvalue(),
                                }
                            )
                        page.locator('button[type="submit"]').last.click()
                        expect(page.locator("h1")).to_contain_text(
                            f"Browser Borrower {width}"
                        )
                        capture("party")
                        visit(self._loan_url("pawn_loan_create"))
                        capture("draft-empty")
                        page.get_by_role(
                            "button", name="Save draft", exact=True
                        ).click()
                        expect(
                            page.locator("[data-pawn-draft-error-summary]")
                        ).to_be_visible()
                        page.locator("#select2-id_borrower-container").click()
                        page.locator(".select2-search__field").last.fill(
                            f"Browser Borrower {width}"
                        )
                        page.get_by_role("option").filter(
                            has_text=f"Browser Borrower {width}"
                        ).click()
                        page.locator("#select2-id_series-container").click()
                        page.get_by_role("option").filter(
                            has_text=licence_number
                        ).click()
                        expect(page.locator("#id_series")).to_have_value(
                            str(self.series.pk)
                        )
                        product = page.locator('[name="product_version"]')
                        if product.is_visible():
                            product.select_option(str(self.product.pk))
                        expect(product).to_have_value(str(self.product.pk))
                        page.locator('[name="loan_date"]').fill(self.today.isoformat())
                        tenure = page.locator('[name="tenure_months"]')
                        if not tenure.is_visible():
                            page.locator("[data-direct-tenure] summary").click()
                        tenure.fill("3")
                        initial_rows = page.locator("[data-collateral-form]").count()
                        page.locator("#add-collateral").click()
                        expect(page.locator("[data-collateral-form]")).to_have_count(
                            initial_rows + 1
                        )
                        page.locator("[data-remove-collateral]").last.click()
                        for name, value in {
                            "description": "Browser gold chain",
                            "gross_weight": "10",
                            "net_weight": "9",
                            "purity_percentage": "91.6",
                            "latest_appraised_value": "50000",
                            "allocated_principal": "10000",
                        }.items():
                            page.locator(f'[name="collateral-0-{name}"]').fill(value)
                        page.locator('[name="collateral-0-metal"]').select_option(
                            "GOLD"
                        )
                        expect(
                            page.get_by_label("Entered principal summary").locator(
                                "[data-summary-principal]"
                            )
                        ).to_have_text("10,000")
                        expect(page.locator("[data-summary-borrower]")).to_contain_text(
                            f"Browser Borrower {width}"
                        )
                        expect(page.locator("[data-summary-items]")).to_contain_text(
                            "Net 9 g"
                        )
                        expect(page.locator("[data-summary-items]")).to_contain_text(
                            "Photo required before approval"
                        )
                        selected_borrower = page.locator("#id_borrower").input_value()
                        selected_series = page.locator("#id_series").input_value()
                        description = page.locator('[name="collateral-0-description"]')
                        description.fill("")
                        expect(
                            page.locator(
                                '[data-amounts-result][data-state="calculated"]'
                            )
                        ).to_be_visible(timeout=15000)
                        page.get_by_role(
                            "button", name="Save draft", exact=True
                        ).click()
                        expect(
                            page.locator("[data-pawn-draft-error-summary]")
                        ).to_be_visible()
                        expect(page.locator("#id_borrower")).to_have_value(
                            selected_borrower
                        )
                        expect(page.locator("#id_series")).to_have_value(
                            selected_series
                        )
                        expect(
                            page.locator("#select2-id_borrower-container")
                        ).to_contain_text(f"Browser Borrower {width}")
                        expect(
                            page.locator("#select2-id_series-container")
                        ).to_contain_text(licence_number)
                        expect(description).to_have_value("")
                        description.fill("Browser gold chain")
                        capture("draft-validation")
                        page.locator(".js-collateral-camera").first.click()
                        camera = page.locator("#collateral-camera-dialog")
                        expect(camera.locator("[data-camera-status]")).to_contain_text(
                            "Could not access this camera"
                        )
                        camera.get_by_role("button", name="Cancel", exact=True).click()
                        page.locator(
                            ".js-collateral-photo-input"
                        ).first.set_input_files(
                            {
                                "name": "chain.jpg",
                                "mimeType": "image/jpeg",
                                "buffer": photograph.getvalue(),
                            }
                        )
                        report["camera"].append(
                            {
                                "width": width,
                                "simulated_denial_upload_fallback": True,
                                "physical_capture": "not exercised",
                            }
                        )
                        capture("draft-filled")
                        expect(page.locator("[data-summary-items]")).to_contain_text(
                            "Photo selected"
                        )
                        expect(
                            page.locator(
                                '[data-amounts-result][data-state="calculated"]'
                            )
                        ).to_be_visible(timeout=15000)
                        page.get_by_role(
                            "button", name="Save draft", exact=True
                        ).click()
                        expect(
                            page.locator("[data-pawn-draft-error-summary]")
                        ).to_have_count(0)
                        page.get_by_label("Page layout").select_option("classic")
                        capture("draft-saved")
                        if width == 1440:
                            page.once("dialog", lambda dialog: dialog.accept())
                            page.get_by_role(
                                "button", name="Delete photo", exact=True
                            ).click()
                            expect(
                                page.get_by_role(
                                    "button", name="Delete photo", exact=True
                                )
                            ).to_have_count(0)
                            expect(
                                page.get_by_text(
                                    "Required before approval.", exact=True
                                )
                            ).to_be_visible()
                            page.locator(".js-collateral-photo-input").set_input_files(
                                {
                                    "name": "replacement.jpg",
                                    "mimeType": "image/jpeg",
                                    "buffer": photograph.getvalue(),
                                }
                            )
                            page.get_by_role(
                                "button", name="Save photo", exact=True
                            ).click()
                            expect(
                                page.get_by_role(
                                    "button", name="Delete photo", exact=True
                                )
                            ).to_have_count(1)
                            capture("draft-photo-replaced")
                        if width == 390:
                            detail_url = page.url
                            visit(f"/w/{slug}/loans/setup/workflow/")
                            page.locator('input[value="SIMPLE"]').check()
                            page.get_by_role(
                                "button", name="Save workflow", exact=True
                            ).click()
                            page.goto(detail_url)
                            page.get_by_role(
                                "link", name="Review and disburse", exact=True
                            ).click()
                            capture("review-disburse")
                            page.get_by_label(
                                "I have reviewed the terms and paid the borrower the amount shown."
                            ).check()
                            page.get_by_role(
                                "button", name="Confirm payout", exact=True
                            ).click()
                        else:
                            page.get_by_role(
                                "link", name="Review loan", exact=True
                            ).click()
                            page.get_by_role(
                                "button", name="Approve loan", exact=True
                            ).click()
                            capture("approved")
                            page.get_by_role(
                                "link", name="Disburse loan", exact=True
                            ).click()
                            page.locator('button[type="submit"]').last.click()
                        capture("active")
                        loan_url = page.url
                        page.get_by_role(
                            "link", name="Record repayment", exact=True
                        ).click()
                        page.locator('[name="amount"]').fill("1000")
                        page.locator('button[type="submit"]').last.click()
                        page.get_by_role(
                            "link", name="Close / release loan", exact=True
                        ).click()
                        page.locator("#closing-purpose").select_option("CURRENT")
                        page.get_by_role(
                            "button", name="Continue to review", exact=True
                        ).click()
                        capture("release")
                        page.locator('[name="confirm_collateral_handoff"]').check()
                        page.get_by_role(
                            "button", name="Confirm collection and full release"
                        ).click()
                        expect(
                            page.locator('[name="confirm_collateral_handoff"]')
                        ).to_have_count(0)
                        visit(loan_url.removeprefix(self.live_server_url))
                        expect(
                            page.get_by_role(
                                "link", name="Close / release loan", exact=True
                            )
                        ).to_have_count(0)
                        expect(
                            page.get_by_role(
                                "link", name="Loan history", exact=True
                            ).first
                        ).to_be_visible()
                        capture("closed")
                        expect(
                            page.get_by_role("link", name="Print Form H").first
                        ).to_be_visible()
                        for label, name in (
                            ("Loan ticket PDF", "ticket"),
                            ("Receipt PDF", "receipt"),
                        ):
                            copies = []
                            for copy in range(2):
                                with page.expect_download() as pending:
                                    page.get_by_role(
                                        "link", name=re.compile(r"^" + re.escape(label))
                                    ).first.click()
                                destination = artifacts / f"{width}-{name}-{copy}.pdf"
                                pending.value.save_as(destination)
                                downloaded_urls.add(pending.value.url)
                                copies.append(destination.read_bytes())
                            self.assertTrue(copies[0].startswith(b"%PDF"))
                            self.assertEqual(copies[0], copies[1])
                            report["documents"].append(
                                {
                                    "width": width,
                                    "type": name,
                                    "bytes": len(copies[0]),
                                    "identical_reprint": True,
                                }
                            )
                        visit(
                            self._loan_url("pawn_loan_list")
                            + f"?state=CLOSED&q=Browser+Borrower+{width}"
                        )
                        row = page.locator(".directory-loan").filter(
                            has_text=f"Browser Borrower {width}"
                        )
                        expect(row).to_have_count(1)
                        if width == 1440:
                            photo = row.locator("img.directory-avatar")
                            expect(photo).to_be_visible()
                            photo.scroll_into_view_if_needed()
                            expect(photo).to_have_js_property("complete", True)
                            self.assertGreater(
                                photo.evaluate("image => image.naturalWidth"), 0
                            )
                        else:
                            expect(row.locator("span.directory-avatar")).to_have_count(
                                1
                            )
                        capture("loan-list-photos")
                        visit(self._loan_url("pawn_collateral_list"))
                        page.locator('[name="q"]').fill(f"Browser Borrower {width}")
                        page.get_by_role("button", name="Search", exact=True).click()
                        expect(
                            page.locator('#browse-content [role="status"]')
                        ).to_have_text("1 matching record")
                        expect(page).to_have_url(re.compile(r"q=Browser"))
                        page.get_by_role("link", name="Net weight", exact=True).click()
                        expect(page).to_have_url(re.compile(r"sort=net_weight"))
                        expect(page.locator("tbody img.loan-list-photo")).to_have_count(
                            1
                        )
                        expect(
                            page.locator("tbody img.loan-list-photo")
                        ).to_be_visible()
                        page.locator(
                            "tbody img.loan-list-photo"
                        ).scroll_into_view_if_needed()
                        page.wait_for_function(
                            "document.querySelector('tbody img.loan-list-photo').naturalWidth > 0"
                        )
                        capture("collateral-list")
                        page.get_by_role(
                            "link", name="Browser gold chain", exact=True
                        ).click()
                        expect(
                            page.get_by_role(
                                "link", name="Loan history", exact=True
                            ).first
                        ).to_be_visible()
                        visit(self._loan_url("pawn_release_list"))
                        page.locator('[name="q"]').fill(f"Browser Borrower {width}")
                        page.get_by_role("button", name="Search", exact=True).click()
                        expect(
                            page.locator('#browse-content [role="status"]')
                        ).to_have_text("1 matching record")
                        capture("release-list")
                        page.locator("tbody tr td a").first.click()
                        expect(
                            page.get_by_role("heading", name="Settlement details")
                        ).to_be_visible()
                        capture("release-detail")
                        page.go_back()
                        expect(
                            page.get_by_role("heading", name="Releases", exact=True)
                        ).to_be_visible()
                    except Exception:
                        report["failure"] = traceback.format_exc()
                        try:
                            (artifacts / f"{width}-failure.html").write_text(
                                page.content(), encoding="utf-8"
                            )
                            page.screenshot(
                                path=str(artifacts / f"{width}-failure.png"),
                                full_page=True,
                                timeout=5000,
                            )
                        except Exception:
                            pass
                        raise
                    finally:
                        context.close()
            finally:
                browser.close()
                # Chromium reports downloads and superseded readiness lookups as aborted.
                report["failed_requests"] = [
                    failure
                    for failure in report["failed_requests"]
                    if not (
                        failure["error"] == "net::ERR_ABORTED"
                        and (
                            failure["url"] in downloaded_urls
                            or failure["url"].partition("?")[0] == readiness_url
                        )
                    )
                ]
                (artifacts / "report.json").write_text(
                    json.dumps(report, indent=2), encoding="utf-8"
                )
        self.assertEqual(report["page_errors"], [])
        self.assertEqual(report["failed_requests"], [])

    def test_dashboard_sections_show_navigation_before_financial_data(self):
        from playwright.sync_api import sync_playwright, expect
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.models import PawnLoan

        party = MVPOperatorJourneyTests._party(self)
        with workspace_context(self.workspace.pk):
            for index in range(23):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"ASYNC-{index:03d}",
                    state="DRAFT",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )
        artifacts = Path.cwd() / ".tmp/dashboard-sections-20261012/browser"
        artifacts.mkdir(parents=True, exist_ok=True)
        url = (
            self.live_server_url
            + reverse("workspace_slug_dashboard", args=[self.workspace.slug])
            + "?view=today"
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(viewport={"width": 1440, "height": 800})
                context.add_cookies(
                    [
                        {
                            "name": "sessionid",
                            "value": self.client.cookies["sessionid"].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page = context.new_page()
                pending, requests, errors = [], [], []
                page.on("request", lambda request: requests.append(request.url))
                page.on("pageerror", lambda error: errors.append(str(error)))

                def hold_queues(route):
                    if not pending:
                        pending.append(route)
                    else:
                        route.continue_()

                page.route("**/*section=queues*", hold_queues)
                page.goto(url.removesuffix("?view=today"), wait_until="networkidle")
                expect(page.locator("#counter-search")).to_be_visible()
                worklists = page.get_by_label("Payment worklists")
                expect(
                    worklists.get_by_role("link", name="Payments due today")
                ).to_be_visible()
                expect(
                    worklists.get_by_role("link", name="Overdue payments")
                ).to_be_visible()
                expect(page.locator("[data-dashboard-section]")).to_have_count(0)
                self.assertFalse(any("section=" in request for request in requests))
                page.goto(url, wait_until="domcontentloaded")
                expect(
                    page.get_by_role("button", name="Find loan / repayment", exact=True)
                ).to_be_visible()
                expect(
                    page.get_by_role("link", name="New loan", exact=True).first
                ).to_be_visible()
                expect(page.locator("#dashboard-queues")).to_have_attribute(
                    "aria-busy", "true"
                )
                page.locator("#counter-search").fill("Search remains usable")
                page.screenshot(
                    path=str(artifacts / "navigation-ready.png"), full_page=True
                )
                page.wait_for_timeout(100)
                self.assertEqual(len(pending), 1)
                pending[0].continue_()
                expect(
                    page.get_by_role("link", name="ASYNC-000", exact=True)
                ).to_be_visible()
                expect(page.locator("#dashboard-queues")).to_have_attribute(
                    "aria-busy", "false"
                )
                page.wait_for_timeout(200)
                self.assertFalse(
                    any("section=overview" in request for request in requests)
                )
                page.get_by_role("link", name="Business overview", exact=True).click()
                expect(
                    page.get_by_text("Recorded interest outstanding", exact=True)
                ).to_be_visible()
                page.get_by_label("Period", exact=True).select_option("today")
                page.locator("form:has(#id_period)").get_by_role(
                    "button", name="Apply", exact=True
                ).click()
                expect(page.locator("#lending-activity-title")).to_be_visible()
                expect(page.locator("#queue-title")).to_have_count(0)
                page.get_by_role("link", name="Today", exact=True).click()
                expect(page.locator("#queue-title")).to_have_text("Drafts to review")
                page.get_by_role("link", name="Business overview", exact=True).click()
                expect(page.locator("#lending-activity-title")).to_be_visible()
                self.assertIn("period=today", page.url)
                page.screenshot(
                    path=str(artifacts / "overview-loaded.png"), full_page=True
                )
                self.assertEqual(errors, [])
                context.close()
                context = browser.new_context(java_script_enabled=False)
                context.add_cookies(
                    [
                        {
                            "name": "sessionid",
                            "value": self.client.cookies["sessionid"].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page = context.new_page()
                page.goto(url)
                page.get_by_role(
                    "link", name="Open this view without deferred loading", exact=True
                ).click()
                expect(page.locator("#queue-title")).to_have_text("Drafts to review")
                expect(
                    page.get_by_text("Recorded interest outstanding", exact=True)
                ).to_have_count(0)
                page.get_by_role("link", name="Next", exact=True).click()
                expect(
                    page.get_by_role("link", name="ASYNC-022", exact=True)
                ).to_be_visible()
                self.assertIn("section=full", page.url)
                page.get_by_role("link", name="Business overview", exact=True).click()
                expect(
                    page.get_by_text("Recorded interest outstanding", exact=True)
                ).to_be_visible()
                self.assertIn("section=full", page.url)
                context.close()
            finally:
                browser.close()

    def test_dashboard_section_failures_retry_and_expired_login(self):
        from playwright.sync_api import sync_playwright, expect

        url = (
            self.live_server_url
            + reverse("workspace_slug_dashboard", args=[self.workspace.slug])
            + "?view=today"
        )
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                context = browser.new_context(viewport={"width": 390, "height": 844})
                context.add_cookies(
                    [
                        {
                            "name": "sessionid",
                            "value": self.client.cookies["sessionid"].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page = context.new_page()
                failures = {"queues": 0, "overview": 0}

                def fail_once(route):
                    key = (
                        "queues"
                        if "section=queues" in route.request.url
                        else "overview"
                    )
                    failures[key] += 1
                    if failures[key] == 1:
                        route.fulfill(status=503, body="Temporary test failure")
                    else:
                        route.continue_()

                page.route("**/*section=queues*", fail_once)
                page.route("**/*section=overview*", fail_once)
                page.goto(url)
                expect(page.locator("#dashboard-queues-error")).to_be_visible()
                page.locator("#dashboard-queues-error").get_by_role(
                    "button", name="Retry"
                ).click()
                expect(page.locator("#dashboard-queues-error")).to_be_hidden()
                expect(
                    page.get_by_text("No items in this queue.", exact=True)
                ).to_be_visible()
                page.get_by_role("link", name="Business overview", exact=True).click()
                expect(page.locator("#dashboard-overview-error")).to_be_visible()
                page.locator("#dashboard-overview-error").get_by_role(
                    "button", name="Retry"
                ).click()
                expect(page.locator("#dashboard-overview-error")).to_be_hidden()
                expect(
                    page.get_by_text("Recorded interest outstanding", exact=True)
                ).to_be_visible()
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 391
                )
                page.unroute("**/*section=queues*", fail_once)
                page.unroute("**/*section=overview*", fail_once)
                page.route(
                    "**/*section=queues*",
                    lambda route: route.fulfill(
                        status=200,
                        content_type="text/html",
                        body="<h1>Wrong fragment sentinel</h1>",
                    ),
                )
                page.goto(url)
                expect(page.locator("#dashboard-queues-error")).to_be_visible()
                expect(
                    page.get_by_text("Wrong fragment sentinel", exact=True)
                ).to_have_count(0)
                page.unroute("**/*section=queues*")
                pending = []
                page.route("**/*section=queues*", lambda route: pending.append(route))
                page.goto(url, wait_until="domcontentloaded")
                expect(page.locator("#dashboard-queues")).to_have_attribute(
                    "aria-busy", "true"
                )
                page.wait_for_timeout(100)
                self.assertEqual(len(pending), 1)
                context.clear_cookies()
                headers = {
                    key: value
                    for key, value in pending[0].request.headers.items()
                    if key.lower() != "cookie"
                }
                pending[0].continue_(headers=headers)
                page.wait_for_url("**/accounts/login/**")
                self.assertNotIn("section%3Dqueues", page.url)
                self.assertNotIn("section=queues", page.url)
                context.close()
            finally:
                browser.close()
