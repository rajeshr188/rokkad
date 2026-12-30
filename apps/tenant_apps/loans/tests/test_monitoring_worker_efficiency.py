"""Bounded candidate rechecks retain currentness and fingerprint boundaries."""

from datetime import timedelta
from unittest.mock import patch

from django.db import connection
from django.test import TransactionTestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot, PawnLoan
from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT
from apps.tenant_apps.loans.services import risk_snapshots
from . import test_monitoring_operations as fixtures


class MonitoringWorkerEfficiencyTests(TransactionTestCase):
    setUp = fixtures.MonitoringOperationsTests.setUp
    drop_role = fixtures.MonitoringOperationsTests.drop_role
    restrict = fixtures.MonitoringOperationsTests.restrict
    add_invalidation_rows = fixtures.MonitoringOperationsTests.add_invalidation_rows

    def test_scoped_recheck_matches_full_selection_at_currentness_boundaries(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            unrelated = self.add_invalidation_rows(3)
            now = timezone.now()
            for case, status, day, contract, deadline, pending in (
                ("current", "CURRENT", self.today, SNAPSHOT_CONTRACT, None, False),
                ("stale", "STALE", self.today, SNAPSHOT_CONTRACT, None, True),
                ("error", "ERROR", self.today, SNAPSHOT_CONTRACT, None, True),
                (
                    "yesterday",
                    "CURRENT",
                    self.today - timedelta(days=1),
                    SNAPSHOT_CONTRACT,
                    None,
                    True,
                ),
                (
                    "old contract",
                    "CURRENT",
                    self.today,
                    "LOAN_RISK_SNAPSHOT_V12",
                    None,
                    True,
                ),
                (
                    "future evidence",
                    "CURRENT",
                    self.today,
                    SNAPSHOT_CONTRACT,
                    now + timedelta(hours=1),
                    False,
                ),
                (
                    "reached evidence",
                    "CURRENT",
                    self.today,
                    SNAPSHOT_CONTRACT,
                    now - timedelta(seconds=1),
                    True,
                ),
            ):
                with self.subTest(case=case):
                    LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
                        status=status,
                        as_of_date=day,
                        source_provenance={
                            "calculation_contract": contract,
                            "valuation": {
                                "next_evidence_at": (
                                    deadline.isoformat() if deadline else None
                                )
                            },
                        },
                    )
                    expected = tuple(
                        risk_snapshots._pending_loans(
                            PawnLoan.objects.all(), self.tenant.pk, self.today
                        )
                        .filter(pk=self.loan.pk)
                        .values_list("pk", flat=True)
                    )
                    with self.assertNumQueries(1):
                        actual = tuple(
                            risk_snapshots._pending_loans(
                                PawnLoan.objects.all(),
                                self.tenant.pk,
                                self.today,
                                loan_ids=(value for value in (self.loan.pk,)),
                            ).values_list("pk", flat=True)
                        )
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual, (self.loan.pk,) if pending else ())
                    self.assertFalse(set(actual) & {row.pk for row in unrelated})

    def test_empty_subset_and_missing_loans_are_not_assessed(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            with patch.object(risk_snapshots, "refresh_loan_risk_snapshot") as refresh:
                empty = risk_snapshots.reassess_pawn_loans_batch(
                    workspace_id=self.tenant.pk,
                    as_of_date=self.today,
                    loan_ids=iter(()),
                    batch_size=1,
                )
                self.assertEqual(empty, {"selected": 0, "current": 0, "errors": []})
                # A missing source identity must not resolve to an unrelated loan.
                missing = risk_snapshots.reassess_pawn_loans_batch(
                    workspace_id=self.tenant.pk,
                    as_of_date=self.today,
                    loan_ids=(self.loan.pk + 1000000,),
                    batch_size=1,
                )
                self.assertEqual(missing, empty)
                refresh.assert_not_called()

    def test_history_markers_match_independent_counts_and_maxima(self):
        from django.db.models import Count, Max

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.loan
            histories = {
                "events": loan.loan_events,
                "transaction_reviews": loan.transaction_reviews,
                "schedules": loan.repayment_schedules,
                "obligations": loan.repayment_obligations,
                "allocations": loan.obligation_allocations,
                "schedule_changes": loan.repayment_schedule_changes,
            }
            expected = {
                name: history.aggregate(count=Count("pk"), max_pk=Max("pk"))
                for name, history in histories.items()
            }
            self.assertGreater(expected["events"]["count"], 0)
            with self.assertNumQueries(1):
                self.assertEqual(
                    risk_snapshots._history_markers((loan.pk,), self.tenant.pk)[
                        loan.pk
                    ],
                    expected,
                )
            with self.assertRaises(ValueError):
                risk_snapshots._history_markers((loan.pk,), self.tenant.pk + 1)
        with self.assertRaises(ValueError):
            risk_snapshots._history_markers((loan.pk,), self.tenant.pk)

    def test_fingerprint_reuses_one_scoped_loan_read_and_still_changes_with_sources(
        self,
    ):
        with workspace_context(self.tenant.pk):
            self.restrict()
            with CaptureQueriesContext(connection) as queries:
                before = risk_snapshots._source_fingerprint(
                    self.loan.pk, self.tenant.pk, self.today
                )
            loan_reads = [
                row for row in queries if 'FROM "loans_pawnloan"' in row["sql"]
            ]
            self.assertLessEqual(len(queries), 7)
            self.assertEqual(len(loan_reads), 1)
            self.assertIn('"policy_snapshot_id"', loan_reads[0]["sql"])
            self.assertEqual(
                before,
                risk_snapshots._source_fingerprint(
                    self.loan.pk, self.tenant.pk, self.today
                ),
            )
            item = self.loan.collateral_items.first()
            item.description = "Corrected fictional description"
            item.save(update_fields=("description", "updated_at"))
            self.assertNotEqual(
                before,
                risk_snapshots._source_fingerprint(
                    self.loan.pk, self.tenant.pk, self.today
                ),
            )

    def test_page_and_locked_reads_keep_balance_item_policy_and_quote_evidence(self):
        from datetime import datetime, time
        from apps.tenant_apps.loans.models import PawnLoanCurrentBalance
        from apps.tenant_apps.rates.models import Rate

        with workspace_context(self.tenant.pk):
            self.restrict()
            current = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            balance = PawnLoanCurrentBalance.objects.get(loan=current)
            ids = (self.loan.pk, current.pk)
            with patch.object(
                risk_snapshots, "_fingerprints", wraps=risk_snapshots._fingerprints
            ) as encode:
                page = risk_snapshots._source_fingerprints(
                    ids, self.tenant.pk, self.today
                )
            payloads = {call.args[1]: call.args[2] for call in encode.call_args_list}
            self.assertEqual(set(payloads), set(ids))
            self.assertEqual(
                payloads[self.loan.pk]["appraisals"],
                {"count": 1, "max_pk": self.original.pk},
            )
            facts = payloads[current.pk]
            self.assertEqual(facts["policies"], [self.policy.pk])
            self.assertEqual(
                facts["loan"]["policy_snapshot_id"], current.policy_snapshot_id
            )
            for name in (
                "revision",
                "source_fingerprint",
                "source",
                "interest_review_required",
                "position_date",
                "principal_outstanding",
                "interest_outstanding",
                "fees_outstanding",
            ):
                self.assertEqual(
                    facts["loan"]["current_balance__" + name], getattr(balance, name)
                )
            self.assertEqual(facts["items"][0][0], current.collateral_items.get().pk)
            self.assertEqual(facts["rates"]["max_pk"], self.quote.pk)
            self.assertIsNotNone(page[current.pk].valuation)
            self.assertIsNone(page[self.loan.pk].valuation)
            for pk in ids:
                self.assertEqual(
                    page[pk],
                    risk_snapshots._source_fingerprint(pk, self.tenant.pk, self.today),
                )
            self.assertEqual(
                risk_snapshots._source_fingerprints([], self.tenant.pk, self.today), {}
            )
            with self.assertRaises(ValueError):
                risk_snapshots._source_fingerprints(ids, self.tenant.pk + 1, self.today)
            # A price just beyond the local day cannot enter today's evidence.
            midnight = timezone.make_aware(
                datetime.combine(self.today + timedelta(days=1), time.min)
            )
            Rate.objects.create(
                rate_source=self.source,
                buying_rate=3010,
                selling_rate=3110,
                effective_at=midnight,
            )
            self.assertEqual(
                page[current.pk],
                risk_snapshots._source_fingerprint(
                    current.pk, self.tenant.pk, self.today
                ),
            )
            Rate.objects.create(
                rate_source=self.source,
                buying_rate=3020,
                selling_rate=3120,
                effective_at=midnight - timedelta(seconds=1),
            )
            self.assertNotEqual(
                page[current.pk],
                risk_snapshots._source_fingerprint(
                    current.pk, self.tenant.pk, self.today
                ),
            )

    def test_later_correction_still_marks_the_original_quote_as_changed(self):
        from apps.tenant_apps.rates.models import Rate

        with workspace_context(self.tenant.pk):
            self.restrict()
            revised = Rate.objects.create(
                rate_source=self.source,
                supersedes=self.quote,
                buying_rate=3020,
                selling_rate=3120,
                recorded_by=self.actor,
                reason="Correct the effective date",
                effective_at=timezone.now() + timedelta(days=2),
            )
            self.assertEqual(
                risk_snapshots._rate_markers(
                    self.tenant.pk, self.today, {Rate.Metal.GOLD}
                ),
                {"count": 2, "max_pk": revised.pk, "latest": revised.timestamp},
            )
            self.assertEqual(
                risk_snapshots._rate_markers(self.tenant.pk, self.today, set()),
                {"count": 0, "max_pk": None, "latest": None},
            )
