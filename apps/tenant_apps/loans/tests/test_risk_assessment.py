from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from django.test import SimpleTestCase
from apps.tenant_apps.loans.domain.risk import RiskPolicy, assess_pawn_loan_risk
from apps.tenant_apps.loans.selectors.risk import get_pawn_loan_risk_assessment


class RiskAssessmentTests(SimpleTestCase):
    policy = RiskPolicy(
        "policy-v1", 30, 1, 90, Decimal("0.70"), Decimal("0.75"), Decimal("0.90")
    )

    def assess(self, **overrides):
        values = dict(
            as_of_date=date(2026, 8, 11),
            maturity_date=date(2026, 9, 10),
            days_past_due=0,
            ltv_ratio=Decimal("0.60"),
            policy=self.policy,
        )
        values.update(overrides)
        return assess_pawn_loan_risk(**values)

    def test_thresholds_are_explainable_and_composable(self):
        result = self.assess(
            days_past_due=90,
            ltv_ratio=Decimal("0.91"),
            overdue_interpretation_variance=True,
        )
        self.assertEqual(result.performance_class, "SUBSTANDARD")
        self.assertEqual(result.severity, "CRITICAL")
        self.assertIn("DPD_SUBSTANDARD", result.flags)
        self.assertIn("LTV_CRITICAL", result.flags)
        self.assertIn("OVERDUE_INTERPRETATION_VARIANCE", result.flags)
        self.assertEqual(len(result.flags), len(result.explanations))

    def test_missing_valuation_is_not_healthy(self):
        result = self.assess(ltv_ratio=None, valuation_blockers=("STALE_RATE",))
        self.assertIn("VALUATION_UNKNOWN", result.flags)
        self.assertEqual(result.severity, "HIGH")
        self.assertIn("VALUATION_UNKNOWN", self.assess(ltv_ratio=None).flags)

    def test_display_rounding_does_not_change_the_actual_ltv_threshold(self):
        below = self.assess(ltv_ratio=Decimal("0.899999"))
        self.assertIn("Monitoring LTV 90.00% triggered ltv breach.", below.explanations)
        self.assertIn("LTV_BREACH", below.flags)
        self.assertNotIn("LTV_CRITICAL", below.flags)
        at_limit = self.assess(ltv_ratio=Decimal("0.90"))
        self.assertIn("LTV_CRITICAL", at_limit.flags)
        self.assertNotEqual(below.fingerprint, at_limit.fingerprint)

    def test_cure_and_fingerprint_are_deterministic(self):
        first = self.assess(
            days_past_due=0, ltv_ratio=Decimal("0.60"), maturity_date=date(2027, 8, 11)
        )
        second = self.assess(
            days_past_due=0, ltv_ratio=Decimal("0.60"), maturity_date=date(2027, 8, 11)
        )
        self.assertEqual(first.flags, ())
        self.assertEqual(first.severity, "LOW")
        self.assertEqual(first.fingerprint, second.fingerprint)

    def test_maturity_and_ltv_edges(self):
        self.assertIn("MATURITY_APPROACHING", self.assess().flags)
        self.assertIn("LTV_WARNING", self.assess(ltv_ratio=Decimal("0.70")).flags)
        self.assertNotIn("LTV_BREACH", self.assess(ltv_ratio=Decimal("0.75")).flags)
        self.assertIn("LTV_BREACH", self.assess(ltv_ratio=Decimal("0.750001")).flags)

    @patch("apps.tenant_apps.loans.selectors.risk.get_pawn_loan_collateral_valuation")
    @patch("apps.tenant_apps.loans.selectors.risk.resolve_monitoring_policy")
    @patch("apps.tenant_apps.loans.selectors.risk.get_current_loan_position")
    @patch(
        "apps.tenant_apps.loans.selectors.risk.current_tenant_workspace_id",
        return_value=7,
    )
    def test_selector_uses_schedule_maturity_not_nonexistent_loan_field(
        self,
        _workspace,
        get_position,
        resolve_policy,
        collateral,
    ):
        loan = SimpleNamespace(
            pk=11,
            license_id=3,
            policy_snapshot_id=None,
            _prefetched_objects_cache={"transaction_reviews": (), "loan_events": ()},
        )
        inputs = SimpleNamespace(
            loan=loan,
            schedule=SimpleNamespace(maturity_date=date(2026, 12, 31)),
            transaction_coverage=SimpleNamespace(complete=True),
        )
        get_position.return_value = SimpleNamespace(
            require=lambda loan_id, as_of_date: None,
            as_of_date=date(2026, 8, 12),
            workspace_id=7,
            loan=loan,
            financial_inputs=inputs,
            exposure=SimpleNamespace(integrity_findings=()),
            delinquency=SimpleNamespace(
                assessment=SimpleNamespace(days_past_due=0),
                overdue_variance=False,
            ),
            maturity_date=date(2026, 12, 31),
        )
        resolve_policy.return_value = SimpleNamespace(
            pk=2,
            workspace_id=7,
            license_id=3,
            version=1,
            compliance_profile="pilot",
            maturity_warning_days=30,
            dpd_watch_threshold=1,
            dpd_substandard_threshold=90,
            ltv_warning_ratio=Decimal("0.70"),
            ltv_breach_ratio=Decimal("0.80"),
            ltv_critical_ratio=Decimal("0.90"),
        )
        collateral.return_value = SimpleNamespace(
            loan_id=11,
            as_of_date=date(2026, 8, 12),
            ltv=SimpleNamespace(ltv_ratio=Decimal("0.60"), blockers=()),
        )

        result = get_pawn_loan_risk_assessment(11, as_of_date=date(2026, 8, 12))

        self.assertEqual(result.days_to_maturity, 141)
        from apps.tenant_apps.loans.selectors.risk import LoanRiskAssessmentError

        for workspace, licence in ((8, 3), (7, 4)):
            with self.subTest(workspace=workspace, licence=licence):
                resolve_policy.return_value.workspace_id = workspace
                resolve_policy.return_value.license_id = licence
                with self.assertRaises(LoanRiskAssessmentError):
                    get_pawn_loan_risk_assessment(11, as_of_date=date(2026, 8, 12))
