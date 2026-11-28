"""Summary parity, bounded reads and unknown-history disclosures."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context, without_workspace_context
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.closed_position import read_closed_evidence
from apps.tenant_apps.loans.selectors.portfolio_summary import (
    get_pawn_portfolio_summary,
)
from apps.tenant_apps.loans.selectors.reports import (
    get_pawn_loan_reports,
    get_pawn_report_page,
)
from . import test_closed_position_admission as closed
from . import test_recorded_history as recorded
from . import test_compact_closed_position as compact


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class PortfolioSummaryTests(WorkspaceTestCase):
    setup_tenant = classmethod(
        closed.ClosedPositionAdmissionTests.setup_tenant.__func__
    )
    make_snapshot = closed.ClosedPositionAdmissionTests.make_snapshot
    prepare_history = recorded.RecordedHistoryTests.prepare_history
    prepare_position = closed.ClosedPositionAdmissionTests.prepare_position
    admit_position = closed.ClosedPositionAdmissionTests.admit_position
    retain_source = closed.ClosedPositionAdmissionTests.retain_source
    row = recorded.RecordedHistoryTests.row
    admit = recorded.RecordedHistoryTests.admit
    restricted = compact.CompactClosedPositionTests.restricted

    @classmethod
    def get_test_schema_name(cls):
        return "portfolio-summary"

    def setUp(self):
        super().setUp()
        self.prepare_position()

    def assert_matches_bundle(self, on):
        expected = get_pawn_loan_reports(as_of_date=on)
        actual = get_pawn_portfolio_summary(as_of_date=on)
        self.assertEqual(actual.active_count, expected.active_count)
        self.assertEqual(actual.overdue_count, expected.overdue_count)
        self.assertEqual(
            actual.total_principal_outstanding, expected.total_principal_outstanding
        )
        self.assertEqual(
            actual.balance_error_count,
            sum(bool(row.balance_error) for row in expected.portfolio),
        )
        return actual

    def test_matches_recorded_payments_closed_imports_and_selected_dates(self):
        self.retain_source()
        self.admit_position()
        self.data["number"] = "P-0020"
        self.data["events"] = [self.row(amount="500")]
        self.admit()
        self.make_snapshot()
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.SUMMARY_BATCH_SIZE", 1
        ):
            for on in (self.day, self.today, self.today + timedelta(days=150)):
                with self.subTest(on=on):
                    self.assert_matches_bundle(on)

    def test_unknown_closed_history_is_unavailable_before_the_checkpoint(self):
        self.admit_position()
        result = self.assert_matches_bundle(self.today - timedelta(days=1))
        self.assertEqual(result.balance_error_count, 1)

    def test_summary_omits_full_audit_and_evidence_work(self):
        self.admit_position()
        with (
            patch(
                "apps.tenant_apps.loans.selectors.reports.get_pawn_loan_reports",
                side_effect=AssertionError("Full bundle must not run"),
            ),
            patch(
                "apps.tenant_apps.loans.selectors.evidence_quality.loan_evidence_quality",
                side_effect=AssertionError("Evidence labels must not run"),
            ),
        ):
            context = get_pawn_report_page(section="summary", as_of_date=self.today)
        self.assertEqual(context["report_summary"].active_count, 0)
        self.assertEqual(context["balance_error_count"], 0)
        self.assertFalse(hasattr(context["report_summary"], "portfolio"))
        self.assertFalse(hasattr(context["report_summary"], "issues"))

    def test_ordinary_loan_query_count_does_not_grow_per_loan(self):
        for count in (1, 3):
            self.make_snapshot()
            if count == 3:
                self.make_snapshot()
            with self.subTest(count=count), self.assertNumQueries(3):
                result = get_pawn_portfolio_summary(as_of_date=self.today)
            self.assertEqual(result.active_count, count)

    def test_bad_financial_evidence_is_counted_without_inventing_a_balance(self):
        self.make_snapshot()
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.calculate_pawn_loan_balance",
            side_effect=ValueError("Invalid retained checkpoint"),
        ):
            result = get_pawn_portfolio_summary(as_of_date=self.today)
        self.assertEqual(result.active_count, 1)
        self.assertEqual(result.balance_error_count, 2)
        self.assertEqual(result.total_principal_outstanding, Decimal("0"))

    def test_workspace_and_date_boundaries(self):
        self.make_snapshot()
        with without_workspace_context(), self.assertRaises(ValueError):
            get_pawn_portfolio_summary(as_of_date=self.today)
        with self.assertRaises(ValueError):
            get_pawn_portfolio_summary(as_of_date="2026-10-20")
        other = Company.all_objects.create(
            name="Other summary workspace",
            slug="other-summary",
            owner=self.actor,
            creator=self.actor,
        )
        with without_workspace_context(), workspace_context(other.pk):
            result = get_pawn_portfolio_summary(as_of_date=self.today)
        self.assertEqual(
            (
                result.active_count,
                result.overdue_count,
                result.total_principal_outstanding,
                result.balance_error_count,
            ),
            (0, 0, 0, 0),
        )

    def test_closed_sources_are_joined_without_skipping_their_validation(self):
        self.retain_source()
        self.admit_position()
        with self.assertNumQueries(3):
            result = get_pawn_portfolio_summary(as_of_date=self.today)
        self.assertEqual(result.balance_error_count, 0)
        with patch(
            "apps.tenant_apps.loans.services.closed_position.contract.validate_document",
            side_effect=ValueError("Changed retained source"),
        ):
            result = get_pawn_portfolio_summary(as_of_date=self.today)
        self.assertEqual(result.balance_error_count, 1)

    def test_restricted_runtime_reads_the_same_joined_closed_position(self):
        self.retain_source()
        self.admit_position()
        expected = get_pawn_portfolio_summary(as_of_date=self.today)
        with self.restricted():
            self.assertEqual(
                get_pawn_portfolio_summary(as_of_date=self.today), expected
            )

    def test_joined_provenance_still_checks_identity_hash_and_missing_source(self):
        self.retain_source()
        admitted, _, _ = self.admit_position()
        for mutation in (
            "origin_loan",
            "origin_workspace",
            "source_workspace",
            "source_hash",
            "missing_source",
        ):
            with self.subTest(mutation=mutation):
                loan = m.PawnLoan.objects.select_related(
                    "historical_import__archive_evidence"
                ).get(pk=admitted.pk)
                event = loan.loan_events.get()
                origin = loan.historical_import
                evidence = origin.archive_evidence
                if mutation == "origin_loan":
                    origin.loan_id += 1000000
                elif mutation == "origin_workspace":
                    origin.workspace_id += 1000000
                elif mutation == "source_workspace":
                    evidence.workspace_id += 1000000
                elif mutation == "source_hash":
                    evidence.source_sha256 = "f" * 64
                else:
                    origin._state.fields_cache["archive_evidence"] = None
                with self.assertRaises(ValueError):
                    read_closed_evidence(loan, event)

    def test_summary_page_shows_separate_audit_and_selected_date(self):
        self.admit_position()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        path = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        on = self.today - timedelta(days=1)
        response = client.get(path, {"section": "summary", "as_of": on.isoformat()})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["as_of_date"], on)
        self.assertContains(
            response,
            "Principal and overdue totals exclude those loans and are incomplete",
        )
        self.assertContains(response, "Review integrity findings")
        self.assertContains(
            response, "This summary does not run a full integrity audit"
        )
        self.assertNotContains(
            response,
            '<div class="small text-body-secondary">Integrity findings</div><strong',
        )
