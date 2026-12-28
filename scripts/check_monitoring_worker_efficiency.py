"""Bounded fictional selection measurement, never a capacity acceptance run.

python manage.py test scripts.check_monitoring_worker_efficiency.WorkerEfficiency.test_claim \
    --settings django_project.settings.test --keepdb
"""

import json
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import batched
from statistics import median
from time import perf_counter
from unittest.mock import patch

from django.db import connection, transaction
from django.db.models import Q
from django.test import TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import (
    LoanRiskAlert,
    LoanRiskSnapshot,
    PawnLoan,
    PawnCollateralItem,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.live_risk import live_risk
from apps.tenant_apps.loans.selectors.assessment_evidence import (
    snapshot_coverage_usable,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import (
    SNAPSHOT_CONTRACT,
    current_snapshot_filter,
)
from apps.tenant_apps.loans.services.risk_valuation import (
    collateral_valuation_provenance,
)
from apps.tenant_apps.loans.services import risk_snapshots
from apps.tenant_apps.loans.services.risk_scheduling import (
    invalidate_risk_snapshots,
    next_midnight,
    scheduled_loan_ids,
)
from apps.tenant_apps.loans.tests import test_monitoring_operations as fixtures


def _unchanged_low_risk(saved, row):
    """Compare evidence, never give yesterday's assessment a new date."""
    risk = row.assessment
    valuation = row.collateral
    if not (
        snapshot_coverage_usable(saved)
        and saved.exposure == row.exposure > 0
        and saved.days_past_due == row.days_past_due == 0
        and saved.days_to_maturity == risk.days_to_maturity + 1
        and saved.policy_identity == risk.policy_identity
        and saved.performance_class == risk.performance_class == "STANDARD"
        and saved.severity == risk.severity == "LOW"
        and saved.action_hint == risk.action_hint == "NONE"
        and saved.flags == []
        and not risk.flags
        and valuation.ltv.ltv_ratio is not None
        and saved.ltv_ratio
        == valuation.ltv.ltv_ratio.quantize(
            Decimal("0.00000001"), rounding=ROUND_HALF_UP
        )
        and saved.collateral_value == valuation.eligible_collateral_value
        and valuation.items
        and valuation.next_evidence_at is None
    ):
        return False
    evidence = collateral_valuation_provenance(valuation)
    # Compare the actual quote and item identities even for equal prices.
    previous = saved.source_provenance
    basis = previous.get("valuation")
    if not isinstance(basis, dict) or not basis.get("evidence_at"):
        return False
    evidence["valuation"]["evidence_at"] = basis["evidence_at"]
    return all(previous.get(key) == value for key, value in evidence.items())


def _quiet_after_rollover(workspace, batch, day):
    """Fictional rehearsal only. Re-read after rollover, without using a forecast."""
    rows, _ = live_risk(batch)
    yesterday = day - timedelta(days=1)
    prior = LoanRiskSnapshot.objects.filter(
        current_snapshot_filter(yesterday),
        workspace_id=workspace,
        loan_id__in=rows,
        refresh_due_at=next_midnight(yesterday),
        failure_count=0,
    ).exclude(
        loan_id__in=LoanRiskAlert.objects.filter(
            workspace_id=workspace, loan_id__in=rows, status="OPEN"
        ).values("loan_id")
    )
    return {
        saved.loan_id
        for saved in prior
        if _unchanged_low_risk(saved, rows[saved.loan_id])
    }


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class WorkerEfficiency(TransactionTestCase):
    setUp = fixtures.MonitoringOperationsTests.setUp
    drop_role = fixtures.MonitoringOperationsTests.drop_role
    restrict = fixtures.MonitoringOperationsTests.restrict
    add_invalidation_rows = fixtures.MonitoringOperationsTests.add_invalidation_rows

    def exception_pass(self, workspace):
        """One bounded page at a time. Only the existing writer may emit events."""
        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        day = timezone.localdate()
        last = refreshed = deferred = 0
        started = perf_counter()
        with CaptureQueriesContext(connection) as queries:
            while True:
                with workspace_context(workspace):
                    batch = tuple(
                        PawnLoan.objects.filter(
                            workspace_id=workspace, state="ACTIVE", pk__gt=last
                        )
                        .order_by("pk")
                        .values_list("pk", flat=True)[:10]
                    )
                    if not batch:
                        break
                    last = batch[-1]
                    quiet = _quiet_after_rollover(workspace, batch, day)
                    deferred += len(quiet)
                for pk in batch:
                    if pk in quiet:
                        continue
                    with workspace_context(workspace):
                        result = risk_snapshots.reassess_pawn_loans_batch(
                            workspace_id=workspace,
                            as_of_date=day,
                            batch_size=1,
                            loan_ids=(pk,),
                            scheduled_only=True,
                        )
                        self.assertFalse(result["errors"])
                        refreshed += result["current"]
        return dict(
            refreshed=refreshed,
            deferred=deferred,
            seconds=round(perf_counter() - started, 3),
            queries=len(queries),
        )

    def drain(self, expected, *, defer_quiet=False):
        from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass

        workspace = self.tenant.pk
        total = 0
        started = perf_counter()
        with CaptureQueriesContext(connection) as queries:
            for _ in range(expected // 10 + 2):
                check = reassess_pawn_loans_pass(
                    workspace_id=workspace,
                    as_of_date=timezone.localdate(),
                    batch_size=10,
                    reconcile=total == 0,
                    defer_quiet=defer_quiet,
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

    def test_rollover(self):
        """Compare the unchanged worker to a test-only exception pass."""
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )
        from apps.tenant_apps.loans.models import LoanRiskEvent
        from apps.tenant_apps.rates.models import Rate

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        workspace = self.tenant.pk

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
            first = self.drain(33)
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
                rollover = self.drain(33)
                with workspace_context(workspace):
                    self.assertEqual(events.count(), original)
                    self.assertFalse(alerts.exists())
                self.assertEqual(compare_live(workspace)["matched"], 32)
            # On the second midnight use an actual exception pass. Deferred
            # assessments stay visibly out of date. Do not modify their hints.
            midnight = next_midnight(timezone.localdate(midnight))
            with patch("django.utils.timezone.now", return_value=midnight):
                exceptions = self.exception_pass(workspace)
                self.assertEqual(exceptions["deferred"], 32, exceptions)
                self.assertEqual(exceptions["refreshed"], 1)
                deferred = compare_live(workspace)
                self.assertEqual(deferred["no_current_snapshot"], 32)
                self.assertEqual(deferred["coverage_matched"], 32)
                # An ordinary worker restart must still see every due row.
                recovery = self.drain(32)
                self.assertEqual(compare_live(workspace)["matched"], 32)
                with workspace_context(workspace):
                    self.assertEqual(events.count(), original)
                    self.assertFalse(alerts.exists())

            midnight = next_midnight(timezone.localdate(midnight))
            with patch("django.utils.timezone.now", return_value=midnight):
                repeat = self.exception_pass(workspace)
                self.assertEqual(repeat["deferred"], 32, repeat)
                self.assertEqual(repeat["refreshed"], 1)

            # A new quote must also invalidate yesterday's assessments.
            # Keep the earliest due time and publish all 32 real alerts.
            with patch(
                "django.utils.timezone.now", return_value=midnight + timedelta(hours=1)
            ):
                with workspace_context(workspace):
                    Rate.objects.create(
                        rate_source=self.source,
                        buying_rate=500,
                        selling_rate=550,
                        # The model default captured the real clock at import.
                        effective_at=timezone.now(),
                    )
                    self.assertEqual(
                        LoanRiskSnapshot.objects.filter(
                            loan_id__in=ids,
                            as_of_date=timezone.localdate() - timedelta(days=1),
                            status="STALE",
                            refresh_due_at=midnight,
                        ).count(),
                        32,
                    )
                stale = compare_live(workspace)
                self.assertEqual(stale["quiet_at_midnight"], 0)
                self.assertEqual(stale["no_current_snapshot"], 32)
                repriced = self.exception_pass(workspace)
                self.assertEqual(repriced["refreshed"], 33, repriced)
                self.assertEqual(repriced["deferred"], 0)
                self.drain(0)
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
                        exceptions=exceptions,
                        recovery=recovery,
                        repeat=repeat,
                        repriced=repriced,
                        quiet=forecast["quiet_at_midnight"],
                    )
                ),
                flush=True,
            )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def seed_current(self, start, stop, *, mixed, other=None):
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months

        ids = []
        for batch in batched(range(start, stop), 250):
            loans = PawnLoan.objects.bulk_create(
                [
                    PawnLoan(
                        workspace=self.tenant,
                        license=other.license if other and i % 2 else self.loan.license,
                        series=other if other and i % 2 else self.loan.series,
                        borrower=self.loan.borrower,
                        product_version=self.loan.product_version,
                        state="ACTIVE",
                        loan_number=f"READ-{i}",
                        principal_amount=1000,
                        monthly_interest_rate=2,
                        loan_date=(
                            self.today
                            if not mixed or i % 10 < 6
                            else add_calendar_months(
                                self.today
                                - timedelta(days=(0, 28, 58, 88)[i % 10 - 6]),
                                -6,
                            )
                        ),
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
                        metal="SILVER" if other and i % 3 == 1 else "GOLD",
                        gross_weight=1,
                        net_weight=(
                            1 if not mixed or i % 10 in (0, 1) else Decimal("0.25")
                        ),
                        purity_percentage=100,
                        allocated_principal=1000,
                        custody_state="IN_VAULT",
                    )
                    for i, loan in zip(batch, loans, strict=True)
                ]
            )
            PawnLoanCurrentBalance.objects.bulk_create(
                [
                    PawnLoanCurrentBalance(
                        workspace=self.tenant,
                        loan=loan,
                        principal_outstanding=500 if not mixed or i % 10 == 0 else 925,
                        interest_outstanding=0,
                        fees_outstanding=0,
                        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                        position_date=self.today,
                        source_fingerprint="a" * 64,
                    )
                    for i, loan in zip(batch, loans, strict=True)
                ]
            )
            ids.extend(loan.pk for loan in loans)
        return ids

    def test_command_lifecycle(self):
        """Two simultaneous bounded commands and a cold versus warm empty turn."""
        import os
        import subprocess
        import sys
        from concurrent.futures import ThreadPoolExecutor
        from apps.tenant_apps.rates.models import Rate
        from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass

        db = connection.settings_dict
        self.assertTrue(db["NAME"].startswith("test_"))
        self.assertIn(db["HOST"], ("localhost", "127.0.0.1", "::1"))
        workspace = self.tenant.pk
        with workspace_context(workspace):
            self.seed_current(0, 19, mixed=True)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        env = dict(
            os.environ,
            DB_MIGRATION_NAME=db["NAME"],
            DB_HOST=db["HOST"],
            DB_PORT=str(db["PORT"]),
            PGOPTIONS="-c role=" + self.role.strip('"'),
        )

        def run():
            start = perf_counter()
            result = subprocess.run(
                [
                    sys.executable,
                    "manage.py",
                    "reassess_pawn_loans",
                    "--settings",
                    "django_project.settings.test",
                    "--workspace-id",
                    str(workspace),
                    "--material-changes",
                    "--batch-size",
                    "10",
                ],
                env=env,
                check=False,
                capture_output=True,
                text=True,
                timeout=120,
            )
            if (
                result.returncode
                and f"workspace={workspace} skipped=overlap" in result.stdout
            ):
                return dict(
                    wall=round(perf_counter() - start, 3),
                    skipped="overlap",
                    refreshed=0,
                )
            self.assertEqual(result.returncode, 0, "Isolated command failed")
            line = next(
                line
                for line in result.stdout.splitlines()
                if line.startswith("workspace=")
            )
            fields = dict(pair.split("=", 1) for pair in line.split())
            self.assertLessEqual(int(fields["selected"]), 10)
            return dict(
                wall=round(perf_counter() - start, 3),
                pass_s=float(fields["elapsed_seconds"]),
                refreshed=int(fields["current"]),
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            overlapping = list(pool.map(lambda _: run(), range(2)))
        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
        try:

            def warm():
                return reassess_pawn_loans_pass(
                    workspace_id=workspace,
                    as_of_date=self.today,
                    batch_size=10,
                    material=True,
                )

            total = sum(row["refreshed"] for row in overlapping)
            for _ in range(3):
                turn = warm()
                self.assertFalse(turn["errors"])
                total += turn["current"]
            self.assertEqual(total, 20)
            with workspace_context(workspace):
                self.assertEqual(LoanRiskSnapshot.objects.count(), 20)
                from apps.tenant_apps.loans.models import LoanRiskEvent

                self.assertEqual(
                    LoanRiskEvent.objects.filter(
                        event_type="ASSESSMENT_INITIALIZED"
                    ).count(),
                    20,
                )
            start = perf_counter()
            self.assertEqual(warm()["selected"], 0)
            empty = round(perf_counter() - start, 3)
            cold = run()
            self.assertNotIn("skipped", cold)
            self.assertEqual(cold["refreshed"], 0)
            print(
                json.dumps(
                    dict(overlap=overlapping, warm_empty_s=empty, cold_empty=cold)
                ),
                flush=True,
            )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_stopped_worker_scale(self):
        from apps.tenant_apps.loans.models import LoanLicense, LoanSeries
        from apps.tenant_apps.loans.selectors.dashboard_health import (
            get_dashboard_health_summary,
        )
        from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )
        from apps.tenant_apps.rates.models import Rate
        from scripts.check_pledge_book_capacity import peak_rss_mib

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        workspace = self.tenant.pk
        with workspace_context(workspace):
            license = LoanLicense.objects.create(
                workspace=self.tenant,
                name="Second",
                license_number="TEST-2",
                issued_on=self.today - timedelta(days=365),
                expires_on=self.today + timedelta(days=365),
            )
            other = LoanSeries.objects.create(license=license, name="Second", code="B")
            for metal, price in ((Rate.Metal.GOLD, 3000), (Rate.Metal.SILVER, 110)):
                Rate.objects.create(
                    rate_source=self.source,
                    metal=metal,
                    buying_rate=price,
                    selling_rate=price + 10,
                )
        from apps.tenancy.testing import start_workspace_trial
        from django.urls import reverse
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )

        start_workspace_trial(self.tenant)
        self.client.force_login(self.actor)
        start = 0
        for size in (1000, 4000, 9000):
            with workspace_context(workspace):
                added = self.seed_current(start, size - 1, mixed=True, other=other)
                start = size - 1
            with connection.cursor() as cursor:
                cursor.execute(
                    "ANALYZE loans_pawnloan, loans_pawnloancurrentbalance, loans_pawncollateralitem"
                )
                cursor.execute(f"SET ROLE {self.role}")
            try:
                begin = perf_counter()
                comparison = compare_live(workspace)
                self.assertEqual(comparison["coverage_matched"], size - 1, comparison)
                self.assertEqual(comparison["historical"], 1)
                self.assertEqual(comparison["no_current_snapshot"], size - 1)
                metrics = dict(size=size, comparison_s=round(perf_counter() - begin, 3))
                with workspace_context(workspace):
                    begin = perf_counter()
                    with CaptureQueriesContext(connection) as sql:
                        health = get_dashboard_health_summary(workspace=self.tenant)
                    self.assertEqual(health["live_count"], size - 1)
                    metrics.update(
                        health_s=round(perf_counter() - begin, 3),
                        health_queries=len(sql),
                        undercovered=health["undercovered_count"],
                    )
                    begin = perf_counter()
                    impact = get_live_rate_impact(
                        trial_rates={"GOLD": Decimal("2400"), "SILVER": Decimal("88")}
                    )
                    self.assertEqual(len(impact.rows), size - 1)
                    self.assertFalse(LoanRiskSnapshot.objects.exists())
                    metrics.update(
                        shock_s=round(perf_counter() - begin, 3),
                        peak_mib=peak_rss_mib(),
                    )
                    print(json.dumps(metrics), flush=True)
                samples = []
                for loan_id in added[:20]:
                    begin = perf_counter()
                    with workspace_context(workspace):
                        self.restrict()
                        record_current_state_payment(
                            loan_id,
                            actor=self.actor,
                            payment_date=self.today,
                            principal_paid=1,
                            expected_revision=1,
                        )
                    samples.append(perf_counter() - begin)
                print(
                    json.dumps(
                        dict(
                            size=size,
                            payment_service_p95_s=round(sorted(samples)[18], 3),
                        )
                    ),
                    flush=True,
                )
                for route, filters in (
                    ("workspace_slug_loan_list", {"q": "READ-72"}),
                    (
                        "workspace_slug_dashboard",
                        {"view": "risk", "section": "full", "work": "shortfall"},
                    ),
                    ("workspace_loans:pawn_risk_portfolio", {}),
                ):
                    url = reverse(route, args=[self.tenant.slug])
                    samples = []
                    for _ in range(20):
                        with connection.cursor() as cursor:
                            cursor.execute(f"SET ROLE {self.role}")
                        begin = perf_counter()
                        response = self.client.get(url, filters)
                        samples.append(perf_counter() - begin)
                        self.assertEqual(response.status_code, 200, route)
                        if route == "workspace_slug_loan_list":
                            self.assertContains(response, "READ-72")
                        del response
                    print(
                        json.dumps(
                            dict(
                                size=size,
                                route=route,
                                p95_s=round(sorted(samples)[18], 3),
                                peak_mib=peak_rss_mib(),
                            )
                        ),
                        flush=True,
                    )
            finally:
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")

    def test_overlapping_work(self):
        """Opt-in local throughput smoke test with a real PostgreSQL archive."""
        import os
        import subprocess
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )
        from apps.tenant_apps.loans.services.report_exports import render_report_dataset
        from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
        from apps.tenant_apps.loans.web.reports import _owner_dataset
        from apps.tenant_apps.rates.models import Rate

        db = connection.settings_dict
        self.assertIn(db["HOST"], ("127.0.0.1", "localhost"))
        self.assertTrue(db["NAME"].startswith("test_"))
        workspace = self.tenant.pk
        with workspace_context(workspace):
            ids = self.seed_current(0, 999, mixed=True)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        start = Barrier(4, timeout=60)

        def backup():
            start.wait()
            return subprocess.run(
                ["pg_dump", "-Fc", *access, db["NAME"]],
                env=pg_env,
                stdout=subprocess.PIPE,
                check=True,
                timeout=180,
            ).stdout

        access = [
            "--no-password",
            "-h",
            db["HOST"],
            "-p",
            str(db["PORT"] or 5432),
            "-U",
            db["USER"],
        ]
        pg_env = {**os.environ, "PGPASSWORD": db["PASSWORD"]}

        def work(kind):
            try:
                with connection.cursor() as cursor:
                    cursor.execute(f"SET ROLE {self.role}")
                start.wait()
                if kind == "monitor":
                    result = reassess_pawn_loans_pass(
                        workspace_id=workspace,
                        as_of_date=self.today,
                        batch_size=20,
                        material=True,
                    )
                    self.assertFalse(result["errors"])
                    self.assertEqual(result["current"], 20)
                    return result["current"]
                if kind == "export":
                    with workspace_context(workspace):
                        report = get_owner_report(
                            section="collateral_exposure",
                            as_of_date=self.today,
                            export=True,
                        )
                        data = _owner_dataset("collateral_exposure", report, self.today)
                        content, _ = render_report_dataset(data, "csv")
                        self.assertTrue(content)
                        return len(data.rows)
                samples = []
                for pk in ids[-20:]:
                    begin = perf_counter()
                    with workspace_context(workspace):
                        record_current_state_payment(
                            pk,
                            actor=self.actor,
                            payment_date=self.today,
                            principal_paid=1,
                            expected_revision=1,
                        )
                    samples.append(perf_counter() - begin)
                return round(sorted(samples)[18], 3)
            finally:
                connection.close()

        begin = perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            archive = pool.submit(backup)
            jobs = {
                kind: pool.submit(work, kind)
                for kind in ("monitor", "export", "payment_p95_s")
            }
            metrics = {key: job.result() for key, job in jobs.items()}
            dump = archive.result()
            metrics.update(
                archive_bytes=len(dump),
                elapsed_s=round(perf_counter() - begin, 3),
            )

        # Only retire the disposable target if this test created it.
        from uuid import uuid4

        target = "test_monitoring_restore_" + uuid4().hex

        def pg(program, *args, data=None):
            return subprocess.run(
                [program, *access, *args],
                input=data,
                env=pg_env,
                check=True,
                stdout=subprocess.PIPE,
                timeout=180,
            ).stdout

        pg("createdb", "-T", "template0", target)
        try:
            pg("pg_restore", "--exit-on-error", "-d", target, data=dump)
            result = pg(
                "psql",
                "-XAt",
                "-d",
                target,
                "-c",
                "SELECT count(*), bool_and(relforcerowsecurity) FROM loans_pawnloan "
                "CROSS JOIN pg_class WHERE pg_class.oid='loans_pawnloan'::regclass",
            )
            self.assertEqual(result.strip(), b"1000|t")
            metrics["restored_loans"] = 1000
        finally:
            pg("dropdb", target)
        print(json.dumps(metrics), flush=True)

    def test_mixed_midnights(self):
        """Run one mode in a fresh process for a comparable high-water mark."""
        import os
        from time import process_time
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )
        from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
        from apps.tenant_apps.rates.models import Rate
        from scripts.check_pledge_book_capacity import peak_rss_mib

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        mode = os.environ.get("MONITORING_MODE", "daily")
        size = int(os.environ.get("MONITORING_SIZE", "100"))
        self.assertIn(mode, ("daily", "quiet", "material"))
        self.assertTrue(10 <= size <= 9000)
        workspace = self.tenant.pk
        with workspace_context(workspace):
            ids = self.seed_current(0, size - 1, mixed=True)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        with connection.cursor() as cursor:
            cursor.execute(
                "ANALYZE loans_pawnloan, loans_pawnloancurrentbalance, loans_pawncollateralitem"
            )
            cursor.execute(f"SET ROLE {self.role}")
        try:
            for age in range(4):
                instant = (
                    timezone.now()
                    if age == 0
                    else next_midnight(self.today + timedelta(days=age - 1))
                )
                with patch("django.utils.timezone.now", return_value=instant):
                    if age == 3:
                        with workspace_context(workspace):
                            Rate.objects.create(
                                rate_source=self.source,
                                buying_rate=6000,
                                selling_rate=6200,
                                effective_at=instant,
                            )
                    metrics = dict(
                        mode=mode,
                        size=size,
                        day=age,
                        sql=0,
                        writes=0,
                        rows=0,
                        refreshed=0,
                    )

                    def count(execute, sql, params, many, context):
                        result = execute(sql, params, many, context)
                        metrics["sql"] += 1
                        if sql.lstrip().split(None, 1)[0].upper() in (
                            "INSERT",
                            "UPDATE",
                            "DELETE",
                        ):
                            metrics["writes"] += 1
                            metrics["rows"] += context["cursor"].rowcount
                            if LoanRiskAlert._meta.db_table in sql:

                                def alert_committed():
                                    elapsed = round(perf_counter() - start, 3)
                                    metrics.setdefault("first_alert_s", elapsed)
                                    metrics["last_alert_s"] = elapsed

                                transaction.on_commit(alert_committed)
                        return result

                    with workspace_context(workspace):
                        metrics["backlog"] = (
                            PawnLoan.objects.filter(state="ACTIVE")
                            .filter(
                                Q(risk_snapshot__refresh_due_at__lte=instant)
                                | Q(risk_snapshot__refresh_due_at__isnull=True)
                            )
                            .count()
                        )
                    start = perf_counter()
                    cpu = process_time()
                    with connection.execute_wrapper(count):
                        for turn in range(size // 100 + 3):
                            result = reassess_pawn_loans_pass(
                                workspace_id=workspace,
                                as_of_date=timezone.localdate(),
                                batch_size=100,
                                reconcile=turn == 0,
                                defer_quiet=mode == "quiet",
                                material=mode == "material",
                            )
                            self.assertFalse(result["errors"])
                            if not result["selected"]:
                                break
                            metrics["refreshed"] += result["current"]
                            metrics["last_pass_s"] = round(perf_counter() - start, 3)
                        else:
                            self.fail("Backlog did not drain")
                    metrics.update(
                        cpu_s=round(process_time() - cpu, 3),
                        elapsed_s=round(perf_counter() - start, 3),
                        peak_mib=peak_rss_mib(),
                    )
                    audit = compare_live(workspace)
                    self.assertEqual(audit["coverage_matched"], len(ids))
                    self.assertEqual(audit["different"], 0)
                    with workspace_context(workspace):
                        from apps.tenant_apps.loans.models import LoanRiskEvent
                        from collections import Counter
                        from apps.tenant_apps.loans.services.risk_alerts import (
                            expected_open_alerts,
                        )

                        rows = LoanRiskSnapshot.objects.filter(loan_id__in=ids)
                        self.assertEqual(rows.count(), len(ids))
                        metrics["alerts"] = Counter(
                            LoanRiskAlert.objects.filter(status="OPEN").values_list(
                                "alert_kind", flat=True
                            )
                        )
                        metrics["events"] = Counter(
                            LoanRiskEvent.objects.filter(
                                as_of_date=timezone.localdate()
                            ).values_list("event_type", flat=True)
                        )
                        expected = {}
                        for batch in batched(ids, 500):
                            live, errors = live_risk(batch)
                            self.assertFalse(errors)
                            for saved in rows.filter(loan_id__in=batch):
                                fresh = live[saved.loan_id]
                                self.assertEqual(
                                    saved.flags, list(fresh.assessment.flags)
                                )
                                self.assertEqual(saved.exposure, fresh.exposure)
                                self.assertEqual(
                                    saved.performance_class,
                                    fresh.assessment.performance_class,
                                )
                                self.assertEqual(
                                    saved.collateral_value,
                                    fresh.collateral.eligible_collateral_value,
                                )
                                expected.update(
                                    {
                                        (saved.loan_id, kind): severity
                                        for kind, severity in expected_open_alerts(
                                            saved
                                        ).items()
                                    }
                                )
                        actual = {
                            (loan, kind): severity
                            for loan, kind, severity in LoanRiskAlert.objects.filter(
                                status="OPEN", loan_id__in=ids
                            ).values_list("loan_id", "alert_kind", "severity")
                        }
                        self.assertEqual(expected, actual)
                    print(json.dumps(metrics, sort_keys=True), flush=True)
                    if age == 0:
                        print(
                            json.dumps(compare_live(workspace, alerts=True)), flush=True
                        )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_indexed_midnights(self):
        """Run bounded pilot claims with startup reconciliation at every midnight."""
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )
        from apps.tenant_apps.loans.models import LoanRiskEvent
        from apps.tenant_apps.rates.models import Rate

        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        workspace = self.tenant.pk
        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
        try:
            with workspace_context(workspace):
                ids = [
                    fixtures.MonitoringOperationsTests.current_monitoring_loan(
                        self, f"INDEX-{index}"
                    ).pk
                    for index in range(32)
                ]
                Rate.objects.create(
                    rate_source=self.source, buying_rate=3000, selling_rate=3200
                )
            seed = self.drain(33, defer_quiet=True)
            days = self.policy.rate_freshness_days
            forecast = compare_live(workspace)
            self.assertEqual(forecast["quiet_loan_nights"], 32 * days, forecast)
            snapshots = LoanRiskSnapshot.objects.filter(
                workspace_id=workspace, loan_id__in=ids
            )
            expiry = next_midnight(self.today + timedelta(days=days))
            with workspace_context(workspace):
                self.assertEqual(snapshots.filter(refresh_due_at=expiry).count(), 32)
            events = LoanRiskEvent.objects.filter(
                workspace_id=workspace, loan_id__in=ids
            )
            indexed = []
            for age in range(days):
                midnight = next_midnight(self.today + timedelta(days=age))
                with patch("django.utils.timezone.now", return_value=midnight):
                    indexed.append(self.drain(1, defer_quiet=True))
                    # Audit separately from the measured pass.
                    with workspace_context(workspace):
                        self.assertEqual(
                            snapshots.filter(
                                as_of_date=self.today, refresh_due_at=expiry
                            ).count(),
                            32,
                        )
                        self.assertEqual(events.count(), 32)
                        self.assertFalse(
                            LoanRiskAlert.objects.filter(
                                loan_id__in=ids, status="OPEN"
                            ).exists()
                        )
                    audit = compare_live(workspace)
                    self.assertEqual(audit["coverage_matched"], 32, audit)
                    self.assertEqual(audit["no_current_snapshot"], 32, audit)
            with patch("django.utils.timezone.now", return_value=expiry):
                expired = self.drain(33, defer_quiet=True)
                with workspace_context(workspace):
                    self.assertEqual(
                        events.filter(
                            event_type="VALUATION_ERROR_ENTERED",
                            as_of_date=timezone.localdate(),
                        ).count(),
                        32,
                    )
                    self.assertEqual(
                        snapshots.filter(
                            ltv_ratio=None, flags__contains=["VALUATION_UNKNOWN"]
                        ).count(),
                        32,
                    )
                self.assertEqual(compare_live(workspace)["matched"], 32)
                self.drain(0)
            print(
                json.dumps(dict(indexed=indexed, seed=seed, expired=expired)),
                flush=True,
            )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_rollover_new_inputs(self):
        """A quiet forecast must not hide later amendments or a pending alert."""
        from apps.tenant_apps.loans.selectors.live_risk import quiet_midnights
        from apps.tenant_apps.loans.tests.test_monitoring_valuation_basis import (
            MonitoringValuationTests,
        )
        from apps.tenant_apps.rates.models import Rate

        workspace = self.tenant.pk
        midnight = next_midnight(self.today)
        tomorrow = timezone.localdate(midnight)
        with workspace_context(workspace):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            batch = (loan.pk, self.loan.pk)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            rows, _ = live_risk(batch)
            self.assertEqual(
                quiet_midnights(rows, day=self.today),
                {loan.pk: self.policy.rate_freshness_days},
            )
            with patch("django.utils.timezone.now", return_value=midnight):
                self.assertEqual(
                    _quiet_after_rollover(workspace, batch, tomorrow), {loan.pk}
                )
            for case in ("same_price", "intraday", "policy", "notice"):
                with self.subTest(case=case), transaction.atomic():
                    if case == "policy":
                        fixtures.create_loan_monitoring_policy(
                            workspace=self.tenant,
                            actor=self.actor,
                            **MonitoringValuationTests.data(
                                self, effective_from=tomorrow, maturity_warning_days=1
                            ),
                        )
                    elif case == "notice":
                        LoanRiskAlert.objects.create(
                            workspace=self.tenant,
                            loan=loan,
                            source_event=loan.risk_events.get(
                                event_type="ASSESSMENT_INITIALIZED"
                            ),
                            alert_kind=LoanRiskAlert.Kind.MATURITY,
                            severity="HIGH",
                            message="Pending review",
                            recommended_action="Review notice",
                        )
                    else:
                        Rate.objects.create(
                            rate_source=self.source,
                            buying_rate=3000,
                            selling_rate=3200,
                            effective_at=midnight
                            + timedelta(hours=1 if case == "intraday" else 0),
                        )
                    with patch("django.utils.timezone.now", return_value=midnight):
                        # The numerical result alone would miss all four cases.
                        fresh, _ = live_risk(batch)
                        self.assertEqual(
                            fresh[loan.pk].collateral.ltv, rows[loan.pk].collateral.ltv
                        )
                        self.assertFalse(fresh[loan.pk].assessment.flags)
                        self.assertEqual(
                            _quiet_after_rollover(workspace, batch, tomorrow), set()
                        )
                    transaction.set_rollback(True)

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
            ids.extend(self.seed_current(0, 9000, mixed=False))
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
