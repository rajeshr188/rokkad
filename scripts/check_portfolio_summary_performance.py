"""Fictional historical-portfolio measurement; run only with Django test settings.

python manage.py test scripts.check_portfolio_summary_performance.SummaryScale.test_scale \
    --settings django_project.settings.test --keepdb
"""

from copy import deepcopy
import gc
import json
import math
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.balances import get_pawn_loan_balance
from apps.tenant_apps.loans.selectors.portfolio_summary import (
    SUMMARY_BATCH_SIZE,
    get_pawn_portfolio_summary,
)
from apps.tenant_apps.loans.services import closed_position
from apps.tenant_apps.loans.services.archive_contract import review_document
from apps.tenant_apps.loans.services.history_contract import digest
from apps.tenant_apps.loans.tests import test_compact_closed_position as fixtures
from apps.tenant_apps.loans.tests.test_portfolio_summary import PortfolioSummaryTests


def clone(row, **changes):
    values = {
        field.attname: getattr(row, field.attname)
        for field in row._meta.concrete_fields
        if not field.primary_key and not field.generated and field.name != "public_id"
    }
    values.update(changes)
    return type(row)(**values)


def rss_kib():
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    raise AssertionError("Linux process memory measurement unavailable")


class SummaryScale(PortfolioSummaryTests):
    @classmethod
    def get_test_schema_name(cls):
        return "portfolio-summary-scale"

    def prepare_scale(self, count):
        self.assertTrue(1 <= count <= 10000)
        self.retain_source()
        seed, _, _ = fixtures.CompactClosedPositionTests.admit_legacy(self)
        origin = seed.historical_import
        source = origin.archive_evidence
        opening = seed.loan_events.get()

        # These are fictional fixture inserts, never an admission shortcut for
        # production. Each clone retains an exact source/event/origin graph.
        for start in range(1, count, 250):
            batch = range(start, min(start + 250, count))
            loans = m.PawnLoan.objects.bulk_create(
                [clone(seed, loan_number=f"SCALE-{index:05}") for index in batch]
            )
            sources = []
            for index, loan in zip(batch, loans):
                document = deepcopy(source.document)
                document["source"]["loan_id"] = f"scale-{index}"
                document["source"]["snapshot_reference"] = f"fictional-page-{index}"
                document["facts"]["loan_number"] = loan.loan_number
                document["source_records"] = [
                    {
                        "loan": loan.loan_number,
                        "status": "released",
                        "note": "Fictional retained paper record",
                    }
                    for _ in range(8)
                ]
                sources.append(
                    clone(
                        source,
                        document=document,
                        review=review_document(document),
                        source_id=f"scale-{index}",
                        source_sha256=digest(document),
                    )
                )
            sources = m.HistoricalLoanEvidence.objects.bulk_create(sources)
            accepted_rows, events = [], []
            for loan, evidence in zip(loans, sources):
                accepted = deepcopy(origin.document)
                accepted["position"]["loan"]["number"] = loan.loan_number
                accepted["position"]["source"]["loan_id"] = evidence.source_id
                accepted["position"]["retained_evidence"] = evidence.document
                accepted["archive"] = dict(
                    id=evidence.pk,
                    sha256=evidence.source_sha256,
                    snapshots=[[evidence.pk, evidence.source_sha256]],
                )
                accepted_rows.append(accepted)
                payload = deepcopy(opening.payload)
                payload["source_identity"]["loan_id"] = loan.pk
                payload["opening"]["review"] = accepted
                events.append(
                    clone(
                        opening,
                        loan_id=loan.pk,
                        payload=payload,
                        payload_fingerprint=digest(payload),
                        idempotency_key=uuid4().hex,
                    )
                )
            events = m.PawnLoanEvent.objects.bulk_create(events)
            m.HistoricalLoanImport.objects.bulk_create(
                [
                    clone(
                        origin,
                        loan_id=loan.pk,
                        archive_evidence_id=evidence.pk,
                        document=accepted,
                        source_sha256=digest(accepted),
                        source_id=closed_position.position_source_id(
                            accepted["position"]["source"]
                        ),
                        references=dict(events=dict(opening=event.pk)),
                    )
                    for loan, evidence, accepted, event in zip(
                        loans, sources, accepted_rows, events
                    )
                ]
            )
        connection.check_constraints()
        self.assertEqual(
            m.PawnLoan.objects.filter(is_imported_closed_position=True).count(), count
        )
        for loan in m.PawnLoan.objects.filter(
            is_imported_closed_position=True
        ).order_by("pk")[:3]:
            self.assertEqual(
                get_pawn_loan_balance(
                    loan, as_of_date=self.today
                ).principal_outstanding,
                0,
            )

    def test_scale(self):
        count = int(os.environ.get("SUMMARY_SCALE_COUNT", "10000"))
        self.prepare_scale(count)
        gc.collect()

        baseline = rss_kib()
        samples = [baseline]
        stop = threading.Event()

        def sample():
            while not stop.wait(0.02):
                samples.append(rss_kib())

        observer = threading.Thread(target=sample, daemon=True)
        observer.start()
        started = time.perf_counter()
        try:
            with CaptureQueriesContext(connection) as queries:
                result = get_pawn_portfolio_summary(as_of_date=self.today)
        finally:
            elapsed = time.perf_counter() - started
            stop.set()
            observer.join()
        self.assertEqual(result.balance_error_count, 0)
        self.assertEqual(result.active_count, 0)
        self.assertEqual(result.total_principal_outstanding, 10000)
        self.assertLessEqual(
            len(queries), 1 + math.ceil((count + 1) / SUMMARY_BATCH_SIZE)
        )
        print(
            "SUMMARY_MEASUREMENT "
            + json.dumps(
                dict(
                    imported_closed_loans=count,
                    legacy_sources_with_retained_records=True,
                    seconds=round(elapsed, 3),
                    queries=len(queries),
                    batch_size=SUMMARY_BATCH_SIZE,
                    baseline_rss_mib=round(baseline / 1024, 2),
                    peak_rss_mib=round(max(samples) / 1024, 2),
                    incremental_rss_mib=round((max(samples) - baseline) / 1024, 2),
                    unavailable=result.balance_error_count,
                )
            ),
            flush=True,
        )
        self.assertLess(
            elapsed, 30, "Summary exceeds the local 30-second performance gate"
        )
        client = self.make_workspace_client()
        client.force_login(self.actor)
        started = time.perf_counter()
        response = client.get(
            reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug]),
            {"section": "summary", "as_of": self.today.isoformat()},
        )
        http_elapsed = time.perf_counter() - started
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["balance_error_count"], 0)
        self.assertEqual(response.context["report_summary"], result)
        print(
            "SUMMARY_HTTP_MEASUREMENT "
            + json.dumps(
                dict(
                    imported_closed_loans=count,
                    seconds=round(http_elapsed, 3),
                    status=response.status_code,
                )
            ),
            flush=True,
        )
        self.assertLess(http_elapsed, 30, "Summary HTTP request exceeds the local gate")
