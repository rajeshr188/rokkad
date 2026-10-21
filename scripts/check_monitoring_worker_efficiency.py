"""Bounded fictional selection measurement, never a capacity acceptance run.

python manage.py test scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_claim \
    --settings django_project.settings.test --keepdb
"""

import json
from statistics import median
from time import perf_counter
from unittest.mock import patch

from django.db import connection
from django.test import TransactionTestCase
from django.test.utils import CaptureQueriesContext

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import PawnLoan, LoanRiskSnapshot
from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT
from apps.tenant_apps.loans.services import risk_snapshots
from apps.tenant_apps.loans.services.risk_scheduling import (
    invalidate_risk_snapshots,
    next_midnight,
    scheduled_loan_ids,
)
from apps.tenant_apps.loans.tests import test_monitoring_operations as fixtures


class WorkerEfficiency(TransactionTestCase):
    setUp = fixtures.MonitoringOperationsTests.setUp
    drop_role = fixtures.MonitoringOperationsTests.drop_role
    restrict = fixtures.MonitoringOperationsTests.restrict
    add_invalidation_rows = fixtures.MonitoringOperationsTests.add_invalidation_rows

    def test_due_work(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            metadata = self.add_invalidation_rows(
                1000,
                source_provenance={"calculation_contract": SNAPSHOT_CONTRACT},
                refresh_due_at=next_midnight(self.today),
            )
            LoanRiskSnapshot.objects.filter(
                loan_id__in=[row.pk for row in metadata[:10]]
            ).update(status="ERROR", failure_count=3)
            invalidate_risk_snapshots(
                LoanRiskSnapshot.objects.filter(pk=snapshot.pk),
                message="Fictional due target",
            )
            # Refresh statistics for the fictional cohort as the test owner,
            # then restore the restricted role before any measured selection.
            with connection.cursor() as cursor:
                cursor.execute("SET LOCAL ROLE NONE")
                cursor.execute("ANALYZE loans_loanrisksnapshot, loans_pawnloan")
            self.restrict()
            samples = []
            for _ in range(5):
                with CaptureQueriesContext(connection) as queries:
                    started = perf_counter()
                    ids = scheduled_loan_ids(
                        workspace_id=self.tenant.pk,
                        as_of_date=self.today,
                        batch_size=10,
                    )
                    samples.append((perf_counter() - started) * 1000)
                self.assertEqual(ids, (self.loan.pk,))
                self.assertEqual(len(queries), 2)
            plans = []
            for row in queries:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + row["sql"]
                    )
                    plan = cursor.fetchone()[0][0]
                nodes = []

                def collect(node):
                    if (
                        node.get("Relation Name") == LoanRiskSnapshot._meta.db_table
                        or node.get("Index Name") == "loans_risk_due_idx"
                    ):
                        nodes.append(
                            {
                                key: node.get(key)
                                for key in (
                                    "Node Type",
                                    "Index Name",
                                    "Actual Rows",
                                    "Actual Loops",
                                    "Rows Removed by Filter",
                                )
                            }
                        )
                    for child in node.get("Plans", []):
                        collect(child)

                collect(plan["Plan"])
                plans.append(
                    dict(
                        seconds=round(plan["Execution Time"] / 1000, 6),
                        snapshot_scans=nodes,
                    )
                )
            self.assertTrue(
                any(
                    node.get("Index Name") == "loans_risk_due_idx"
                    for node in plans[-1]["snapshot_scans"]
                )
            )
            print(
                "WORKER_MEASUREMENT "
                + json.dumps(
                    dict(
                        case="scheduled_due_selection",
                        metadata_rows=1000,
                        deferred_errors=10,
                        selected=1,
                        queries=2,
                        samples=5,
                        median_ms=round(median(samples), 3),
                        plans=plans,
                    )
                ),
                flush=True,
            )

    def test_claim(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            self.add_invalidation_rows(1000)
            # Metadata-only fixture rows test selection cost. They are never
            # assessed or presented as admitted financial positions.
            LoanRiskSnapshot.objects.exclude(loan=self.loan).update(
                source_provenance={"calculation_contract": SNAPSHOT_CONTRACT}
            )
            LoanRiskSnapshot.objects.filter(loan=self.loan).update(status="STALE")
            samples = []
            for _ in range(5):
                with (
                    CaptureQueriesContext(connection) as queries,
                    patch.object(
                        risk_snapshots, "refresh_loan_risk_snapshot"
                    ) as refresh,
                ):
                    started = perf_counter()
                    result = risk_snapshots.reassess_pawn_loans_batch(
                        workspace_id=self.tenant.pk,
                        as_of_date=self.today,
                        batch_size=1,
                        loan_ids=(self.loan.pk,),
                    )
                    samples.append((perf_counter() - started) * 1000)
                refresh.assert_called_once_with(self.loan.pk, as_of_date=self.today)
                self.assertEqual(result, {"selected": 1, "current": 1, "errors": []})
            claim_sql = next(
                row["sql"] for row in queries if "SKIP LOCKED" in row["sql"]
            )
            with connection.cursor() as cursor:
                cursor.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + claim_sql)
                explain = cursor.fetchone()[0][0]
            scans = []

            def collect(node):
                if node.get("Relation Name") == LoanRiskSnapshot._meta.db_table:
                    scans.append(
                        {
                            key: node.get(key)
                            for key in (
                                "Node Type",
                                "Index Name",
                                "Actual Rows",
                                "Actual Loops",
                                "Rows Removed by Filter",
                                "Shared Hit Blocks",
                            )
                        }
                    )
                for child in node.get("Plans", []):
                    collect(child)

            collect(explain["Plan"])
            print(
                "WORKER_MEASUREMENT "
                + json.dumps(
                    dict(
                        current_metadata_rows=1000,
                        claim_samples=5,
                        claim_median_ms=round(median(samples), 3),
                        plan_execution_ms=explain["Execution Time"],
                        snapshot_scans=scans,
                    )
                ),
                flush=True,
            )
