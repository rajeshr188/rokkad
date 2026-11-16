"""Reviewed defaults, product focus and date/scope guidance keep existing contracts."""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.economic_policies import (
    create_pawn_economic_configuration,
    resolve_pawn_loan_economic_policy,
    resolve_pawn_metal_interest_rate_policy,
    PawnEconomicPolicyError,
)
from apps.tenant_apps.loans.services.product_catalog import seed_default_loan_products
from apps.tenant_apps.loans.web.lending_setup_forms import BusinessLendingTermsForm
from . import test_lending_setup as fixtures


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class SetupExperienceTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.LendingSetupTests.setup_tenant.__func__)

    def setUp(self):
        super().setUp()
        self.enterContext(
            patch("django.utils.timezone.localdate", return_value=date(2026, 11, 16))
        )
        self.start_active_trial()
        self.owner = self.tenant.owner
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.licence = m.LoanLicense.objects.create(
            workspace=self.tenant,
            name="Local licence",
            license_number="REVIEW",
            issued_on=date(2026, 1, 1),
            expires_on=date(2028, 1, 1),
        )
        self.series = m.LoanSeries.objects.create(
            workspace=self.tenant,
            license=self.licence,
            name="Review register",
            code="RV",
        )

    def url(self, name):
        return reverse("workspace_loans:" + name, args=[self.tenant.slug])

    def configure(self):
        return create_pawn_economic_configuration(
            workspace=self.tenant,
            actor=self.owner,
            valuation_method="LATEST_APPRAISAL",
            maximum_ltv_ratio=Decimal(".8"),
            gold_monthly_interest_rate=Decimal("2"),
            silver_monthly_interest_rate=None,
            effective_from=date(2026, 11, 1),
            default_tenure_months=3,
        )

    def test_primary_seed_is_one_flexible_draft_and_retry_preserves_terms(self):
        (version,) = seed_default_loan_products(actor=self.owner, primary_only=True)
        self.assertEqual(version.product.code, "GOLD-FLEXIBLE")
        self.assertEqual(version.repayment_structure, "FLEXIBLE_PARTIAL_PAYMENT")
        self.assertEqual(version.status, "DRAFT")
        before = list(m.LoanProductVersion.objects.values())
        m.LoanProduct.objects.filter(pk=version.product_id).update(
            name="Our flexible loan"
        )
        (repeated,) = seed_default_loan_products(actor=self.owner, primary_only=True)
        self.assertEqual(repeated.pk, version.pk)
        self.assertEqual(list(m.LoanProductVersion.objects.values()), before)
        self.assertEqual(repeated.product.name, "Our flexible loan")
        self.assertEqual(m.LoanProductVersion.objects.count(), 1)
        self.assertFalse(m.LoanProductVersion.objects.filter(status="ACTIVE").exists())

    def test_product_get_retains_unused_catalogue_and_separates_it_from_primary(self):
        versions = seed_default_loan_products(actor=self.owner)
        before = list(m.LoanProductVersion.objects.order_by("pk").values())
        response = self.client.get(self.url("loan_product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [p.code for p in response.context["products"]], ["GOLD-FLEXIBLE"]
        )
        self.assertEqual(len(response.context["other_products"]), 3)
        self.assertEqual(
            before, list(m.LoanProductVersion.objects.order_by("pk").values())
        )
        for product in (
            response.context["products"] + response.context["other_products"]
        ):
            self.assertEqual(product.versions.all()[0].loan_count, 0)
        self.assertEqual(
            len(versions), 4, "explicit old catalogue seeding remains supported"
        )

    def test_other_active_product_stays_in_the_ordinary_catalogue(self):
        versions = seed_default_loan_products(actor=self.owner)
        m.LoanProductVersion.objects.filter(pk=versions[0].pk).update(status="ACTIVE")
        response = self.client.get(self.url("loan_product_list"))
        self.assertEqual(
            {p.code for p in response.context["products"]},
            {"GOLD-FLEXIBLE", "GOLD-BULLET"},
        )

    def test_missing_rules_identify_actual_date_and_register_without_inventing_policy(
        self,
    ):
        self.configure()
        with self.assertRaises(PawnEconomicPolicyError) as caught:
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk,
                license_id=self.licence.pk,
                series_id=self.series.pk,
                as_of_date=date(2026, 10, 31),
            )
        message = str(caught.exception)
        self.assertIn("2026-10-31", message)
        self.assertIn("Review register", message)
        self.assertIn("Applies from", message)
        self.assertEqual(m.PawnLoanEconomicPolicy.objects.count(), 1)

    def test_missing_monthly_rate_is_distinct_from_metal_buying_price(self):
        self.configure()
        with self.assertRaisesMessage(
            PawnEconomicPolicyError, "Silver monthly interest rate"
        ):
            resolve_pawn_metal_interest_rate_policy(
                workspace_id=self.tenant.pk,
                license_id=self.licence.pk,
                series_id=self.series.pk,
                metal="SILVER",
                as_of_date=date(2026, 11, 16),
            )

    def test_opening_setup_with_suggestions_creates_no_financial_defaults(self):
        response = self.client.get(self.url("pawn_economics_setup"))
        self.assertContains(response, "Suggested values are not yet saved")
        self.assertFalse(m.PawnLoanEconomicPolicy.objects.exists())
        self.assertFalse(m.PawnMetalInterestRatePolicy.objects.exists())
        self.assertFalse(m.PawnLoanFeePolicy.objects.exists())
        self.assertFalse(m.PawnLoan.objects.exists())

    def test_existing_rules_and_rates_are_loaded_without_a_new_revision(self):
        config = self.configure()
        response = self.client.get(self.url("pawn_economics_setup"))
        form = response.context["configuration_form"]
        self.assertEqual(form["default_tenure_months"].value(), 3)
        self.assertEqual(form["gold_monthly_interest_rate"].value(), Decimal("2"))
        self.assertEqual(
            response.context["configuration_source"].pk, config.economic_policy.pk
        )
        self.assertEqual(m.PawnLoanEconomicPolicy.objects.count(), 1)

    def test_first_monitoring_form_is_open_with_separate_warning_explanation(self):
        response = self.client.get(
            self.url("pawn_economics_setup"), {"section": "monitoring"}
        )
        self.assertContains(response, "not permission to lend more money")
        self.assertContains(
            response, 'id="monitoring-policy" class="card card-body mb-3" open>'
        )
        self.assertFalse(m.LoanMonitoringPolicy.objects.exists())

    def test_essential_form_reordering_preserves_service_fields_and_expands_override(
        self,
    ):
        form = BusinessLendingTermsForm(
            workspace=self.tenant,
            prefix="configuration",
            initial={"series": self.series.pk},
        )
        self.assertEqual(form.sections[0]["fields"][0].name, "metals_to_configure")
        self.assertTrue(form.sections[3]["expanded"])
        self.assertIn("maximum_ltv_ratio", form.fields)
        self.assertIn("default_entry_purpose", form.fields)
        self.assertEqual(
            form.fields["default_entry_purpose"].widget.input_type, "hidden"
        )
