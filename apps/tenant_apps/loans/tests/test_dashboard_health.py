import uuid
from datetime import timedelta
from decimal import Decimal

from django.db import connection
from django.test import TestCase
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.dashboard_health import (
    get_dashboard_health_summary,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT
from apps.tenant_apps.loans.tests import test_dashboard_batch as fixtures


class DashboardHealthTests(TestCase):
    setUp = fixtures.DashboardBatchTests.setUp
    loan = fixtures.DashboardBatchTests.loan

    def test_paid_records_stay_visible_outside_assessment_denominator(self):
        from apps.tenant_apps.loans.models import PawnLoanCurrentBalance
        from apps.tenant_apps.loans.selectors.dashboard_health import (
            get_dashboard_risk_context,
        )

        with workspace_context(self.workspace.pk):
            for amount in (0, 500):
                PawnLoanCurrentBalance.objects.create(
                    workspace=self.workspace,
                    loan=self.loan(self.workspace),
                    source="CURRENT_STATE",
                    principal_outstanding=amount,
                    interest_outstanding=0,
                    fees_outstanding=0,
                    position_date=timezone.localdate(),
                    source_fingerprint="a" * 64,
                    interest_review_required=False,
                )
            context = get_dashboard_risk_context(
                workspace=self.workspace, work="assessment"
            )
            health = context["dashboard_health"]
            self.assertEqual(health["active_records"], 2)
            self.assertEqual(health["settled_count"], 1)
            self.assertEqual(health["open_debt_count"], 1)
            self.assertEqual(health["financial_count"], 0)
            self.assertEqual(health["unassessed_financial"], 1)
            self.assertEqual(context["risk_page"].paginator.count, 1)

    def snapshot(self, workspace=None, *, collateral="800", shortfall="300", **changes):
        workspace = workspace or self.workspace
        loan = self.loan(workspace)
        values = dict(
            workspace=workspace,
            loan=loan,
            as_of_date=timezone.localdate(),
            status="CURRENT",
            assessed_at=timezone.now(),
            assessment_fingerprint=uuid.uuid4().hex,
            exposure=Decimal("1100"),
            collateral_value=Decimal(collateral),
            ltv_ratio=Decimal("1.375"),
            source_provenance={
                "calculation_contract": SNAPSHOT_CONTRACT,
                "financial": {
                    "projected_interest": "100.00",
                    "recorded_total_due": "1000.00",
                    "integrity_findings": [],
                },
                "coverage": {
                    "exposure": "1100",
                    "shortfall": shortfall,
                    "blockers": [],
                    "status": "BREACH",
                },
            },
        )
        values.update(changes)
        return LoanRiskSnapshot.objects.create(**values)

    def summary(self):
        return get_dashboard_health_summary(workspace=self.workspace)

    def test_monitoring_guide_link_follows_health_management_visibility(self):
        with workspace_context(self.workspace.pk):
            health = self.summary()
        url = reverse(
            "workspace_loans:pawn_risk_guide",
            kwargs={"workspace_slug": self.workspace.slug},
        )
        context = dict(
            workspace=self.workspace,
            business_overview={"health": health},
            can_manage_health=True,
        )
        html = render_to_string("company/_financial_health.html", context)
        self.assertIn(url, html)
        self.assertIn("Loan monitoring guide", html)
        context["can_manage_health"] = False
        self.assertNotIn(
            url, render_to_string("company/_financial_health.html", context)
        )

    def test_empty_then_many_loans_use_one_query_without_netting_shortfalls(self):
        with workspace_context(self.workspace.pk):
            with self.assertNumQueries(1):
                empty = self.summary()
            self.assertTrue(empty["financial_complete"])
            self.assertEqual(empty["economic_exposure"], 0)
            self.snapshot()
            with self.assertNumQueries(1):
                single = self.summary()
            self.assertEqual(single["projected_interest"], Decimal("100"))
            for _ in range(10):
                self.snapshot(collateral="2000", shortfall="0")
            with self.assertNumQueries(1):
                result = self.summary()
            self.assertEqual(result["economic_exposure"], Decimal("12100"))
            self.assertEqual(result["collateral_value"], Decimal("20800"))
            self.assertEqual(result["full_shortfall"], Decimal("300"))
            self.assertEqual(result["undercovered_count"], 1)

    def test_incomplete_assessments_exclude_closed_and_label_available_totals(self):
        with workspace_context(self.workspace.pk):
            self.snapshot()
            closed = self.snapshot()
            closed.loan.state = "CLOSED"
            closed.loan.save(update_fields=["state"])
            self.loan(self.workspace)
            for changes in (
                {"status": "STALE"},
                {"status": "ERROR"},
                {"as_of_date": timezone.localdate() - timedelta(days=1)},
                {"as_of_date": timezone.localdate() + timedelta(days=1)},
                {
                    "source_provenance": {
                        "calculation_contract": "LOAN_RISK_SNAPSHOT_V2"
                    }
                },
            ):
                self.snapshot(**changes)
            result = self.summary()
            self.assertEqual(result["loan_count"], 7)
            self.assertEqual(result["current_count"], 1)
            self.assertEqual(result["stale_count"], 4)
            self.assertEqual(result["error_count"], 1)
            self.assertEqual(result["unassessed_count"], 1)
            self.assertEqual(result["undercovered_count"], 1)
            self.assertFalse(result["financial_complete"])
            self.assertFalse(result["coverage_complete"])
            self.assertEqual(result["economic_exposure"], Decimal("1100"))
            self.assertEqual(result["projected_interest"], Decimal("100"))
            self.assertEqual(result["collateral_value"], Decimal("800"))
            self.assertEqual(result["full_shortfall"], Decimal("300"))

    def test_unknown_coverage_keeps_valid_financial_totals(self):
        with workspace_context(self.workspace.pk):
            snapshot = self.snapshot(ltv_ratio=None, shortfall=None)
            snapshot.source_provenance["coverage"].update(
                blockers=["STALE_RATE"], status="UNKNOWN"
            )
            snapshot.save(update_fields=["source_provenance"])
            result = self.summary()
            self.assertEqual(result["economic_exposure"], Decimal("1100"))
            self.assertEqual(result["projected_interest"], Decimal("100"))
            self.assertEqual(result["unknown_coverage_count"], 1)
            self.assertIsNone(result["collateral_value"])

    def test_freshness_capture_assumption_and_inconsistent_money_are_independent(self):
        from apps.tenant_apps.loans.selectors.risk_portfolio import (
            get_risk_portfolio_summary,
        )

        with workspace_context(self.workspace.pk):
            good = self.snapshot(overdue=Decimal("0"))
            good.source_provenance["financial"]["calculation_status"] = "SUPPORTED"
            good.source_provenance["transactions"] = dict(
                complete=True, capture_basis="SYSTEM_CAPTURE_ASSUMPTION"
            )
            good.save(update_fields=["source_provenance"])
            bad = self.snapshot(overdue=Decimal("0"))
            bad.source_provenance["financial"].update(
                calculation_status="INCONSISTENT",
                integrity_findings=["Schedule mismatch"],
            )
            bad.source_provenance["transactions"] = dict(
                complete=False, capture_basis="BOOK_REVIEW"
            )
            bad.save(update_fields=["source_provenance"])
            health = self.summary()
            portfolio = get_risk_portfolio_summary()
            self.assertEqual(health["current_count"], 2)
            self.assertEqual(health["financial_count"], 1)
            self.assertEqual(health["assumed_capture_count"], 1)
            self.assertEqual(health["provisional_count"], 1)
            self.assertFalse(health["financial_complete"])
            self.assertEqual(portfolio.current_count, 2)
            self.assertEqual(portfolio.inconsistent_calculation_count, 1)
            self.assertEqual(portfolio.assumed_capture_count, 1)
            self.assertEqual(portfolio.total_exposure, good.exposure)
            self.assertEqual(portfolio.unavailable_count, 1)
            self.assertFalse(portfolio.totals_complete)

    def test_missing_malformed_or_inconsistent_financial_evidence_is_unavailable(self):
        with workspace_context(self.workspace.pk):
            snapshot = self.snapshot()
            for value in (None, "NaN", "Infinity", "bad", "-1", "9" * 80, "99", {}, []):
                with self.subTest(value=value):
                    snapshot.source_provenance["financial"]["projected_interest"] = (
                        value
                    )
                    snapshot.save(update_fields=["source_provenance"])
                    result = self.summary()
                    self.assertIsNone(result["economic_exposure"])
                    self.assertEqual(result["financial_count"], 0)
            snapshot.source_provenance["financial"].update(
                projected_interest="100", integrity_findings=["Schedule mismatch"]
            )
            snapshot.save(update_fields=["source_provenance"])
            self.assertIsNone(self.summary()["economic_exposure"])
            del snapshot.source_provenance["financial"]
            snapshot.save(update_fields=["source_provenance"])
            self.assertIsNone(self.summary()["economic_exposure"])

    def test_malformed_coverage_is_unknown_without_hiding_financial_totals(self):
        with workspace_context(self.workspace.pk):
            snapshot = self.snapshot()
            for value in (None, "NaN", "bad", "-3", "9" * 80):
                snapshot.source_provenance["coverage"]["shortfall"] = value
                snapshot.save(update_fields=["source_provenance"])
                result = self.summary()
                self.assertEqual(result["economic_exposure"], Decimal("1100"))
                self.assertIsNone(result["full_shortfall"])

    def test_workspace_boundary_under_restricted_role(self):
        with self.assertNumQueries(0), self.assertRaises(ValueError):
            self.summary()
        other = Company.objects.create(
            name="Other health",
            schema_name="health-other",
            owner=self.owner,
            creator=self.owner,
        )
        with workspace_context(other.pk):
            self.snapshot(other, collateral="99999", shortfall="0")
        with workspace_context(self.workspace.pk):
            self.snapshot()
            with self.assertNumQueries(0), self.assertRaises(ValueError):
                get_dashboard_health_summary(workspace=other)
            role = connection.ops.quote_name("health_read_" + uuid.uuid4().hex)
            with connection.cursor() as cursor:
                cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
                cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
                cursor.execute(f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {role}")
                cursor.execute(f"SET LOCAL ROLE {role}")
            try:
                result = self.summary()
                self.assertEqual(result["loan_count"], 1)
                self.assertEqual(result["collateral_value"], Decimal("800"))
            finally:
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")

    def test_grouped_flags_preserve_independent_review_and_transaction_counts(self):
        with workspace_context(self.workspace.pk):
            for complete, capture, status in (
                (True, "BOOK_REVIEW", "CURRENT"),
                (False, "SYSTEM_CAPTURE_ASSUMPTION", "CURRENT"),
                (True, "SYSTEM_CAPTURE_ASSUMPTION", "STALE"),
            ):
                snapshot = self.snapshot(status=status)
                snapshot.source_provenance["transactions"] = dict(
                    complete=complete,
                    capture_basis=capture,
                    book_review=dict(complete=True, status="CONFIRMED"),
                )
                snapshot.save(update_fields=["source_provenance"])
            with self.assertNumQueries(1):
                result = self.summary()
            self.assertEqual(result["loan_count"], 3)
            self.assertEqual(result["current_count"], 2)
            self.assertEqual(result["transaction_count"], 1)
            self.assertEqual(result["book_reviewed_count"], 2)
            self.assertEqual(result["provisional_count"], 1)
            self.assertEqual(result["assumed_capture_count"], 1)
            self.assertEqual(result["financial_count"], 2)
            self.assertEqual(result["coverage_count"], 2)
            self.assertEqual(result["economic_exposure"], Decimal("2200"))
            self.assertEqual(result["full_shortfall"], Decimal("600"))
            self.assertFalse(result["financial_complete"])

    def test_missing_json_keys_keep_the_canonical_negated_coverage_predicate(self):
        from django.db.models import Count, Q
        from apps.tenant_apps.loans.selectors.assessment_evidence import (
            with_assessment_amounts,
            usable_coverage_assessment,
        )
        from apps.tenant_apps.loans.selectors.risk_portfolio import _active_portfolio

        with workspace_context(self.workspace.pk):
            for evidence in (
                {},
                {"financial": None},
                {"coverage": None},
                {"financial": {"integrity_findings": None}},
            ):
                self.snapshot(
                    source_provenance={
                        "calculation_contract": SNAPSHOT_CONTRACT,
                        **evidence,
                    }
                )
            expected = with_assessment_amounts(
                _active_portfolio(timezone.localdate())
            ).aggregate(
                unknown=Count(
                    "pk",
                    filter=Q(assessment_status="CURRENT")
                    & ~usable_coverage_assessment(),
                )
            )
            self.assertEqual(
                self.summary()["unknown_coverage_count"], expected["unknown"]
            )
