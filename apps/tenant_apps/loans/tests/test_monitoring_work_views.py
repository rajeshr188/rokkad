import json
from io import StringIO
from unittest.mock import patch
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenancy.context import without_workspace_context
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.monitoring_readiness import (
    get_monitoring_readiness,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import get_risk_portfolio
from apps.tenant_apps.loans.services.risk_snapshots import refresh_loan_risk_snapshot
from . import (
    test_monitoring_valuation_basis as fixtures,
    test_collateral_reappraisal as collateral,
    test_monitoring_operations as operations,
)


class MonitoringWorkViewsTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.MonitoringValuationTests.setup_tenant.__func__)

    def setUp(self):
        collateral.CollateralReappraisalTests.make_loan(self)
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.actor)

    current_monitoring_loan = (
        operations.MonitoringOperationsTests.current_monitoring_loan
    )

    def test_readiness_groups_methods_without_queries_per_licence(self):
        with CaptureQueriesContext(connection) as before:
            original = get_monitoring_readiness(workspace=self.tenant)
        self.assertTrue(original["scopes"][0]["appraisal_required"])
        for index in range(5):
            licence = m.LoanLicense.objects.create(
                workspace=self.tenant,
                name=f"Shop {index}",
                license_number=f"L{index}",
                issued_on=self.loan.license.issued_on,
                expires_on=self.loan.license.expires_on,
            )
            series = m.LoanSeries.objects.create(license=licence, name="Main", code="A")
            self.current_monitoring_loan(f"ACCEPTED-{index}", series=series)
        with CaptureQueriesContext(connection) as after:
            result = get_monitoring_readiness(workspace=self.tenant)
        operations.report("readiness", one_licence=len(before), six_licences=len(after))
        self.assertEqual(len(after), len(before), (len(before), len(after)))
        with CaptureQueriesContext(connection) as compact:
            status = get_monitoring_readiness(
                workspace=self.tenant, include_scopes=False
            )
        self.assertEqual(status, {**result, "scopes": []})
        self.assertLess(len(compact), len(after))
        operations.report("queue_without_scopes", six_licences=len(compact))
        self.assertEqual(result["pending_count"], 6)
        self.assertEqual(len(result["scopes"]), 6)
        for scope in result["scopes"]:
            self.assertEqual(scope["loans"], 1)
            self.assertEqual(
                scope["appraisal_required"], scope["license"].pk == self.loan.license_id
            )
            self.assertTrue(scope["metals"][0]["price_required"])

        operations.create_loan_monitoring_policy(
            workspace=self.tenant,
            actor=self.actor,
            **fixtures.MonitoringValuationTests.data(
                self,
                license=licence,
                supersedes=None,
                valuation_basis="LATEST_APPRAISAL",
            ),
        )
        override = get_monitoring_readiness(workspace=self.tenant)["scopes"][-1]
        self.assertEqual(override["license"], licence)
        self.assertTrue(override["appraisal_required"])
        self.assertFalse(override["metals"][0]["price_required"])

    def test_health_pending_count_matches_full_queue_without_retry_query(self):
        refresh_loan_risk_snapshot(self.loan.pk, as_of_date=timezone.localdate())
        self.current_monitoring_loan()
        with CaptureQueriesContext(connection) as full_queries:
            full = get_monitoring_readiness(
                workspace=self.tenant, include_breakdowns=False
            )
        with CaptureQueriesContext(connection) as page_queries:
            page = get_monitoring_readiness(
                workspace=self.tenant,
                include_breakdowns=False,
                include_queue_details=False,
            )
        self.assertEqual(len(page_queries) + 1, len(full_queries))
        self.assertEqual(page["pending_count"], 1)
        self.assertEqual(page["pending_count"], full["pending_count"])
        self.assertEqual(page["summary"], full["summary"])
        self.assertNotIn("eligible_now", page)
        self.assertIn("eligible_now", full)

    def test_pending_live_positions_are_separate_from_worker_evidence(self):
        from apps.tenant_apps.rates.models import Rate
        from decimal import Decimal

        path = reverse("workspace_loans:pawn_risk_portfolio", args=[self.tenant.slug])
        loan = self.current_monitoring_loan()
        Rate.objects.create(
            rate_source=self.source, buying_rate=3000, selling_rate=3200
        )
        response = self.client.get(path, {"attention": "assessment"})
        self.assertContains(response, "Live position", count=1)
        rows = {row.pk: row for row in response.context["risk_rows"]}
        self.assertEqual(rows[loan.pk].assessment_status, "UNASSESSED")
        self.assertEqual(rows[loan.pk].live_position.exposure, Decimal("925"))
        self.assertIsNone(rows[self.loan.pk].live_position)
        self.assertIsNone(response.context["summary"].total_exposure)
        self.assertEqual(
            response.context["health"]["economic_exposure"], Decimal("925")
        )
        self.assertEqual(
            response.context["health"]["collateral_value"], Decimal("3000")
        )
        self.assertFalse(m.LoanRiskSnapshot.objects.exists())
        self.assertFalse(m.LoanRiskEvent.objects.exists())
        saved = refresh_loan_risk_snapshot(loan.pk, as_of_date=self.today)
        self.assertNotContains(self.client.get(path), "Live position")
        Rate.objects.create(rate_source=self.source, buying_rate=500, selling_rate=550)
        stale = self.client.get(path, {"status": "STALE"})
        self.assertContains(stale, "Live position")
        self.assertContains(stale, "CRITICAL")
        self.assertContains(stale, "185%")
        self.assertEqual(stale.context["summary"].stale_count, 1)
        self.assertEqual(stale.context["health"]["full_shortfall"], Decimal("425"))
        self.assertEqual(stale.context["health"]["undercovered_count"], 1)
        saved.refresh_from_db()
        self.assertEqual(saved.status, "STALE")
        self.assertFalse(loan.risk_alerts.exists())
        self.assertNotContains(
            self.client.get(path, {"severity": "CRITICAL"}), "Live position"
        )

    def test_pending_page_keeps_worker_failure_and_unusable_inputs_visible(self):
        from apps.tenant_apps.loans.selectors.monitoring_policy import (
            LoanRiskAssessmentError,
        )

        loan = self.current_monitoring_loan()
        m.LoanRiskSnapshot.objects.create(
            workspace=self.tenant,
            loan=loan,
            status="ERROR",
            as_of_date=self.today,
            error_message="Synthetic worker failure",
        )
        path = reverse("workspace_loans:pawn_risk_portfolio", args=[self.tenant.slug])
        failed = self.client.get(path, {"status": "ERROR"})
        self.assertContains(failed, "Synthetic worker failure")
        self.assertContains(failed, "Saved assessment evidence")
        self.assertContains(failed, "Saved valuation")
        self.assertContains(failed, "Live position")
        self.assertContains(failed, "Unknown coverage")
        self.assertContains(failed, "The metal price is older")
        self.assertNotContains(failed, "Live severity: LOW")
        with patch(
            "apps.tenant_apps.loans.selectors.live_risk.live_risk",
            side_effect=LoanRiskAssessmentError("Quote boundary"),
        ):
            retry = self.client.get(path, {"status": "ERROR"})
            self.assertContains(retry, "Reload to check the current position")
            self.assertNotContains(retry, "Live position")
        m.PawnLoanCurrentBalance.objects.filter(loan=loan).update(
            interest_review_required=True
        )
        disputed = self.client.get(path, {"status": "ERROR"})
        self.assertContains(disputed, "Review the recorded interest")
        self.assertNotContains(disputed, "Live position")
        self.assertEqual(disputed.context["summary"].error_count, 1)

    def test_pending_positions_require_a_matching_workspace_and_date(self):
        from datetime import timedelta
        from types import SimpleNamespace
        from apps.tenant_apps.loans.selectors.live_risk import show_pending_positions

        loan = self.current_monitoring_loan()
        loan.assessment_status = "STALE"
        with self.assertRaisesMessage(ValueError, "matching Workspace"):
            show_pending_positions(
                [loan, SimpleNamespace(workspace_id=self.tenant.pk + 1)], day=self.today
            )
        with (
            without_workspace_context(),
            self.assertRaisesMessage(ValueError, "matching Workspace"),
        ):
            show_pending_positions([loan], day=self.today)
        show_pending_positions([loan], day=self.today - timedelta(days=1))
        self.assertIsNone(loan.live_position)
        self.assertEqual(loan.live_exclusion, "RETRY")

    def test_live_work_is_bounded_to_the_visible_page(self):
        from time import perf_counter
        from apps.tenant_apps.loans.selectors.live_risk import live_risk
        from apps.tenant_apps.rates.models import Rate

        Rate.objects.create(
            rate_source=self.source, buying_rate=3000, selling_rate=3200
        )
        path = reverse("workspace_loans:pawn_risk_portfolio", args=[self.tenant.slug])
        for index in range(51):
            self.current_monitoring_loan(f"PAGE-{index}")
        counts = []
        for page, expected in ((2, 2), (1, 49)):
            started = perf_counter()
            with (
                patch(
                    "apps.tenant_apps.loans.selectors.live_risk.live_risk",
                    wraps=live_risk,
                ) as read,
                CaptureQueriesContext(connection) as queries,
            ):
                response = self.client.get(path, {"page": page})
            counts.append(len(queries))
            operations.report(
                "pending_page",
                page=page,
                queries=len(queries),
                seconds=round(perf_counter() - started, 3),
            )
            self.assertContains(response, "Live position", count=expected)
            read.assert_called_once_with(
                [loan.pk for loan in response.context["risk_rows"]]
            )
        self.assertLessEqual(counts[1], counts[0])

    def test_health_excludes_expired_portfolios_until_access_returns(self):
        from datetime import timedelta
        from apps.orgs.services.worker_health import queue_counts
        from apps.tenancy.testing import set_workspace_trial_end
        from apps.tenant_apps.loans.selectors.monitoring_readiness import (
            configured_worker_assignment,
        )

        pk = self.tenant.pk
        self.assertEqual(
            configured_worker_assignment(
                pk, {"ROKKAD_MONITOR_WORKSPACE_IDS": "eligible"}
            ),
            "AUTOMATIC",
        )
        with without_workspace_context():
            for days, expected in ((3, [pk]), (-365, []), (7, [pk])):
                set_workspace_trial_end(
                    self.tenant, ends_at=timezone.now() + timedelta(days=days)
                )
                self.assertEqual(queue_counts([pk])["active"], expected)

    def test_readiness_includes_stopped_register_and_reports_actual_evidence_separately(
        self,
    ):
        m.LoanLicense.objects.filter(pk=self.loan.license_id).update(is_active=False)
        before = list(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint"))
        readiness = get_monitoring_readiness(
            workspace=self.tenant, environ={"ROKKAD_MONITOR_WORKSPACE_IDS": "999999"}
        )
        self.assertEqual(readiness["summary"].loan_count, 1)
        self.assertEqual(readiness["scopes"][0]["license"].pk, self.loan.license_id)
        self.assertEqual(readiness["assignment"], "NOT_LISTED")
        self.assertEqual(readiness["pending_count"], 1)
        self.assertEqual(readiness["scopes"][0]["metals"][0]["price_status"], "STALE")
        self.assertEqual(
            list(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")),
            before,
        )

    def test_read_only_command_requires_explicit_context_and_reports_without_refresh(
        self,
    ):
        before = (
            m.LoanRiskSnapshot.objects.count(),
            m.LoanRiskEvent.objects.count(),
            m.PawnLoanEvent.objects.count(),
        )
        out = StringIO()
        with (
            without_workspace_context(),
            patch(
                "apps.tenant_apps.loans.selectors.monitoring_readiness._monitoring_scopes"
            ) as scopes,
        ):
            call_command("monitoring_status", workspace_id=[self.tenant.pk], stdout=out)
            scopes.assert_not_called()
        report = json.loads(out.getvalue())
        self.assertEqual((report["workspace"], report["pending"]), (self.tenant.pk, 1))
        self.assertEqual(
            (
                m.LoanRiskSnapshot.objects.count(),
                m.LoanRiskEvent.objects.count(),
                m.PawnLoanEvent.objects.count(),
            ),
            before,
        )

    def test_work_filters_separate_unknown_valuation_from_measured_risk_and_pending(
        self,
    ):
        self.assertEqual(get_risk_portfolio(attention="assessment").paginator.count, 1)
        refresh_loan_risk_snapshot(self.loan.pk, as_of_date=self.today)
        self.assertEqual(get_risk_portfolio(attention="assessment").paginator.count, 0)
        self.assertEqual(get_risk_portfolio(attention="evidence").paginator.count, 1)
        self.assertEqual(get_risk_portfolio(attention="measured").paginator.count, 0)
        self.assertEqual(
            get_risk_portfolio(attention="transactions").paginator.count, 0
        )

    def test_more_than_one_hundred_alerts_remain_reachable_with_old_critical_first(
        self,
    ):
        # Derivative UI fixtures, not admitted financial agreements. A retained
        # breach alert can outlive a failed replacement projection.
        loans = m.PawnLoan.objects.bulk_create(
            [
                m.PawnLoan(
                    workspace=self.tenant,
                    license_id=self.loan.license_id,
                    series_id=self.loan.series_id,
                    borrower_id=self.loan.borrower_id,
                    product_version_id=self.loan.product_version_id,
                    loan_number=f"ALERT-{i:03}",
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    loan_date=self.loan.loan_date,
                    state="ACTIVE",
                )
                for i in range(101)
            ]
        )
        snapshots = m.LoanRiskSnapshot.objects.bulk_create(
            [
                m.LoanRiskSnapshot(
                    workspace=self.tenant,
                    loan=loan,
                    as_of_date=self.today,
                    status="ERROR",
                    error_message="Synthetic unavailable current evidence",
                )
                for loan in loans
            ]
        )
        events = m.LoanRiskEvent.objects.bulk_create(
            [
                m.LoanRiskEvent(
                    workspace=self.tenant,
                    loan=loan,
                    snapshot=snapshot,
                    event_type=(
                        "LTV_CRITICAL_ENTERED" if i == 0 else "LTV_BREACH_ENTERED"
                    ),
                    as_of_date=self.today,
                    trigger_key=f"ui-alert-{i}",
                )
                for i, (loan, snapshot) in enumerate(zip(loans, snapshots))
            ]
        )
        m.LoanRiskAlert.objects.bulk_create(
            [
                m.LoanRiskAlert(
                    workspace=self.tenant,
                    loan=loan,
                    source_event=event,
                    alert_kind="LTV_BREACH",
                    severity="CRITICAL" if i == 0 else "HIGH",
                    message="Retained breach",
                    recommended_action="Review actual evidence",
                )
                for i, (loan, event) in enumerate(zip(loans, events))
            ]
        )
        path = reverse("workspace_loans:pawn_risk_portfolio", args=[self.tenant.slug])
        first = self.client.get(path)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.context["alerts_page"].paginator.count, 101)
        self.assertEqual(first.context["open_alert_rows"][0][0].loan_id, loans[0].pk)
        self.assertContains(first, "Next alerts")
        last = self.client.get(path, {"alert_page": 5})
        self.assertEqual(len(last.context["open_alert_rows"]), 1)
        self.assertEqual(last.context["open_alert_rows"][0][0].loan_id, loans[-1].pk)
