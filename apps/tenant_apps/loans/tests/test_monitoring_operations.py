"""Local PostgreSQL characterization; timings are observations, never SLO gates.

Set ROKKAD_MONITORING_MEASURE=1 to print aggregate synthetic measurements.
Only run with Django's isolated test database, not against operational data.
"""

import json
import os
import uuid
from importlib import import_module
from concurrent.futures import ThreadPoolExecutor
from statistics import median
from threading import Event
from time import perf_counter
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection, connections, transaction
from django.forms.models import model_to_dict
from django.test import TransactionTestCase, override_settings

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import LoanRiskSnapshot, PawnCollateralItem, PawnLoan
from apps.tenant_apps.loans.services import risk_snapshots
from apps.tenant_apps.loans.services import (
    record_pawn_loan_repayment,
    reverse_pawn_loan_event,
)
from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
from apps.tenant_apps.loans.services.monitoring_policies import (
    create_loan_monitoring_policy,
)
from apps.tenant_apps.loans.web.economic_forms import LoanMonitoringPolicyForm
from apps.tenant_apps.loans.tests import test_collateral_reappraisal as fixtures
from apps.tenant_apps.rates.models import Rate


def report(case, **values):
    if os.environ.get("ROKKAD_MONITORING_MEASURE") == "1":
        print(
            "LS06 " + json.dumps(dict(case=case, **values), sort_keys=True), flush=True
        )


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    }
)
class MonitoringOperationsTests(TransactionTestCase):
    def setUp(self):
        suffix = uuid.uuid4().hex
        self.actor = get_user_model().objects.create_user(
            username="monitor-ops-" + suffix
        )
        self.tenant = Company.objects.create(
            name=suffix, schema_name=suffix, owner=self.actor, creator=self.actor
        )
        Membership.objects.create(
            user=self.actor,
            company=self.tenant,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        with workspace_context(self.tenant.pk):
            fixtures.CollateralReappraisalTests.make_loan(
                self, method="LATEST_APPRAISAL"
            )
        self.role = connection.ops.quote_name("monitor_ops_" + suffix)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {self.role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {self.role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {self.role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {self.role}"
            )
        self.addCleanup(self.drop_role)

    def drop_role(self):
        with connection.cursor() as cursor:
            cursor.execute(f"DROP OWNED BY {self.role}")
            cursor.execute(f"DROP ROLE {self.role}")

    def restrict(self):
        with connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {self.role}")
            cursor.execute(
                "SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )
            self.assertEqual(cursor.fetchone(), (False, False))

    def current_monitoring_loan(self, number="COMPARE", *, series=None):
        from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

        series = series or self.loan.series
        loan = PawnLoan.objects.create(
            workspace=self.tenant,
            license=series.license,
            series=series,
            borrower=self.loan.borrower,
            product_version=self.loan.product_version,
            state="ACTIVE",
            loan_number=number,
            principal_amount=1000,
            monthly_interest_rate=2,
            loan_date=self.today,
            tenure_months=6,
        )
        PawnLoanCurrentBalance.objects.create(
            workspace=self.tenant,
            loan=loan,
            principal_outstanding=900,
            interest_outstanding=20,
            fees_outstanding=5,
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
            position_date=self.today,
            source_fingerprint="a" * 64,
        )
        PawnCollateralItem.objects.create(
            workspace=self.tenant,
            loan=loan,
            description="Synthetic gold",
            metal="GOLD",
            gross_weight=1,
            net_weight=1,
            purity_percentage=100,
            allocated_principal=1000,
            custody_state="IN_VAULT",
        )
        return loan

    def test_live_comparison_requires_restricted_independent_read(self):
        from io import StringIO
        from django.core.management import call_command, CommandError
        from apps.tenant_apps.loans.selectors import monitoring_comparison

        def compare():
            output = StringIO()
            call_command(
                "monitoring_status",
                workspace_id=[self.tenant.pk],
                compare_live=True,
                stdout=output,
            )
            return json.loads(output.getvalue())["comparison"]

        with self.assertRaises(CommandError):
            compare()
        read = monitoring_comparison.live_risk

        def verify(ids):
            with connection.cursor() as cursor:
                cursor.execute("SHOW transaction_read_only")
                self.assertEqual(cursor.fetchone(), ("on",))
                cursor.execute("SHOW transaction_isolation")
                self.assertEqual(cursor.fetchone(), ("repeatable read",))
            return read(ids)

        with connection.cursor() as cursor:
            cursor.execute(f"SET ROLE {self.role}")
            try:
                with patch.object(
                    monitoring_comparison, "live_risk", side_effect=verify
                ):
                    result = compare()
                self.assertEqual(result["active"], 1)
                self.assertEqual(result["historical"], 1)
                self.assertEqual(result["matched"], 0)
                self.assertEqual(result["different"], 0)
                self.assertEqual(result["coverage_matched"], 0)
                with workspace_context(self.tenant.pk):
                    loan = self.current_monitoring_loan()
                # No fresh quote and no saved assessment. Unknown must agree.
                result = compare()
                self.assertEqual(result["coverage_matched"], 1, result)
                self.assertEqual(result["no_current_snapshot"], 1)
                self.assertEqual(result["quiet_at_midnight"], 0)
                with workspace_context(self.tenant.pk):
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=800, selling_rate=820
                    )
                    snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                        loan.pk, as_of_date=self.today
                    )
                    self.assertIn("LTV_CRITICAL", snapshot.flags)
                result = compare()
                self.assertEqual(result["matched"], 1, result)
                self.assertEqual(result["coverage_matched"], 1)
                self.assertEqual(result["coverage_different"], 0)
                self.assertEqual(result["quiet_at_midnight"], 0)
                with workspace_context(self.tenant.pk):
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=3000, selling_rate=3200
                    )
                    risk_snapshots.refresh_loan_risk_snapshot(
                        loan.pk, as_of_date=self.today
                    )
                result = compare()
                self.assertEqual(result["quiet_at_midnight"], 1, result)
                self.assertEqual(
                    result["quiet_loan_nights"], self.policy.rate_freshness_days
                )
                with patch.object(
                    monitoring_comparison,
                    "projected_positions",
                    return_value=({}, set()),
                ):
                    mismatch = compare()
                self.assertEqual(mismatch["coverage_different"], 1)
                self.assertEqual(mismatch["quiet_at_midnight"], 0)
                self.assertEqual(mismatch["matched"], 1)
                with patch.object(
                    monitoring_comparison, "get_loan_coverage", return_value={}
                ):
                    mismatch = compare()
                self.assertEqual(mismatch["coverage_different"], 1)
                self.assertEqual(mismatch["matched"], 1)
                self.assertEqual(mismatch["quiet_at_midnight"], 0)
                # An outstanding earlier notice must remain eligible for review
                # even if today's position has no measured risk flags.
                from apps.tenant_apps.loans.models import LoanRiskAlert

                with workspace_context(self.tenant.pk):
                    LoanRiskAlert.objects.create(
                        workspace=self.tenant,
                        loan=loan,
                        source_event=loan.risk_events.get(
                            event_type="ASSESSMENT_INITIALIZED"
                        ),
                        alert_kind=LoanRiskAlert.Kind.MATURITY,
                        severity="HIGH",
                        message="Pending synthetic review",
                        recommended_action="Review outstanding notice",
                    )
                guarded = compare()
                self.assertEqual(guarded["matched"], 1)
                self.assertEqual(guarded["quiet_at_midnight"], 0)
            finally:
                cursor.execute("RESET ROLE")

    def test_rollover_forecast_matches_daily_refresh_through_quote_expiry(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.tenant_apps.loans.models import LoanRiskEvent
        from apps.tenant_apps.loans.selectors.live_risk import (
            live_risk,
            quiet_midnights,
        )
        from apps.tenant_apps.loans.services.risk_scheduling import next_midnight

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.current_monitoring_loan()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            current = risk_snapshots.refresh_loan_risk_snapshot(
                loan.pk, as_of_date=self.today
            )
            self.assertEqual(current.flags, [])
            events = LoanRiskEvent.objects.filter(loan=loan)
            initial_count = events.count()

        day = self.today
        instant = timezone.now()
        for age in range(self.policy.rate_freshness_days + 1):
            with (
                patch("django.utils.timezone.now", return_value=instant),
                workspace_context(self.tenant.pk),
            ):
                self.restrict()
                rows, errors = live_risk([loan.pk])
                self.assertFalse(errors)
                self.assertEqual(
                    rows[loan.pk].assessment.fingerprint, current.assessment_fingerprint
                )
                remaining = self.policy.rate_freshness_days - age
                expected = {loan.pk: remaining} if remaining else {}
                self.assertEqual(quiet_midnights(rows, day=day), expected)
                self.assertEqual(events.count(), initial_count)
                instant = next_midnight(day) + timedelta(seconds=1)
            day += timedelta(days=1)
            with (
                patch("django.utils.timezone.now", return_value=instant),
                workspace_context(self.tenant.pk),
            ):
                self.restrict()
                current = risk_snapshots.refresh_loan_risk_snapshot(
                    loan.pk, as_of_date=day
                )
                if expected:
                    self.assertEqual(current.flags, [])
                    self.assertEqual(events.count(), initial_count)
                else:
                    self.assertIn("VALUATION_UNKNOWN", current.flags)
                    self.assertTrue(
                        events.filter(
                            event_type="VALUATION_ERROR_ENTERED", as_of_date=day
                        ).exists()
                    )

    def test_rollover_retains_maturity_and_scheduled_rate_work(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
        from apps.tenant_apps.loans.selectors.live_risk import (
            live_risk,
            quiet_midnights,
        )
        from apps.tenant_apps.loans.services.risk_scheduling import next_midnight
        from .test_monitoring_valuation_basis import MonitoringValuationTests

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.current_monitoring_loan()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            tomorrow = self.today + timedelta(days=1)
            warning = (add_calendar_months(self.today, 6) - tomorrow).days
            self.policy = create_loan_monitoring_policy(
                workspace=self.tenant,
                actor=self.actor,
                **MonitoringValuationTests.data(self, maturity_warning_days=warning),
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            rows, _ = live_risk([loan.pk])
            self.assertFalse(rows[loan.pk].assessment.flags)
            self.assertEqual(quiet_midnights(rows, day=self.today), {})
            with patch(
                "django.utils.timezone.now", return_value=next_midnight(self.today)
            ):
                after, _ = live_risk([loan.pk])
                self.assertIn("MATURITY_APPROACHING", after[loan.pk].assessment.flags)

            self.policy = create_loan_monitoring_policy(
                workspace=self.tenant,
                actor=self.actor,
                **MonitoringValuationTests.data(self, maturity_warning_days=1),
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            rows, _ = live_risk([loan.pk])
            self.assertEqual(
                quiet_midnights(rows, day=self.today),
                {loan.pk: self.policy.rate_freshness_days},
            )
            Rate.objects.create(
                rate_source=self.source,
                buying_rate=500,
                selling_rate=600,
                effective_at=next_midnight(self.today),
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            rows, _ = live_risk([loan.pk])
            self.assertFalse(rows[loan.pk].assessment.flags)
            self.assertEqual(quiet_midnights(rows, day=self.today), {})
            with patch(
                "django.utils.timezone.now", return_value=next_midnight(self.today)
            ):
                after, _ = live_risk([loan.pk])
                self.assertIn("LTV_CRITICAL", after[loan.pk].assessment.flags)

    def test_rollover_keeps_tomorrows_policy_change_due(self):
        from datetime import timedelta
        from apps.tenant_apps.loans.selectors.live_risk import (
            live_risk,
            quiet_midnights,
        )
        from .test_monitoring_valuation_basis import MonitoringValuationTests

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.current_monitoring_loan()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
            rows, _ = live_risk([loan.pk])
            self.assertEqual(
                quiet_midnights(rows, day=self.today),
                {loan.pk: self.policy.rate_freshness_days},
            )
            create_loan_monitoring_policy(
                workspace=self.tenant,
                actor=self.actor,
                **MonitoringValuationTests.data(
                    self,
                    effective_from=self.today + timedelta(days=1),
                    valuation_basis="LATEST_APPRAISAL",
                ),
            )
            self.assertEqual(quiet_midnights(rows, day=self.today), {})

    def test_forecast_ends_at_earliest_price_policy_or_maturity_boundary(self):
        from datetime import timedelta
        from apps.tenant_apps.loans.domain.monthly_contract import add_calendar_months
        from apps.tenant_apps.loans.selectors.live_risk import (
            live_risk,
            quiet_midnights,
        )
        from apps.tenant_apps.loans.services.risk_scheduling import next_midnight
        from .test_monitoring_valuation_basis import MonitoringValuationTests

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.current_monitoring_loan()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            Rate.objects.create(
                rate_source=self.source,
                buying_rate=500,
                selling_rate=550,
                effective_at=next_midnight(self.today + timedelta(days=5))
                + timedelta(hours=4),
            )

            def forecast():
                risk_snapshots.refresh_loan_risk_snapshot(
                    loan.pk, as_of_date=self.today
                )
                rows, errors = live_risk([loan.pk])
                self.assertFalse(errors)
                return quiet_midnights(rows, day=self.today)

            self.assertEqual(forecast(), {loan.pk: 5})
            for case, expected in (("start", 4), ("end", 3), ("warning", 2)):
                with self.subTest(case=case), transaction.atomic():
                    changes = {}
                    if case == "start":
                        changes["effective_from"] = self.today + timedelta(days=5)
                    elif case == "end":
                        changes.update(
                            license=loan.license,
                            supersedes=None,
                            effective_until=self.today + timedelta(days=3),
                        )
                    else:
                        changes["maturity_warning_days"] = (
                            add_calendar_months(self.today, 6) - self.today
                        ).days - 3
                    create_loan_monitoring_policy(
                        workspace=self.tenant,
                        actor=self.actor,
                        **MonitoringValuationTests.data(self, **changes),
                    )
                    self.assertEqual(forecast(), {loan.pk: expected})
                    transaction.set_rollback(True)

    def test_future_writes_bring_forward_only_later_monitoring_deadlines(self):
        from datetime import timedelta
        from django.utils import timezone
        from apps.tenant_apps.loans.models import LoanRiskAlert
        from apps.tenant_apps.loans.services.risk_scheduling import next_midnight
        from .test_monitoring_valuation_basis import MonitoringValuationTests

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = self.current_monitoring_loan()
            Rate.objects.create(
                rate_source=self.source, buying_rate=3000, selling_rate=3200
            )
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                loan.pk, as_of_date=self.today
            )
            original = snapshot.assessment_fingerprint
            tomorrow = next_midnight(self.today)
            later = next_midnight(self.today + timedelta(days=7))
            activation = next_midnight(self.today + timedelta(days=2))
            price_at = activation + timedelta(hours=4)
            # Only the synthetic test fixture has a multi-day hint.
            LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(refresh_due_at=later)
            with transaction.atomic():
                create_loan_monitoring_policy(
                    workspace=self.tenant,
                    actor=self.actor,
                    **MonitoringValuationTests.data(
                        self,
                        effective_from=timezone.localdate(activation),
                        maturity_warning_days=200,
                    ),
                )
                snapshot.refresh_from_db()
                self.assertEqual(snapshot.refresh_due_at, activation)
                self.assertEqual(snapshot.status, "CURRENT")
                with patch("django.utils.timezone.now", return_value=activation):
                    risk_snapshots.reassess_pawn_loans_batch(
                        workspace_id=self.tenant.pk,
                        as_of_date=timezone.localdate(),
                        loan_ids=(loan.pk,),
                        scheduled_only=True,
                    )
                    self.assertTrue(
                        LoanRiskAlert.objects.filter(
                            loan=loan, status="OPEN", alert_kind="MATURITY"
                        ).exists()
                    )
                transaction.set_rollback(True)
            snapshot.refresh_from_db()
            self.assertEqual(snapshot.refresh_due_at, later)
            Rate.objects.create(
                rate_source=self.source,
                metal=Rate.Metal.SILVER,
                buying_rate=500,
                selling_rate=550,
                effective_at=tomorrow,
            )
            snapshot.refresh_from_db()
            self.assertEqual(snapshot.refresh_due_at, later)
            for instant in (price_at, later):
                Rate.objects.create(
                    rate_source=self.source,
                    buying_rate=500,
                    selling_rate=550,
                    effective_at=instant,
                )
                snapshot.refresh_from_db()
                self.assertEqual(snapshot.refresh_due_at, activation)
                self.assertEqual(snapshot.status, "CURRENT")
                self.assertEqual(snapshot.assessment_fingerprint, original)
        for instant, expected in ((tomorrow, 0), (activation, 1), (price_at, 1)):
            with (
                patch("django.utils.timezone.now", return_value=instant),
                workspace_context(self.tenant.pk),
            ):
                self.restrict()
                result = risk_snapshots.reassess_pawn_loans_batch(
                    workspace_id=self.tenant.pk,
                    as_of_date=timezone.localdate(),
                    loan_ids=(loan.pk,),
                    scheduled_only=True,
                )
                self.assertEqual(result["current"], expected, result)
                snapshot.refresh_from_db()
                if instant == activation:
                    self.assertEqual(snapshot.refresh_due_at, price_at)
                self.assertEqual(
                    LoanRiskAlert.objects.filter(
                        loan=loan, status="OPEN", alert_kind="LTV_BREACH"
                    ).exists(),
                    instant == price_at,
                )

    def add_invalidation_rows(self, count, **snapshot_fields):
        # Deliberately minimal synthetic source/projection rows, NOT admitted
        # financial loans. Used only to measure fan-out, never to assess debt.
        rows = PawnLoan.objects.bulk_create(
            [
                PawnLoan(
                    workspace=self.tenant,
                    license=self.loan.license,
                    series=self.loan.series,
                    borrower=self.loan.borrower,
                    product_version=self.loan.product_version,
                    state="ACTIVE",
                    loan_number="MEASURE-" + uuid.uuid4().hex,
                    principal_amount=1000,
                    monthly_interest_rate=2,
                )
                for _ in range(count)
            ]
        )
        PawnCollateralItem.objects.bulk_create(
            [
                PawnCollateralItem(
                    workspace=self.tenant,
                    loan=row,
                    description="Synthetic gold",
                    metal="GOLD",
                    gross_weight=1,
                    net_weight=1,
                    purity_percentage=100,
                    allocated_principal=1000,
                )
                for row in rows
            ]
        )
        LoanRiskSnapshot.objects.bulk_create(
            [
                LoanRiskSnapshot(
                    workspace=self.tenant,
                    loan=row,
                    as_of_date=self.today,
                    status="CURRENT",
                    assessment_fingerprint="synthetic-only",
                    **snapshot_fields,
                )
                for row in rows
            ]
        )
        return rows

    def test_rate_invalidation_fanout_and_repeated_stale_updates(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            # Include a genuine assessed loan; it must also be invalidated.
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            previous = 1
            # Keep routine regression small; the explicit measurement run also
            # exercises the largest bounded cohort.
            sizes = (
                (1, 100, 2500)
                if os.environ.get("ROKKAD_MONITORING_MEASURE") == "1"
                else (1, 100)
            )
            for size in sizes:
                self.add_invalidation_rows(size - previous)
                previous = size
                samples, repeat_samples = [], []
                for _ in range(5):
                    LoanRiskSnapshot.objects.update(status="CURRENT")
                    for target in (samples, repeat_samples):
                        updates = []

                        def observe(execute, sql, params, many, context):
                            started = perf_counter()
                            result = execute(sql, params, many, context)
                            if sql.lstrip().startswith(
                                'UPDATE "loans_loanrisksnapshot"'
                            ):
                                updates.append(
                                    (
                                        context["cursor"].rowcount,
                                        (perf_counter() - started) * 1000,
                                    )
                                )
                            return result

                        with connection.execute_wrapper(observe):
                            Rate.objects.create(
                                rate_source=self.source,
                                buying_rate=3200,
                                selling_rate=3300,
                            )
                        self.assertEqual(len(updates), 1)
                        self.assertEqual(updates[0][0], size)
                        target.append(updates[0][1])
                        self.assertEqual(
                            LoanRiskSnapshot.objects.filter(status="STALE").count(),
                            size,
                        )
                report(
                    "rate_invalidation",
                    rows=size,
                    samples=5,
                    current_median_ms=round(median(samples), 3),
                    current_max_ms=round(max(samples), 3),
                    already_stale_median_ms=round(median(repeat_samples), 3),
                    updates_per_source_save=1,
                    rewritten_rows_per_source_save=size,
                )
            snapshot.refresh_from_db()
            self.assertEqual(snapshot.status, "STALE")

    def test_worker_natural_claim_duration_and_query_count(self):
        samples, holds, counts = [], [], []
        for _ in range(5):
            with workspace_context(self.tenant.pk):
                LoanRiskSnapshot.objects.filter(loan=self.loan).update(status="STALE")
            claimed, queries = [], []

            def observe(execute, sql, params, many, context):
                result = execute(sql, params, many, context)
                queries.append(None)
                # Reconciliation also locks snapshot hints. Measure the actual
                # per-loan claim, retaining exactly one claim per assessment.
                if "SKIP LOCKED" in sql and 'FROM "loans_pawnloan"' in sql:
                    claimed.append(perf_counter())
                return result

            # SET ROLE applies to both the candidate-selection and claim contexts.
            with connection.cursor() as cursor:
                cursor.execute(f"SET ROLE {self.role}")
            try:
                start = perf_counter()
                with connection.execute_wrapper(observe):
                    result = reassess_pawn_loans_pass(
                        workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=1
                    )
                finish = perf_counter()
            finally:
                with connection.cursor() as cursor:
                    cursor.execute("RESET ROLE")
            self.assertEqual(result, {"selected": 1, "current": 1, "errors": []})
            self.assertEqual(len(claimed), 1)
            samples.append((finish - start) * 1000)
            holds.append((finish - claimed[0]) * 1000)
            counts.append(len(queries))
        report(
            "worker_single_item",
            samples=5,
            pass_median_ms=round(median(samples), 3),
            claim_to_return_median_ms=round(median(holds), 3),
            claim_to_return_max_ms=round(max(holds), 3),
            query_counts=counts,
        )

    def test_real_receipt_and_reversal_invalidate_without_monitoring_postings(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
        payment = None
        for action in ("receipt", "reversal"):
            with workspace_context(self.tenant.pk):
                self.restrict()
                before_refresh = self.loan.loan_events.count()
                risk_snapshots.refresh_loan_risk_snapshot(
                    self.loan.pk, as_of_date=self.today
                )
                self.assertEqual(self.loan.loan_events.count(), before_refresh)
                event_count = self.loan.loan_events.count()
            updates = []

            def observe(execute, sql, params, many, context):
                start = perf_counter()
                result = execute(sql, params, many, context)
                if sql.lstrip().startswith('UPDATE "loans_loanrisksnapshot"'):
                    updates.append(
                        (context["cursor"].rowcount, (perf_counter() - start) * 1000)
                    )
                return result

            start = perf_counter()
            with connection.execute_wrapper(observe), workspace_context(self.tenant.pk):
                self.restrict()
                if action == "receipt":
                    payment = record_pawn_loan_repayment(
                        self.loan.pk,
                        amount="100",
                        request_key="measurement-receipt",
                        actor=self.actor,
                    )
                else:
                    reverse_pawn_loan_event(
                        payment.loan_event.pk,
                        reason="Synthetic measurement reversal",
                        actor=self.actor,
                    )
                snapshot.refresh_from_db()
                self.assertEqual(snapshot.status, "STALE")
                if action == "receipt":
                    # Ordinary servicing also recognizes eligible completed
                    # monthly charges; monitoring itself recognized none.
                    self.assertTrue(
                        self.loan.loan_events.filter(pk=payment.loan_event.pk).exists()
                    )
                    self.assertGreater(self.loan.loan_events.count(), event_count)
                else:
                    self.assertEqual(self.loan.loan_events.count(), event_count + 1)
            elapsed = (perf_counter() - start) * 1000
            self.assertTrue(updates)
            self.assertTrue(all(rows == 1 for rows, _ in updates))
            report(
                action,
                invalidation_statements=len(updates),
                invalidation_total_ms=round(sum(ms for _, ms in updates), 3),
                operation_with_assertions_commit_ms=round(elapsed, 3),
            )

    def test_claim_blocks_same_loan_but_not_other_loan_or_competing_worker(self):
        with workspace_context(self.tenant.pk):
            other = self.add_invalidation_rows(1)[0]
        claimed, release, waiter_ready = Event(), Event(), Event()
        worker_pid = []
        real_inputs = risk_snapshots.get_pawn_loan_financial_inputs

        def paused(*args, **kwargs):
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_backend_pid()")
                worker_pid.append(cursor.fetchone()[0])
            claimed.set()
            if not release.wait(15):
                raise AssertionError("Characterization release was not signalled")
            return real_inputs(*args, **kwargs)

        def worker():
            try:
                with connection.cursor() as cursor:
                    cursor.execute(f"SET ROLE {self.role}")
                return reassess_pawn_loans_pass(
                    workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=1
                )
            finally:
                connections.close_all()

        def waiter():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout = '10s'")
                    start = perf_counter()
                    waiter_ready.set()
                    PawnLoan.objects.select_for_update().get(pk=self.loan.pk)
                    return (perf_counter() - start) * 1000
            finally:
                connections.close_all()

        with (
            ThreadPoolExecutor(max_workers=2) as pool,
            patch.object(
                risk_snapshots, "get_pawn_loan_financial_inputs", side_effect=paused
            ),
        ):
            refresh = pool.submit(worker)
            try:
                self.assertTrue(claimed.wait(10))
                blocked = pool.submit(waiter)
                self.assertTrue(waiter_ready.wait(10))
                # Verify actual PostgreSQL blocking, not a sleep-based timing guess.
                deadline = perf_counter() + 5
                observed = False
                while perf_counter() < deadline:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT EXISTS (SELECT 1 FROM pg_stat_activity "
                            "WHERE %s = ANY(pg_blocking_pids(pid)))",
                            [worker_pid[0]],
                        )
                        observed = cursor.fetchone()[0]
                    if observed:
                        break
                    Event().wait(0.01)
                self.assertTrue(observed)
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    PawnLoan.objects.select_for_update(nowait=True).get(pk=other.pk)
                    competitor = risk_snapshots.reassess_pawn_loans_batch(
                        workspace_id=self.tenant.pk,
                        as_of_date=self.today,
                        batch_size=1,
                        loan_ids=(self.loan.pk,),
                    )
                    self.assertEqual(competitor["selected"], 0)
            finally:
                release.set()
            self.assertEqual(refresh.result(timeout=15)["current"], 1)
            wait_ms = blocked.result(timeout=15)
        report(
            "controlled_contention",
            same_loan_block_observed=True,
            unrelated_loan_nowait_succeeded=True,
            competitor_selected=0,
            deliberately_paused_wait_ms=round(wait_ms, 3),
        )

    def test_source_and_invalidation_rollback_together_and_failure_is_not_swallowed(
        self,
    ):
        with workspace_context(self.tenant.pk):
            self.restrict()
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            before = Rate.objects.count()
            with (
                self.assertRaisesMessage(ValueError, "abort source"),
                transaction.atomic(),
            ):
                Rate.objects.create(
                    rate_source=self.source, buying_rate=3200, selling_rate=3300
                )
                self.assertEqual(
                    LoanRiskSnapshot.objects.get(pk=snapshot.pk).status, "STALE"
                )
                raise ValueError("abort source")
            self.assertEqual(Rate.objects.count(), before)
            self.assertEqual(
                LoanRiskSnapshot.objects.get(pk=snapshot.pk).status, "CURRENT"
            )

            def reject(execute, sql, params, many, context):
                if sql.lstrip().startswith('UPDATE "loans_loanrisksnapshot"'):
                    raise DatabaseError("Synthetic projection unavailability")
                return execute(sql, params, many, context)

            with (
                self.assertRaisesMessage(DatabaseError, "projection unavailability"),
                transaction.atomic(),
            ):
                with connection.execute_wrapper(reject):
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=3400, selling_rate=3500
                    )
            self.assertEqual(Rate.objects.count(), before)
            self.assertEqual(
                LoanRiskSnapshot.objects.get(pk=snapshot.pk).status, "CURRENT"
            )

    def test_committed_rate_during_worker_calculation_cannot_publish_current(self):
        with workspace_context(self.tenant.pk):
            self.restrict()
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(status="STALE")
            before_events = self.loan.risk_events.count()
        entered, release = Event(), Event()
        real_inputs = risk_snapshots.get_pawn_loan_financial_inputs

        def paused(*args, **kwargs):
            entered.set()
            if not release.wait(15):
                raise AssertionError("Rate-race release was not signalled")
            return real_inputs(*args, **kwargs)

        def worker():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    return risk_snapshots.reassess_pawn_loans_batch(
                        workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=1
                    )
            finally:
                connections.close_all()

        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            patch.object(
                risk_snapshots, "get_pawn_loan_financial_inputs", side_effect=paused
            ),
        ):
            future = pool.submit(worker)
            try:
                self.assertTrue(entered.wait(10))
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=3200, selling_rate=3300
                    )
            finally:
                release.set()
            result = future.result(timeout=15)
        self.assertEqual(result["current"], 0)
        self.assertEqual(len(result["errors"]), 1)
        self.assertIn("Source evidence changed", result["errors"][0]["error"])
        with workspace_context(self.tenant.pk):
            self.restrict()
            self.assertEqual(
                LoanRiskSnapshot.objects.get(pk=snapshot.pk).status, "STALE"
            )
            self.assertEqual(self.loan.risk_events.count(), before_events)

    def test_obsolete_failure_preserves_a_newer_current_loan_assessment(self):
        from dataclasses import replace

        from apps.tenant_apps.loans.services.current_state_origination import (
            originate_current_state_loan,
        )
        from apps.tenant_apps.loans.tests.test_current_state_origination import (
            CurrentStateOriginationTests,
        )

        with workspace_context(self.tenant.pk):
            self.restrict()
            loan = originate_current_state_loan(
                replace(
                    CurrentStateOriginationTests.command(self), product_version_id=None
                ),
                actor=self.actor,
            )
            risk_snapshots.refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)

        real_assess = risk_snapshots.get_pawn_loan_risk_assessment
        newer = None

        def publish_and_refresh():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    Rate.objects.create(
                        rate_source=self.source, buying_rate=3400, selling_rate=3500
                    )
                    return risk_snapshots.refresh_loan_risk_snapshot(
                        loan.pk, as_of_date=self.today
                    )
            finally:
                connections.close_all()

        def older_attempt(*args, **kwargs):
            nonlocal newer
            with (
                patch.object(
                    risk_snapshots, "get_pawn_loan_risk_assessment", real_assess
                ),
                ThreadPoolExecutor(max_workers=1) as pool,
            ):
                newer = pool.submit(publish_and_refresh).result(timeout=15)
            raise ValueError("Simulated failure on the previous quote")

        with workspace_context(self.tenant.pk):
            self.restrict()
            with (
                patch.object(
                    risk_snapshots,
                    "get_pawn_loan_risk_assessment",
                    side_effect=older_attempt,
                ),
                self.assertRaisesMessage(
                    risk_snapshots.RiskSnapshotRefreshError,
                    "failure on the previous quote",
                ),
            ):
                risk_snapshots.refresh_loan_risk_snapshot(
                    loan.pk, as_of_date=self.today
                )
            saved = LoanRiskSnapshot.objects.get(loan=loan)
            self.assertEqual(saved.status, "CURRENT")
            self.assertEqual(saved.assessment_fingerprint, newer.assessment_fingerprint)
            self.assertEqual(saved.refresh_due_at, newer.refresh_due_at)
            self.assertFalse(
                loan.risk_alerts.filter(alert_kind="ASSESSMENT_FAILURE").exists()
            )

    def test_stale_scope_lock_fences_rate_and_policy_after_final_fingerprint(self):
        self._late_source_change("stale")

    def test_rollover_fences_late_rate_and_policy_writers(self):
        self._late_source_change("yesterday")

    def test_initial_assessment_fences_late_rate_and_policy_writers(self):
        self._late_source_change("missing")

    def test_future_change_waits_and_cannot_delay_a_concurrent_refresh(self):
        self._late_source_change("future")

    def test_quote_writer_can_wait_for_a_new_transition(self):
        self._late_source_change("transition")

    def test_busy_first_publication_retries_without_an_alert_or_backoff(self):
        def attempt():
            try:
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    with connection.cursor() as cursor:
                        cursor.execute("SET LOCAL lock_timeout = '2s'")
                    return risk_snapshots.reassess_pawn_loans_batch(
                        workspace_id=self.tenant.pk, as_of_date=self.today, batch_size=1
                    )
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool:
            with workspace_context(self.tenant.pk):
                self.restrict()
                Company.objects.select_for_update(no_key=True).get(pk=self.tenant.pk)
                for failure in (False, True):
                    with self.subTest(failure=failure):
                        assess = risk_snapshots.get_pawn_loan_risk_assessment
                        with patch.object(
                            risk_snapshots,
                            "get_pawn_loan_risk_assessment",
                            side_effect=(
                                ValueError("Synthetic failure") if failure else assess
                            ),
                        ):
                            result = pool.submit(attempt).result(timeout=10)
                        self.assertEqual(result["current"], 0)
                        self.assertIn("Workspace busy", result["errors"][0]["error"])
                        self.assertFalse(
                            LoanRiskSnapshot.objects.filter(loan=self.loan).exists()
                        )
                        self.assertFalse(self.loan.risk_events.exists())
                        self.assertFalse(self.loan.risk_alerts.exists())
            self.assertEqual(pool.submit(attempt).result(timeout=10)["current"], 1)

    def _late_source_change(self, previous):
        from datetime import timedelta
        from django.utils import timezone
        from apps.tenant_apps.rates.services import record_quote

        from apps.tenant_apps.loans.services.risk_scheduling import next_midnight

        delay = timedelta(days=3 if previous == "future" else 0)
        sources = ("rate",) if previous == "transition" else ("rate", "policy")
        for source in sources:
            with self.subTest(source=source):
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    loan = self.loan
                    if previous in ("missing", "transition"):
                        loan = self.current_monitoring_loan("INITIAL-" + source)
                    if previous != "missing":
                        snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                            loan.pk, as_of_date=self.today
                        )
                    if previous == "transition":
                        Rate.objects.create(
                            rate_source=self.source, buying_rate=500, selling_rate=550
                        )
                    elif previous == "yesterday":
                        LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
                            as_of_date=self.today - timedelta(days=1),
                            refresh_due_at=timezone.now() - timedelta(minutes=1),
                        )
                    elif previous == "future":
                        LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
                            status="STALE",
                            refresh_due_at=next_midnight(
                                self.today + timedelta(days=7)
                            ),
                        )
                    elif previous == "stale":
                        LoanRiskSnapshot.objects.filter(pk=snapshot.pk).update(
                            status="STALE"
                        )
                entered, release, writer_ready = Event(), Event(), Event()
                worker_pid = []
                real_values = risk_snapshots._snapshot_values

                def paused(**kwargs):
                    # Pause after the final check but before the new date
                    # and result become visible to the source writer.
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT pg_backend_pid()")
                        worker_pid.append(cursor.fetchone()[0])
                    entered.set()
                    if not release.wait(15):
                        raise AssertionError("Late-race release was not signalled")
                    return real_values(**kwargs)

                def worker():
                    try:
                        with workspace_context(self.tenant.pk):
                            self.restrict()
                            return risk_snapshots.reassess_pawn_loans_batch(
                                workspace_id=self.tenant.pk,
                                as_of_date=self.today,
                                batch_size=1,
                                loan_ids=(loan.pk,),
                            )
                    finally:
                        connections.close_all()

                def writer():
                    try:
                        with workspace_context(self.tenant.pk):
                            self.restrict()
                            with connection.cursor() as cursor:
                                cursor.execute("SET LOCAL lock_timeout = '10s'")
                            writer_ready.set()
                            if source == "rate" and previous != "stale":
                                record_quote(
                                    workspace=self.tenant,
                                    actor=self.actor,
                                    values=dict(
                                        rate_source=self.source,
                                        metal="Gold",
                                        currency="INR",
                                        purity="24k",
                                        buying_rate=3400,
                                        selling_rate=3500,
                                        effective_at=timezone.now() + delay,
                                    ),
                                )
                            elif source == "rate":
                                Rate.objects.create(
                                    rate_source=self.source,
                                    buying_rate=3400,
                                    selling_rate=3500,
                                )
                            else:
                                values = model_to_dict(
                                    self.policy,
                                    fields=LoanMonitoringPolicyForm.Meta.fields,
                                )
                                values.update(
                                    license=None,
                                    supersedes=self.policy,
                                    effective_from=self.today + delay,
                                    amendment_reason="Synthetic late amendment",
                                    rate_freshness_days=8,
                                )
                                create_loan_monitoring_policy(
                                    workspace=self.tenant, actor=self.actor, **values
                                )
                    finally:
                        connections.close_all()

                with (
                    ThreadPoolExecutor(max_workers=2) as pool,
                    patch.object(
                        risk_snapshots, "_snapshot_values", side_effect=paused
                    ),
                ):
                    refresh = pool.submit(worker)
                    try:
                        self.assertTrue(entered.wait(10))
                        mutation = pool.submit(writer)
                        self.assertTrue(writer_ready.wait(10))
                        deadline, observed = perf_counter() + 5, False
                        while perf_counter() < deadline and not mutation.done():
                            with connection.cursor() as cursor:
                                cursor.execute(
                                    "SELECT EXISTS (SELECT 1 FROM pg_stat_activity "
                                    "WHERE %s = ANY(pg_blocking_pids(pid)))",
                                    [worker_pid[0]],
                                )
                                observed = cursor.fetchone()[0]
                            if observed:
                                break
                            Event().wait(0.01)
                    finally:
                        release.set()
                    self.assertEqual(refresh.result(timeout=15)["current"], 1)
                    mutation.result(timeout=15)
                with workspace_context(self.tenant.pk):
                    self.restrict()
                    snapshot = LoanRiskSnapshot.objects.get(loan=loan)
                    self.assertEqual(snapshot.as_of_date, self.today)
                    self.assertTrue(observed)
                    if previous == "future":
                        self.assertEqual(snapshot.status, "CURRENT")
                        self.assertEqual(
                            snapshot.refresh_due_at, next_midnight(self.today)
                        )
                    else:
                        self.assertEqual(snapshot.status, "STALE")
                        self.assertLessEqual(snapshot.refresh_due_at, timezone.now())
                    if previous == "transition":
                        self.assertTrue(
                            loan.risk_events.filter(
                                event_type="LTV_CRITICAL_ENTERED"
                            ).exists()
                        )

    def test_policy_guard_upgrade_is_reversible_and_preserves_populated_evidence(self):
        migration = import_module(
            "apps.tenant_apps.loans.migrations.0086_monitoring_policy_lock_mode"
        )
        with workspace_context(self.tenant.pk):
            snapshot = risk_snapshots.refresh_loan_risk_snapshot(
                self.loan.pk, as_of_date=self.today
            )
            policy_before = model_to_dict(self.policy)
            snapshot_before = model_to_dict(snapshot)
            events_before = list(self.loan.risk_events.values())
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT pg_get_functiondef('loans_guard_monitoring_policy()'::regprocedure)"
            )
            installed = cursor.fetchone()[0]
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(migration.PREVIOUS)
                cursor.execute(
                    "SELECT pg_get_functiondef('loans_guard_monitoring_policy()'::regprocedure)"
                )
                previous = cursor.fetchone()[0]
                self.assertIn("FOR UPDATE;", previous)
                cursor.execute(migration.CURRENT)
                cursor.execute(
                    "SELECT pg_get_functiondef('loans_guard_monitoring_policy()'::regprocedure)"
                )
                current = cursor.fetchone()[0]
                self.assertEqual(
                    current.replace("FOR NO KEY UPDATE;", "FOR UPDATE;"), previous
                )
        finally:
            # Later migrations can extend this function. Never leave a historical
            # guard installed for the remaining database/concurrency tests.
            with connection.cursor() as cursor:
                cursor.execute(installed)
        with workspace_context(self.tenant.pk):
            self.policy.refresh_from_db()
            snapshot.refresh_from_db()
            self.assertEqual(model_to_dict(self.policy), policy_before)
            self.assertEqual(model_to_dict(snapshot), snapshot_before)
            self.assertEqual(list(self.loan.risk_events.values()), events_before)
