"""Measure the monthly statement on fictional retained or current-state loans.

Run only the named method with Django test settings:
python manage.py test scripts.check_owner_report_performance.OwnerReportScale.test_owner_scale \
    --settings django_project.settings.test --keepdb

The accepted-balance workload is CurrentOwnerReportScale.test_current_scale
in this module. It defaults to 2,500 synthetic active records.
Run QueuedOwnerReportScale.test_monthly_delivery separately for restricted
worker generation, publication and private download.
"""

import json
import os
from time import perf_counter

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
from apps.tenant_apps.loans.services.current_state_origination import (
    originate_current_state_loan,
)
from apps.tenant_apps.loans.tests import test_current_state_origination as current
from apps.tenant_apps.loans.tests import test_loan_report_jobs as prepared
from scripts.check_portfolio_summary_performance import SummaryScale, clone


class OwnerReportScale(SummaryScale):
    @classmethod
    def get_test_schema_name(cls):
        return "owner-report-scale"

    def test_owner_scale(self):
        # Reuse the exact validated fictional graphs, including retained
        # evidence/hash checks; do not time an unrelated report first.
        count = int(os.environ.get("SUMMARY_SCALE_COUNT", "10000"))
        self.prepare_scale(count)
        started = perf_counter()
        with CaptureQueriesContext(connection) as queries:
            report = get_owner_report(section="monthly_business", as_of_date=self.today)
        elapsed = perf_counter() - started
        self.assertTrue(
            report["warnings"], "Pre-cutover history must remain unavailable"
        )
        closing = next(
            row["cells"][1]
            for row in report["rows"]
            if row["cells"][0] == "Principal outstanding at end"
        )
        self.assertEqual(closing, 10000)
        print(
            "OWNER_MONTHLY_MEASUREMENT "
            + json.dumps(
                dict(
                    seconds=round(elapsed, 3),
                    imported_closed_loans=count,
                    queries=len(queries),
                    measures=len(report["rows"]),
                    unavailable_history_disclosed=True,
                )
            ),
            flush=True,
        )
        self.assertLess(elapsed, 30, "Monthly statement exceeds the local request gate")


class CurrentOwnerReportScale(current.CurrentStateOriginationTests):
    def test_current_scale(self):
        count = int(os.environ.get("CURRENT_OWNER_SCALE_COUNT", "2500"))
        self.assertTrue(1 <= count <= 5000)
        seed = originate_current_state_loan(self.command(), actor=self.actor)
        balance = seed.current_balance

        # A read workload needs accepted rows, without fabricating individual
        # payment or payout history. Only the command-created seed has that history.
        for start in range(1, count, 250):
            loans = PawnLoan.objects.bulk_create(
                [
                    clone(
                        seed,
                        loan_number=f"CURRENT-SCALE-{index:05}",
                        sequence_number=None,
                        creation_submission_id=None,
                    )
                    for index in range(start, min(start + 250, count))
                ]
            )
            PawnLoanCurrentBalance.objects.bulk_create(
                [clone(balance, loan_id=loan.pk) for loan in loans]
            )

        analyzed = os.environ.get("MONITORING_ANALYZE") == "1"
        if analyzed:
            with connection.cursor() as cursor:
                cursor.execute("ANALYZE loans_pawnloan, loans_pawnloancurrentbalance")

        started = perf_counter()
        with CaptureQueriesContext(connection) as queries:
            report = get_owner_report(
                section="monthly_business",
                as_of_date=self.today,
                query=seed.borrower.display_name,
            )
        elapsed = perf_counter() - started
        closing = next(
            row["cells"][1]
            for row in report["rows"]
            if row["cells"][0] == "Principal outstanding at end"
        )
        self.assertEqual(closing, balance.principal_outstanding * count)
        print(
            "CURRENT_OWNER_MONTHLY_MEASUREMENT "
            + json.dumps(
                dict(
                    seconds=round(elapsed, 3),
                    accepted_active_loans=count,
                    analyzed=analyzed,
                    queries=len(queries),
                )
            ),
            flush=True,
        )
        self.assertLess(elapsed, 30, "Monthly statement exceeds the local request gate")


class QueuedOwnerReportScale(prepared.LoanReportJobTests):
    def seed_current_loans(self):
        # This workload needs only accepted balances and ordinary gold collateral.
        original = self.fixture.loan
        for start in range(0, 2500, 250):
            loans = PawnLoan.objects.bulk_create(
                [
                    PawnLoan(
                        workspace=self.workspace,
                        license=original.license,
                        series=original.series,
                        borrower=original.borrower,
                        product_version=original.product_version,
                        state="ACTIVE",
                        loan_number=f"READ-{index}",
                        principal_amount=1000,
                        monthly_interest_rate=2,
                        loan_date=self.fixture.today,
                        tenure_months=6,
                    )
                    for index in range(start, start + 250)
                ]
            )
            PawnCollateralItem.objects.bulk_create(
                [
                    PawnCollateralItem(
                        workspace=self.workspace,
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
                        workspace=self.workspace,
                        loan=loan,
                        principal_outstanding=500,
                        interest_outstanding=0,
                        fees_outstanding=0,
                        source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                        position_date=self.fixture.today,
                        source_fingerprint="a" * 64,
                    )
                    for loan in loans
                ]
            )

    def test_monthly_delivery(self):
        from apps.tenancy.context import workspace_context
        from apps.tenant_apps.loans.services import loan_report_jobs as jobs

        with workspace_context(self.workspace.pk):
            self.seed_current_loans()
            self.parameters["query"] = "READ-"
            self.assertTrue(
                jobs.needs_preparation(section="monthly_business", **self.parameters)
            )
        for analyzed in (False, True):
            if analyzed:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "ANALYZE loans_pawnloan, loans_pawnloancurrentbalance"
                    )
            job = self.request()
            self.assertTrue(self.process())
            published = timezone.now()
            result = jobs.read_result(self.refresh(job))
            closing = next(
                row["cells"][1]
                for row in result["rows"]
                if row["cells"][0] == "Principal outstanding at end"
            )
            self.assertEqual(closing, 2500 * 500)
            start = perf_counter()
            download = self.client.get(self.url(job, "xlsx"))
            self.assertEqual(download.status_code, 200)
            self.assertIn("no-store", download.headers["Cache-Control"])
            print(
                "QUEUED_OWNER_MONTHLY_MEASUREMENT",
                json.dumps(
                    dict(
                        analyzed=analyzed,
                        pickup_s=(job.generated_at - job.created_at).total_seconds(),
                        total_s=(published - job.created_at).total_seconds(),
                        download_s=round(perf_counter() - start, 3),
                    )
                ),
                flush=True,
            )
