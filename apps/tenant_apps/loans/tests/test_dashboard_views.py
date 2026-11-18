"""Task views share authority, financial sources and exact worklist populations."""

from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import SimpleTestCase, TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from apps.orgs.models import Company, Membership, Role
from apps.orgs.services.dashboard_views import dashboard_presentation
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import WorkspaceTestCase, workspace_role_permissions
from apps.tenant_apps.loans.models import PawnLoanEvent
from apps.tenant_apps.loans.selectors.dashboard_health import (
    get_dashboard_health_summary,
    get_dashboard_risk_context,
)
from apps.tenant_apps.loans.selectors.business_overview import get_business_overview
from apps.tenant_apps.loans.web.counter_navigation import counter_return
from . import test_dashboard_health as health_fixtures
from . import test_business_overview as business_fixtures


class DashboardPresentationTests(SimpleTestCase):
    def test_role_defaults_and_explicit_choice_do_not_create_roles(self):
        for role in ("Owner", "Admin", "Superuser", "Viewer", "Staff"):
            expected = (
                "business" if role in ("Owner", "Admin", "Superuser") else "today"
            )
            self.assertEqual(
                dashboard_presentation({}, role_name=role)["dashboard_view"], expected
            )
            for view in ("today", "business", "risk"):
                self.assertEqual(
                    dashboard_presentation({"view": view}, role_name=role)[
                        "dashboard_view"
                    ],
                    view,
                )

    def test_legacy_sections_and_queue_links_choose_the_right_view(self):
        for query, expected in (
            ({"section": "queues"}, "today"),
            ({"section": "overview"}, "business"),
            ({"section": "health"}, "risk"),
            ({"queue": "draft"}, "today"),
        ):
            self.assertEqual(
                dashboard_presentation(query, role_name="Owner")["dashboard_view"],
                expected,
            )

    def test_invalid_or_mismatched_views_are_rejected(self):
        for query in (
            {"view": "admin"},
            {"view": ""},
            {"section": "secret"},
            {"view": "today", "section": "health"},
        ):
            with self.subTest(query=query), self.assertRaises(ValueError):
                dashboard_presentation(query, role_name="Owner")

    def test_view_links_preserve_period_and_full_mode_but_drop_old_queue_and_page(self):
        result = dashboard_presentation(
            {
                "view": "risk",
                "section": "full",
                "period": "custom",
                "start": "2026-09-01",
                "end": "2026-09-30",
                "page": "4",
                "queue": "draft",
            },
            role_name="Staff",
        )
        for tab in result["dashboard_tabs"]:
            query = parse_qs(tab["query"])
            self.assertEqual(query["section"], ["full"])
            self.assertEqual(query["period"], ["custom"])
            self.assertNotIn("queue", query)
            self.assertNotIn("page", query)

    def test_return_to_preserves_selected_view_and_worklist(self):
        from django.test import RequestFactory

        request = RequestFactory().get(
            "/w/acme/?view=risk&work=dpd30&page=2&section=health"
        )
        request.workspace = SimpleNamespace(slug="acme")
        self.assertEqual(
            counter_return(request, from_page=True),
            "/w/acme/?view=risk&work=dpd30&page=2",
        )


