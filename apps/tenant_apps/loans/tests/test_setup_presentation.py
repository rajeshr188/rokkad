"""Setup renders one section and keeps every bounded history page reachable."""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.test import override_settings
from django.urls import reverse

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from . import test_lending_setup as fixtures


@override_settings(
    ROOT_URLCONF="django_project.workspace_urls",
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class SetupPresentationTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.LendingSetupTests.setup_tenant.__func__)

    @classmethod
    def get_test_schema_name(cls):
        return "setup-presentation"

    def setUp(self):
        super().setUp()
        self.enterContext(
            patch("django.utils.timezone.localdate", return_value=date(2026, 11, 15))
        )
        self.start_active_trial()
        self.owner = self.tenant.owner
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.path = reverse(
            "workspace_loans:pawn_economics_setup", args=[self.tenant.slug]
        )

    def seed_histories(self):
        economic, rates, fees, monitoring = [], [], [], []
        for number in range(25):
            day = date(2026, 1, 1) + timedelta(days=number * 2)
            economic.append(
                m.PawnLoanEconomicPolicy(
                    workspace=self.tenant,
                    effective_from=day,
                    revision=number + 1,
                    is_active=False,
                    valuation_method="LATEST_APPRAISAL",
                    maximum_ltv_ratio=Decimal(".8"),
                )
            )
            rates.append(
                m.PawnMetalInterestRatePolicy(
                    workspace=self.tenant,
                    effective_from=day,
                    revision=number + 1,
                    is_active=False,
                    metal="GOLD",
                    monthly_interest_rate=Decimal("2"),
                )
            )
            fees.append(
                m.PawnLoanFeePolicy(
                    workspace=self.tenant,
                    effective_from=day,
                    is_active=False,
                    code=f"FEE-{number:02d}",
                    name=f"Synthetic fee {number}",
                    calculation_type="FIXED",
                    value=Decimal("10"),
                )
            )
            monitoring.append(
                m.LoanMonitoringPolicy(
                    workspace=self.tenant,
                    version=number + 1,
                    effective_from=day,
                    effective_until=day + timedelta(days=1),
                    compliance_profile=f"Synthetic monitoring {number}",
                    ltv_warning_ratio=Decimal(".7"),
                    ltv_breach_ratio=Decimal(".8"),
                    ltv_critical_ratio=Decimal(".9"),
                    eligible_custody_states=["IN_VAULT"],
                    severity_mapping={"strategy": "derived-v1"},
                    created_by=self.owner,
                )
            )
        for model, rows in (
            (m.PawnLoanEconomicPolicy, economic),
            (m.PawnMetalInterestRatePolicy, rates),
            (m.PawnLoanFeePolicy, fees),
            (m.LoanMonitoringPolicy, monitoring),
        ):
            model.objects.bulk_create(rows)
        return monitoring[-1]

    def test_selected_sections_do_not_construct_opposite_forms(self):
        with patch(
            "apps.tenant_apps.loans.web.economic_setup.LoanMonitoringPolicyForm",
            side_effect=AssertionError("Unselected monitoring form"),
        ):
            lending = self.client.get(self.path)
        self.assertEqual(lending.status_code, 200)
        self.assertEqual(lending.context["setup_section"], "lending")
        self.assertNotIn("monitoring_history", lending.context)
        self.assertNotContains(lending, 'name="monitoring-effective_from"')
        with patch(
            "apps.tenant_apps.loans.web.economic_setup.BusinessLendingTermsForm",
            side_effect=AssertionError("Unselected lending form"),
        ):
            monitoring = self.client.get(self.path, {"section": "monitoring"})
        self.assertEqual(monitoring.status_code, 200)
        self.assertNotIn("economic_history", monitoring.context)
        self.assertNotContains(monitoring, 'name="configuration-effective_from"')
        self.assertContains(monitoring, 'name="monitoring-effective_from"')

    def test_lending_histories_are_independent_bounded_and_reachable(self):
        self.seed_histories()
        first = self.client.get(
            self.path, {"series": "", "effective_from": "2026-11-15"}
        )
        second = self.client.get(
            self.path,
            {
                "economic_page": "2",
                "rate_page": "1",
                "fee_page": "2",
                "effective_from": "2026-11-15",
            },
        )
        for kind, expected_length in (("economic", 5), ("rate", 20), ("fee", 5)):
            with self.subTest(kind=kind):
                history = second.context[kind + "_history"]
                self.assertEqual(history["page"].paginator.count, 25)
                self.assertEqual(len(history["page"]), expected_length)
                self.assertEqual(history["page"].paginator.per_page, 20)
                if kind != "rate":
                    ids = {
                        row.pk for row in first.context[kind + "_history"]["page"]
                    } | {row.pk for row in history["page"]}
                    self.assertEqual(len(ids), 25)
                    query = parse_qs(urlsplit(history["previous_url"]).query)
                    self.assertEqual(query[kind + "_page"], ["1"])
                    self.assertEqual(query["rate_page"], ["1"])
                    self.assertEqual(query["effective_from"], ["2026-11-15"])
                    self.assertEqual(query["section"], ["lending"])
        self.assertTrue(second.context["history_open"])

    def test_monitoring_history_and_legacy_amendment_links_remain_reachable(self):
        latest = self.seed_histories()
        first = self.client.get(self.path, {"section": "monitoring"})
        second = self.client.get(
            self.path, {"section": "monitoring", "monitoring_page": "2"}
        )
        self.assertEqual(len(first.context["monitoring_history"]["page"]), 20)
        self.assertEqual(len(second.context["monitoring_history"]["page"]), 5)
        ids = {row.pk for row in first.context["monitoring_history"]["page"]} | {
            row.pk for row in second.context["monitoring_history"]["page"]
        }
        self.assertEqual(len(ids), 25)
        amended = self.client.get(self.path, {"amend_monitoring": latest.pk})
        self.assertEqual(amended.context["setup_section"], "monitoring")
        self.assertEqual(amended.context["monitoring_amendment"].pk, latest.pk)
        self.assertEqual(
            self.client.get(self.path, {"amend_monitoring": "invalid"}).status_code, 404
        )

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["setup-presentation"],
    )
    def test_new_lending_and_monitoring_show_effective_register_rules(self):
        licence = fixtures.create_license(
            workspace=self.tenant,
            name="Main licence",
            license_number="MAIN",
            issued_on=date(2026, 1, 1),
            expires_on=date(2028, 1, 1),
            actor=self.owner,
        )
        register = m.LoanSeries.objects.create(
            workspace=self.tenant, license=licence, name="Silver register", code="S"
        )
        m.PawnLendingSettings.objects.create(
            workspace=self.tenant, overrides={"maximum_ltv_ratio": "0.82"}
        )
        m.PawnLendingSettings.objects.create(
            workspace=self.tenant,
            license=licence,
            series=register,
            overrides={"valuation_method": "CALCULATED_METAL_VALUE"},
        )
        workspace_policy = m.LoanMonitoringPolicy.objects.create(
            workspace=self.tenant,
            effective_from=date(2026, 11, 1),
            version=1,
            compliance_profile="Workspace",
            ltv_warning_ratio=Decimal("0.70"),
            ltv_breach_ratio=Decimal("0.80"),
            ltv_critical_ratio=Decimal("0.90"),
            eligible_custody_states=["IN_VAULT"],
            severity_mapping={"strategy": "derived-v1"},
        )
        scope = {"series": register.pk}
        inherited = self.client.get(self.path, {"section": "monitoring", **scope})
        self.assertEqual(
            inherited.context["effective_rules"]["monitoring_policy"], workspace_policy
        )
        self.assertIsNone(inherited.context["monitoring_amendment"])
        self.assertEqual(
            inherited.context["monitoring_form"].initial["license"], licence
        )

        scheduled = m.LoanMonitoringPolicy.objects.create(
            workspace=self.tenant,
            license=licence,
            effective_from=date(2026, 12, 1),
            version=1,
            compliance_profile="Licence",
            valuation_basis="LATEST_APPRAISAL",
            ltv_warning_ratio=Decimal("0.72"),
            ltv_breach_ratio=Decimal("0.85"),
            ltv_critical_ratio=Decimal("0.95"),
            eligible_custody_states=["IN_VAULT"],
            severity_mapping={"strategy": "derived-v1"},
        )
        defaults = self.client.get(self.path, {"section": "defaults", **scope})
        monitoring = self.client.get(self.path, {"section": "monitoring", **scope})
        for response in (defaults, monitoring):
            self.assertContains(response, "Rules in effect today")
            rules = response.context["effective_rules"]
            self.assertEqual(rules["lending_method"], "Current calculated metal value")
            self.assertEqual(rules["lending_source"], "Register")
            self.assertEqual(rules["lending_ltv"], Decimal("0.82"))
            self.assertEqual(rules["lending_ltv_source"], "Workspace")
            self.assertEqual(rules["monitoring_policy"], workspace_policy)
        self.assertEqual(monitoring.context["monitoring_amendment"], scheduled)
        self.assertContains(monitoring, "More monitoring settings")
        legacy_link = self.client.get(self.path, {"amend_monitoring": scheduled.pk})
        self.assertEqual(legacy_link.context["effective_rules"]["license"], licence)
        with patch("django.utils.timezone.localdate", return_value=date(2026, 12, 1)):
            in_effect = self.client.get(self.path, {"section": "defaults", **scope})
        self.assertEqual(
            in_effect.context["effective_rules"]["monitoring_policy"], scheduled
        )
        self.assertContains(in_effect, "Latest approved appraisal")
        self.assertContains(in_effect, "72% / 85% / 95%")
        self.assertEqual(
            m.LoanMonitoringPolicy.objects.filter(workspace=self.tenant).count(), 2
        )

    def test_invalid_history_page_values_have_bounded_standard_fallbacks(self):
        self.seed_histories()
        page = self.client.get(
            self.path,
            {"economic_page": "invalid", "rate_page": "999", "fee_page": "-1"},
        )
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["economic_history"]["page"].number, 1)
        for kind in ("economic", "rate", "fee"):
            self.assertLessEqual(len(page.context[kind + "_history"]["page"]), 20)
