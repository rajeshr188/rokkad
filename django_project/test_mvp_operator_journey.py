"""Full HTTP acceptance of a new Workspace's first lending workflow."""

from datetime import timedelta
from decimal import Decimal
from io import BytesIO
import re
from tempfile import TemporaryDirectory
from uuid import uuid4
from unittest.mock import patch

from allauth.account.models import EmailAddress
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from django.test import Client, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils import timezone

from apps.orgs.models import Company, Membership, Role
from apps.subscriptions.models import Plan, Subscription
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenancy.testing import start_workspace_trial
from apps.tenant_apps.loans.models import (
    LoanDocumentIssue,
    LoanLicense,
    LegacyRepaymentTerms,
    LoanSeries,
    PawnLoan,
    PawnLoanRelease,
    PawnLoanEconomicPolicy,
)
from apps.tenant_apps.loans.selectors import get_pawn_loan_balance
from apps.tenant_apps.party.models import Party, PartyContactMethod


@override_settings(
    BILLING_ALLOW_TRIAL_START=True,
    ALLOWED_HOSTS=["testserver"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class MVPOperatorJourneyTests(TransactionTestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(override_settings(MEDIA_ROOT=media.name))
        self.owner = get_user_model().objects.create_user(
            username="mvp-owner",
            email="mvp-owner@example.invalid",
        )
        EmailAddress.objects.create(
            user=self.owner,
            email=self.owner.email,
            verified=True,
            primary=True,
        )
        Role.objects.get_or_create(name="Owner")
        self.member_role, _ = Role.objects.get_or_create(name="Member")
        self.plan = Plan.objects.create(
            name="MVP trial",
            tier=Plan.PlanTierChoices.STARTER,
            price=0,
            description="Acceptance catalog",
            trial_days=30,
            max_users=6,
        )
        self.enterContext(override_settings(BILLING_PUBLIC_TRIAL_PLAN_ID=self.plan.pk))
        self.client = Client(enforce_csrf_checks=True)
        self.client.force_login(self.owner)
        self.today = timezone.localdate()
        role = connection.ops.quote_name(f"mvp_runtime_{uuid4().hex}")
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            self.addCleanup(self._drop_runtime_role, role)
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
            cursor.execute(f"SET ROLE {role}")

    def _drop_runtime_role(self, role):
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            cursor.execute(f"DROP OWNED BY {role}")
            cursor.execute(f"DROP ROLE {role}")

    def _get(self, url):
        response = self.client.get(url)
        self.assertEqual(
            response.status_code, 200, msg=f"GET {url}: {response.status_code}"
        )
        return response

    def _post(self, url, data=None, *, expected_url=None):
        response = self.client.post(
            url,
            data or {},
            HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value,
        )
        errors = ""
        if response.context:
            for key in ("form", "collateral_formset"):
                form = response.context.get(key)
                if form is not None:
                    errors += str(form.errors)
        self.assertEqual(response.status_code, 302, msg=f"POST {url}: {errors}")
        if expected_url:
            self.assertEqual(response.url, expected_url)
        return response

    def _workspace(self, name, *, public_trial=False):
        url = reverse("app_workspace_create")
        self._get(url)
        response = self._post(url, {"name": name, "theme": "#123456"})
        workspace = Company.objects.get(name=name)
        self.assertTrue(
            Membership.objects.filter(user=self.owner, company=workspace).exists()
        )
        self.assertFalse(Subscription.objects.filter(company=workspace).exists())
        destination = self.client.get(response.url, follow=True)
        self.assertEqual(destination.status_code, 200)
        choice = reverse(
            "workspace_subscriptions:plan-list",
            kwargs={"workspace_slug": workspace.slug},
        )
        self.assertEqual(response.url, choice + "?setup_step=business&setup_path=new")
        self.assertEqual(destination.request["PATH_INFO"], choice)
        self.assertContains(destination, "Set up first")
        setup = reverse(
            "workspace_slug_settings_setup",
            kwargs={"workspace_slug": workspace.slug},
        )
        self.assertContains(destination, setup + "?step=business&amp;path=new")
        self.assertFalse(Subscription.objects.filter(company=workspace).exists())
        destination = self._get(setup + "?step=business&path=new")
        self.assertEqual(
            destination.request["PATH_INFO"],
            setup,
        )
        self.assertFalse(Subscription.objects.filter(company=workspace).exists())
        if public_trial:
            from apps.subscriptions.public_trial import PUBLIC_TRIAL_TERMS

            start_url = reverse(
                "workspace_subscriptions:start-trial",
                kwargs={"workspace_slug": workspace.slug, "plan_id": self.plan.pk},
            )
            self._post(start_url, {"accepted_terms": PUBLIC_TRIAL_TERMS})
        else:
            start_workspace_trial(workspace)
        subscription = Subscription.objects.get(company=workspace)
        self.assertEqual(subscription.status, "trial")
        if public_trial:
            self.assertTrue(
                subscription.events.filter(event_type="trial.started").exists()
            )
        self._get(
            reverse(
                "workspace_slug_dashboard", kwargs={"workspace_slug": workspace.slug}
            )
        )
        return workspace

    def _loan_url(self, name, *args, workspace=None):
        workspace = workspace or self.workspace
        return f"/w/{workspace.slug}" + reverse(f"loans:{name}", args=args)

    def _setup_loans(self, *, current_defaults=False):
        setup = self._get(
            reverse(
                "workspace_slug_settings_setup",
                kwargs={"workspace_slug": self.workspace.slug},
            )
        )
        checklist_url = reverse(
            "workspace_slug_settings_numbering",
            kwargs={"workspace_slug": self.workspace.slug},
        )
        self.assertContains(setup, checklist_url)
        setup = self._get(checklist_url)
        for name in ("license_list", "pawn_economics_setup"):
            self.assertContains(setup, self._loan_url(name))
        self.assertNotContains(setup, "setup/products/")
        self._get(self._loan_url("license_list"))
        self._post(
            self._loan_url("license_create"),
            {
                "name": "Counter licence",
                "license_number": "MVP-001",
                "issuing_authority": "Acceptance authority",
                "issued_on": (self.today - timedelta(days=30)).isoformat(),
                "expires_on": (self.today + timedelta(days=365)).isoformat(),
                "supporting_document": SimpleUploadedFile(
                    "licence.pdf", b"%PDF-1.4\n%%EOF", content_type="application/pdf"
                ),
            },
        )
        with workspace_context(self.workspace.pk):
            license = LoanLicense.objects.get()
        self._post(
            self._loan_url("series_create", license.pk),
            {
                "name": "Counter A",
                "code": "A",
                "is_active": "on",
                "pawn_loan_prefix": "PL-A-",
                "release_prefix": "RL-A-",
                "number_width": "5",
                "maximum_number": "10000",
            }
            | (
                {
                    "minimum_number": "1",
                    "release_number_width": "5",
                    "release_maximum_number": "10000",
                }
                if current_defaults
                else {}
            ),
        )
        configuration = {
            "action": "configuration",
            "configuration-license": "",
            "configuration-valuation_method": "LATEST_APPRAISAL",
            "configuration-maximum_ltv_ratio": "0.80",
            "configuration-advance_interest_periods": "1",
            "configuration-interest_method": "SIMPLE",
            "configuration-partial_month_method": "FULL_MONTH",
            "configuration-partial_month_cutoff_days": "15",
            "configuration-partial_month_lower_fraction": "0.5",
            "configuration-capitalization_interval_periods": "12",
            "configuration-rounding_method": "PER_ACCRUAL_PERIOD",
            "configuration-currency_quantum": "0.01",
            "configuration-gold_monthly_interest_rate": "2",
            "configuration-silver_monthly_interest_rate": "4",
            "configuration-effective_from": (
                self.today - timedelta(days=1)
            ).isoformat(),
        }
        url = self._loan_url("pawn_economics_setup")
        if current_defaults:
            from apps.tenant_apps.loans.services.current_lending_settings import (
                SETTING_FIELDS,
            )

            page = self._get(url)
            self.assertContains(page, "Defaults for new loans")
            form = page.context["current_defaults_form"]
            self._post(
                url,
                {
                    name: configuration[f"configuration-{name}"]
                    for name in SETTING_FIELDS
                    if f"configuration-{name}" in configuration
                }
                | {
                    "action": "current_defaults",
                    "revision": form.initial["revision"],
                    "default_tenure_months": "3",
                    "minimum_first_month": "no",
                    "advance_interest_periods": "0",
                },
            )
        else:
            review = self.client.post(
                url,
                configuration,
                HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value,
            )
            self.assertContains(review, "Review configuration change")
            with workspace_context(self.workspace.pk):
                self.assertFalse(PawnLoanEconomicPolicy.objects.exists())
            configuration.update(
                economic_confirm="1",
                economic_acknowledged="on",
                economic_review_token=review.context["configuration_review_token"],
            )
            self._post(url, configuration)
        if not current_defaults:
            self._post(
                self._loan_url("pawn_economics_setup"), {"action": "legacy_repayment"}
            )
        with workspace_context(self.workspace.pk):
            self.series = LoanSeries.objects.get()
            if current_defaults:
                self.assertFalse(LegacyRepaymentTerms.objects.exists())
                return
            self.product = LegacyRepaymentTerms.objects.get(code="GOLD-FLEXIBLE")
        self._post(
            self._loan_url("pawn_economics_setup"),
            {"action": "legacy_repayment", "reviewed_id": self.product.pk},
        )

    def _party(self):
        url = reverse(
            "workspace_slug_party_create",
            kwargs={"workspace_slug": self.workspace.slug},
        )
        self._get(url)
        response = self._post(
            url,
            {
                "display_name": "MVP Borrower",
                "party_type": "INDIVIDUAL",
                "status": "ACTIVE",
            },
        )
        with workspace_context(self.workspace.pk):
            party = Party.objects.get(display_name="MVP Borrower")
        detail_url = reverse(
            "workspace_slug_party_detail",
            kwargs={"workspace_slug": self.workspace.slug, "pk": party.pk},
        )
        self.assertEqual(response.url, detail_url)
        self.assertContains(self._get(detail_url), "MVP Borrower")
        edit_url = reverse(
            "workspace_slug_party_update",
            kwargs={"workspace_slug": self.workspace.slug, "pk": party.pk},
        )
        self._get(edit_url)
        self._post(
            edit_url,
            {
                "display_name": "MVP Borrower",
                "party_type": "INDIVIDUAL",
                "status": "ACTIVE",
                "legal_name": "MVP Borrower Updated",
            },
            expected_url=detail_url,
        )
        self.assertContains(self._get(detail_url), "MVP Borrower Updated")
        return party

    def test_first_loan_from_workspace_creation_to_release_and_reprint(self):
        self._complete_first_loan()

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_current_state_first_loan_uses_saved_defaults(self):
        from apps.tenant_apps.rates.models import Rate, RateSource

        self.workspace = self._workspace("First Current Pawn Loan", public_trial=True)
        setup = reverse("workspace_slug_settings_setup", args=[self.workspace.slug])
        terms = self._get(setup + "?step=terms&path=new")
        self.assertContains(terms, "Set lending defaults")
        fee_url = (
            self._loan_url("pawn_economics_setup")
            + "?section=fees&setup_step=terms&setup_path=new"
        )
        self.assertContains(terms, fee_url.replace("&", "&amp;"))
        self.assertContains(self._get(fee_url), "Saved fees")
        self._setup_loans(current_defaults=True)
        review = self._get(setup + "?step=review&path=new")
        self.assertTrue(review.context["business_setup"]["ready"])
        self.assertContains(review, "Create your first loan")
        borrower = self._party()
        create_url = self._loan_url("pawn_loan_create")
        entry = self._get(create_url + f"?series={self.series.pk}&party={borrower.pk}")
        self.assertContains(entry, "Save Loan")
        self.assertNotContains(entry, 'name="product_version"')
        self.assertNotContains(entry, "Automatic ticket number")
        suggested_number = entry.context["form"]["sequence_number"].value()
        self.assertEqual(suggested_number, 1)
        with workspace_context(self.workspace.pk):
            source = RateSource.objects.create(
                name="Fictional buying rate", location="Local"
            )
            Rate.objects.create(
                rate_source=source,
                metal="Gold",
                currency="INR",
                purity="24k",
                buying_rate="1000",
                selling_rate="1000",
            )
            Rate.objects.create(
                rate_source=source,
                metal="Silver",
                buying_rate="100",
                selling_rate="100",
                effective_at=timezone.now() - timedelta(days=30),
            )
        appraisal_url = self._loan_url("collateral_appraisal_suggestion")
        appraisal_inputs = {
            "series": self.series.pk,
            "as_of": self.today,
            "request_key": 1,
            "metal": "GOLD",
            "gross_weight": "10",
            "net_weight": "9",
            "purity": "91.6",
            "current_state_entry": "1",
        }
        suggestion = self.client.get(appraisal_url, appraisal_inputs)
        self.assertContains(suggestion, 'data-value="8244.00"')
        self.assertContains(
            self.client.get(appraisal_url, appraisal_inputs | {"appraisal": "1000"}),
            'data-eligible-value="1000.000000"',
        )
        stale = self.client.get(appraisal_url, appraisal_inputs | {"metal": "SILVER"})
        self.assertNotContains(stale, "data-value=")
        self.assertContains(stale, "Enter a staff appraisal")
        data = {
            "action": "complete",
            "confirmed": "on",
            "submission_token": entry.context["submission_token"],
            "series": self.series.pk,
            "sequence_number": suggested_number,
            "borrower": borrower.pk,
            "loan_date": self.today.isoformat(),
            "tenure_months": "3",
            "collateral-TOTAL_FORMS": "1",
            "collateral-INITIAL_FORMS": "0",
            "collateral-0-description": "Fictional ring",
            "collateral-0-metal": "GOLD",
            "collateral-0-gross_weight": "10",
            "collateral-0-net_weight": "9",
            "collateral-0-purity_percentage": "91.6",
            "collateral-0-latest_appraised_value": "8244.00",
            "collateral-0-allocated_principal": "500",
        }
        quote = self.client.post(
            self._loan_url("pawn_draft_amounts"),
            data | {"request_key": 1},
            HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value,
        )
        self.assertContains(quote, 'name="payout_review"')
        economics = quote.context["economics_preview"].economics
        self.assertEqual(economics.gross_principal, Decimal("500"))
        self.assertEqual(economics.net_disbursed, Decimal("500"))
        result = self._post(
            create_url, data | {"payout_review": quote.context["payout_review"]}
        )
        self.assertContains(self._get(result.url), "PL-A-00001")
        with workspace_context(self.workspace.pk):
            self.assertFalse(PawnLoanEconomicPolicy.objects.exists())
            loan = PawnLoan.objects.get()
            self.assertEqual(loan.state, "ACTIVE")
            self.assertIsNone(loan.product_version_id)
            self.assertEqual(loan.monthly_interest_rate, Decimal("2"))
            self.assertEqual(loan.advance_interest_deducted, Decimal("0"))
            self.assertEqual(loan.fees_deducted_at_payout, Decimal("0"))
            self.assertEqual(loan.current_balance.principal_outstanding, 500)
            self.assertEqual(
                loan.collateral_items.get().latest_appraised_value, Decimal("8244")
            )

    def test_first_loan_inside_an_outer_transaction(self):
        with transaction.atomic():
            self._complete_first_loan()
            self.assertIsNone(current_workspace_id())

    def _complete_first_loan(self):
        self.workspace = self._workspace("MVP Counter")
        self._setup_loans()
        party = self._party()
        photograph = BytesIO()
        Image.new("RGB", (12, 12), "gold").save(photograph, format="JPEG")
        draft_form = self._get(self._loan_url("pawn_loan_create"))
        response = self._post(
            self._loan_url("pawn_loan_create"),
            {
                "submission_token": draft_form.context["submission_token"],
                "borrower": party.pk,
                "series": self.series.pk,
                "product_version": self.product.pk,
                "loan_date": self.today.isoformat(),
                "tenure_months": "3",
                "collateral-TOTAL_FORMS": "1",
                "collateral-INITIAL_FORMS": "0",
                "collateral-MIN_NUM_FORMS": "1",
                "collateral-MAX_NUM_FORMS": "1000",
                "collateral-0-description": "Gold chain",
                "collateral-0-metal": "GOLD",
                "collateral-0-gross_weight": "10",
                "collateral-0-net_weight": "9",
                "collateral-0-purity_percentage": "91.6",
                "collateral-0-latest_appraised_value": "50000",
                "collateral-0-allocated_principal": "10000",
                "collateral-0-photograph": SimpleUploadedFile(
                    "chain.jpg", photograph.getvalue(), content_type="image/jpeg"
                ),
            },
        )
        with workspace_context(self.workspace.pk):
            loan = PawnLoan.objects.get()
            self.assertEqual(loan.state, "DRAFT")
        detail_url = self._loan_url("pawn_loan_detail", loan.pk)
        self.assertEqual(response.url, detail_url)
        self._get(detail_url)
        dashboard_url = reverse(
            "workspace_slug_dashboard", kwargs={"workspace_slug": self.workspace.slug}
        )
        draft_work = self._get(dashboard_url + "?view=today&section=full")
        self.assertEqual(
            draft_work.context["counter_work"]["queues"]["draft"]["count"], 1
        )
        self.assertContains(draft_work, loan.loan_number)
        self._post(
            self._loan_url("pawn_loan_approve", loan.pk), expected_url=detail_url
        )
        approved_work = self._get(dashboard_url + "?section=full&queue=approved")
        self.assertEqual(
            approved_work.context["counter_work"]["queues"]["approved"]["count"], 1
        )
        self.assertContains(
            approved_work, self._loan_url("pawn_loan_disburse", loan.pk)
        )
        self._post(
            self._loan_url("pawn_loan_disburse", loan.pk),
            {"effective_date": self.today.isoformat()},
            expected_url=detail_url,
        )
        with workspace_context(self.workspace.pk):
            loan.refresh_from_db()
            self.assertEqual(loan.state, "ACTIVE")
            self.assertEqual(
                get_pawn_loan_balance(
                    loan.pk, as_of_date=self.today
                ).principal_outstanding,
                Decimal("10000"),
            )
        ticket_url = self._loan_url("pawn_loan_ticket_pdf", loan.pk)
        dashboard = self._get(
            reverse(
                "workspace_slug_dashboard",
                kwargs={
                    "workspace_slug": self.workspace.slug,
                },
            )
            + "?view=today&section=full"
        )
        self.assertEqual(
            dashboard.context["counter_work"]["queues"]["approved"]["count"], 0
        )
        self.assertEqual(
            dashboard.context["counter_work"]["queues"]["review"]["count"], 0
        )
        from apps.tenant_apps.loans.selectors.counter_work import (
            get_workspace_counter_work,
        )
        from apps.tenant_apps.loans.selectors.obligation_state import (
            get_active_repayment_schedule_as_of,
        )

        with workspace_context(self.workspace.pk):
            schedule = get_active_repayment_schedule_as_of(loan, self.today)
            due_date = schedule.obligations.order_by("due_date").first().due_date
            due_work = get_workspace_counter_work(
                workspace=self.workspace, as_of_date=due_date
            )
            self.assertEqual(due_work["queues"]["due"]["count"], 1)
            self.assertEqual(due_work["queues"]["overdue"]["count"], 0)
            overdue_work = get_workspace_counter_work(
                workspace=self.workspace, as_of_date=due_date + timedelta(days=1)
            )
            self.assertEqual(overdue_work["queues"]["overdue"]["count"], 1)
        with patch(
            "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work",
            return_value=due_work,
        ):
            payment_queue = self._get(dashboard_url + "?section=full&queue=due")
        self.assertContains(payment_queue, self._loan_url("pawn_loan_repay", loan.pk))
        self.assertContains(payment_queue, "Record repayment")
        breadcrumb = re.search(
            r'<nav aria-label="breadcrumb"[^>]*>(.*?)</nav>',
            dashboard.content.decode(),
            re.S,
        )
        self.assertIsNotNone(breadcrumb)
        labels = [
            strip_tags(item).strip()
            for item in re.findall(r"<li\b[^>]*>(.*?)</li>", breadcrumb.group(1), re.S)
        ]
        self.assertEqual(labels, ["Home", self.workspace.name, "Dashboard"])
        ticket = self._get(ticket_url)
        ticket_bytes = self._pdf_bytes(ticket)
        self.assertIn("X-Rokkad-Document-Issue", ticket)
        repayment_url = self._loan_url("pawn_loan_repay", loan.pk)
        self._get(repayment_url)
        payment = {"amount": "1000", "request_key": "mvp-repayment"}
        self._post(repayment_url, payment, expected_url=detail_url)
        with workspace_context(self.workspace.pk):
            event_count = loan.loan_events.count()
            self.assertEqual(
                get_pawn_loan_balance(
                    loan.pk, as_of_date=self.today
                ).principal_outstanding,
                Decimal("9000"),
            )
        self._post(repayment_url, payment, expected_url=detail_url)
        with workspace_context(self.workspace.pk):
            self.assertEqual(loan.loan_events.count(), event_count)
            event = loan.loan_events.get(event_kind="REPAYMENT")
        receipt_url = self._loan_url("pawn_repayment_receipt_pdf", loan.pk, event.pk)
        receipt = self._pdf_bytes(self._get(receipt_url))
        self.assertEqual(self._pdf_bytes(self._get(receipt_url)), receipt)
        release_url = self._loan_url("pawn_loan_release_full", loan.pk)
        release_page = self._get(release_url)
        quote = release_page.context["quote"]
        self.assertFalse(quote.blockers)
        settlement_input = release_page.context["form"]["settlement_amount"].value()
        self.assertEqual(Decimal(settlement_input), quote.minimum_settlement)
        self._post(
            release_url,
            {
                "settlement_amount": str(settlement_input),
                "request_key": "mvp-release",
                "confirm_collateral_handoff": "on",
            },
            expected_url=detail_url,
        )
        with workspace_context(self.workspace.pk):
            loan.refresh_from_db()
            self.assertEqual(loan.state, "CLOSED")
            self.assertEqual(
                get_pawn_loan_balance(loan.pk, as_of_date=self.today).total_due,
                Decimal("0"),
            )
            release = PawnLoanRelease.objects.get(loan=loan)
            self.assertEqual(release.items.count(), 1)
        self._get(detail_url)
        memo_url = self._loan_url("pawn_release_memo_pdf", release.pk)
        memo = self._pdf_bytes(self._get(memo_url))
        self.assertEqual(self._pdf_bytes(self._get(memo_url)), memo)
        self.assertEqual(self._pdf_bytes(self._get(ticket_url)), ticket_bytes)
        with workspace_context(self.workspace.pk):
            self.assertEqual(
                LoanDocumentIssue.objects.filter(document_type="loan_ticket").count(), 1
            )
            self.assertEqual(
                LoanDocumentIssue.objects.filter(
                    document_type="repayment_receipt"
                ).count(),
                1,
            )
            self.assertEqual(
                LoanDocumentIssue.objects.filter(document_type="release_memo").count(),
                1,
            )

    def _pdf_bytes(self, response):
        content = (
            b"".join(response.streaming_content)
            if response.streaming
            else response.content
        )
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertTrue(content.startswith(b"%PDF"))
        return content

    def test_collateral_and_release_browsing_is_workspace_scoped(self):
        from apps.tenant_apps.loans.models import PawnCollateralItem
        from apps.tenant_apps.loans.services.pawn_reversal import (
            reverse_pawn_loan_event,
        )

        self._complete_first_loan()
        with workspace_context(self.workspace.pk):
            release = PawnLoanRelease.objects.get()
            item = PawnCollateralItem.objects.get()
            for index in range(26):
                PawnCollateralItem.objects.create(
                    workspace=self.workspace,
                    loan=item.loan,
                    description=f"Browse fixture {index:02d}",
                    metal="SILVER",
                    gross_weight=10,
                    net_weight=9,
                    purity_percentage=90,
                )
        collateral_url = self._loan_url("pawn_collateral_list")
        releases_url = self._loan_url("pawn_release_list")
        detail_url = self._loan_url("pawn_release_detail", release.pk)
        page = self._get(collateral_url)
        self.assertEqual(page.context["table"].paginator.count, 27)
        self.assertEqual(len(page.context["table"].page.object_list), 25)
        self.assertEqual(
            len(
                self._get(collateral_url + "?page=2").context["table"].page.object_list
            ),
            2,
        )
        page = self._get(collateral_url + "?q=CI-" + item.public_id.hex[:12].upper())
        self.assertEqual(page.context["table"].paginator.count, 1)
        self.assertEqual(
            self._get(collateral_url + "?metal=SILVER")
            .context["table"]
            .paginator.count,
            26,
        )
        fragment = self.client.get(
            releases_url, {"q": release.release_number}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(fragment, release.release_number)
        self.assertNotContains(fragment, "<html")
        self.assertIn("HX-Request", fragment.headers["Vary"])
        self.assertContains(self._get(detail_url), item.description)
        self.assertContains(self._get(detail_url), "Settlement details")
        self.assertEqual(
            self._get(releases_url + "?kind=partial").context["table"].paginator.count,
            0,
        )
        self.assertEqual(
            self._get(releases_url + "?date_from=invalid")
            .context["table"]
            .paginator.count,
            0,
        )
        with workspace_context(self.workspace.pk):
            reverse_pawn_loan_event(
                release.loan_event_id,
                reason="Browse reversal fixture",
                actor=self.owner,
            )
        self.assertContains(self._get(detail_url), "Browse reversal fixture")
        self.assertEqual(
            self._get(releases_url + "?status=reversed")
            .context["table"]
            .paginator.count,
            1,
        )
        self.assertEqual(
            self._get(releases_url + "?status=recorded")
            .context["table"]
            .paginator.count,
            0,
        )
        self.workspace = self._workspace("Other browse workspace")
        self.assertEqual(
            self._get(self._loan_url("pawn_collateral_list"))
            .context["table"]
            .paginator.count,
            0,
        )
        self.assertEqual(
            self._get(self._loan_url("pawn_release_list"))
            .context["table"]
            .paginator.count,
            0,
        )
        self.assertEqual(
            self.client.get(
                self._loan_url("pawn_release_detail", release.pk)
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                self._loan_url("pawn_collateral_scan", item.public_id)
            ).status_code,
            404,
        )
        self.client.force_login(
            get_user_model().objects.create_user(username="browse-outsider")
        )
        self.assertEqual(self.client.get(collateral_url).status_code, 302)
        self.assertEqual(self.client.get(releases_url).status_code, 302)

    def test_workspace_list_and_account_do_not_change_selected_workspace(self):
        first = self._workspace("Navigation First")
        second = self._workspace("Navigation Second")
        first_page = self._get(
            reverse("workspace_slug_dashboard", kwargs={"workspace_slug": first.slug})
        )
        self.assertContains(first_page, first.name)
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.workspace_id, first.pk)
        for route in ("app_workspaces", "workspace_selector", "workspace_home"):
            with self.subTest(route=route):
                response = self._get(reverse(route))
                self.assertTemplateUsed(response, "company/workspace_home.html")
                self.assertIsNone(getattr(response.wsgi_request, "workspace", None))
        for route in ("app_invitations", "team_invitations", "workspace_invitations"):
            with self.subTest(route=route):
                self.assertTemplateUsed(
                    self._get(reverse(route)), "company/workspace_invitations.html"
                )
        response = self._get(reverse("account_settings"))
        self.assertIsNone(getattr(response.wsgi_request, "workspace", None))
        for route in ("workspace_management", "workspace_list", "my_memberships"):
            with self.subTest(route=route):
                self.assertRedirects(
                    self.client.get(reverse(route)), reverse("workspace_selector")
                )
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.workspace_id, first.pk)
        landing = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            landing,
            reverse("workspace_slug_dashboard", kwargs={"workspace_slug": first.slug}),
        )

    def test_current_state_dashboard_puts_older_unfinished_loans_behind_details(self):
        self.workspace = self._workspace("Current-state counter")
        self._setup_loans()
        party = self._party()
        self.enterContext(
            override_settings(
                CURRENT_STATE_LENDING_ENABLED=True,
                CURRENT_STATE_LENDING_WORKSPACE_SLUGS=[self.workspace.slug],
            )
        )
        url = reverse("workspace_slug_dashboard", args=[self.workspace.slug])
        empty = self._get(url + "?view=today&section=full&queue=draft")
        self.assertNotContains(empty, "Drafts to review")
        self.assertNotContains(empty, "Awaiting disbursal")
        self.assertNotContains(empty, "Older unfinished loans")
        self.assertEqual(empty.context["selected_queue"]["key"], "due")

        with workspace_context(self.workspace.pk):
            for state in ("DRAFT", "APPROVED"):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"OLDER-{state}",
                    state=state,
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )

        for section in ("full", "queues"):
            with self.subTest(section=section):
                page = self._get(url + f"?view=today&section={section}")
                self.assertContains(page, "<summary>Older unfinished loans</summary>")
                self.assertContains(page, "Drafts to review (1)")
                self.assertContains(page, "Awaiting disbursal (1)")
                self.assertNotContains(page, "OLDER-DRAFT")
                self.assertNotContains(page, "OLDER-APPROVED")
                self.assertEqual(
                    [queue["key"] for queue in page.context["work_queues"]],
                    ["due", "overdue", "review"],
                )
        for queue in ("draft", "approved"):
            with self.subTest(queue=queue):
                page = self._get(url + f"?view=today&section=full&queue={queue}")
                self.assertContains(page, f"OLDER-{queue.upper()}")
                self.assertContains(page, '<details class="mb-3" open>')
                self.assertContains(page, ">View loan</a>")
                self.assertNotContains(page, ">Review disbursal</a>")

    def test_counter_dashboard_permissions_and_workspace_queues(self):
        self.workspace = self._workspace("Counter Queue First")
        self._setup_loans()
        party = self._party()
        with workspace_context(self.workspace.pk):
            for number in range(23):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"QUEUE-{number:03d}",
                    state="DRAFT",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )
        url = reverse(
            "workspace_slug_dashboard", kwargs={"workspace_slug": self.workspace.slug}
        )
        page = self._get(url + "?section=full&queue=draft&page=2")
        self.assertContains(page, "Business overview")
        self.assertEqual(page.context["dashboard_view"], "today")
        self.assertNotContains(page, "Financial health")
        self.assertNotContains(page, "Recorded interest outstanding")
        self.assertNotIn("business_overview", page.context)
        business = self._get(url + "?view=business&section=full")
        self.assertContains(business, "Recorded interest outstanding")
        self.assertNotIn("counter_work", business.context)
        self.assertEqual(business.context["business_overview"]["active_loans"], 0)
        self.assertEqual(
            business.context["business_overview"]["principal_outstanding"], Decimal("0")
        )
        health = self._get(url + "?view=risk&section=full")
        self.assertContains(health, "Financial health")
        self.assertContains(health, "Estimated unfinalized interest")
        self.assertContains(health, "Monitoring administration")
        self.assertNotIn("counter_work", health.context)
        self.assertContains(
            page, "period=month&amp;section=full&amp;queue=draft&amp;page=1"
        )
        self.assertEqual(page.context["selected_queue"]["count"], 23)
        self.assertEqual(len(page.context["work_page"]), 3)
        self.assertContains(page, "QUEUE-022")
        custom = self._get(
            url
            + f"?section=full&period=custom&start={self.today}&end={self.today}&queue=draft"
        )
        custom_business = self._get(
            url
            + f"?view=business&section=full&period=custom&start={self.today}&end={self.today}"
        )
        self.assertEqual(
            custom_business.context["business_overview"]["activity"]["calendar_days"], 1
        )
        self.assertContains(
            custom,
            f"period=custom&amp;start={self.today}&amp;end={self.today}&amp;section=full&amp;queue=draft&amp;page=2",
        )
        invalid = self._get(url + "?view=business&section=full&period=custom&start=bad")
        self.assertIsNone(invalid.context["business_overview"]["activity"])
        self.assertContains(invalid, "Correct the period")
        today_invalid_period = self._get(
            url + "?view=today&section=full&period=custom&start=bad&queue=draft"
        )
        self.assertContains(today_invalid_period, "QUEUE-000")
        other = self._workspace("Counter Queue Other")
        other_page = self._get(
            reverse("workspace_slug_dashboard", kwargs={"workspace_slug": other.slug})
            + "?view=today&section=full"
        )
        self.assertEqual(
            other_page.context["counter_work"]["queues"]["draft"]["count"], 0
        )
        member = get_user_model().objects.create_user(username="counter-queue-member")
        membership = Membership.objects.create(
            user=member, company=self.workspace, role=self.member_role
        )
        self.client.force_login(member)
        member_home = self._get(url)
        self.assertEqual(member_home.context["dashboard_view"], "home")
        self.assertContains(member_home, "Find a borrower or loan")
        self.assertNotContains(member_home, "QUEUE-000")
        member_page = self._get(url + "?view=today&section=full")
        self.assertContains(member_page, "QUEUE-000")
        self.assertNotContains(member_page, "Financial health")
        member_health = self._get(url + "?view=risk&section=full")
        self.assertContains(member_health, "Financial health")
        self.assertNotContains(member_health, "Monitoring administration")
        limited_role = Role.objects.create(name="Counter no loan access")
        membership.role = limited_role
        membership.save(update_fields=["role"])
        with (
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work"
            ) as counter_query,
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview"
            ) as overview_query,
        ):
            denied = self._get(url)
        counter_query.assert_not_called()
        overview_query.assert_not_called()
        self.assertNotContains(denied, "Business overview")
        self.assertNotContains(denied, "Financial health")
        self.assertNotContains(denied, "QUEUE-000")
        self.assertContains(denied, "does not include access to loan operations")

    def test_dashboard_shell_skips_financial_work_and_has_complete_fallback(self):
        self.workspace = self._workspace("Fast dashboard")
        url = reverse("workspace_slug_dashboard", args=[self.workspace.slug])
        with (
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work"
            ) as queues,
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview"
            ) as overview,
        ):
            page = self._get(url + "?queue=draft&page=2&period=custom&start=bad")
        queues.assert_not_called()
        overview.assert_not_called()
        self.assertNotIn("counter_work", page.context)
        self.assertNotIn("business_overview", page.context)
        self.assertContains(page, "Find a borrower or loan")
        self.assertContains(page, 'id="dashboard-queues"')
        self.assertNotContains(page, 'id="dashboard-overview"')
        self.assertContains(page, "Open this view without deferred loading")
        self.assertContains(page, "section=full")
        self.assertContains(page, "start=bad")
        self.assertNotContains(page, "Recorded interest outstanding")
        self.assertIn("no-store", page["Cache-Control"])
        self.assertEqual(self.client.get(url + "?section=invalid").status_code, 400)
        self.assertEqual(
            self.client.post(
                url, HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value
            ).status_code,
            405,
        )

    def test_dashboard_sections_preserve_pagination_filters_and_workspace(self):
        from apps.tenant_apps.loans.selectors.counter_work import (
            get_workspace_counter_work,
        )
        from apps.tenant_apps.loans.selectors.business_overview import (
            get_business_overview,
        )

        self.workspace = self._workspace("Dashboard section scope")
        self._setup_loans()
        party = self._party()
        with workspace_context(self.workspace.pk):
            for number in range(23):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"SECTION-{number:03d}",
                    state="DRAFT",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )
        other = self._workspace("Dashboard section other")
        url = reverse("workspace_slug_dashboard", args=[self.workspace.slug])
        query = f"period=custom&start={self.today}&end={self.today}&queue=draft&page=2"
        with (
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work",
                wraps=get_workspace_counter_work,
            ) as queues,
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview"
            ) as overview,
        ):
            fragment = self._get(url + "?section=queues&" + query)
        queues.assert_called_once()
        overview.assert_not_called()
        self.assertEqual(fragment["X-Rokkad-Fragment"], "dashboard-queues")
        self.assertIn("no-store", fragment["Cache-Control"])
        self.assertContains(fragment, "SECTION-022")
        self.assertNotContains(fragment, "SECTION-000")
        self.assertContains(fragment, "23 loans")
        self.assertContains(fragment, "period=custom&amp;start=")
        self.assertNotContains(fragment, "Business overview")
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.workspace_id, other.pk)
        with (
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work"
            ) as queues,
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview",
                wraps=get_business_overview,
            ) as overview,
        ):
            fragment = self._get(url + "?section=overview&" + query)
        queues.assert_not_called()
        overview.assert_called_once()
        self.assertEqual(overview.call_args.kwargs["workspace"].pk, self.workspace.pk)
        self.assertEqual(fragment["X-Rokkad-Fragment"], "dashboard-overview")
        self.assertIn("no-store", fragment["Cache-Control"])
        self.assertContains(fragment, "Recorded interest outstanding")
        self.assertContains(fragment, "Portfolio exceptions")
        self.assertContains(fragment, f"{url}?view=risk")
        self.assertNotContains(fragment, "Financial health")
        self.assertContains(fragment, f'action="{url}"')
        invalid = self._get(url + "?section=overview&period=custom&start=bad")
        self.assertContains(invalid, "Correct the period")
        other_fragment = self._get(
            reverse("workspace_slug_dashboard", args=[other.slug]) + "?section=queues"
        )
        self.assertNotContains(other_fragment, "SECTION-")
        self.assertContains(other_fragment, "No items in this queue")

    def test_dashboard_section_permissions_and_context_are_rechecked(self):
        from django.test import RequestFactory
        from apps.orgs.web.workspace_navigation import workspace_dashboard

        self.workspace = self._workspace("Dashboard section permissions")
        url = reverse("workspace_slug_dashboard", args=[self.workspace.slug])
        member = get_user_model().objects.create_user(username="section-member")
        membership = Membership.objects.create(
            user=member, company=self.workspace, role=self.member_role
        )
        self.client.force_login(member)
        allowed = self._get(url + "?section=overview")
        self.assertContains(allowed, "Portfolio exceptions")
        self.assertNotContains(allowed, "Financial health")
        allowed_health = self._get(url + "?section=health")
        self.assertContains(allowed_health, "Financial health")
        self.assertNotContains(allowed_health, "Monitoring administration")
        membership.role = Role.objects.create(name="Section without loan access")
        membership.save(update_fields=["role"])
        with (
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work"
            ) as queues,
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview"
            ) as overview,
        ):
            for section in ("queues", "overview", "health"):
                self.assertEqual(
                    self.client.get(url + "?section=" + section).status_code, 403
                )
            self.client.logout()
            self.assertEqual(self.client.get(url + "?section=queues").status_code, 302)
            request = RequestFactory().get(url + "?section=overview")
            request.user = self.owner
            request.workspace = self.workspace
            self.assertEqual(
                workspace_dashboard(request, self.workspace.pk).status_code, 403
            )
            with workspace_context(self.workspace.pk):
                request.workspace = None
                self.assertEqual(
                    workspace_dashboard(request, self.workspace.pk).status_code, 403
                )
        queues.assert_not_called()
        overview.assert_not_called()

    def test_overdue_dashboard_preview_is_bounded_and_complete_page_enforces_access(
        self,
    ):
        self.workspace = self._workspace("Overdue Follow Up")
        self._setup_loans()
        party = self._party()
        from apps.tenant_apps.loans.selectors.counter_work import (
            get_workspace_counter_work,
        )

        with workspace_context(self.workspace.pk):
            for number in range(23):
                PawnLoan.objects.create(
                    workspace=self.workspace,
                    product_version=self.product,
                    license_id=self.series.license_id,
                    series=self.series,
                    borrower=party,
                    loan_number=f"FOLLOW-UP-{number:03d}",
                    state="DRAFT",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.today,
                    created_by=self.owner,
                )
            work = get_workspace_counter_work(workspace=self.workspace)
        # Schedule calculations have selector integration coverage; this fixture
        # exercises the moved page, pagination and permission boundary.
        rows = work["queues"]["draft"]["rows"]
        work["queues"]["draft"].update(rows=[], count=0)
        for row in rows:
            row.update(date=self.today - timedelta(days=1), amount=Decimal("70.00"))
        work["queues"]["overdue"].update(rows=rows, count=len(rows))
        work["queues"]["review"].update(rows=[rows[0]], count=1)
        dashboard_url = reverse(
            "workspace_slug_dashboard", kwargs={"workspace_slug": self.workspace.slug}
        )
        overdue_url = self._loan_url("overdue_payments")
        query = f"period=custom&start={self.today}&end={self.today}"
        with patch(
            "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work",
            return_value=work,
        ):
            dashboard = self._get(dashboard_url + "?view=today&section=full&" + query)
        self.assertContains(dashboard, overdue_url)
        self.assertContains(dashboard, "View overdue payments")
        self.assertContains(dashboard, "Business overview")
        self.assertContains(dashboard, 'id="queue-title"')
        self.assertContains(dashboard, "FOLLOW-UP-000")
        self.assertNotContains(dashboard, "FOLLOW-UP-005")
        self.assertEqual(len(dashboard.context["work_page"]), 5)
        self.assertContains(dashboard, "Open all 23 overdue loans")
        with patch(
            "apps.tenant_apps.loans.web.counter_work.get_workspace_counter_work",
            return_value=work,
        ) as selector:
            page = self._get(overdue_url + "?" + query + "&page=2")
        self.assertEqual(selector.call_args.kwargs["workspace"].pk, self.workspace.pk)
        self.assertEqual(page.context["selected_queue"]["count"], 23)
        self.assertEqual(len(page.context["work_page"]), 3)
        self.assertContains(page, "FOLLOW-UP-022")
        self.assertNotContains(page, "FOLLOW-UP-000")
        self.assertContains(page, "Record repayment")
        self.assertContains(page, "Payment queues are incomplete: 1 active loan")
        self.assertContains(page, "queue=review")
        self.assertContains(page, "period=custom&amp;start=")
        self.assertNotContains(page, "Business overview")
        self.assertIn("no-store", page["Cache-Control"])
        legacy = self.client.get(dashboard_url + "?queue=overdue&page=2&" + query)
        self.assertEqual(legacy.status_code, 302)
        self.assertEqual(legacy.url, overdue_url + "?" + query + "&page=2")
        self.assertEqual(
            self.client.post(
                overdue_url, HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value
            ).status_code,
            405,
        )

        other = self._workspace("Overdue Other Workspace")
        other_url = self._loan_url("overdue_payments", workspace=other)
        with patch(
            "apps.tenant_apps.loans.web.counter_work.get_workspace_counter_work",
            wraps=get_workspace_counter_work,
        ) as selector:
            empty = self._get(other_url)
        self.assertEqual(selector.call_args.kwargs["workspace"].pk, other.pk)
        self.assertContains(empty, "No items in this queue.")
        self.assertNotContains(empty, "FOLLOW-UP-")
        limited_role = Role.objects.create(name="Overdue no data access")
        member = get_user_model().objects.create_user(username="overdue-limited")
        Membership.objects.create(
            user=member, company=self.workspace, role=limited_role
        )
        self.client.force_login(member)
        with patch(
            "apps.tenant_apps.loans.web.counter_work.get_workspace_counter_work"
        ) as selector:
            self.assertEqual(self.client.get(overdue_url).status_code, 403)
            self.assertEqual(self.client.get(other_url).status_code, 302)
        selector.assert_not_called()
        self.client.logout()
        self.assertEqual(self.client.get(overdue_url).status_code, 302)

    def test_two_workspaces_and_member_permissions_remain_independent(self):
        self.workspace = self._workspace("MVP First")
        party = self._party()
        second = self._workspace("MVP Second")
        detail = reverse(
            "workspace_slug_party_detail",
            kwargs={"workspace_slug": self.workspace.slug, "pk": party.pk},
        )
        self.assertContains(self._get(detail), "MVP Borrower")
        wrong = reverse(
            "workspace_slug_party_detail",
            kwargs={"workspace_slug": second.slug, "pk": party.pk},
        )
        self.assertEqual(self.client.get(wrong).status_code, 404)
        self.assertEqual(
            self.client.post(
                self._loan_url("pawn_economics_setup"), {"action": "legacy_repayment"}
            ).status_code,
            403,
        )
        member = get_user_model().objects.create_user(username="mvp-member")
        Membership.objects.create(
            user=member, company=self.workspace, role=self.member_role
        )
        self.client.force_login(member)
        self._get(self._loan_url("pawn_loan_list"))
        self.assertEqual(
            self.client.get(self._loan_url("license_list")).status_code, 403
        )
        billing = reverse(
            "workspace_subscriptions:dashboard",
            kwargs={"workspace_slug": self.workspace.slug},
        )
        self.assertEqual(self.client.get(billing).status_code, 403)
        self.assertEqual(
            self.client.get(
                self._loan_url("pawn_loan_list", workspace=second)
            ).status_code,
            302,
        )
        Membership.objects.filter(user=member, company=self.workspace).delete()
        self.assertEqual(
            self.client.get(self._loan_url("pawn_loan_list")).status_code, 302
        )

    def test_party_actions_keep_workspace_identity(self):
        self.workspace = self._workspace("Party Actions")
        party = self._party()
        second = self._workspace("Party Other")
        detail = reverse(
            "workspace_slug_party_detail",
            kwargs={
                "workspace_slug": self.workspace.slug,
                "pk": party.pk,
            },
        )
        from apps.tenant_apps.party.urls import urlpatterns
        from django.urls import resolve

        for pattern in urlpatterns:
            kwargs = {key: party.pk for key in pattern.pattern.converters}
            kwargs["workspace_slug"] = self.workspace.slug
            url = reverse(f"workspace_party:{pattern.name}", kwargs=kwargs)
            self.assertTrue(url.startswith(f"/w/{self.workspace.slug}/parties/"))
            self.assertEqual(resolve(url).kwargs["workspace_slug"], self.workspace.slug)
        for tab in (
            "overview",
            "contacts",
            "addresses",
            "kyc",
            "relationships",
            "merge",
        ):
            response = self._get(f"{detail}?tab={tab}")
            self.assertNotContains(response, 'action="/party/')
        add = reverse(
            "workspace_party:party_contact_add", args=[self.workspace.slug, party.pk]
        )
        self.assertContains(self._get(f"{detail}?tab=contacts"), f'action="{add}"')
        self.assertEqual(self.client.post(add, {}).status_code, 403)
        data = {"contact_type": "MOBILE", "value": "9999999999", "is_primary": "on"}
        self._post(add, data, expected_url=f"{detail}?tab=contacts")
        with workspace_context(self.workspace.pk):
            contact = PartyContactMethod.objects.get(party=party)
            self.assertEqual(contact.value, "+919999999999")
        update = reverse(
            "workspace_party:party_contact_update",
            args=[self.workspace.slug, party.pk, contact.pk],
        )
        invalid = self.client.post(
            update,
            {
                "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value,
                "contact_type": "MOBILE",
                "value": "bad",
            },
        )
        self.assertEqual(invalid.status_code, 200)
        self.assertNotContains(invalid, 'action="/party/')
        wrong = reverse(
            "workspace_party:party_contact_update",
            args=[second.slug, party.pk, contact.pk],
        )
        self.assertEqual(
            self.client.post(
                wrong,
                {**data, "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value},
            ).status_code,
            404,
        )
        data["value"] = "8888888888"
        self._post(update, data, expected_url=f"{detail}?tab=contacts")
        delete = reverse(
            "workspace_party:party_contact_delete",
            args=[self.workspace.slug, party.pk, contact.pk],
        )
        self._post(delete, {}, expected_url=f"{detail}?tab=contacts")
        with workspace_context(self.workspace.pk):
            self.assertFalse(PartyContactMethod.objects.filter(pk=contact.pk).exists())
        denied_role, _ = Role.objects.get_or_create(name="NoAccess")
        outsider = get_user_model().objects.create_user(username="party-denied")
        Membership.objects.create(
            user=outsider, company=self.workspace, role=denied_role
        )
        self.client.force_login(outsider)
        self.assertEqual(
            self.client.post(
                add,
                {**data, "csrfmiddlewaretoken": self.client.cookies["csrftoken"].value},
            ).status_code,
            403,
        )

    def test_borrower_autocomplete_is_workspace_scoped(self):
        import subprocess
        import sys
        from django.core import signing
        from django_select2.cache import cache
        from apps.tenant_apps.party.widgets import PartyAutocompleteWidget
        from apps.tenant_apps.loans.forms import PawnDraftForm

        self.workspace = self._workspace("Search First")
        party = self._party()
        other = self._workspace("Search Second")
        with workspace_context(other.pk):
            Party.objects.create(display_name="MVP Other Borrower")
        for operation in ("get", "set", "delete"):
            self.enterContext(
                patch.object(
                    cache, operation, side_effect=ConnectionError("Cache unavailable")
                )
            )
        with workspace_context(self.workspace.pk):
            form = PawnDraftForm(workspace=self.workspace)
            rendered = str(form["borrower"])
            widget = form.fields["borrower"].widget
            url = widget.get_url()
            token = widget.field_id
            self.assertIn(f'data-field_id="{token}"', rendered)
            self.assertEqual(signing.loads(token, salt=widget.token_salt), url)
        response = self.client.get(url, {"field_id": token, "term": "MVP"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [str(row["id"]) for row in response.json()["results"]], [str(party.pk)]
        )
        # A separate worker can issue a token without populating any shared cache.
        worker = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import os,sys; os.environ['DJANGO_SETTINGS_MODULE']='django_project.settings.test'; "
                    "from django.core import signing; "
                    "print(signing.dumps(sys.argv[1], salt='party.autocomplete.v1'))"
                ),
                url,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        response = self.client.get(
            url, {"field_id": worker.stdout.strip(), "term": "MVP"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [str(row["id"]) for row in response.json()["results"]], [str(party.pk)]
        )
        with patch("django.core.signing.time.time", return_value=0):
            expired = signing.dumps(url, salt=PartyAutocompleteWidget.token_salt)
        self.assertEqual(
            self.client.get(url, {"field_id": expired, "term": "MVP"}).status_code, 404
        )
        self.assertEqual(self.client.get(url, {"term": "MVP"}).status_code, 404)
        wrong = reverse("workspace_party:party_autocomplete", args=[other.slug])
        self.assertEqual(
            self.client.get(wrong, {"field_id": token, "term": "MVP"}).status_code, 404
        )
        self.assertEqual(
            self.client.get(url, {"field_id": "invalid", "term": "MVP"}).status_code,
            404,
        )
        denied_role, _ = Role.objects.get_or_create(name="NoAccess")
        denied = get_user_model().objects.create_user(username="search-denied")
        Membership.objects.create(user=denied, company=self.workspace, role=denied_role)
        self.client.force_login(denied)
        self.assertEqual(
            self.client.get(url, {"field_id": token, "term": "MVP"}).status_code, 403
        )

    def test_appraisal_suggestion_reads_only_current_workspace_rates(self):
        from apps.tenant_apps.rates.models import Rate, RateSource

        first = self._workspace("Appraisal First")
        second = self._workspace("Appraisal Second")
        for workspace, value in ((first, "7000"), (second, "1000")):
            with workspace_context(workspace.pk):
                source = RateSource.objects.create(name="Reference", location="Local")
                Rate.objects.create(
                    rate_source=source,
                    metal="Gold",
                    currency="INR",
                    purity="24k",
                    buying_rate=value,
                    selling_rate=value,
                )
        values = {
            "metal": "GOLD",
            "gross_weight": "10",
            "net_weight": "9",
            "purity": "90",
            "as_of": timezone.localdate().isoformat(),
            "request_key": "1",
        }
        for workspace, amount in ((first, "56700.00"), (second, "8100.00")):
            url = f"/w/{workspace.slug}/loans/internal/appraisal-suggestion/"
            self.assertContains(self.client.get(url, values), f'data-value="{amount}"')
        values["as_of"] = "2000-01-01"
        self.assertContains(self.client.get(url, values), "No usable INR")
        denied = get_user_model().objects.create_user(username="appraisal-readonly")
        role, _ = Role.objects.get_or_create(name="Viewer")
        Membership.objects.create(user=denied, company=second, role=role)
        self.client.force_login(denied)
        self.assertEqual(self.client.get(url, values).status_code, 403)

    def test_rates_navigation_and_mutations_keep_workspace(self):
        from apps.tenant_apps.rates.models import Rate, RateSource

        self.workspace = self._workspace("Rates First")
        other = self._workspace("Rates Second")

        def url(name, *args, workspace=None):
            return reverse(
                "workspace_rates:" + name,
                args=[(workspace or self.workspace).slug, *args],
            )

        self.assertContains(self._get(url("rate_list")), url("ratesource_create"))
        self._get(url("ratesource_create"))
        source_data = {
            "name": "Local source",
            "location": "Counter",
            "tax_included": "on",
        }
        response = self._post(url("ratesource_create"), source_data)
        with workspace_context(self.workspace.pk):
            source = RateSource.objects.get()
        self.assertEqual(response.url, url("ratesource_detail", source.pk))
        rate_data = {
            "rate_source": source.pk,
            "metal": "Gold",
            "currency": "INR",
            "purity": "24k",
            "buying_rate": "100",
            "selling_rate": "110",
        }
        self.assertContains(self._get(url("rate_create")), url("rate_list"))
        self._post(url("rate_create"), rate_data)
        with workspace_context(self.workspace.pk):
            rate = Rate.objects.get()
        rate_data["buying_rate"] = "101"
        rate_data["reason"] = "Correct price"
        response = self._post(url("rate_update", rate.pk), rate_data)
        with workspace_context(self.workspace.pk):
            corrected = Rate.objects.get(supersedes=rate)
        self.assertEqual(response.url, url("rate_detail", corrected.pk))
        self.assertEqual(
            self.client.get(url("rate_update", rate.pk, workspace=other)).status_code,
            404,
        )
        self.assertEqual(self.client.post(url("rate_delete", rate.pk)).status_code, 403)
        response = self._post(
            url("rate_delete", corrected.pk), {"reason": "Withdraw test quote"}
        )
        with workspace_context(self.workspace.pk):
            withdrawal = Rate.objects.get(supersedes=corrected)
        self.assertEqual(response.url, url("rate_detail", withdrawal.pk))
        response = self.client.post(
            url("ratesource_delete", source.pk),
            HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value,
        )
        self.assertContains(response, "must remain in history")

    def test_notify_navigation_artifacts_and_actions_keep_workspace(self):
        from apps.tenant_apps.notify_v2.models import (
            NotificationArtifact,
            NotificationBatch,
            NotificationEvent,
            NotificationEventType,
            NotificationJob,
            NotificationRecipient,
        )

        self.workspace = self._workspace("Notify First")
        other = self._workspace("Notify Second")
        with workspace_context(self.workspace.pk):
            kind = NotificationEventType.objects.create(
                key="acceptance", name="Acceptance", domain="LOAN"
            )
            batch = NotificationBatch.objects.create(
                event_type=kind, name="Test letters"
            )
            recipient = NotificationRecipient.objects.create(
                name_snapshot="Test Recipient"
            )
            event = NotificationEvent.objects.create(
                event_type=kind, recipient=recipient, batch=batch
            )
            job = NotificationJob.objects.create(
                event=event, batch=batch, channel="LETTER"
            )
            artifact = NotificationArtifact.objects.create(
                job=job,
                artifact_type="PDF",
                file=SimpleUploadedFile(
                    "test.pdf", b"%PDF-test", content_type="application/pdf"
                ),
            )
            empty = NotificationBatch.objects.create(event_type=kind, name="Empty")

        def url(name, *args, workspace=None):
            return reverse(
                "workspace_notify:notify_v2_" + name,
                args=[(workspace or self.workspace).slug, *args],
            )

        detail = url("batch_detail", batch.pk)
        self.assertContains(self._get(url("batch_list")), detail)
        download = url("artifact_download", batch.pk, artifact.pk)
        response = self._get(detail)
        self.assertContains(response, download)
        self.assertNotContains(response, artifact.file.url)
        self.assertEqual(self._pdf_bytes(self._get(download)), b"%PDF-test")
        wrong_batch = url("artifact_download", empty.pk, artifact.pk)
        self.assertEqual(self.client.get(wrong_batch).status_code, 404)
        self.assertEqual(
            self.client.get(
                url("artifact_download", batch.pk, artifact.pk, workspace=other)
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(url("batch_mark_printed", batch.pk)).status_code, 403
        )
        self._post(url("batch_mark_printed", batch.pk), expected_url=detail)
        self._post(url("batch_mark_posted", batch.pk), expected_url=detail)
        self.assertContains(
            self._get(url("settings")), url("whatsapp_cloud_integration")
        )
        self._get(url("whatsapp_cloud_integration"))
        denied = get_user_model().objects.create_user(username="notify-route-denied")
        role, _ = Role.objects.get_or_create(name="NoAccess")
        Membership.objects.create(user=denied, company=self.workspace, role=role)
        self.client.force_login(denied)
        self.assertEqual(self.client.get(download).status_code, 403)

    @override_settings(
        WORKSPACE_SECRET_ENCRYPTION_KEY="lHcKWFYTr7srGTRy2gq31ALX5RzzX_UkI95mGaSeP-8="
    )
    def test_anonymous_signed_notify_callback_and_replay(self):
        import hashlib, hmac, json
        from apps.orgs.models import Domain
        from apps.tenant_apps.notify_v2.models import WhatsAppCloudWebhookReceipt
        from apps.tenant_apps.notify_v2.services.whatsapp_integration import (
            set_whatsapp_cloud_integration,
        )

        self.workspace = self._workspace("Webhook First")
        other = self._workspace("Webhook Other")
        for workspace, phone, secret in (
            (self.workspace, "phone-first", "first-secret"),
            (other, "phone-other", "other-secret"),
        ):
            with workspace_context(workspace.pk):
                set_whatsapp_cloud_integration(
                    workspace_id=workspace.pk,
                    actor=self.owner,
                    api_version="v20.0",
                    phone_number_id=phone,
                    access_token="test-token",
                    webhook_verify_token="test-verify",
                    app_secret=secret,
                    is_enabled=True,
                )
        endpoint = reverse(
            "workspace_notify:notify_v2_whatsapp_cloud_webhook",
            args=[self.workspace.slug],
        )
        client = Client(enforce_csrf_checks=True)
        verified = client.get(
            endpoint,
            {
                "hub.mode": "subscribe",
                "hub.verify_token": "test-verify",
                "hub.challenge": "challenge",
            },
        )
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.content, b"challenge")
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "metadata": {"phone_number_id": "phone-first"},
                                "statuses": [
                                    {
                                        "id": "test-message",
                                        "status": "delivered",
                                        "timestamp": "123",
                                    }
                                ],
                            }
                        }
                    ]
                }
            ],
        }
        body = json.dumps(payload).encode()
        signature = (
            "sha256=" + hmac.new(b"first-secret", body, hashlib.sha256).hexdigest()
        )
        self.assertEqual(
            client.post(endpoint, body, content_type="application/json").status_code,
            403,
        )
        accepted = client.post(
            endpoint,
            body,
            content_type="application/json",
            HTTP_X_HUB_SIGNATURE_256=signature,
        )
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(
            client.post(
                endpoint,
                body,
                content_type="application/json",
                HTTP_X_HUB_SIGNATURE_256=signature,
            ).json()["duplicate_statuses"],
            1,
        )
        wrong = reverse(
            "workspace_notify:notify_v2_whatsapp_cloud_webhook", args=[other.slug]
        )
        self.assertEqual(
            client.post(
                wrong,
                body,
                content_type="application/json",
                HTTP_X_HUB_SIGNATURE_256=signature,
            ).status_code,
            403,
        )
        self.assertIsNone(current_workspace_id())
        with workspace_context(self.workspace.pk):
            self.assertEqual(WhatsAppCloudWebhookReceipt.objects.count(), 1)
        with workspace_context(other.pk):
            self.assertEqual(WhatsAppCloudWebhookReceipt.objects.count(), 0)
        self.assertEqual(
            client.get(
                reverse(
                    "workspace_notify:notify_v2_settings", args=[self.workspace.slug]
                )
            ).status_code,
            302,
        )
        Domain.objects.create(tenant=other, domain="other-webhook.test")
        with override_settings(ALLOWED_HOSTS=["testserver", "other-webhook.test"]):
            self.assertEqual(
                client.get(endpoint, HTTP_HOST="other-webhook.test").status_code, 403
            )
        Company.all_objects.filter(pk=self.workspace.pk).update(
            lifecycle_state=Company.LifecycleState.SUSPENDED
        )
        self.assertEqual(client.get(endpoint).status_code, 403)

    def test_notify_admin_links_require_registered_workspace_domain(self):
        from apps.orgs.models import Domain

        self.workspace = self._workspace("Admin Links")
        Domain.objects.filter(tenant=self.workspace).delete()
        self.owner.is_staff = True
        self.owner.save(update_fields=["is_staff"])
        settings_url = reverse(
            "workspace_notify:notify_v2_settings", args=[self.workspace.slug]
        )
        self.assertNotContains(self._get(settings_url), ">Manage Templates</a>")
        Domain.objects.create(tenant=self.workspace, domain="admin-links.test")
        response = self._get(settings_url)
        self.assertContains(
            response,
            "http://admin-links.test"
            + reverse("admin:notify_v2_notificationtemplate_changelist"),
        )
