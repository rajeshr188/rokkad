"""Measure the monthly statement on the existing fictional closed-source cohort.

Run only the named method with Django test settings:
python manage.py test scripts.check_owner_report_performance.OwnerReportScale.test_owner_scale \
    --settings django_project.settings.test --keepdb
"""

import json
import os
from time import perf_counter

from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
from scripts.check_portfolio_summary_performance import SummaryScale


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
