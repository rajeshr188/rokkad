"""Reviewed defaults, legacy schedules and date/scope guidance keep existing contracts."""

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

    @override_settings(CURRENT_STATE_LENDING_ENABLED=False)
    def test_legacy_review_retry_preserves_original_draft(self):
        url = self.url("pawn_economics_setup")
        data = {"action": "legacy_repayment"}
        self.client.post(url, data)
        version = m.LegacyRepaymentTerms.objects.get()
        self.assertEqual(version.code, "GOLD-FLEXIBLE")
        self.assertEqual(version.repayment_structure, "FLEXIBLE_PARTIAL_PAYMENT")
        self.assertEqual(version.status, "DRAFT")
        before = list(m.LegacyRepaymentTerms.objects.values())

        self.client.post(url, data)
        self.assertEqual(list(m.LegacyRepaymentTerms.objects.values()), before)

    @override_settings(CURRENT_STATE_LENDING_ENABLED=False)
    def test_out_of_date_legacy_draft_cannot_be_enabled(self):
        url = self.url("pawn_economics_setup")
        data = {"action": "legacy_repayment"}
        self.client.post(url, data)
        version = m.LegacyRepaymentTerms.objects.get()
        m.LegacyRepaymentTerms.objects.filter(pk=version.pk).update(
            available_until=date(2000, 1, 1)
        )
        self.client.post(url, dict(data, reviewed_id=version.pk))
        version.refresh_from_db()
        self.assertEqual(version.status, "DRAFT")

    @override_settings(CURRENT_STATE_LENDING_ENABLED=False)
    def test_legacy_repayment_requires_review_in_lending_rules(self):
        url = self.url("pawn_economics_setup")
        data = {"action": "legacy_repayment"}
        self.assertContains(self.client.get(url), "Prepare flexible terms for review")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        version = m.LegacyRepaymentTerms.objects.get()
        self.assertEqual(version.status, "DRAFT")
        self.assertContains(self.client.get(url), "Enable for legacy entry")
        self.client.post(url, dict(data, reviewed_id=version.pk + 1))
        version.refresh_from_db()
        self.assertEqual(version.status, "DRAFT")
        self.assertEqual(
            self.client.post(url, dict(data, reviewed_id=version.pk)).status_code, 302
        )
        version.refresh_from_db()
        self.assertEqual(version.status, "ACTIVE")
        self.assertNotContains(self.client.get(url), "Enable for legacy entry")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_current_lending_never_reads_or_administers_catalogue(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.configure()
        url = self.url("pawn_economics_setup")
        for section in ("defaults", "lending", "fees", "monitoring"):
            with (
                self.subTest(section=section),
                CaptureQueriesContext(connection) as queries,
            ):
                response = self.client.get(url, {"section": section})
                self.assertNotContains(response, "Loan products")
                self.assertNotContains(response, "Enabled repayment types")
                self.assertNotContains(response, "legacy_repayment")
                self.assertFalse(
                    any(
                        (
                            "loans_loanproduct" in row["sql"]
                            or "loans_legacyrepaymentterms" in row["sql"]
                        )
                        for row in queries
                    )
                )
        self.assertEqual(
            self.client.post(url, {"action": "legacy_repayment"}).status_code, 404
        )
        self.assertFalse(m.LegacyRepaymentTerms.objects.exists())

    def test_retired_catalogue_models_and_tables_stay_removed(self):
        from django.apps import apps
        from django.db import connection

        tables = set(connection.introspection.table_names())
        for model in ("LoanProduct", "LoanProductVersion"):
            with self.assertRaises(LookupError):
                apps.get_model("loans", model)
            self.assertNotIn("loans_" + model.lower(), tables)

    def test_retired_catalogue_endpoints_have_no_routes(self):
        from django.urls import NoReverseMatch

        base = self.url("pawn_economics_setup").removesuffix("economics/")
        for suffix in (
            "",
            "seed-defaults/",
            "1/versions/create/",
            "versions/1/activate/",
            "versions/1/retire/",
        ):
            path = base + "products/" + suffix
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(self.client.post(path).status_code, 404)
        with self.assertRaises(NoReverseMatch):
            self.url("loan_product_list")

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
        self.assertContains(
            response,
            "Monitoring settings control collateral valuation and warnings for existing loans. Lending rules set terms for new loans.",
        )
        self.assertContains(
            response, 'id="monitoring-policy" class="card card-body mb-3" open>'
        )
        self.assertFalse(
            m.LoanMonitoringPolicy.objects.filter(workspace=self.tenant).exists()
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_current_setup_separates_fees_and_keeps_dated_lending_available(self):
        from apps.tenant_apps.loans.services.economic_policies import (
            resolve_pawn_loan_fee_policies,
        )

        self.configure()
        url = self.url("pawn_economics_setup")
        fee = m.PawnLoanFeePolicy.objects.create(
            workspace=self.tenant,
            license=self.licence,
            code="HANDLING",
            name="Handling",
            calculation_type="FIXED",
            value=Decimal("7"),
            effective_from=date(2026, 11, 1),
        )
        home = self.client.get(self.url("license_list"))
        self.assertContains(home, f"{url}?section=fees")
        self.assertContains(home, f"{url}?section=monitoring")
        page = self.client.get(url, {"section": "fees", "revise_fee": fee.pk})
        self.assertContains(page, "Deducted at payout")
        self.assertNotContains(page, 'name="configuration-valuation_method"')
        self.assertEqual(page.context["fee_form"]["code"].value(), fee.code)
        self.assertIsNone(page.context["fee_form"]["value"].value())
        self.assertEqual(m.PawnLoanFeePolicy.objects.count(), 1)
        payload = {
            "action": "fee",
            "fee-license": self.licence.pk,
            "fee-code": fee.code,
            "fee-name": fee.name,
            "fee-calculation_type": "FIXED",
            "fee-value": "9",
            "fee-deducted_at_disbursal": "on",
            "fee-effective_from": "2026-11-16",
        }
        saved = self.client.post(f"{url}?section=fees", payload)
        self.assertRedirects(saved, f"{url}?section=fees")
        for day, amount in ((date(2026, 11, 15), 7), (date(2026, 11, 16), 9)):
            (applicable_fee,) = resolve_pawn_loan_fee_policies(
                workspace_id=self.tenant.pk,
                license_id=self.licence.pk,
                as_of_date=day,
            )
            self.assertEqual(applicable_fee.value, amount)
        dated = self.client.get(
            url, {"section": "lending", "effective_from": "2026-11-15"}
        )
        self.assertContains(dated, 'name="section" value="lending"')
        self.assertNotContains(dated, 'name="fee-code"')
        self.assertEqual(
            dated.context["effective_lending_terms"]["day"], date(2026, 11, 15)
        )
        legacy = self.client.get(url, {"fee_page": "1"})
        self.assertContains(legacy, 'name="fee-code"')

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

    def test_basic_setup_steps_and_licence_list_do_not_load_portfolio_diagnostics(self):
        setup_url = reverse("workspace_slug_settings_setup", args=[self.tenant.slug])
        with patch(
            "apps.tenant_apps.loans.selectors.monitoring_readiness.get_monitoring_readiness"
        ) as monitoring:
            for step in (
                "business",
                "starting",
                "license",
                "lending",
                "terms",
                "review",
            ):
                response = self.client.get(setup_url, {"step": step})
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(
                    response, "General checklist and dashboard reminders"
                )
                self.assertContains(response, "Review or add borrowers")
            self.assertEqual(self.client.get(self.url("license_list")).status_code, 200)
        monitoring.assert_not_called()

    def test_dashboard_reminder_does_not_load_lending_or_monitoring_checklists(self):
        with patch(
            "apps.tenant_apps.loans.selectors.setup.get_pawn_setup_checklist"
        ) as setup:
            response = self.client.get(
                reverse("workspace_slug_dashboard", args=[self.tenant.slug])
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "View setup")
        self.assertNotContains(response, "general setup progress")
        setup.assert_not_called()

    def test_licence_navigation_has_one_link_and_compatibility_route_remains(self):
        page = self.client.get(self.url("pawn_economics_setup"))
        self.assertNotContains(page, ">Lending setup</a>")
        self.assertContains(page, ">Licenses &amp; numbering</a>", count=1)
        self.assertEqual(
            self.client.get(
                reverse("workspace_slug_settings_numbering", args=[self.tenant.slug])
            ).status_code,
            200,
        )

    def rate_payload(self, *, legacy=False):
        prefix = "series-rates" if legacy else "rates"
        return {
            "action": "series_rates" if legacy else "rates",
            prefix + "-series": self.series.pk,
            prefix + "-effective_from": "2026-11-16",
            prefix + "-gold_monthly_interest_rate": "1.1",
            prefix + "-silver_monthly_interest_rate": "3",
        }

    def test_one_rate_editor_previews_then_atomically_saves_and_retries_once(self):
        from apps.configuration.models import PreferenceAuditLog
        from apps.orgs.audit import AuditLog

        self.configure()
        before = list(m.PawnLoanEconomicPolicy.objects.values())
        payload = self.rate_payload()
        page = self.client.post(self.url("pawn_economics_setup"), payload)
        self.assertContains(page, "Review configuration change")
        self.assertEqual(
            m.PawnMetalInterestRatePolicy.objects.filter(series=self.series).count(), 0
        )
        payload.update(
            economic_review_token=page.context["narrow_forms"][0]["token"],
            economic_confirm="1",
            economic_acknowledged="on",
        )
        for _ in range(2):
            self.assertEqual(
                self.client.post(self.url("pawn_economics_setup"), payload).status_code,
                302,
            )
        self.assertEqual(
            m.PawnMetalInterestRatePolicy.objects.filter(series=self.series).count(), 2
        )
        self.assertEqual(list(m.PawnLoanEconomicPolicy.objects.values()), before)
        audit = AuditLog.objects.get(
            company=self.tenant, description="Updated monthly interest rates."
        )
        self.assertEqual(audit.data["series_id"], self.series.pk)
        self.assertEqual(audit.data["rates"], {"GOLD": "1.1", "SILVER": "3"})
        self.assertEqual(
            PreferenceAuditLog.objects.filter(
                workspace=self.tenant, key__startswith="loans.calculation.review."
            ).count(),
            1,
        )

    def test_old_open_form_and_signed_review_keep_values_scope_and_retry_identity(self):
        from django.core import signing
        from apps.tenant_apps.loans.services.economic_policy_reviews import SALT, _state

        self.configure()
        # Exact pre-consolidation v2 payload: no licence or bronze wire fields.
        token = signing.dumps(
            dict(
                workspace=self.tenant.pk,
                actor=self.owner.pk,
                kind="series_rates",
                values={
                    "series": self.series.pk,
                    "effective_from": "2026-11-16",
                    "gold_monthly_interest_rate": "1.1",
                    "silver_monthly_interest_rate": "3",
                },
                state=_state(self.tenant),
                state_version=2,
                date="2026-11-16",
            ),
            salt=SALT,
            compress=True,
        )
        payload = self.rate_payload(legacy=True)
        payload.update(
            economic_review_token=token,
            economic_confirm="1",
            economic_acknowledged="on",
        )
        for _ in range(2):
            self.assertEqual(
                self.client.post(self.url("pawn_economics_setup"), payload).status_code,
                302,
            )
        self.assertEqual(
            m.PawnMetalInterestRatePolicy.objects.filter(series=self.series).count(), 2
        )
        self.assertEqual(
            set(
                m.PawnMetalInterestRatePolicy.objects.filter(
                    series=self.series
                ).values_list("license_id", flat=True)
            ),
            {self.licence.pk},
        )

    def test_old_unsigned_form_uses_shared_review_and_rejects_missing_second_rate(self):
        payload = self.rate_payload(legacy=True)
        page = self.client.post(self.url("pawn_economics_setup"), payload)
        self.assertContains(page, "Review configuration change")
        self.assertTrue(page.context["narrow_forms"][0]["token"])
        payload["series-rates-silver_monthly_interest_rate"] = ""
        page = self.client.post(self.url("pawn_economics_setup"), payload)
        self.assertTrue(page.context["narrow_forms"][0]["form"].errors)
        self.assertFalse(m.PawnMetalInterestRatePolicy.objects.exists())

    def test_second_rate_failure_rolls_back_first_rate_and_audit(self):
        from django.core.exceptions import ValidationError
        from apps.orgs.audit import AuditLog
        from apps.configuration.models import PreferenceAuditLog
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
            confirm_economic_change,
        )
        from apps.tenant_apps.loans.services.economic_policies import (
            create_pawn_metal_interest_rate_policy,
        )

        args = dict(
            workspace=self.tenant,
            actor=self.owner,
            kind="rates",
            values=dict(
                series=self.series,
                effective_from=date(2026, 11, 16),
                gold_monthly_interest_rate=Decimal("1.1"),
                silver_monthly_interest_rate=Decimal("3"),
            ),
        )
        _, token = preview_economic_change(**args)

        def fail_second(**kwargs):
            if kwargs["metal"] == "SILVER":
                raise ValidationError("Synthetic second-metal failure")
            return create_pawn_metal_interest_rate_policy(**kwargs)

        with patch(
            "apps.tenant_apps.loans.services.economic_policy_reviews.create_pawn_metal_interest_rate_policy",
            side_effect=fail_second,
        ):
            with self.assertRaises(ValidationError):
                confirm_economic_change(**args, token=token, acknowledged=True)
        self.assertFalse(m.PawnMetalInterestRatePolicy.objects.exists())
        self.assertFalse(
            AuditLog.objects.filter(
                company=self.tenant, description="Updated monthly interest rates."
            ).exists()
        )
        self.assertFalse(
            PreferenceAuditLog.objects.filter(
                workspace=self.tenant, key__startswith="loans.calculation.review."
            ).exists()
        )