class DashboardRiskWorkTests(TestCase):
    setUp = health_fixtures.DashboardHealthTests.setUp
    loan = health_fixtures.DashboardHealthTests.loan
    snapshot = health_fixtures.DashboardHealthTests.snapshot

    def test_dpd_boundaries_counts_and_worklists_use_the_same_current_financial_subset(
        self,
    ):
        with workspace_context(self.workspace.pk):
            for dpd in (0, 1, 29, 30, 59, 60, 89, 90, 120):
                self.snapshot(days_past_due=dpd)
            self.snapshot(days_past_due=90, status="STALE")
            self.snapshot(
                days_past_due=90, as_of_date=timezone.localdate() - timedelta(days=1)
            )
            invalid = self.snapshot(days_past_due=90)
            invalid.source_provenance["financial"]["integrity_findings"] = [
                "Missing source"
            ]
            invalid.save(update_fields=["source_provenance"])
            with self.assertNumQueries(1):
                summary = get_dashboard_health_summary(workspace=self.workspace)
            for work, field in (
                ("dpd1", "dpd_1_29"),
                ("dpd30", "dpd_30_59"),
                ("dpd60", "dpd_60_89"),
                ("dpd90", "dpd_90_plus"),
            ):
                self.assertEqual(summary[field], 2)
                self.assertEqual(
                    get_dashboard_risk_context(workspace=self.workspace, work=work)[
                        "risk_page"
                    ].paginator.count,
                    2,
                )

    def test_shortfall_count_matches_worklist_without_netting_surpluses(self):
        with workspace_context(self.workspace.pk):
            short = self.snapshot(shortfall="300")
            self.snapshot(collateral="2000", shortfall="0")
            self.snapshot(shortfall="300", status="STALE")
            result = get_dashboard_risk_context(
                workspace=self.workspace, work="shortfall"
            )
            self.assertEqual(result["dashboard_health"]["undercovered_count"], 1)
            self.assertEqual([loan.pk for loan in result["risk_page"]], [short.loan_id])

    def test_evidence_freshness_and_position_worklists_are_distinct(self):
        with workspace_context(self.workspace.pk):
            stale = self.snapshot(status="STALE")
            missing = self.snapshot(shortfall=None)
            missing.source_provenance["coverage"].update(
                status="UNKNOWN", blockers=["MISSING_PRICE"]
            )
            missing.source_provenance["transactions"] = {"complete": True}
            missing.save(update_fields=["source_provenance"])
            for work, expected in (
                ("assessment", stale.loan_id),
                ("evidence", missing.loan_id),
            ):
                result = get_dashboard_risk_context(workspace=self.workspace, work=work)
                self.assertEqual([loan.pk for loan in result["risk_page"]], [expected])
            self.assertEqual(
                get_dashboard_risk_context(
                    workspace=self.workspace, work="transactions"
                )["risk_page"].paginator.count,
                0,
            )

    def test_worklist_is_paginated_and_gets_do_not_refresh_or_write(self):
        with workspace_context(self.workspace.pk):
            for _ in range(27):
                self.snapshot()
            with CaptureQueriesContext(connection) as queries:
                result = get_dashboard_risk_context(
                    workspace=self.workspace, work="shortfall", page=2
                )
            self.assertEqual(len(result["risk_page"]), 2)
            self.assertEqual(result["risk_page"].paginator.count, 27)
            self.assertFalse(
                any(
                    q["sql"]
                    .lstrip()
                    .upper()
                    .startswith(("INSERT ", "UPDATE ", "DELETE "))
                    for q in queries
                )
            )

    def test_invalid_work_and_cross_workspace_context_are_rejected(self):
        with workspace_context(self.workspace.pk):
            with self.assertRaisesMessage(ValueError, "Unknown Loan health"):
                get_dashboard_risk_context(workspace=self.workspace, work="anything")
            with self.assertRaisesMessage(ValueError, "matching Workspace"):
                get_dashboard_risk_context(
                    workspace=SimpleNamespace(pk=self.workspace.pk + 1)
                )


