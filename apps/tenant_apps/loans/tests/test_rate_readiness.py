import uuid
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.utils import timezone

from apps.orgs.models import Membership, Role
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.domain import (
    CollateralEconomicsError,
    CollateralTrancheInput,
    ValuationMethod,
    calculate_pawn_disbursal_economics,
)
from apps.tenant_apps.loans.domain.policies import WorkspacePolicyDefaults
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnLoanEconomicPolicy,
)
from apps.tenant_apps.loans.selectors.rate_readiness import get_metal_rate_readiness
from apps.tenant_apps.loans.selectors.setup import get_pawn_setup_checklist
from apps.tenant_apps.loans.web.rate_readiness import pawn_valuation_readiness
from apps.tenant_apps.rates.models import Rate, RateSource


class RateReadinessTests(WorkspaceTestCase):
    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    @patch(
        "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy"
    )
    def test_delayed_current_state_entry_uses_historical_quote(self, policy):
        policy.return_value.valuation_method = "CALCULATED_METAL_VALUE"
        earlier = self.quote(effective_at=timezone.now() - timedelta(days=30))
        self.quote(buying_rate="9000", selling_rate="9100")
        response = pawn_valuation_readiness(
            self.request(as_of=self.today - timedelta(days=1))
        )
        self.assertContains(response, 'data-ready="true"')
        self.assertContains(response, 'data-attention="false"')
        self.assertContains(response, "For this earlier loan")
        self.assertContains(
            response, timezone.localdate(earlier.effective_at).strftime("%d/%m/%Y")
        )
        self.assertNotContains(response, "Loan date must be today")

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_current_state_readiness_matches_save_on_the_current_date(self):
        PawnLoanEconomicPolicy.objects.create(
            workspace=self.tenant,
            valuation_method="CALCULATED_METAL_VALUE",
            effective_from=self.today,
        )
        missing = pawn_valuation_readiness(self.request())
        self.assertContains(missing, 'data-ready="false"')
        self.assertContains(missing, "Missing prices")
        self.quote(effective_at=timezone.now() - timedelta(days=30))
        response = pawn_valuation_readiness(self.request())
        self.assertContains(response, 'data-ready="true"')
        self.assertContains(response, 'data-attention="false"')
        self.assertContains(response, "30 calendar days old")
        self.assertNotContains(response, "Update prices before approval")
        future = pawn_valuation_readiness(
            self.request(as_of=self.today + timedelta(days=1))
        )
        self.assertContains(future, 'data-ready="false"')
        self.assertContains(future, "Loan date cannot be in the future.")

    def test_current_economics_checks_missing_defaults_without_repeating_dated_reads(
        self,
    ):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        from apps.tenant_apps.loans.services.pawn_economics import (
            resolve_pawn_draft_economics,
        )

        args = dict(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            series_id=self.series.pk,
            as_of_date=self.today,
            collateral=[SimpleNamespace(metal="BRONZE")],
            current_settings=True,
        )
        with (
            CaptureQueriesContext(connection) as queries,
            self.assertRaisesMessage(
                ValueError, "Complete the current lending defaults"
            ),
        ):
            resolve_pawn_draft_economics(**args)
        self.assertEqual(
            sum("loans_pawnloaneconomicpolicy" in query["sql"] for query in queries), 1
        )
        PawnLoanEconomicPolicy.objects.create(
            workspace=self.tenant,
            valuation_method="LATEST_APPRAISAL",
            effective_from=self.today,
        )
        with (
            CaptureQueriesContext(connection) as queries,
            self.assertRaisesMessage(
                ValueError, "Configure the Bronze monthly interest rate"
            ),
        ):
            resolve_pawn_draft_economics(**args)
        self.assertEqual(
            sum(
                "loans_pawnmetalinterestratepolicy" in query["sql"] for query in queries
            ),
            1,
        )

    @classmethod
    def get_test_schema_name(cls):
        return "quote-readiness"

    @classmethod
    def setup_tenant(cls, tenant):
        cls.owner = get_user_model().objects.create_user(
            username="quote-readiness-owner"
        )
        tenant.name = "Quote readiness"
        tenant.owner = cls.owner
        tenant.creator = cls.owner
        tenant.save()
        Membership.objects.create(
            user=cls.owner,
            company=tenant,
            role=Role.objects.get_or_create(name="Owner")[0],
        )

    def setUp(self):
        self.today = timezone.localdate()
        self.source = RateSource.objects.create(name="Market", location="Local")
        self.license = LoanLicense.objects.create(
            workspace=self.tenant,
            name="License",
            license_number=uuid.uuid4().hex,
            issued_on=self.today - timedelta(days=1),
            expires_on=self.today + timedelta(days=365),
        )
        self.series = LoanSeries.objects.create(
            license=self.license, name="Main", code="A"
        )
        from apps.tenant_apps.loans.models import PawnMetalInterestRatePolicy

        for metal, rate in (("GOLD", "2"), ("SILVER", "4")):
            PawnMetalInterestRatePolicy.objects.create(
                workspace=self.tenant,
                metal=metal,
                monthly_interest_rate=rate,
                effective_from=self.today - timedelta(days=10),
            )

    def quote(self, **kwargs):
        values = dict(
            rate_source=self.source,
            metal="Gold",
            purity="24k",
            currency="INR",
            buying_rate="7000",
            selling_rate="7100",
        )
        values.update(kwargs)
        return Rate.objects.create(**values)

    def request(self, **changes):
        data = dict(
            series=self.series.pk, as_of=self.today, metals="GOLD", request_key=1
        )
        data.update(changes)
        request = RequestFactory().get("/readiness/", data)
        request.workspace = self.tenant
        request.user = self.owner
        return request

    def test_source_alone_is_not_ready_and_gold_does_not_require_silver(self):
        self.assertFalse(
            any(
                row["usable"]
                for row in get_metal_rate_readiness(
                    workspace=self.tenant, as_of_date=self.today
                )
            )
        )
        with (
            patch("apps.tenant_apps.loans.selectors.setup.preview_number"),
            patch(
                "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_metal_interest_rate_policy"
            ),
            patch(
                "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy",
                return_value=SimpleNamespace(
                    **vars(
                        WorkspacePolicyDefaults(
                            valuation_method=ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
                        )
                    ),
                    default_tenure_months=None,
                    advance_interest_periods=0,
                ),
            ),
        ):
            step = next(
                row
                for row in get_pawn_setup_checklist(self.tenant)["steps"]
                if row["key"] == "metal_rates"
            )
            self.assertFalse(step["complete"])
            self.quote()
            step = next(
                row
                for row in get_pawn_setup_checklist(self.tenant)["steps"]
                if row["key"] == "metal_rates"
            )
            self.assertTrue(step["complete"])
            self.assertIn("Silver: no usable", step["description"])
        self.assertEqual(
            sum(
                row["usable"]
                for row in get_metal_rate_readiness(
                    workspace=self.tenant, as_of_date=self.today
                )
            ),
            1,
        )

    def test_appraisal_only_setup_does_not_require_quotes(self):
        with (
            patch("apps.tenant_apps.loans.selectors.setup.preview_number"),
            patch(
                "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_metal_interest_rate_policy"
            ),
            patch(
                "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy",
                return_value=SimpleNamespace(
                    **vars(
                        WorkspacePolicyDefaults(
                            valuation_method=ValuationMethod.LATEST_APPRAISAL,
                        )
                    ),
                    default_tenure_months=None,
                    advance_interest_periods=0,
                ),
            ),
        ):
            step = next(
                row
                for row in get_pawn_setup_checklist(self.tenant)["steps"]
                if row["key"] == "metal_rates"
            )
            self.assertTrue(step["complete"])

    def test_lookup_respects_currency_purity_date_and_positive_latest_price(self):
        self.quote(currency="USD")
        self.quote(purity="22k")
        self.quote(effective_at=timezone.now() + timedelta(days=2))
        self.assertFalse(
            get_metal_rate_readiness(
                workspace=self.tenant, as_of_date=self.today, metals=("GOLD",)
            )[0]["usable"]
        )
        self.quote(effective_at=timezone.now() - timedelta(days=3))
        row = get_metal_rate_readiness(
            workspace=self.tenant, as_of_date=self.today, metals=("GOLD",)
        )[0]
        self.assertTrue(row["usable"])
        self.assertEqual(row["age_days"], 3)
        with self.assertRaises(ValidationError):
            self.quote(buying_rate="0")

    @patch(
        "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy"
    )
    def test_preflight_checks_selected_metals_date_and_policy(self, policy):
        policy.return_value.valuation_method = "LOWER_OF_CALCULATED_AND_APPRAISAL"
        response = pawn_valuation_readiness(self.request())
        self.assertContains(response, 'data-ready="false"')
        self.assertContains(response, 'target="_blank"')
        self.assertEqual(response["Cache-Control"], "no-store")
        self.quote()
        self.assertContains(
            pawn_valuation_readiness(self.request()), 'data-ready="true"'
        )
        self.assertContains(
            pawn_valuation_readiness(self.request(metals="GOLD,SILVER")),
            'data-ready="false"',
        )
        self.assertContains(
            pawn_valuation_readiness(
                self.request(as_of=self.today - timedelta(days=1))
            ),
            'data-ready="false"',
        )
        policy.return_value.valuation_method = "LATEST_APPRAISAL"
        self.assertContains(
            pawn_valuation_readiness(self.request(metals="SILVER")), 'data-ready="true"'
        )

    def test_invalid_selection_scope_and_read_only_access(self):
        self.assertContains(
            pawn_valuation_readiness(self.request(as_of="bad")), 'data-ready="false"'
        )
        with self.assertRaises(Http404):
            pawn_valuation_readiness(self.request(series=self.series.pk + 10000))
        with self.assertRaises(ValueError):
            get_metal_rate_readiness(
                workspace=SimpleNamespace(pk=self.tenant.pk + 1), as_of_date=self.today
            )
        request = self.request()
        request.user = get_user_model().objects.create_user(username="quote-outsider")
        with self.assertRaises(PermissionDenied):
            pawn_valuation_readiness(request)
        request = self.request()
        request.method = "POST"
        self.assertEqual(pawn_valuation_readiness(request).status_code, 405)

    @patch(
        "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy"
    )
    def test_stale_quote_allows_draft_but_explains_approval_requirement(self, policy):
        policy.return_value.valuation_method = "CALCULATED_METAL_VALUE"
        self.quote(effective_at=timezone.now() - timedelta(days=8))
        response = pawn_valuation_readiness(self.request())
        self.assertContains(response, 'data-ready="true"')
        self.assertContains(
            response,
            "approval needs today's loan date and quotes within the configured age limit",
        )
        self.assertContains(response, 'data-attention="true"')
        self.assertContains(response, "Update prices before approval")

    @patch(
        "apps.tenant_apps.loans.services.current_lending_settings.resolve_pawn_loan_economic_policy"
    )
    def test_previous_day_draft_guidance_identifies_date_instead_of_requesting_more_quotes(
        self, policy
    ):
        policy.return_value.valuation_method = "CALCULATED_METAL_VALUE"
        self.quote(effective_at=timezone.now() - timedelta(days=1))
        self.quote()
        yesterday = self.today - timedelta(days=1)
        response = pawn_valuation_readiness(self.request(as_of=yesterday))
        self.assertContains(response, 'data-ready="true"')
        self.assertContains(response, "Loan date must be today")
        self.assertContains(response, yesterday.strftime("%d/%m/%Y"))
        self.assertNotContains(response, "add today's prices in Rates")
        policy.return_value.valuation_method = "LATEST_APPRAISAL"
        self.assertNotContains(
            pawn_valuation_readiness(self.request(as_of=yesterday)),
            "Loan date must be today",
        )


class MissingValuationInputTests(SimpleTestCase):
    def test_error_names_only_missing_inputs_and_targets_the_collateral_row(self):
        for price, appraisal, field, message in (
            (None, Decimal("1000"), "metal", "a usable metal valuation rate"),
            (Decimal("1000"), None, "latest_appraised_value", "a staff appraisal"),
            (
                None,
                None,
                "metal",
                "a usable metal valuation rate and a staff appraisal",
            ),
        ):
            with (
                self.subTest(price=price, appraisal=appraisal),
                self.assertRaises(CollateralEconomicsError) as caught,
            ):
                calculate_pawn_disbursal_economics(
                    [
                        CollateralTrancheInput(
                            "2",
                            "GOLD",
                            Decimal("1"),
                            Decimal("100"),
                            Decimal("100"),
                            Decimal("2"),
                            price,
                            appraisal,
                        )
                    ],
                    valuation_method=ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
                    maximum_ltv_ratio=Decimal("0.8"),
                )
            self.assertEqual(
                str(caught.exception),
                f"Collateral 2 requires {message} for the configured valuation method.",
            )
            self.assertEqual(caught.exception.reference, "2")
            self.assertEqual(caught.exception.field, field)
