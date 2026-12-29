"""Measure the monthly statement on fictional retained or current-state loans.

Run only the named method with Django test settings:
python manage.py test scripts.check_owner_report_performance.OwnerReportScale.test_owner_scale \
    --settings django_project.settings.test --keepdb

The accepted-balance workload is CurrentOwnerReportScale.test_current_scale
in this module. It defaults to 2,500 synthetic active records.
"""

import json
import os
from time import perf_counter

from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.tenant_apps.loans.models import PawnLoan, PawnLoanCurrentBalance
from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
from apps.tenant_apps.loans.services.current_state_origination import (
    originate_current_state_loan,
)
from apps.tenant_apps.loans.tests import test_current_state_origination as current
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
