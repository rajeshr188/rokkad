"""Scheduling hints never change balances, currentness or tenant authority."""

from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from django.db import connection, connections, transaction
from django.db.migrations.executor import MigrationExecutor
from django.forms.models import model_to_dict
from django.template.loader import render_to_string
from django.test import TransactionTestCase
from django.utils import timezone

from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot, LoanRiskAlert
from apps.tenant_apps.loans.selectors.monitoring_readiness import (
    get_monitoring_readiness,
)
from apps.tenant_apps.loans.services import risk_snapshots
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

    def test_same_band_reprice_only_resumes_verified_deadline(self):
        from apps.tenant_apps.loans.selectors.live_risk import live_risk
        from apps.tenant_apps.loans.selectors.risk_portfolio import snapshot_is_current
        from apps.tenant_apps.loans.services.risk_communication_readiness import (
            assess_risk_alert_communication_readiness,
        )

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            other = fixtures.MonitoringOperationsTests.current_monitoring_loan(
                self, "SERVICED"
            )
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        self.assertEqual(self.run_pass(material=True)["current"], 3)
        with workspace_context(self.tenant.pk):
            self.restrict()
            row = LoanRiskSnapshot.objects.get(loan=loan)
            before = model_to_dict(row)
            alert = LoanRiskAlert.objects.get(loan=loan, status="OPEN")
            identity = alert.pk, alert.source_event_id
            invalidate_risk_snapshots(
                LoanRiskSnapshot.objects.filter(loan=other), message="Balance change"
            )
            Rate.objects.create(
                rate_source=self.source, buying_rate=510, selling_rate=560
            )
        result = self.run_pass(material=True)
        self.assertEqual(result, dict(selected=3, current=2, screened=1, errors=[]))
        self.assertEqual(self.run_pass(material=True)["selected"], 0)
        with workspace_context(self.tenant.pk):
            self.restrict()
            row.refresh_from_db()
            self.assertFalse(snapshot_is_current(row, self.today))
            self.assertEqual(row.status, "STALE")
            for key in (
                "refresh_due_at",
                "source_provenance",
                "assessment_fingerprint",
                "collateral_value",
                "as_of_date",
            ):
                self.assertEqual(model_to_dict(row)[key], before[key])
            self.assertEqual(
                live_risk([loan.pk])[0][loan.pk].collateral.eligible_collateral_value,
                510,
            )
            self.assertFalse(
                assess_risk_alert_communication_readiness(alert.pk).eligible
            )
            self.assertEqual(loan.risk_events.count(), 1)
            self.assertEqual(
                get_monitoring_readiness(workspace=self.tenant)["deferred_material"], 1
            )
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        self.assertEqual(self.run_pass(material=True)["current"], 3)
        with workspace_context(self.tenant.pk):
            self.restrict()
            alert.refresh_from_db()
            self.assertEqual((alert.pk, alert.source_event_id), identity)
            self.assertEqual(alert.status, "RESOLVED")

    def test_rate_screen_skips_servicing_lock_and_restarts_after_expiry(self):
        from apps.tenant_apps.loans.services.risk_jobs import _screen_repricing

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        self.assertEqual(self.run_pass(material=True)["current"], 2)
        with workspace_context(self.tenant.pk):
            self.restrict()
            alert = LoanRiskAlert.objects.get(loan=loan, status="OPEN")
            Rate.objects.create(
                rate_source=self.source, buying_rate=510, selling_rate=560
            )

        def check_price():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    return _screen_repricing(self.tenant.pk, self.today, (loan.pk,))
            finally:
                connections.close_all()

        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            workspace_context(self.tenant.pk),
        ):
            self.restrict()
            type(loan).objects.select_for_update().get(pk=loan.pk)
            self.assertEqual(pool.submit(check_price).result(timeout=15), set())
        with workspace_context(self.tenant.pk):
            self.restrict()
            with transaction.atomic():
                self.assertEqual(
                    _screen_repricing(self.tenant.pk, self.today, (loan.pk,)), {loan.pk}
                )
                transaction.set_rollback(True)
            self.assertLessEqual(
                LoanRiskSnapshot.objects.get(loan=loan).refresh_due_at, timezone.now()
            )
        self.assertEqual(self.run_pass(material=True)["screened"], 1)
        # The worker misses the expiry. A missing price cannot establish recovery.
        late = next_midnight(
            self.today + timedelta(days=max(8, self.policy.rate_freshness_days))
        )
        with patch("django.utils.timezone.now", return_value=late):
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            with workspace_context(self.tenant.pk):
                self.restrict()
                saved = LoanRiskSnapshot.objects.get(loan=loan)
                self.assertIn("VALUATION_UNKNOWN", saved.flags)
                alert.refresh_from_db()
                self.assertEqual(alert.status, "OPEN")
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=3000,
                    selling_rate=3200,
                    effective_at=late,
                )
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            self.assertEqual(self.run_pass(material=True)["selected"], 0)
            with workspace_context(self.tenant.pk):
                self.restrict()
                alert.refresh_from_db()
                self.assertEqual(alert.status, "RESOLVED")
                self.assertIsNotNone(alert.resolved_by_event_id)

    def test_material_alert_persists_until_repricing_and_recovers_once(self):
        from apps.tenant_apps.loans.selectors.risk_portfolio import snapshot_is_current
        from apps.tenant_apps.loans.services.risk_communication_readiness import (
            assess_risk_alert_communication_readiness,
        )

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        self.assertEqual(self.run_pass(material=True)["current"], 2)
        with workspace_context(self.tenant.pk):
            self.restrict()
            alert = LoanRiskAlert.objects.get(loan=loan, status="OPEN")
            identity = (alert.pk, alert.source_event_id)
            self.assertEqual(alert.severity, "CRITICAL")
            old = LoanRiskSnapshot.objects.get(loan=loan)
            self.assertGreater(old.refresh_due_at, next_midnight(self.today))
        from apps.tenant_apps.loans.management.commands.monitoring_status import (
            compare_live,
        )

        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
            try:
                profile = compare_live(self.tenant.pk, alerts=True)
                self.assertEqual(
                    sum(
                        row["count"]
                        for row in profile
                        if row["kind"] == "LTV_BREACH"
                        and row["saved_evidence"] == "supported"
                    ),
                    1,
                )
            finally:
                cursor.execute("RESET ROLE")
        instant = next_midnight(self.today) + timedelta(hours=1)
        with patch("django.utils.timezone.now", return_value=instant):
            self.assertEqual(self.run_pass(material=True)["current"], 1)
            with workspace_context(self.tenant.pk):
                self.restrict()
                state = get_monitoring_readiness(
                    workspace=self.tenant, include_scopes=False
                )
                self.assertEqual(state["deferred_material"], 1)
                self.assertEqual(state["eligible_now"], 0)
                old.refresh_from_db()
                self.assertFalse(snapshot_is_current(old, timezone.localdate()))
                self.assertEqual(old.as_of_date, self.today)
                self.assertFalse(
                    assess_risk_alert_communication_readiness(alert.pk).eligible
                )
                alert.refresh_from_db()
                self.assertEqual((alert.pk, alert.source_event_id), identity)
                self.assertEqual(alert.status, "OPEN")
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=3000,
                    selling_rate=3200,
                    effective_at=instant,
                )
            self.assertEqual(
                self.run_pass(material=True, reconcile=False)["current"], 2
            )
            self.assertEqual(self.run_pass(material=True)["selected"], 0)
            with workspace_context(self.tenant.pk):
                self.restrict()
                alert.refresh_from_db()
                self.assertEqual(alert.status, "RESOLVED")
                self.assertIsNotNone(alert.resolved_by_event_id)
                self.assertEqual((alert.pk, alert.source_event_id), identity)

    def test_material_dpd_deadline_uses_live_days_and_preserves_alert_identity(self):
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
        from apps.tenant_apps.loans.selectors.live_risk import live_risk

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            loan.loan_date = add_calendar_months(self.today - timedelta(days=25), -6)
            loan.save(update_fields=["loan_date"])
            maturity = add_calendar_months(loan.loan_date, 6)
            deadline = next_midnight(maturity + timedelta(days=29))
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        self.assertEqual(self.run_pass(material=True)["current"], 2)
        with workspace_context(self.tenant.pk):
            self.restrict()
            row = LoanRiskSnapshot.objects.get(loan=loan)
            self.assertEqual(row.refresh_due_at, deadline)
            alerts = LoanRiskAlert.objects.filter(loan=loan, status="OPEN").order_by(
                "pk"
            )
            old = list(alerts.values_list("pk", "source_event_id"))
            self.assertEqual(len(old), 2)
        with patch(
            "django.utils.timezone.now", return_value=deadline - timedelta(hours=1)
        ):
            self.assertEqual(self.run_pass(material=True)["current"], 1)
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertEqual(live_risk([loan.pk])[0][loan.pk].days_past_due, 29)
                row.refresh_from_db()
                self.assertLess(row.days_past_due, 29)
        with patch("django.utils.timezone.now", return_value=deadline):
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            with workspace_context(self.tenant.pk):
                self.restrict()
                row.refresh_from_db()
                self.assertEqual(row.days_past_due, 30)
                self.assertEqual(
                    loan.risk_events.filter(event_type="DPD_BUCKET_CHANGED").count(), 1
                )
                self.assertEqual(list(alerts.values_list("pk", "source_event_id")), old)
        with patch(
            "django.utils.timezone.now", return_value=deadline + timedelta(days=1)
        ):
            self.assertEqual(self.run_pass()["current"], 2)

    def test_material_restart_and_changed_alert_evidence_fail_closed(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=500, selling_rate=550
            )
        # Interrupt the optional post-pass after the assessment transaction.
        with patch(
            "apps.tenant_apps.loans.services.risk_jobs.compare_batch",
            side_effect=KeyboardInterrupt,
        ):
            with self.assertRaises(KeyboardInterrupt):
                self.run_pass(material=True)
        with workspace_context(self.tenant.pk):
            self.restrict()
            row = LoanRiskSnapshot.objects.get(loan=loan)
            self.assertEqual(row.refresh_due_at, next_midnight(self.today))
            alert = LoanRiskAlert.objects.get(loan=loan)
        with patch("django.utils.timezone.now", return_value=next_midnight(self.today)):
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            with workspace_context(self.tenant.pk):
                self.restrict()
                row.refresh_from_db()
                self.assertIn("material_v1", row.source_provenance)
                LoanRiskAlert.objects.filter(pk=alert.pk).update(severity="HIGH")
        with patch(
            "django.utils.timezone.now",
            return_value=next_midnight(self.today + timedelta(days=1)),
        ):
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            with workspace_context(self.tenant.pk):
                self.restrict()
                alert.refresh_from_db()
                self.assertEqual(alert.severity, "CRITICAL")
                self.assertEqual(loan.risk_alerts.count(), 1)
                self.assertEqual(loan.risk_events.count(), 1)
        expiry = next_midnight(
            self.today + timedelta(days=self.policy.rate_freshness_days)
        )
        with patch("django.utils.timezone.now", return_value=expiry):
            self.assertEqual(self.run_pass(material=True)["current"], 2)
            with workspace_context(self.tenant.pk):
                self.restrict()
                alert.refresh_from_db()
                row.refresh_from_db()
                self.assertEqual(alert.status, "OPEN")
                self.assertIn("VALUATION_UNKNOWN", row.flags)
                self.assertNotIn("material_v1", row.source_provenance)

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

    def test_quiet_comparison_skips_busy_workspace_and_rejects_wrong_scope(self):
        from apps.orgs.models import Company
        from apps.tenant_apps.loans.selectors.monitoring_comparison import compare_batch
        from apps.tenant_apps.loans.services.risk_jobs import _schedule_deadlines

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            with self.assertRaises(ValueError):
                compare_batch(self.tenant.pk + 1, (loan.pk,), self.today)

        def schedule():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    _schedule_deadlines(self.tenant.pk, self.today, [loan.pk])
            finally:
                connections.close_all()

        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            workspace_context(self.tenant.pk),
        ):
            self.restrict()
            Company.objects.select_for_update(no_key=True).get(pk=self.tenant.pk)
            pool.submit(schedule).result(timeout=8)
            row = LoanRiskSnapshot.objects.get(loan=loan)
            self.assertEqual(row.refresh_due_at, next_midnight(self.today))
            self.assertNotIn("quiet_until_v1", row.source_provenance)

    def test_quiet_restart_reconciles_changed_hints_notices_and_rollback(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loans = [
                fixtures.MonitoringOperationsTests.current_monitoring_loan(
                    self, f"PLAN-{i}"
                )
                for i in range(3)
            ]
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        self.assertEqual(self.run_pass(defer_quiet=True)["current"], 4)
        tomorrow = next_midnight(self.today)
        with workspace_context(self.tenant.pk):
            self.restrict()
            rows = LoanRiskSnapshot.objects.filter(loan__in=loans)
            self.assertEqual(rows.filter(refresh_due_at__gt=tomorrow).count(), 3)
            rows.filter(loan=loans[0]).update(
                refresh_due_at=tomorrow + timedelta(days=10)
            )
            LoanRiskAlert.objects.create(
                workspace=self.tenant,
                loan=loans[1],
                source_event=loans[1].risk_events.get(
                    event_type="ASSESSMENT_INITIALIZED"
                ),
                alert_kind=LoanRiskAlert.Kind.MATURITY,
                severity="HIGH",
                message="Review",
                recommended_action="Review",
            )
        with patch("django.utils.timezone.now", return_value=tomorrow):

            def readiness():
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    return get_monitoring_readiness(
                        workspace=self.tenant, include_scopes=False
                    )

            # A changed deadline and a new alert both cancel a prior deferral.
            self.assertEqual(readiness()["deferred_quiet"], 1)
            self.assertEqual(self.run_pass(defer_quiet=True)["current"], 3)
            state = readiness()
            self.assertEqual(state["deferred_quiet"], 1)
            self.assertEqual(state["pending_count"], 1)
            self.assertEqual(state["eligible_now"], 0)
            self.assertEqual(state["summary"].current_count, 3)
            rendered = render_to_string(
                "loans/setup/_monitoring_readiness.html",
                {"monitoring_readiness": state},
            )
            self.assertIn("1 low-risk loan scheduled for later", rendered)
            with workspace_context(self.tenant.pk):
                self.restrict()
                self.assertEqual(rows.get(as_of_date=self.today).loan_id, loans[2].pk)
            self.assertEqual(self.run_pass()["current"], 1)
            self.assertEqual(readiness()["deferred_quiet"], 0)
            self.assertEqual(self.run_pass()["current"], 0)

    def test_quiet_repricing_produces_immediate_alert_and_keeps_daily_follow_up(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = fixtures.MonitoringOperationsTests.current_monitoring_loan(self)
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
        self.assertEqual(self.run_pass(defer_quiet=True)["current"], 2)
        instant = next_midnight(self.today) + timedelta(hours=1)
        with patch("django.utils.timezone.now", return_value=instant):
            self.assertEqual(self.run_pass(defer_quiet=True)["current"], 1)
            with workspace_context(self.tenant.pk):
                self.restrict()
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=500,
                    selling_rate=550,
                    effective_at=instant,
                )
            self.assertEqual(
                self.run_pass(defer_quiet=True, reconcile=False)["current"], 2
            )
            with workspace_context(self.tenant.pk):
                self.restrict()
                row = LoanRiskSnapshot.objects.get(loan=loan)
                self.assertIn("LTV_CRITICAL", row.flags)
                self.assertEqual(
                    row.refresh_due_at, next_midnight(timezone.localdate())
                )
                self.assertNotIn("quiet_until_v1", row.source_provenance)
                self.assertEqual(
                    loan.risk_alerts.filter(
                        alert_kind="LTV_BREACH", status="OPEN"
                    ).count(),
                    1,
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
        # Exercise only the actual reversible schema operations in one
        # transaction. Keep later evidence guards and migration history intact.
        loader = MigrationExecutor(connection).loader
        migration = loader.get_migration("loans", "0099_risk_refresh_schedule")
        prior = loader.project_state(migration.dependencies)
        with transaction.atomic():
            with connection.schema_editor() as editor:
                migration.unapply(prior.clone(), editor)
            with connection.cursor() as cursor:
                cursor.execute("SELECT to_regclass('loans_risk_due_idx')")
                self.assertIsNone(cursor.fetchone()[0])
            with connection.schema_editor() as editor:
                migration.apply(prior.clone(), editor)
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT relrowsecurity, relforcerowsecurity, "
                    "to_regclass('loans_risk_due_idx') IS NOT NULL "
                    "FROM pg_class WHERE oid='loans_loanrisksnapshot'::regclass"
                )
                self.assertEqual(cursor.fetchone(), (True, True, True))
            after = model_to_dict(self.snapshot())
            self.assertIsNone(after.pop("refresh_due_at"))
            self.assertEqual(after.pop("failure_count"), 0)
            self.assertEqual(after, before)
            transaction.set_rollback(True)
        self.assertEqual(self.run_pass()["selected"], 0)