class DashboardPeriodReceiptTests(TestCase):
    setUp = business_fixtures.BusinessOverviewTests.setUp
    loan = business_fixtures.BusinessOverviewTests.loan
    event = business_fixtures.BusinessOverviewTests.event

    def test_period_receipts_use_actual_dates_reversals_and_never_opening_balances(
        self,
    ):
        today = timezone.localdate()
        start = today - timedelta(days=8)
        with workspace_context(self.workspace.pk):
            loan = self.loan(self.workspace)
            self.event(
                loan, "DISBURSAL", {"principal": 1000, "net_cash": 980}, day=start
            )
            self.event(
                loan,
                "REPAYMENT",
                {"principal": 10, "interest": 2},
                day=start - timedelta(days=1),
            )
            kept = self.event(
                loan,
                "REPAYMENT",
                {"principal": 100, "interest": 20, "fees": 3},
                day=start,
            )
            old = self.event(
                loan, "REPAYMENT", {"principal": 50, "interest": 10}, day=start
            )
            self.event(loan, "REVERSAL", old.payload["values"], original=old, day=today)
            result = get_business_overview(
                workspace=self.workspace, activity_start=start, activity_end=today
            )
            self.assertEqual(result["activity"]["receipts"]["total"], Decimal("123"))
            self.assertEqual(result["activity"]["receipts"]["receipts_count"], 1)
            self.assertEqual(result["activity"]["receipts"]["interest"], Decimal("20"))
            weeks = result["activity"]["weeks"]
            self.assertEqual(
                [(week["cash"], week["receipts"]) for week in weeks],
                [(Decimal("980"), Decimal("123")), (Decimal("0"), Decimal("0"))],
            )
            self.assertEqual(weeks[1]["end"], today)
            self.assertIsNotNone(kept.pk)


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class DashboardHttpTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "dashboard-task-views")
    loan = health_fixtures.DashboardHealthTests.loan
    snapshot = health_fixtures.DashboardHealthTests.snapshot

    @classmethod
    def setup_tenant(cls, tenant):
        owner = get_user_model().objects.create_user(username="dashboard-views-owner")
        tenant.name, tenant.owner, tenant.creator = "Dashboard review", owner, owner
        tenant.save()
        role = Role.objects.get_or_create(name="Owner")[0]
        Membership.objects.create(user=owner, company=tenant, role=role)

    def setUp(self):
        self.owner = self.tenant.owner
        self.workspace = self.tenant
        self.start_active_trial()
        self.client = self.make_workspace_client()
        self.client.force_login(self.owner)
        self.url = reverse("workspace_slug_dashboard", args=[self.tenant.slug])
        self.static = patch(
            "django.templatetags.static.StaticNode.handle_simple",
            side_effect=lambda path: "/static/" + path,
        )
        self.static.start()
        self.addCleanup(self.static.stop)

    def test_each_full_view_renders_only_its_purpose(self):
        for view, present, absent in (
            ("today", "counter-search-title", "business-overview-title"),
            ("business", "business-overview-title", "counter-search-title"),
            ("risk", "risk-overview-title", "counter-search-title"),
        ):
            response = self.client.get(self.url, {"view": view, "section": "full"})
            self.assertContains(response, 'id="' + present + '"')
            self.assertNotContains(response, 'id="' + absent + '"')
            self.assertContains(response, 'aria-current="page"')
            self.assertIn("no-store", response["Cache-Control"])

    def test_shell_does_not_load_unselected_calculations(self):
        with (
            patch(
                "apps.tenant_apps.loans.selectors.business_overview.get_business_overview"
            ) as business,
            patch(
                "apps.tenant_apps.loans.selectors.counter_work.get_workspace_counter_work"
            ) as counter,
            patch(
                "apps.tenant_apps.loans.selectors.dashboard_health.get_dashboard_risk_context"
            ) as risk,
        ):
            for view, fragment in (
                ("today", "queues"),
                ("business", "overview"),
                ("risk", "health"),
            ):
                response = self.client.get(self.url, {"view": view})
                self.assertContains(response, 'id="dashboard-' + fragment + '"')
                self.assertEqual(response.content.count(b"data-dashboard-section"), 1)
            business.assert_not_called()
            counter.assert_not_called()
            risk.assert_not_called()

    def test_fragments_recheck_permissions_without_changing_workspace_preference(self):
        self.owner.profile.workspace = self.tenant
        self.owner.profile.save()
        for section in ("queues", "overview", "health"):
            response = self.client.get(self.url, {"section": section})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["X-Rokkad-Fragment"], "dashboard-" + section)
        self.owner.profile.refresh_from_db()
        self.assertEqual(self.owner.profile.workspace_id, self.tenant.pk)

    def test_native_partial_responses_match_the_existing_section_markup(self):
        for section, include in (
            ("queues", "company/_dashboard_queues.html"),
            ("overview", "company/_business_overview.html"),
            ("health", "company/_dashboard_health.html"),
        ):
            with self.subTest(section=section):
                response = self.client.get(self.url, {"section": section})
                self.assertEqual(response.status_code, 200)
                contexts = response.context
                context = contexts[0] if isinstance(contexts, list) else contexts
                values = context.flatten()
                self.assertEqual(
                    response.content.decode().strip(),
                    render_to_string(include, values).strip(),
                )
                self.assertNotIn(b"<!doctype", response.content.lower())
                self.assertNotContains(response, 'aria-label="Dashboard views"')

    def test_partial_names_cannot_select_arbitrary_template_content(self):
        for section in ("workspace_content", "modal", "health#modal", "../health"):
            response = self.client.get(self.url, {"view": "risk", "section": section})
            self.assertEqual(response.status_code, 400)

    def test_read_only_staff_can_review_risk_without_administration_actions(self):
        viewer = get_user_model().objects.create_user(username="dashboard-views-staff")
        role = Role.objects.get_or_create(name="Viewer")[0]
        Membership.objects.create(user=viewer, company=self.tenant, role=role)
        permission = Permission.objects.get(codename="data_view")
        workspace_role_permissions(role, self.tenant).set([permission])
        self.client.force_login(viewer)
        response = self.client.get(self.url)
        self.assertEqual(response.context["dashboard_view"], "today")
        self.assertNotContains(response, ">Business overview</a>")
        response = self.client.get(self.url, {"view": "risk", "section": "full"})
        self.assertContains(response, "Loan health")
        self.assertNotContains(response, "Total economic exposure")
        self.assertNotContains(response, "Assessed exposure by product")
        self.assertNotIn("economic_exposure", response.context["dashboard_health"])
        self.assertIsNone(response.context["risk_summary"])
        self.assertNotContains(response, "Loan monitoring guide")
        self.assertNotContains(response, "Monitoring administration")
        self.assertNotContains(
            self.client.get(self.url, {"section": "health"}), "Total economic exposure"
        )
        for params in ({"view": "today", "section": "full"}, {"section": "queues"}):
            response = self.client.get(self.url, params)
            self.assertContains(response, "Work queues")
            self.assertNotContains(response, "Recorded payout proceeds")
            self.assertIsNone(response.context.get("daily_activity"))
        for params in (
            {"view": "business"},
            {"view": "business", "section": "full"},
            {"section": "overview"},
        ):
            self.assertEqual(self.client.get(self.url, params).status_code, 403)
        workspace_role_permissions(role, self.tenant).clear()
        for section in ("queues", "overview", "health"):
            self.assertEqual(
                self.client.get(self.url, {"section": section}).status_code, 403
            )

    def test_admin_can_use_today_reconciliation_and_view_financial_health(self):
        admin = get_user_model().objects.create_user(username="dashboard-views-admin")
        role = Role.objects.get_or_create(name="Admin")[0]
        Membership.objects.create(user=admin, company=self.tenant, role=role)
        self.client.force_login(admin)
        for params in ({"view": "today", "section": "full"}, {"section": "queues"}):
            response = self.client.get(self.url, params)
            self.assertContains(response, "Recorded payout proceeds")
            self.assertContains(response, "Payment / release receipts")
            self.assertIn("proceeds", response.context["daily_activity"])
            self.assertIn("total", response.context["daily_activity"])
        self.assertContains(
            self.client.get(self.url, {"section": "health"}), "Total economic exposure"
        )
        response = self.client.get(self.url, {"section": "overview"})
        self.assertContains(response, "Principal outstanding by metal")
        self.assertContains(response, "Overdue loans by age")
        self.assertContains(response, "Weekly recorded activity")

    def test_staff_with_export_and_setup_grants_cannot_access_aggregate_surfaces(self):
        with workspace_context(self.tenant.pk):
            loan = self.loan(self.tenant)
        staff = get_user_model().objects.create_user(username="financial-totals-staff")
        role = Role.objects.get_or_create(name="Member")[0]
        Membership.objects.create(user=staff, company=self.tenant, role=role)
        grants = Permission.objects.filter(codename__in=(
            "data_view", "data_export", "report_export", "workspace_settings",
        ))
        workspace_role_permissions(role, self.tenant).set(grants)
        self.client.force_login(staff)

        def url(name, *args):
            return reverse(f"workspace_loans:{name}", args=[self.tenant.slug, *args])

        reports = url("pawn_loan_reports")
        for section in ("summary", "rankings", "license_totals", "series_totals",
                        "collateral_totals", "maturity", "year_totals", "monthly_business",
                        "cash_daybook", "collateral_exposure", "borrower_concentration"):
            with self.subTest(section=section):
                self.assertEqual(self.client.get(reports, {"section": section}).status_code, 403)
        self.assertContains(self.client.get(reports, {"section": "daily"}), "Daily activity")
        self.assertEqual(self.client.get(url("pawn_party_statement", loan.borrower_id)).status_code, 200)
        self.assertEqual(self.client.get(url("pawn_party_statement_export", loan.borrower_id, "csv")).status_code, 200)
        response = self.client.get(reports)
        self.assertNotContains(response, 'value="summary"')
        self.assertNotContains(response, "Download full reports")
        for path, query in (
            (url("pawn_loan_report_export", "active", "csv"), {}),
            (url("pawn_loan_report_export", "active", "xlsx"), {}),
            (url("pawn_loan_report_export", "active", "pdf"), {}),
            (url("pawn_loan_list"), {"export": "xlsx"}),
            (url("khata_reports"), {"export": "csv"}),
            (url("khata_reports"), {"section": "custody", "export": "csv"}),
            (url("khata_export"), {}),
            (url("khata_readiness"), {}),
            (url("pawn_recovery_backup"), {}),
        ):
            with self.subTest(path=path, query=query):
                self.assertEqual(self.client.get(path, query).status_code, 403)
        for name, heading in (
            ("khata_list", "Filtered account totals"),
            ("khata_collections", "All matching accounts"),
            ("khata_reports", "All matching cash sources"),
            ("pawn_risk_portfolio", "Calculated exposure from current assessments"),
        ):
            with self.subTest(name=name):
                self.assertNotContains(self.client.get(url(name)), heading)

    def test_invalid_view_and_cross_view_fragment_are_bad_requests(self):
        for params in (
            {"view": "unknown"},
            {"view": "today", "section": "health"},
            {"view": "risk", "section": "full", "work": "unknown"},
        ):
            self.assertEqual(self.client.get(self.url, params).status_code, 400)

    def test_risk_links_open_exact_worklist_and_preserve_return_view(self):
        snapshot = self.snapshot(days_past_due=35)
        response = self.client.get(
            self.url, {"view": "risk", "section": "full", "work": "dpd30"}
        )
        self.assertContains(response, snapshot.loan.loan_number)
        self.assertEqual(response.context["risk_page"].paginator.count, 1)
        self.assertContains(response, "return_to=")
        self.assertEqual(
            parse_qs(urlsplit(response.context["dashboard_risk_url"]).query)["view"],
            ["risk"],
        )

    def test_risk_view_renders_the_saved_financial_health_values(self):
        self.snapshot(days_past_due=35)
        response = self.client.get(self.url, {"view": "risk", "section": "full"})
        self.assertContains(response, "1,100.00")
        self.assertContains(response, "100.00")
        self.assertContains(response, "1 / 1")
        self.assertEqual(
            response.context["business_overview"]["health"],
            response.context["dashboard_health"],
        )
