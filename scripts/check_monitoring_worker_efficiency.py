"""Bounded fictional selection measurement, never a capacity acceptance run.

python manage.py test scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_claim \
    --settings django_project.settings.test --keepdb
"""

import json
from itertools import batched
from statistics import median
from time import perf_counter
from unittest.mock import patch

from django.db import connection
from django.test import TransactionTestCase
from django.test.utils import CaptureQueriesContext

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    PawnLoan,
    PawnCollateralItem,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.live_risk import live_risk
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

    def test_rollover(self):
        """Compare forecast and actual V14 transitions. Never change the worker."""
        from datetime import timedelta

        from django.utils import timezone
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )
        from apps.tenant_apps.loans.models import LoanRiskEvent, LoanRiskAlert
        from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
        from apps.tenant_apps.rates.models import Rate

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        workspace = self.tenant.pk

        def drain(expected):
            total = 0
            started = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                for _ in range(expected // 10 + 2):
                    check = reassess_pawn_loans_pass(
                        workspace_id=workspace,
                        as_of_date=timezone.localdate(),
                        batch_size=10,
                        reconcile=total == 0,
                    )
                    self.assertFalse(check["errors"])
                    self.assertLessEqual(check["selected"], 10)
                    if not check["selected"]:
                        break
                    total += check["current"]
            self.assertEqual(total, expected)
            return dict(
                refreshed=total,
                seconds=round(perf_counter() - started, 3),
                queries=len(queries),
            )

        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
        try:
            with workspace_context(workspace):
                ids = [
                    fixtures.MonitoringOperationsTests.current_monitoring_loan(
                        self, f"QUIET-{index}"
                    ).pk
                    for index in range(32)
                ]
                Rate.objects.create(
                    rate_source=self.source, buying_rate=3000, selling_rate=3200
                )
            first = drain(33)
            start = perf_counter()
            with CaptureQueriesContext(connection) as checks:
                forecast = compare_live(workspace)
            diagnostic = dict(
                seconds=round(perf_counter() - start, 3), queries=len(checks)
            )
            self.assertEqual(forecast["matched"], 32, forecast)
            self.assertEqual(forecast["quiet_at_midnight"], 32, forecast)
            self.assertEqual(forecast["historical"], 1)
            with workspace_context(workspace):
                events = LoanRiskEvent.objects.filter(loan_id__in=ids)
                alerts = LoanRiskAlert.objects.filter(loan_id__in=ids, status="OPEN")
                original = events.count()
                self.assertEqual(original, 32)
            midnight = next_midnight(self.today)
            with patch("django.utils.timezone.now", return_value=midnight):
                rollover = drain(33)
                with workspace_context(workspace):
                    self.assertEqual(events.count(), original)
                    self.assertFalse(alerts.exists())
                self.assertEqual(compare_live(workspace)["matched"], 32)
            # A real change invalidates all earlier forecasts. Compare again
            # before and after draining claims, including the critical alerts.
            with patch(
                "django.utils.timezone.now", return_value=midnight + timedelta(hours=1)
            ):
                with workspace_context(workspace):
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=500, selling_rate=550
                    )
                stale = compare_live(workspace)
                self.assertEqual(stale["quiet_at_midnight"], 0)
                self.assertEqual(stale["no_current_snapshot"], 32)
                repriced = drain(33)
                critical = compare_live(workspace)
                self.assertEqual(critical["quiet_at_midnight"], 0)
                self.assertEqual(critical["matched"], 32)
                with workspace_context(workspace):
                    self.assertEqual(alerts.filter(alert_kind="LTV_BREACH").count(), 32)
                    self.assertEqual(
                        events.filter(event_type="LTV_CRITICAL_ENTERED").count(), 32
                    )
            print(
                json.dumps(
                    dict(
                        initial=first,
                        comparison=diagnostic,
                        rollover=rollover,
                        repriced=repriced,
                        quiet=forecast["quiet_at_midnight"],
                    )
                ),
                flush=True,
            )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_live_risk(self):
        """Measure a single current metal cohort on a disposable test database."""
        from apps.tenant_apps.rates.models import Rate
        from scripts.check_pledge_book_capacity import peak_rss_mib

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        from django.urls import reverse
        from apps.tenancy.testing import start_workspace_trial

        ids = []
        start_workspace_trial(self.tenant)
        self.client.force_login(self.actor)
        with workspace_context(self.tenant.pk):
            with connection.cursor() as cursor:
                cursor.execute("SET LOCAL jit = off")
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            for batch in batched(range(9000), 250):
                loans = PawnLoan.objects.bulk_create(
                    [
                        PawnLoan(
                            workspace=self.tenant,
                            license=self.loan.license,
                            series=self.loan.series,
                            borrower=self.loan.borrower,
                            product_version=self.loan.product_version,
                            state="ACTIVE",
                            loan_number=f"READ-{i}",
                            principal_amount=1000,
                            monthly_interest_rate=2,
                            loan_date=self.today,
                            tenure_months=6,
                        )
                        for i in batch
                    ]
                )
                PawnCollateralItem.objects.bulk_create(
                    [
                        PawnCollateralItem(
                            workspace=self.tenant,
                            loan=loan,
                            description="Synthetic",
                            metal="GOLD",
                            gross_weight=1,
                            net_weight=1,
                            purity_percentage=100,
                            allocated_principal=1000,
                            custody_state="IN_VAULT",
                        )
                        for loan in loans
                    ]
                )
                PawnLoanCurrentBalance.objects.bulk_create(
                    [
                        PawnLoanCurrentBalance(
                            workspace=self.tenant,
                            loan=loan,
                            principal_outstanding=500,
                            interest_outstanding=0,
                            fees_outstanding=0,
                            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                            position_date=self.today,
                            source_fingerprint="a" * 64,
                        )
                        for loan in loans
                    ]
                )
                ids.extend(loan.pk for loan in loans)
            # TransactionTestCase truncates these tables. Autovacuum cannot
            # see the uncommitted synthetic portfolio to update zero-row estimates.
            with connection.cursor() as cursor:
                cursor.execute(
                    "ANALYZE loans_pawnloan, loans_pawnloancurrentbalance, "
                    "loans_pawncollateralitem, loans_loanpolicysnapshot"
                )
            self.restrict()
            from apps.tenant_apps.loans.selectors.directory_metrics import (
                directory_ltvs,
            )
            from apps.tenant_apps.loans.selectors.rate_impact import (
                get_live_rate_impact,
            )
            from decimal import Decimal

            cohort = PawnLoan.objects.filter(
                workspace_id=self.tenant.pk, loan_number__startswith="READ-"
            )
            samples = []
            for _ in range(5):
                started = perf_counter()
                with CaptureQueriesContext(connection) as queries:
                    ratios = directory_ltvs(
                        cohort, workspace_id=self.tenant.pk, today=self.today
                    )
                samples.append(round(perf_counter() - started, 3))
                self.assertLessEqual(len(queries), 5)
                self.assertEqual(len(ratios), len(ids))
                self.assertTrue(
                    all(ratios[pk][1] == Decimal("0.16666667") for pk in ids)
                )
            print(
                json.dumps(
                    dict(
                        directory=len(ratios),
                        queries=len(queries),
                        seconds=samples,
                        peak_rss_mib=peak_rss_mib(),
                    )
                ),
                flush=True,
            )
            del ratios
            started = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                impact = get_live_rate_impact(trial_rates={"GOLD": Decimal("2000")})
            self.assertEqual(len(impact.rows), len(ids))
            self.assertTrue(
                all(row.trial_ltv == Decimal("0.25") for row in impact.rows)
            )
            print(
                json.dumps(
                    dict(
                        impact=len(impact.rows),
                        queries=len(queries),
                        seconds=round(perf_counter() - started, 3),
                        peak_rss_mib=peak_rss_mib(),
                    )
                ),
                flush=True,
            )
            del impact
            from apps.tenant_apps.loans.selectors.collateral_metrics import (
                collateral_portfolio,
            )

            for metal in ("", "GOLD"):
                started = perf_counter()
                with CaptureQueriesContext(connection) as queries:
                    portfolio = collateral_portfolio(
                        workspace=self.tenant, licence=None, series=None, metal=metal
                    )
                totals = portfolio["totals"]
                self.assertEqual(totals["assessed"], len(ids))
                self.assertEqual(totals["active"], len(ids) + 1)
                self.assertEqual(totals["ltv"], Decimal(500) / 3000)
                self.assertEqual(len(portfolio["band_ids"]["within"]), len(ids))
                self.assertLessEqual(len(queries), 8)
                print(
                    json.dumps(
                        dict(
                            collateral=totals["active"],
                            metal=metal,
                            queries=len(queries),
                            seconds=round(perf_counter() - started, 3),
                            peak_rss_mib=peak_rss_mib(),
                        )
                    ),
                    flush=True,
                )
                del portfolio
            from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
            from apps.tenant_apps.loans.web.reports import _owner_dataset
            from apps.tenant_apps.loans.services.report_exports import (
                render_report_dataset,
            )

            started = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                report = get_owner_report(
                    section="collateral_exposure", as_of_date=self.today, export=True
                )
            self.assertEqual(len(report["rows"]), len(ids) + 1)
            self.assertEqual(
                sum(row["cells"][7] == "Live" for row in report["rows"]), len(ids)
            )
            self.assertLessEqual(len(queries), 8)
            selection_time = perf_counter() - started
            data = _owner_dataset("collateral_exposure", report, self.today)
            content, _ = render_report_dataset(data, "xlsx")
            self.assertTrue(content.startswith(b"PK"))
            print(
                json.dumps(
                    dict(
                        coverage_export=len(report["rows"]),
                        queries=len(queries),
                        select_seconds=round(selection_time, 3),
                        total_seconds=round(perf_counter() - started, 3),
                        xlsx_bytes=len(content),
                        peak_rss_mib=peak_rss_mib(),
                    )
                ),
                flush=True,
            )
            del report, data, content
            routes = (
                ("workspace_slug_loan_list", {"sort": "ltv_desc"}),
                ("workspace_slug_parties", {"sort": "ltv"}),
                (
                    "workspace_loans:pawn_collateral_metrics",
                    {"metal": "GOLD", "band": "within"},
                ),
                ("workspace_loans:live_rate_impact", {"gold": "2000"}),
                ("workspace_slug_dashboard", {}),
                ("workspace_slug_dashboard", {"view": "business", "section": "full"}),
                (
                    "workspace_slug_dashboard",
                    {"view": "risk", "section": "full", "work": "transactions"},
                ),
                ("workspace_loans:pawn_risk_portfolio", {}),
            )

            def render_page(name, filters, *, populated=False):
                url = reverse(name, args=[self.tenant.slug])
                started = perf_counter()
                with CaptureQueriesContext(connection) as queries:
                    response = self.client.get(url, filters)
                self.assertEqual(response.status_code, 200, name)
                if name == "workspace_slug_loan_list":
                    self.assertEqual(len(response.context["directory_rows"]), 25)
                    self.assertEqual(
                        response.context["directory_rows"][0]["metric"],
                        Decimal("0.16666667"),
                    )
                elif filters.get("view") == "business":
                    overview = response.context["business_overview"]
                    self.assertEqual(
                        overview["principal_outstanding"], 500 * len(ids) + 1000
                    )
                    self.assertEqual(overview["active_loans"], len(ids) + 1)
                    self.assertEqual(overview["unavailable_balance_count"], 0)
                    self.assertEqual(overview["health"]["live_count"], len(ids))
                elif filters.get("view") == "risk":
                    health = response.context["dashboard_health"]
                    self.assertEqual(health["live_count"], len(ids))
                    self.assertEqual(health["economic_exposure"], 500 * len(ids))
                    self.assertEqual(health["coverage_count"], len(ids))
                    self.assertEqual(
                        response.context["risk_page"].paginator.count, len(ids)
                    )
                    self.assertEqual(
                        response.context["risk_summary"]["by_register"][0]["count"],
                        len(ids),
                    )
                elif name == "workspace_loans:pawn_collateral_metrics":
                    self.assertEqual(
                        response.context["matches"].paginator.count, len(ids)
                    )
                elif name == "workspace_loans:live_rate_impact":
                    self.assertEqual(response.context["page"].paginator.count, len(ids))
                first = round(perf_counter() - started, 3)
                query_count = len(queries)
                if filters.get("view") == "business":
                    self.assertLess(query_count, 90)
                if name == "workspace_slug_parties":
                    self.assertLess(query_count, 100)
                    self.assertEqual(
                        response.context["page_obj"].object_list[0].maturity.active,
                        len(ids) + 1,
                    )
                samples = []
                for _ in range(20):
                    started = perf_counter()
                    response = self.client.get(url, filters)
                    self.assertEqual(response.status_code, 200, name)
                    samples.append(perf_counter() - started)
                print(
                    json.dumps(
                        dict(
                            page=name,
                            populated=populated,
                            view=filters.get("view", ""),
                            queries=query_count,
                            first_seconds=first,
                            samples=len(samples),
                            p95_seconds=round(sorted(samples)[18], 3),
                            max_seconds=round(max(samples), 3),
                            peak_rss_mib=peak_rss_mib(),
                        )
                    ),
                    flush=True,
                )
                del response

            for name, filters in routes:
                render_page(name, filters)

            # Replicate one fresh V14 payload for query cost only. These rows
            # are synthetic load, never evidence of financial parity or servicing.
            example = risk_snapshots.refresh_loan_risk_snapshot(
                ids[0], as_of_date=self.today
            )
            fields = {
                field.attname: getattr(example, field.attname)
                for field in LoanRiskSnapshot._meta.concrete_fields
                if field.name not in {"id", "loan"}
            }
            for batch in batched(ids[1:], 250):
                LoanRiskSnapshot.objects.bulk_create(
                    [LoanRiskSnapshot(loan_id=pk, **fields) for pk in batch]
                )
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute("ANALYZE loans_loanrisksnapshot")
            self.restrict()
            render_page(
                "workspace_slug_dashboard",
                {"view": "risk", "section": "full", "work": "transactions"},
                populated=True,
            )
            for size in (250, 1000):
                samples = []
                for _ in range(3):
                    started = perf_counter()
                    with CaptureQueriesContext(connection) as queries:
                        for group in batched(ids, size):
                            rows, errors = live_risk(group)
                            self.assertFalse(errors)
                            self.assertEqual(len(rows), len(group))
                            self.assertTrue(
                                all(
                                    row.collateral.ltv.ltv_ratio is not None
                                    for row in rows.values()
                                )
                            )
                    samples.append(round(perf_counter() - started, 3))
                    self.assertLessEqual(len(queries), 6 * (len(ids) // size))
                print(
                    json.dumps(
                        dict(
                            loans=len(ids),
                            batch=size,
                            queries=len(queries),
                            seconds=samples,
                            peak_rss_mib=peak_rss_mib(),
                        )
                    ),
                    flush=True,
                )

            # Reprice below the accepted balance without a V14 refresh.
            from apps.tenant_apps.loans.selectors.risk_portfolio import (
                filter_non_performing_loans,
            )

            Rate.objects.create(
                rate_source=self.source, buying_rate=400, selling_rate=420
            )
            started = perf_counter()
            with CaptureQueriesContext(connection) as queries:
                matches = filter_non_performing_loans(
                    PawnLoan.objects.filter(workspace_id=self.tenant.pk),
                    as_of_date=self.today,
                ).count()
            self.assertEqual(matches, len(ids))
            self.assertLessEqual(len(queries), 6)
            print(
                json.dumps(
                    dict(
                        non_performing=matches,
                        queries=len(queries),
                        seconds=round(perf_counter() - started, 3),
                        peak_rss_mib=peak_rss_mib(),
                    )
                ),
                flush=True,
            )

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
