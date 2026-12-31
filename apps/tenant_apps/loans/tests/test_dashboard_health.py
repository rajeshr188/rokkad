import uuid
from decimal import Decimal

from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.dashboard_health import (
    get_dashboard_health_summary,
)
from apps.tenant_apps.loans.tests.legacy_assessments.risk_portfolio import (
    SNAPSHOT_CONTRACT,
)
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

    def test_old_snapshots_are_ignored_even_if_marked_current(self):
        with workspace_context(self.workspace.pk):
            snapshot = self.snapshot()
            first = self.summary()
            snapshot.exposure = Decimal("9900")
            snapshot.status = "STALE"
            snapshot.save(update_fields=["exposure", "status"])
            self.assertEqual(first, self.summary())
            self.assertIsNone(first["collateral_value"])

    def test_no_worker_commands_or_admin_routes(self):
        from django.core.management import get_commands
        from django.urls import NoReverseMatch

        for command in ("monitoring_status", "reassess_pawn_loans"):
            self.assertNotIn(command, get_commands())
        for name in (
            "pawn_risk_guide",
            "pawn_risk_portfolio",
            "pawn_risk_refresh_batch",
        ):
            with self.assertRaises(NoReverseMatch):
                reverse(
                    "workspace_loans:" + name,
                    kwargs={"workspace_slug": self.workspace.slug},
                )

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
                self.assertIsNone(result["collateral_value"])
            finally:
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")
