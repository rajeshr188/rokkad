"""Scheduling hints never change balances, currentness or tenant authority."""

from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from django.db import connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.forms.models import model_to_dict
from django.test import TransactionTestCase
from django.utils import timezone

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot, LoanRiskAlert
from apps.tenant_apps.loans.selectors.monitoring_readiness import (
    get_monitoring_readiness,
)
from apps.tenant_apps.loans.services import risk_jobs, risk_snapshots
from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
from apps.tenant_apps.loans.services.risk_scheduling import (
    invalidate_risk_snapshots,
    next_midnight,
    reconcile_risk_schedule,
    scheduled_loan_ids,
)
from apps.tenant_apps.rates.models import Rate
from . import test_monitoring_operations as fixtures
from . import test_collateral_reappraisal as collateral

INPUTS = "apps.tenant_apps.loans.services.risk_snapshots.get_pawn_loan_financial_inputs"


class RiskSchedulingTests(TransactionTestCase):
    setUp = fixtures.MonitoringOperationsTests.setUp
    drop_role = fixtures.MonitoringOperationsTests.drop_role
    restrict = fixtures.MonitoringOperationsTests.restrict
    add_invalidation_rows = fixtures.MonitoringOperationsTests.add_invalidation_rows

    def snapshot(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            return LoanRiskSnapshot.objects.get(loan=self.loan)

    def run_pass(self, **kwargs):
        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
        try:
            return reassess_pawn_loans_pass(
                workspace_id=self.tenant.pk,
                as_of_date=timezone.localdate(),
                batch_size=10,
                **kwargs,
            )
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")

    def test_success_waits_until_midnight_and_changes_make_it_due_now(self):
        self.assertEqual(self.run_pass()["current"], 1)
        snapshot = self.snapshot()
        self.assertEqual(snapshot.failure_count, 0)
        self.assertEqual(snapshot.refresh_due_at, next_midnight(self.today))
        self.assertEqual(self.run_pass()["selected"], 0)
        with workspace_context(self.tenant.pk):
            self.restrict()
            item = self.loan.collateral_items.first()
            item.description = "New fictional collateral detail"
            item.save(update_fields=("description", "updated_at"))
        self.assertLessEqual(self.snapshot().refresh_due_at, timezone.now())
        self.assertEqual(self.run_pass()["current"], 1)
        tomorrow = next_midnight(self.today) + timedelta(seconds=1)
        with patch("django.utils.timezone.now", return_value=tomorrow):
            self.assertEqual(self.run_pass()["current"], 1)
            self.assertEqual(self.snapshot().as_of_date, self.today + timedelta(days=1))

    def test_review_preserves_open_alert_through_rollover_and_unknown_then_recovers(
        self,
    ):
        from apps.tenant_apps.loans.models import PawnLoanNotice
        from apps.tenant_apps.loans.selectors.monitoring_comparison import (
            compare_batch,
            open_alert_profile,
        )

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
            with self.assertRaises(ValueError):
                compare_batch(self.tenant.pk + 1, (loan.pk,), self.today)
        with self.assertRaisesMessage(
            risk_snapshots.RiskSnapshotRefreshError, "restricted runtime"
        ):
            reassess_pawn_loans_pass(
                workspace_id=self.tenant.pk,
                as_of_date=self.today,
                review_portfolio=True,
            )
        result = self.run_pass(review_portfolio=True)
        self.assertEqual((result["reviewed"], result["current"]), (2, 2), result)
        with workspace_context(self.tenant.pk):
            self.restrict()
            initial = LoanRiskSnapshot.objects.get(loan=loan)
            alert = loan.risk_alerts.get(alert_kind="LTV_BREACH", status="OPEN")
            events = loan.risk_events.count()
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )

        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
            try:
                profile = compare_live(self.tenant.pk, alerts=True)
                self.assertEqual(
                    sum(
                        group["count"]
                        for group in profile
                        if group["kind"] == "LTV_BREACH"
                        and group["saved_evidence"] == "supported"
                    ),
                    1,
                )
            finally:
                cursor.execute("RESET ROLE")
        tomorrow = next_midnight(self.today)
        with patch("django.utils.timezone.now", return_value=tomorrow):
            # Only the retained appraisal fixture needs its daily check.
            self.assertEqual(self.run_pass(review_portfolio=True)["current"], 1)
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertEqual(loan.risk_events.count(), events)
                self.assertEqual(
                    LoanRiskSnapshot.objects.get(loan=loan).assessed_at,
                    initial.assessed_at,
                )
        expired = tomorrow + timedelta(days=self.policy.rate_freshness_days)
        with patch("django.utils.timezone.now", return_value=expired):
            self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertIn(
                    "VALUATION_UNKNOWN", LoanRiskSnapshot.objects.get(loan=loan).flags
                )
                alert.refresh_from_db()
                self.assertEqual(alert.status, "OPEN")
                unknown = [
                    group
                    for group in open_alert_profile(
                        self.tenant.pk, timezone.localdate()
                    )
                    if group["saved_evidence"] == "coverage_unknown"
                ]
                self.assertTrue(unknown)
                for group in unknown:
                    self.assertIn("Check current evidence", group["owner_action"])
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=3000,
                    selling_rate=3200,
                    effective_at=expired,
                )
            self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
            self.assertEqual(self.run_pass(review_portfolio=True)["selected"], 0)
            with workspace_context(self.tenant.pk):
                self.restrict()
                alert.refresh_from_db()
                self.assertEqual(alert.status, "RESOLVED")
                self.assertTrue(alert.resolved_by_event_id)
                self.assertFalse(
                    loan.risk_events.filter(
                        event_type="COLLATERAL_SHORTFALL_CHANGED"
                    ).exists()
                )
                self.assertFalse(PawnLoanNotice.objects.exists())

    def test_review_skips_small_price_change_and_rechecks_after_interruption(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        self.assertEqual(self.run_pass(review_portfolio=True)["current"], 2)
        with workspace_context(self.tenant.pk):
            self.restrict()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3010, selling_rate=3200
            )
        self.assertEqual(self.run_pass(review_portfolio=True)["current"], 1)
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(LoanRiskSnapshot.objects.get(loan=loan).status, "STALE")
            events = loan.risk_events.count()
            dip = Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        # A committed move and reversal between observations remains in
        # quote history but cannot establish a past observation or cure.
        with workspace_context(self.tenant.pk):
            self.restrict()
            rebound = Rate.objects.create(
                rate_source=self.source, buying_rate=3010, selling_rate=3200
            )
        self.assertEqual(self.run_pass(review_portfolio=True)["current"], 1)
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(
                list(
                    Rate.objects.filter(pk__in=(dip.pk, rebound.pk))
                    .order_by("pk")
                    .values_list("buying_rate", flat=True)
                ),
                [500, 3010],
            )
            self.assertEqual(loan.risk_events.count(), events)
            self.assertFalse(loan.risk_alerts.exists())
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            workspace_context(self.tenant.pk),
        ):
            self.restrict()
            type(loan).objects.select_for_update().get(pk=loan.pk)

            def locked():
                try:
                    return self.run_pass(review_portfolio=True)
                finally:
                    connections.close_all()

            result = pool.submit(locked).result(timeout=20)
            self.assertEqual(result["skipped"], 1)
            self.assertFalse(loan.risk_alerts.exists())
        with patch(
            "apps.tenant_apps.loans.services.risk_jobs._refresh",
            side_effect=KeyboardInterrupt,
        ):
            with self.assertRaises(KeyboardInterrupt):
                self.run_pass(review_portfolio=True)
        self.assertEqual(self.run_pass(review_portfolio=True)["current"], 1)
        self.assertEqual(self.run_pass(review_portfolio=True)["current"], 0)
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(
                loan.risk_alerts.filter(alert_kind="LTV_BREACH", status="OPEN").count(),
                1,
            )
            entry = loan.risk_events.get(event_type="LTV_CRITICAL_ENTERED")
            self.assertIs(entry.metadata["old_shortfall"], False)
            self.assertIs(entry.metadata["new_shortfall"], True)

    def test_review_reuses_live_position_with_full_daily_evidence(self):
        self.assertEqual(self.run_pass()["current"], 1)
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        # The appraisal fixture still needs its own detailed refresh.
        with patch("django.utils.timezone.now", return_value=timezone.now()):
            with patch.object(
                risk_snapshots,
                "refresh_loan_risk_snapshot",
                wraps=risk_snapshots.refresh_loan_risk_snapshot,
            ) as detailed:
                result = self.run_pass(review_portfolio=True)
                self.assertEqual(result["current"], 2, result)
                detailed.assert_called_once_with(self.loan.pk, as_of_date=self.today)
            with workspace_context(self.tenant.pk):
                self.restrict()
                reviewed = LoanRiskSnapshot.objects.get(loan=loan)
                alert = loan.risk_alerts.get(status="OPEN")
                with patch.object(
                    risk_snapshots, "reusable_metal_valuation", return_value=None
                ):
                    ordinary = risk_snapshots.refresh_loan_risk_snapshot(
                        loan.pk, as_of_date=self.today
                    )
                self.assertEqual(model_to_dict(reviewed), model_to_dict(ordinary))
                self.assertEqual(loan.risk_alerts.get(status="OPEN").pk, alert.pk)
                self.assertEqual(loan.risk_events.count(), 1)

    def test_simulated_quote_cannot_become_persisted_evidence(self):
        from decimal import Decimal
        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            sources = risk_snapshots._source_fingerprint(
                loan.pk, self.tenant.pk, self.today
            )
            rows, errors = live_risk([loan.pk], trial_rates={"GOLD": Decimal("500")})
            self.assertFalse(errors)
            self.assertEqual(rows[loan.pk].assessment.severity, "CRITICAL")
            prepared = (sources, rows[loan.pk])
            with self.assertRaises(risk_snapshots.RiskSnapshotRefreshError):
                risk_snapshots._publish_review(
                    self.tenant.pk + 1, self.today, loan.pk, prepared
                )
            self.assertIsNone(
                risk_snapshots._publish_review(
                    self.tenant.pk, self.today, loan.pk, prepared
                )
            )
            self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())
            self.assertFalse(loan.risk_events.exists())
            self.assertFalse(loan.risk_alerts.exists())

    def test_new_rate_after_page_read_cannot_clear_existing_alert(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
        with workspace_context(self.tenant.pk):
            self.restrict()
            alert = loan.risk_alerts.get(status="OPEN")
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )

        refresh = risk_jobs._refresh

        def correct_then_claim(*args, **kwargs):
            self.assertIn(loan.pk, kwargs["prepared"])
            with workspace_context(self.tenant.pk):
                Rate.objects.create(
                    rate_source=self.source, buying_rate=450, selling_rate=550
                )
            return refresh(*args, **kwargs)

        with patch.object(risk_jobs, "_refresh", side_effect=correct_then_claim):
            self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(
                LoanRiskSnapshot.objects.get(loan=loan).collateral_value, 450
            )
            self.assertEqual(loan.risk_alerts.get(status="OPEN").pk, alert.pk)
            self.assertFalse(
                loan.risk_events.filter(event_type="LTV_CRITICAL_CURED").exists()
            )

    def test_payment_between_review_and_claim_recalculates_only_changed_loan(self):
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )

        with workspace_context(self.tenant.pk):
            self.restrict()
            make = fixtures.MonitoringOperationsTests.current_monitoring_loan
            paid = make(self, "PAID")
            other = make(self, "OTHER")
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        refresh = risk_jobs._refresh

        def pay_then_claim(*args, **kwargs):
            with workspace_context(self.tenant.pk):
                record_current_state_payment(
                    paid.pk,
                    actor=self.actor,
                    payment_date=self.today,
                    principal_paid=700,
                    expected_revision=paid.current_balance.revision,
                    recognize_interest=False,
                )
            return refresh(*args, **kwargs)

        with (
            patch.object(risk_jobs, "_refresh", side_effect=pay_then_claim),
            patch.object(
                risk_snapshots,
                "refresh_loan_risk_snapshot",
                wraps=risk_snapshots.refresh_loan_risk_snapshot,
            ) as detailed,
        ):
            result = self.run_pass(review_portfolio=True)
            self.assertEqual(result["current"], 3, result)
            self.assertEqual(
                [call.args[0] for call in detailed.call_args_list],
                [self.loan.pk, paid.pk],
            )
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(LoanRiskSnapshot.objects.get(loan=paid).exposure, 225)
            self.assertFalse(paid.risk_alerts.exists())
            self.assertEqual(other.risk_alerts.get().severity, "CRITICAL")

    def test_review_rolls_back_alert_and_evidence_when_scheduled_price_arrives(self):
        instant = timezone.now().replace(hour=10, minute=0)
        future = instant + timedelta(hours=1)
        with patch("django.utils.timezone.now", return_value=instant) as clock:
            with workspace_context(self.tenant.pk):
                self.restrict()
                loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
                for at, value in ((instant, 500), (future, 3000)):
                    clock.return_value = (
                        instant - timedelta(minutes=1) if at == instant else instant
                    )
                    Rate.objects.create(
                        rate_source=self.source,
                        buying_rate=value,
                        selling_rate=value + 100,
                        effective_at=at,
                    )
            persist = risk_snapshots._persist_transitions

            def cross_boundary(snapshot, *args):
                persist(snapshot, *args)
                if snapshot.loan_id == loan.pk:
                    clock.return_value = future

            with patch.object(
                risk_snapshots, "_persist_transitions", side_effect=cross_boundary
            ):
                result = self.run_pass(review_portfolio=True)
            self.assertEqual(
                [error["loan_id"] for error in result["errors"]], [loan.pk]
            )
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertFalse(LoanRiskSnapshot.objects.filter(loan=loan).exists())
                self.assertFalse(loan.risk_events.exists())
                self.assertFalse(loan.risk_alerts.exists())
            self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertEqual(
                    LoanRiskSnapshot.objects.get(loan=loan).collateral_value, 3000
                )
                self.assertFalse(loan.risk_alerts.exists())

    def test_review_records_shortfall_crossings_within_one_critical_alert(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
        # One gram secures 925. Equality clears the deficit, not the LTV breach.
        for price in (1000, 900, 925, 950):
            with workspace_context(self.tenant.pk):
                self.restrict()
                Rate.objects.create(
                    rate_source=self.source, buying_rate=price, selling_rate=1050
                )
            self.assertFalse(self.run_pass(review_portfolio=True)["errors"])
        with workspace_context(self.tenant.pk):
            self.restrict()
            alert = loan.risk_alerts.get()
            self.assertEqual((alert.status, alert.severity), ("OPEN", "CRITICAL"))
            self.assertEqual(alert.source_event.event_type, "ASSESSMENT_INITIALIZED")
            self.assertEqual(
                list(
                    loan.risk_events.filter(event_type="COLLATERAL_SHORTFALL_CHANGED")
                    .order_by("pk")
                    .values_list("old_value", "new_value")
                ),
                [
                    ({"value": False}, {"value": True}),
                    ({"value": True}, {"value": False}),
                ],
            )

    def test_scheduled_evidence_is_due_before_midnight(self):
        instant = timezone.now()
        future = instant + timedelta(minutes=1)
        with workspace_context(self.tenant.pk):
            self.restrict()
            with patch("django.utils.timezone.now", return_value=future):
                collateral.CollateralReappraisalTests.reassess(self)
        with patch("django.utils.timezone.now", return_value=instant):
            self.assertEqual(self.run_pass()["current"], 1)
            self.assertEqual(
                self.snapshot().refresh_due_at, min(future, next_midnight(self.today))
            )
            self.assertEqual(self.run_pass(reconcile=False)["selected"], 0)
        with patch("django.utils.timezone.now", return_value=future):
            self.assertEqual(self.run_pass()["current"], 1)

    def test_error_backoff_persists_without_hiding_failure(self):
        instant = timezone.now()
        with patch(
            INPUTS, side_effect=ValueError("Fictional unsupported evidence")
        ) as inputs:
            for failures, minutes in ((1, 5), (2, 15), (3, 60), (3, 60)):
                with patch("django.utils.timezone.now", return_value=instant):
                    result = self.run_pass()
                    self.assertEqual(len(result["errors"]), 1)
                    snapshot = self.snapshot()
                    self.assertEqual(snapshot.status, "ERROR")
                    self.assertIsNone(snapshot.exposure)
                    self.assertEqual(snapshot.failure_count, failures)
                    expected = min(
                        instant + timedelta(minutes=minutes),
                        next_midnight(timezone.localdate()),
                    )
                    self.assertEqual(snapshot.refresh_due_at, expected)
                    calls = inputs.call_count
                    self.assertEqual(self.run_pass()["selected"], 0)
                    review = self.run_pass(review_portfolio=True)
                    self.assertEqual((review["selected"], review["skipped"]), (0, 1))
                    self.assertEqual(inputs.call_count, calls)
                    with workspace_context(self.tenant.pk):
                        self.restrict()
                        self.assertTrue(
                            LoanRiskAlert.objects.filter(
                                loan=self.loan,
                                status="OPEN",
                                alert_kind="ASSESSMENT_FAILURE",
                            ).exists()
                        )
                        readiness = get_monitoring_readiness(workspace=self.tenant)
                        self.assertEqual(readiness["pending_count"], 1)
                        self.assertEqual(readiness["deferred_errors"], 1)
                        self.assertEqual(readiness["eligible_now"], 0)
                instant = snapshot.refresh_due_at

    def test_source_change_resets_error_delay_and_manual_retry_still_works(self):
        with patch(INPUTS, side_effect=ValueError("Fictional blocker")):
            self.run_pass()
        error = self.snapshot().error_message
        self.assertEqual(self.run_pass()["selected"], 0)
        with workspace_context(self.tenant.pk):
            self.restrict()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3400, selling_rate=3500
            )
        snapshot = self.snapshot()
        self.assertEqual(
            (snapshot.status, snapshot.failure_count, snapshot.error_message),
            ("ERROR", 0, error),
        )
        self.assertLessEqual(snapshot.refresh_due_at, timezone.now())
        self.assertEqual(self.run_pass()["current"], 1)
        with patch(INPUTS, side_effect=ValueError("Fictional blocker")):
            with workspace_context(self.tenant.pk):
                self.restrict()
                with self.assertRaises(risk_snapshots.RiskSnapshotRefreshError):
                    risk_snapshots.refresh_loan_risk_snapshot(
                        self.loan.pk, as_of_date=self.today
                    )
        self.assertEqual(self.run_pass()["selected"], 0)
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(
                risk_snapshots.reassess_pawn_loans_batch(
                    workspace_id=self.tenant.pk,
                    as_of_date=self.today,
                    loan_ids=(self.loan.pk,),
                )["current"],
                1,
            )
        self.assertEqual(self.snapshot().failure_count, 0)

    def test_late_error_cannot_publish_or_delay_new_source_evidence(self):
        self.run_pass()
        with workspace_context(self.tenant.pk):
            self.restrict()
            invalidate_risk_snapshots(
                LoanRiskSnapshot.objects.filter(loan=self.loan),
                message="Test source change",
            )

        def changed_then_failed(*args, **kwargs):
            Rate.objects.create(
                rate_source=self.source, buying_rate=3400, selling_rate=3500
            )
            raise ValueError("Failure on the old inputs")

        with patch(INPUTS, side_effect=changed_then_failed):
            self.assertEqual(len(self.run_pass()["errors"]), 1)
        snapshot = self.snapshot()
        self.assertEqual(snapshot.status, "STALE")
        self.assertTrue(snapshot.assessment_fingerprint)
        self.assertEqual(snapshot.failure_count, 0)
        self.assertLessEqual(snapshot.refresh_due_at, timezone.now())
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertFalse(
                LoanRiskAlert.objects.filter(
                    loan=self.loan, alert_kind="ASSESSMENT_FAILURE"
                ).exists()
            )
        self.assertEqual(self.run_pass()["current"], 1)

    def test_reconciliation_repairs_missed_hint_and_preserves_error_backoff(self):
        self.run_pass()
        with workspace_context(self.tenant.pk):
            self.restrict()
            LoanRiskSnapshot.objects.filter(loan=self.loan).update(status="STALE")
        self.assertEqual(self.run_pass(reconcile=False)["selected"], 0)
        self.assertEqual(self.run_pass(reconcile=True)["current"], 1)
        with patch(INPUTS, side_effect=ValueError("Fictional failure")):
            with workspace_context(self.tenant.pk):
                self.restrict()
                with self.assertRaises(risk_snapshots.RiskSnapshotRefreshError):
                    risk_snapshots.refresh_loan_risk_snapshot(
                        self.loan.pk, as_of_date=self.today
                    )
        before = self.snapshot()
        self.assertEqual(self.run_pass(reconcile=True)["selected"], 0)
        after = self.snapshot()
        self.assertEqual(
            (after.refresh_due_at, after.failure_count),
            (before.refresh_due_at, before.failure_count),
        )

    def test_invalidation_rollback_keeps_error_backoff_and_diagnostic(self):
        with patch(INPUTS, side_effect=ValueError("Original failure")):
            self.run_pass()
        original = model_to_dict(self.snapshot())
        with workspace_context(self.tenant.pk):
            self.restrict()
            with self.assertRaisesMessage(ValueError, "rollback"):
                with transaction.atomic():
                    invalidate_risk_snapshots(
                        LoanRiskSnapshot.objects.all(), message="Tentative evidence"
                    )
                    raise ValueError("rollback")
        self.assertEqual(model_to_dict(self.snapshot()), original)

    def test_repeated_invalidations_keep_the_earliest_due_time(self):
        self.run_pass()
        instant = timezone.now()
        with workspace_context(self.tenant.pk):
            self.restrict()
            for at in (instant, instant + timedelta(seconds=30)):
                with patch("django.utils.timezone.now", return_value=at):
                    invalidate_risk_snapshots(
                        LoanRiskSnapshot.objects.filter(loan=self.loan),
                        message="Repeated source change",
                    )
            self.assertEqual(
                LoanRiskSnapshot.objects.get(loan=self.loan).refresh_due_at, instant
            )

    def test_reconciliation_skips_a_locked_error_writer_without_clearing_backoff(self):
        self.run_pass()
        with workspace_context(self.tenant.pk):
            self.restrict()
            LoanRiskSnapshot.objects.filter(loan=self.loan).update(status="STALE")
        locked, release = Event(), Event()

        def fail_refresh():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()

                    def observe(execute, sql, params, many, context):
                        result = execute(sql, params, many, context)
                        if (
                            'FROM "loans_loanrisksnapshot"' in sql
                            and "FOR UPDATE" in sql
                        ):
                            locked.set()
                            if not release.wait(15):
                                raise AssertionError("Error writer was not released")
                        return result

                    with (
                        patch(INPUTS, side_effect=ValueError("Concurrent failure")),
                        connection.execute_wrapper(observe),
                    ):
                        with self.assertRaises(risk_snapshots.RiskSnapshotRefreshError):
                            risk_snapshots.refresh_loan_risk_snapshot(
                                self.loan.pk, as_of_date=self.today
                            )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(fail_refresh)
            try:
                self.assertTrue(locked.wait(15))
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    self.assertEqual(
                        reconcile_risk_schedule(
                            workspace_id=self.tenant.pk,
                            as_of_date=self.today,
                            batch_size=10,
                        ),
                        0,
                    )
            finally:
                release.set()
            future.result(timeout=15)
        snapshot = self.snapshot()
        self.assertEqual((snapshot.status, snapshot.failure_count), ("ERROR", 1))
        self.assertGreater(snapshot.refresh_due_at, timezone.now())

    def test_due_selection_and_reconciliation_are_bounded_and_context_scoped(self):
        with self.assertRaises(ValueError):
            scheduled_loan_ids(
                workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=1
            )
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.add_invalidation_rows(3)
            LoanRiskSnapshot.objects.update(
                status="STALE", refresh_due_at=timezone.now() + timedelta(hours=1)
            )
            self.assertEqual(
                reconcile_risk_schedule(
                    workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=2
                ),
                2,
            )
            self.assertEqual(
                len(
                    scheduled_loan_ids(
                        workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=2
                    )
                ),
                2,
            )

    def test_additive_migration_reverse_upgrade_preserves_assessment_and_rls(self):
        self.run_pass()
        before = model_to_dict(self.snapshot())
        for name in ("refresh_due_at", "failure_count"):
            before.pop(name)
        # Exercise only 0099's columns and index. Rewinding the whole graph
        # would cross irreversible 0144. PostgreSQL rolls back the DDL too.
        loader = MigrationExecutor(connection).loader
        migration = loader.get_migration("loans", "0099_risk_refresh_schedule")
        state = loader.project_state(migration.dependencies)
        with transaction.atomic():
            with connection.schema_editor() as editor:
                migration.unapply(state, editor)
            with connection.schema_editor() as editor:
                migration.apply(state, editor)
            after = model_to_dict(self.snapshot())
            self.assertIsNone(after.pop("refresh_due_at"))
            self.assertEqual(after.pop("failure_count"), 0)
            self.assertEqual(after, before)
            transaction.set_rollback(True)
        self.assertEqual(self.run_pass()["selected"], 0)
