import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from apps.orgs.models import Membership, Role
from apps.tenancy.testing import WorkspaceTestCase

from apps.tenant_apps.loans.domain import (
    CollateralMetal,
    FeeCalculationType,
    InterestMethod,
    PartialMonthMethod,
    ValuationMethod,
)
from apps.tenant_apps.loans.services import (
    PawnEconomicPolicyError,
    create_license,
    create_pawn_economic_configuration,
    create_pawn_loan_economic_policy,
    create_pawn_loan_fee_policy,
    create_pawn_metal_interest_rate_policy,
    resolve_pawn_loan_economic_policy,
    resolve_pawn_loan_fee_policies,
    resolve_pawn_metal_interest_rate_policy,
)


class PawnEconomicPolicyServiceTests(WorkspaceTestCase):
    def test_reviewed_series_scope_uses_its_licence_and_rechecks_scope_changes(self):
        from apps.tenant_apps.loans.models import LoanSeries, PawnLoanEconomicPolicy
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
            confirm_economic_change,
        )

        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        args = dict(
            workspace=self.tenant,
            actor=self.user,
            kind="configuration",
            values=self.reviewed_values(license=None, series=series),
        )
        _, old_token = preview_economic_change(**args)
        LoanSeries.objects.filter(pk=series.pk).update(name="Correct register name")
        with self.assertRaisesMessage(ValueError, "Setup changed"):
            confirm_economic_change(**args, token=old_token, acknowledged=True)
        self.assertFalse(PawnLoanEconomicPolicy.objects.exists())
        _, token = preview_economic_change(**args)
        confirm_economic_change(**args, token=token, acknowledged=True)
        self.assertEqual(
            PawnLoanEconomicPolicy.objects.get().license_id, self.license.pk
        )

    def reviewed_values(self, **changes):
        return (
            dict(
                valuation_method="LATEST_APPRAISAL",
                maximum_ltv_ratio=Decimal(".8"),
                gold_monthly_interest_rate=Decimal("1.1"),
                silver_monthly_interest_rate=Decimal("3"),
                effective_from=date(2026, 9, 25),
                license=self.license,
            )
            | changes
        )

    def test_configuration_review_is_read_only_and_confirmation_is_once_only(self):
        from apps.configuration.models import PreferenceAuditLog
        from apps.tenant_apps.loans.models import PawnLoanEconomicPolicy
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
            confirm_economic_change,
        )

        values = self.reviewed_values()
        args = dict(
            workspace=self.tenant, actor=self.user, kind="configuration", values=values
        )
        before = (
            PawnLoanEconomicPolicy.objects.count(),
            PreferenceAuditLog.objects.count(),
        )
        review, token = preview_economic_change(**args)
        self.assertIn(self.license.license_number, review["scope"])
        self.assertEqual(
            before,
            (
                PawnLoanEconomicPolicy.objects.count(),
                PreferenceAuditLog.objects.count(),
            ),
        )
        with self.assertRaisesMessage(ValueError, "Confirm the scope"):
            confirm_economic_change(**args, token=token)
        result = confirm_economic_change(**args, token=token, acknowledged=True)
        self.assertFalse(result["already_saved"])
        self.assertTrue(
            confirm_economic_change(**args, token=token, acknowledged=True)[
                "already_saved"
            ]
        )
        self.assertEqual(PawnLoanEconomicPolicy.objects.count(), before[0] + 1)
        with self.assertRaisesMessage(ValueError, "different values"):
            confirm_economic_change(
                **(
                    args
                    | {"values": self.reviewed_values(maximum_ltv_ratio=Decimal(".7"))}
                ),
                token=token,
                acknowledged=True,
            )

    def test_review_rechecks_setup_changes_and_reports_narrower_overrides(self):
        from apps.tenant_apps.loans.models import LoanSeries
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
            confirm_economic_change,
        )

        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        self.configuration(license=self.license, series=series)
        args = dict(
            workspace=self.tenant,
            actor=self.user,
            kind="configuration",
            values=self.reviewed_values(license=None),
        )
        review, token = preview_economic_change(**args)
        self.assertTrue(review["shadowing"])
        self.configuration(maximum_ltv_ratio=Decimal(".9"))
        with self.assertRaisesMessage(ValueError, "Setup changed"):
            confirm_economic_change(**args, token=token, acknowledged=True)

    def test_configuration_review_rejects_expiry_tampering_and_other_users(self):
        from unittest.mock import patch
        from django.core import signing
        from django.core.exceptions import PermissionDenied
        from apps.tenant_apps.loans.models import PawnLoanEconomicPolicy
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            SALT,
            preview_economic_change,
            confirm_economic_change,
        )

        args = dict(
            workspace=self.tenant,
            actor=self.user,
            kind="configuration",
            values=self.reviewed_values(),
        )
        _, token = preview_economic_change(**args)
        signed = signing.loads(token, salt=SALT)
        with patch("django.core.signing.time.time", return_value=1):
            expired = signing.dumps(signed, salt=SALT)
        for invalid in (
            token + "tampered",
            None,
            signing.dumps([], salt=SALT),
            expired,
        ):
            with self.assertRaises(ValueError):
                confirm_economic_change(**args, token=invalid, acknowledged=True)
        other = get_user_model().objects.create_user(
            username="different-setup-reviewer"
        )
        with self.assertRaises(PermissionDenied):
            confirm_economic_change(
                **(args | {"actor": other}), token=token, acknowledged=True
            )
        self.assertFalse(PawnLoanEconomicPolicy.objects.exists())
        confirm_economic_change(**args, token=token, acknowledged=True)
        with patch("django.core.signing.time.time", return_value=9999999999):
            self.assertTrue(
                confirm_economic_change(**args, token=token, acknowledged=True)[
                    "already_saved"
                ]
            )

    def test_setup_discloses_started_week_capability_limits_before_saving(self):
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
        )
        from apps.tenant_apps.loans.models import PawnLoanEconomicPolicy

        review, _ = preview_economic_change(
            workspace=self.tenant,
            actor=self.user,
            kind="configuration",
            values=self.reviewed_values(partial_month_method="STARTED_WEEKS"),
        )
        self.assertEqual(len(review["warnings"]), 2)
        self.assertIn("cannot be substituted", review["warnings"][0])
        self.assertIn("Financial agreement correction", review["warnings"][1])
        self.assertFalse(PawnLoanEconomicPolicy.objects.exists())

    def test_rate_only_review_retains_calculation_policy_and_other_scopes(self):
        from apps.tenant_apps.loans.models import LoanSeries, PawnLoanEconomicPolicy
        from apps.tenant_apps.loans.services.economic_policy_reviews import (
            preview_economic_change,
            confirm_economic_change,
        )

        original = self.configuration()
        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        args = dict(
            workspace=self.tenant,
            actor=self.user,
            kind="series_rates",
            values=dict(
                series=series,
                effective_from=date(2026, 9, 25),
                gold_monthly_interest_rate=Decimal("1.1"),
                silver_monthly_interest_rate=Decimal("3"),
            ),
        )
        _, token = preview_economic_change(**args)
        confirm_economic_change(**args, token=token, acknowledged=True)
        self.assertEqual(
            PawnLoanEconomicPolicy.objects.get().pk, original.economic_policy.pk
        )
        self.assertEqual(
            resolve_pawn_metal_interest_rate_policy(
                workspace_id=self.tenant.pk,
                license_id=self.license.pk,
                series_id=series.pk,
                as_of_date=date(2026, 9, 25),
                metal="GOLD",
            ).monthly_interest_rate,
            Decimal("1.1"),
        )

    def configuration(self, **changes):
        values = dict(
            workspace=self.tenant,
            actor=self.user,
            valuation_method=ValuationMethod.LATEST_APPRAISAL,
            maximum_ltv_ratio=Decimal("0.80"),
            gold_monthly_interest_rate=Decimal("2"),
            silver_monthly_interest_rate=Decimal("4"),
            effective_from=date(2026, 9, 25),
        )
        return create_pawn_economic_configuration(**(values | changes))

    def test_dated_register_fallback_checks_scope_and_loads_each_policy(self):
        from apps.tenant_apps.loans.models import LoanSeries

        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        workspace_defaults = self.configuration()
        licence_defaults = self.configuration(
            license=self.license, effective_until=date(2026, 9, 26)
        )
        scope = dict(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            series_id=series.pk,
        )
        for date_and_cutoff, expected in (
            (dict(as_of_date=date(2026, 9, 26)), licence_defaults),
            (dict(as_of_date=date(2026, 9, 27)), workspace_defaults),
            (
                dict(
                    as_of_date=date(2026, 9, 26),
                    recorded_before=licence_defaults.economic_policy.created_at,
                ),
                workspace_defaults,
            ),
        ):
            with self.subTest(**date_and_cutoff):
                with self.assertNumQueries(2):
                    policy = resolve_pawn_loan_economic_policy(
                        **scope, **date_and_cutoff
                    )
                with self.assertNumQueries(2):
                    rate = resolve_pawn_metal_interest_rate_policy(
                        **scope, **date_and_cutoff, metal="GOLD"
                    )
                self.assertEqual(policy, expected.economic_policy)
                self.assertEqual(rate, expected.gold_rate_policy)

    def test_same_day_revision_preserves_evidence_scope_and_atomicity(self):
        from apps.orgs.audit import AuditLog
        from apps.tenant_apps.loans.models import (
            LoanSeries,
            PawnLoanEconomicPolicy,
            PawnMetalInterestRatePolicy,
        )
        from apps.tenant_apps.loans.tests.factories import confirm_test_series_rates

        first = self.configuration()
        original = PawnLoanEconomicPolicy.objects.values().get(
            pk=first.economic_policy.pk
        )
        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        confirm_test_series_rates(
            workspace=self.tenant,
            actor=self.user,
            series=series,
            effective_from=date(2026, 9, 25),
            gold_monthly_interest_rate=Decimal("1.1"),
            silver_monthly_interest_rate=Decimal("3"),
        )
        second = self.configuration(maximum_ltv_ratio=Decimal("0.95"))
        self.assertEqual(
            [
                second.economic_policy.revision,
                second.gold_rate_policy.revision,
                second.silver_rate_policy.revision,
            ],
            [2, 2, 2],
        )
        self.assertEqual(
            PawnLoanEconomicPolicy.objects.values().get(pk=first.economic_policy.pk),
            original,
        )
        self.assertEqual(
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk,
                license_id=self.license.pk,
                as_of_date=date(2026, 9, 25),
            ),
            second.economic_policy,
        )
        for metal, rate in (("GOLD", "1.1"), ("SILVER", "3")):
            self.assertEqual(
                resolve_pawn_metal_interest_rate_policy(
                    workspace_id=self.tenant.pk,
                    license_id=self.license.pk,
                    series_id=series.pk,
                    metal=metal,
                    as_of_date=date(2026, 9, 25),
                ).monthly_interest_rate,
                Decimal(rate),
            )
        counts = (
            PawnLoanEconomicPolicy.objects.count(),
            PawnMetalInterestRatePolicy.objects.count(),
            AuditLog.objects.filter(company=self.tenant).count(),
        )
        with self.assertRaises(ValidationError):
            self.configuration(silver_monthly_interest_rate=Decimal("101"))
        self.assertEqual(
            counts,
            (
                PawnLoanEconomicPolicy.objects.count(),
                PawnMetalInterestRatePolicy.objects.count(),
                AuditLog.objects.filter(company=self.tenant).count(),
            ),
        )
        scoped = self.configuration(
            license=self.license, maximum_ltv_ratio=Decimal("0.70")
        )
        self.assertEqual(scoped.economic_policy.revision, 1)
        self.assertEqual(
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk,
                license_id=self.license.pk,
                as_of_date=date(2026, 9, 25),
            ),
            scoped.economic_policy,
        )
        earlier = self.configuration(effective_from=date(2026, 9, 24))
        self.assertEqual(
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk,
                license_id=None,
                as_of_date=date(2026, 9, 24),
            ),
            earlier.economic_policy,
        )

    def test_restricted_runtime_revisions_and_rls_boundary(self):
        from django.core.exceptions import PermissionDenied
        from django.db import connection, transaction, DatabaseError
        from apps.orgs.models import Company
        from apps.tenant_apps.loans.models import PawnLoanEconomicPolicy

        other = Company.objects.create(
            name="Other policy workspace",
            schema_name=uuid.uuid4().hex,
            owner=self.user,
            creator=self.user,
        )
        role = connection.ops.quote_name("policy_revision_" + uuid.uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
            cursor.execute(f"SET LOCAL ROLE {role}")
        try:
            self.configuration()
            revised = self.configuration(maximum_ltv_ratio=Decimal("0.95"))
            self.assertEqual(revised.economic_policy.revision, 2)
            from apps.tenant_apps.loans.services.economic_policy_reviews import (
                preview_economic_change,
                confirm_economic_change,
            )

            reviewed = dict(
                workspace=self.tenant,
                actor=self.user,
                kind="configuration",
                values=self.reviewed_values(maximum_ltv_ratio=Decimal(".7")),
            )
            _, token = preview_economic_change(**reviewed)
            self.assertFalse(
                confirm_economic_change(**reviewed, token=token, acknowledged=True)[
                    "already_saved"
                ]
            )
            with (
                self.assertRaises(DatabaseError),
                transaction.atomic(),
                connection.cursor() as cursor,
            ):
                cursor.execute(
                    "UPDATE loans_pawnloaneconomicpolicy SET workspace_id=%s WHERE id=%s",
                    [other.pk, revised.economic_policy.pk],
                )
            with self.assertRaises(DatabaseError), transaction.atomic():
                PawnLoanEconomicPolicy.objects.filter(
                    pk=revised.economic_policy.pk
                ).update(revision=1)
            with self.assertRaises(PermissionDenied):
                self.configuration(workspace=other)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")

    def test_series_rate_precedence_dates_and_atomic_pair(self):
        from apps.tenant_apps.loans.models import (
            LoanSeries,
            PawnMetalInterestRatePolicy,
        )
        from apps.tenant_apps.loans.tests.factories import confirm_test_series_rates

        series = LoanSeries.objects.create(license=self.license, name="WH", code="WH")
        other = LoanSeries.objects.create(
            license=self.license, name="Other", code="OTHER"
        )
        for metal, rate in (("GOLD", "2"), ("SILVER", "4")):
            create_pawn_metal_interest_rate_policy(
                workspace=self.tenant,
                license=self.license,
                metal=metal,
                monthly_interest_rate=Decimal(rate),
                effective_from=date(2026, 1, 1),
                actor=self.user,
            )
        policies = confirm_test_series_rates(
            workspace=self.tenant,
            series=series,
            gold_monthly_interest_rate=Decimal("1.1"),
            silver_monthly_interest_rate=Decimal("3"),
            effective_from=date(2026, 9, 25),
            actor=self.user,
        )
        for metal, expected, default in (("GOLD", "1.1", "2"), ("SILVER", "3", "4")):

            def resolve(series_id, day):
                return resolve_pawn_metal_interest_rate_policy(
                    workspace_id=self.tenant.pk,
                    license_id=self.license.pk,
                    series_id=series_id,
                    metal=metal,
                    as_of_date=day,
                )

            self.assertEqual(
                resolve(series.pk, date(2026, 9, 25)).monthly_interest_rate,
                Decimal(expected),
            )
            self.assertEqual(
                resolve(series.pk, date(2026, 9, 24)).monthly_interest_rate,
                Decimal(default),
            )
            self.assertEqual(
                resolve(other.pk, date(2026, 9, 25)).monthly_interest_rate,
                Decimal(default),
            )
            self.assertEqual(
                resolve(None, date(2026, 9, 25)).monthly_interest_rate, Decimal(default)
            )
        with self.assertRaises(ValidationError):
            confirm_test_series_rates(
                workspace=self.tenant,
                series=series,
                gold_monthly_interest_rate=Decimal("1.2"),
                silver_monthly_interest_rate=Decimal("101"),
                effective_from=date(2026, 9, 26),
                actor=self.user,
            )
        self.assertFalse(
            PawnMetalInterestRatePolicy.objects.filter(
                series=series, effective_from=date(2026, 9, 26)
            ).exists()
        )
        with self.assertRaises(PawnEconomicPolicyError):
            resolve_pawn_metal_interest_rate_policy(
                workspace_id=self.tenant.pk,
                license_id=None,
                series_id=series.pk,
                metal="GOLD",
                as_of_date=date(2026, 9, 25),
            )
        with self.assertRaises(ValidationError):
            create_pawn_metal_interest_rate_policy(
                workspace=self.tenant,
                series=series,
                metal="GOLD",
                monthly_interest_rate=1,
                effective_from=date(2026, 9, 27),
                actor=self.user,
            )

    test_schema_name = f"loans_economics_{uuid.uuid4().hex[:8]}"
    test_domain = f"{test_schema_name}.test.com"

    @classmethod
    def get_test_schema_name(cls):
        return cls.test_schema_name

    @classmethod
    def get_test_tenant_domain(cls):
        return cls.test_domain

    @classmethod
    def setup_tenant(cls, tenant):
        User = get_user_model()
        owner, _ = User.objects.get_or_create(
            username="loans-economics-owner",
            defaults={"email": "loans-economics-owner@example.com"},
        )
        tenant.name = f"Loans Economics {uuid.uuid4().hex[:8]}"
        tenant.owner = owner
        tenant.creator = owner

    def setUp(self):
        super().setUp()
        self.user = get_user_model().objects.create_user(
            username=f"economics-user-{uuid.uuid4().hex[:8]}",
            email=f"economics-user-{uuid.uuid4().hex[:8]}@example.com",
        )
        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.get_or_create(
            user=self.user, company=self.tenant, defaults={"role": role}
        )
        self.license = create_license(
            workspace=self.tenant,
            name="Pawn Broker License",
            license_number="PBL-ECO",
            issued_on=date(2026, 1, 1),
            expires_on=date(2028, 1, 1),
            actor=self.user,
        )

    def test_license_economic_policy_overrides_workspace_default(self):
        workspace_policy = create_pawn_loan_economic_policy(
            workspace=self.tenant,
            valuation_method=ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL,
            maximum_ltv_ratio=Decimal("0.80"),
            effective_from=date(2026, 1, 1),
            actor=self.user,
        )
        license_policy = create_pawn_loan_economic_policy(
            workspace=self.tenant,
            license=self.license,
            valuation_method=ValuationMethod.LATEST_APPRAISAL,
            maximum_ltv_ratio=Decimal("0.75"),
            advance_interest_periods=2,
            interest_method=InterestMethod.COMPOUND,
            partial_month_method=PartialMonthMethod.SLAB,
            partial_month_cutoff_days=15,
            partial_month_lower_fraction=Decimal("0.5"),
            capitalization_interval_periods=12,
            currency_quantum=Decimal("0.01"),
            effective_from=date(2026, 6, 1),
            actor=self.user,
        )

        resolved = resolve_pawn_loan_economic_policy(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            as_of_date=date(2026, 8, 1),
        )
        fallback = resolve_pawn_loan_economic_policy(
            workspace_id=self.tenant.pk,
            license_id=None,
            as_of_date=date(2026, 8, 1),
        )

        self.assertEqual(resolved, license_policy)
        self.assertEqual(resolved.interest_method, InterestMethod.COMPOUND.value)
        self.assertEqual(resolved.partial_month_method, PartialMonthMethod.SLAB.value)
        self.assertEqual(fallback, workspace_policy)

    def test_complete_configuration_creates_policy_and_both_rates(self):
        configuration = create_pawn_economic_configuration(
            workspace=self.tenant,
            license=self.license,
            valuation_method=ValuationMethod.LATEST_APPRAISAL,
            maximum_ltv_ratio=Decimal("0.75"),
            gold_monthly_interest_rate=Decimal("2.00"),
            silver_monthly_interest_rate=Decimal("4.00"),
            effective_from=date(2026, 8, 1),
            actor=self.user,
        )

        self.assertEqual(configuration.economic_policy.license, self.license)
        self.assertEqual(
            configuration.gold_rate_policy.metal, CollateralMetal.GOLD.value
        )
        self.assertEqual(
            configuration.silver_rate_policy.metal, CollateralMetal.SILVER.value
        )
        self.assertEqual(
            configuration.gold_rate_policy.effective_from, date(2026, 8, 1)
        )
        self.assertEqual(configuration.silver_rate_policy.created_by, self.user)

    def test_complete_configuration_rolls_back_when_second_rate_is_invalid(self):
        with self.assertRaises(ValidationError):
            create_pawn_economic_configuration(
                workspace=self.tenant,
                valuation_method=ValuationMethod.LATEST_APPRAISAL,
                maximum_ltv_ratio=Decimal("0.75"),
                gold_monthly_interest_rate=Decimal("2.00"),
                silver_monthly_interest_rate=Decimal("101.00"),
                effective_from=date(2026, 8, 1),
                actor=self.user,
            )

        self.assertFalse(
            self.tenant.pawn_loan_economic_policies.filter(
                effective_from=date(2026, 8, 1)
            ).exists()
        )
        self.assertFalse(
            self.tenant.pawn_metal_interest_rate_policies.filter(
                effective_from=date(2026, 8, 1)
            ).exists()
        )

    def test_rate_resolution_is_effective_dated_and_falls_back_to_workspace(self):
        old_rate = create_pawn_metal_interest_rate_policy(
            workspace=self.tenant,
            metal=CollateralMetal.GOLD,
            monthly_interest_rate=Decimal("2"),
            effective_from=date(2026, 1, 1),
            effective_until=date(2026, 6, 30),
            actor=self.user,
        )
        current_rate = create_pawn_metal_interest_rate_policy(
            workspace=self.tenant,
            metal=CollateralMetal.GOLD,
            monthly_interest_rate=Decimal("2.5"),
            effective_from=date(2026, 7, 1),
            actor=self.user,
        )
        override = create_pawn_metal_interest_rate_policy(
            workspace=self.tenant,
            license=self.license,
            metal=CollateralMetal.GOLD,
            monthly_interest_rate=Decimal("1.75"),
            effective_from=date(2026, 8, 1),
            actor=self.user,
        )

        june = resolve_pawn_metal_interest_rate_policy(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            metal=CollateralMetal.GOLD,
            as_of_date=date(2026, 6, 15),
        )
        july = resolve_pawn_metal_interest_rate_policy(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            metal=CollateralMetal.GOLD,
            as_of_date=date(2026, 7, 15),
        )
        august = resolve_pawn_metal_interest_rate_policy(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            metal=CollateralMetal.GOLD,
            as_of_date=date(2026, 8, 15),
        )

        self.assertEqual(june, old_rate)
        self.assertEqual(july, current_rate)
        self.assertEqual(august, override)

    def test_fee_resolution_merges_workspace_defaults_with_license_overrides(self):
        processing_fee = create_pawn_loan_fee_policy(
            workspace=self.tenant,
            code="PROCESSING",
            name="Processing fee",
            calculation_type=FeeCalculationType.FIXED,
            value=Decimal("100"),
            effective_from=date(2026, 7, 15),
            actor=self.user,
        )
        document_fee = create_pawn_loan_fee_policy(
            workspace=self.tenant,
            code="DOCUMENT",
            name="Document fee",
            calculation_type=FeeCalculationType.FIXED,
            value=Decimal("25"),
            effective_from=date(2026, 1, 1),
            actor=self.user,
        )
        override = create_pawn_loan_fee_policy(
            workspace=self.tenant,
            license=self.license,
            code="processing",
            name="License processing fee",
            calculation_type=FeeCalculationType.PERCENTAGE,
            value=Decimal("1.5"),
            effective_from=date(2026, 7, 1),
            effective_until=date(2026, 8, 1),
            actor=self.user,
        )

        for date_and_cutoff, selected in (
            (dict(as_of_date=date(2026, 8, 1)), override),
            (dict(as_of_date=date(2026, 8, 2)), processing_fee),
            (
                dict(as_of_date=date(2026, 8, 1), recorded_before=override.created_at),
                processing_fee,
            ),
        ):
            with self.subTest(**date_and_cutoff), self.assertNumQueries(2):
                policies = resolve_pawn_loan_fee_policies(
                    workspace_id=self.tenant.pk,
                    license_id=self.license.pk,
                    **date_and_cutoff,
                )
                self.assertEqual(policies, (document_fee, selected))

    def test_missing_rate_fails_explicitly(self):
        with self.assertRaisesRegex(
            PawnEconomicPolicyError, "Silver monthly interest rate"
        ):
            resolve_pawn_metal_interest_rate_policy(
                workspace_id=self.tenant.pk,
                license_id=self.license.pk,
                metal=CollateralMetal.SILVER,
                as_of_date=date(2026, 8, 1),
            )

    def test_invalid_percentage_fee_is_rejected(self):
        with self.assertRaises(ValidationError):
            create_pawn_loan_fee_policy(
                workspace=self.tenant,
                code="BAD",
                name="Invalid fee",
                calculation_type=FeeCalculationType.PERCENTAGE,
                value=Decimal("100.01"),
                effective_from=date(2026, 1, 1),
                actor=self.user,
            )

    def test_active_tenant_boundary_is_required(self):
        with self.assertRaisesRegex(PawnEconomicPolicyError, "active workspace"):
            resolve_pawn_loan_economic_policy(
                workspace_id=self.tenant.pk + 1000,
                license_id=None,
                as_of_date=date(2026, 8, 1),
            )
