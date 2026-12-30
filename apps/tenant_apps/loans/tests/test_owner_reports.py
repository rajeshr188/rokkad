"""Decision-report amounts, cash evidence, isolation and read-only boundaries."""

import csv
import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context, without_workspace_context
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.loan_cash import (
    current_payout_cash,
    current_renewal_cash,
    event_cash,
)
from apps.tenant_apps.loans.selectors.owner_reports import (
    get_owner_report,
    OWNER_REPORT_SECTIONS,
)
from apps.tenant_apps.loans.web.reports import _owner_dataset
from apps.tenant_apps.loans.services.report_exports import render_report_dataset
from . import test_recorded_history as recorded
from . import test_recorded_origination as origin
from . import test_compact_closed_position as compact
from . import test_closed_position_admission as closed


class LoanCashTests(SimpleTestCase):
    def event(self, kind, values=None, **payload):
        payload.setdefault("reversal", None)
        return SimpleNamespace(
            pk=1,
            event_kind=kind,
            payload=dict(values=values or {}, **payload),
            reversed_by_event=None,
        )

    def test_payout_is_net_cash_and_deductions_are_not_receipt_income(self):
        cash = event_cash(
            self.event(
                "DISBURSAL",
                dict(
                    principal="10000",
                    net_cash="9700",
                    advance_interest="200",
                    fees="100",
                ),
            )
        )
        self.assertEqual(
            (cash.received, cash.paid, cash.withheld_interest, cash.withheld_fees),
            (0, 9700, 200, 100),
        )
        self.assertEqual(cash.interest, 0)

    def test_current_payout_requires_reconciled_saved_evidence(self):
        saved = {
            "principal": "500",
            "net_cash": "475",
            "advance_interest": "10",
            "deducted_fees": "15",
        }
        for payout in ({}, {"payout": saved | {"net_cash": "480"}}):
            with self.subTest(payout=payout):
                self.assertIsNone(
                    current_payout_cash(SimpleNamespace(metadata=payout)).paid
                )
        cash = current_payout_cash(SimpleNamespace(metadata={"payout": saved}))
        self.assertEqual(
            (cash.paid, cash.withheld_interest, cash.withheld_fees), (475, 10, 15)
        )

    def test_current_renewal_collection_preserves_net_without_guessing_components(self):
        renewal = SimpleNamespace(
            mode="TOP_UP_RENEW",
            top_up_amount=Decimal("40"),
            interest_settled=Decimal("50"),
            fees_settled=Decimal("5"),
            successor_advance_interest=Decimal("4"),
            successor_deducted_fees=Decimal("1"),
            valuation_snapshot={
                "profile": "current-state-renewal/1",
                "net_cash_paid_to_customer": "-20",
            },
        )
        cash = current_renewal_cash(renewal)
        self.assertEqual(
            (cash.received, cash.paid, cash.withheld_interest, cash.withheld_fees),
            (20, 0, 4, 1),
        )
        self.assertEqual((cash.principal, cash.interest, cash.fees), (None, None, None))
        renewal.valuation_snapshot["net_cash_paid_to_customer"] = "-21"
        self.assertIsNone(current_renewal_cash(renewal).received)

    def test_proceeds_unknown_or_bad_payout_never_invents_cash(self):
        for values, extra in (
            (dict(principal="1000"), {}),
            (dict(principal="1000", net_cash="999"), {}),
            (
                dict(principal="1000", net_cash="1000"),
                dict(recording=dict(funding=dict(basis="PROCEEDS"))),
            ),
        ):
            with self.subTest(values=values, extra=extra):
                self.assertIsNone(
                    event_cash(self.event("DISBURSAL", values, **extra)).paid
                )

    def test_receipt_components_and_concession_do_not_inflate_cash(self):
        cash = event_cash(
            self.event(
                "RELEASE_RECEIPT",
                dict(
                    principal="1000", interest="80", interest_concession="20", fees="5"
                ),
            )
        )
        self.assertEqual(
            (cash.received, cash.principal, cash.interest, cash.fees),
            (1085, 1000, 80, 5),
        )

    def test_bad_receipt_nonfinite_and_paper_settlement_remain_unknown(self):
        for event in (
            self.event(
                "REPAYMENT",
                dict(principal="100"),
                repayment=dict(amount_received="110"),
            ),
            self.event("REPAYMENT", dict(interest="NaN")),
            self.event(
                "RELEASE_RECEIPT",
                dict(principal="100"),
                release=dict(paper_closure=dict(closure_basis="PAPER_SETTLEMENT")),
            ),
        ):
            self.assertIsNone(event_cash(event).received)

    def test_historical_replacement_restats_original_cash_without_duplicate(self):
        original = self.event("REPAYMENT", dict(principal="100"))
        reversal = self.event(
            "REVERSAL",
            dict(principal="100"),
            reversal=dict(original_event_kind="REPAYMENT"),
            history_correction=dict(schema="recorded-history-correction/1"),
        )
        original.reversed_by_event = reversal
        replacement = self.event(
            "REPAYMENT",
            dict(principal="120"),
            history_correction=dict(
                schema="recorded-history-correction/1", root_event_id=1
            ),
        )
        self.assertEqual(
            sum(
                event_cash(event).received
                for event in (original, reversal, replacement)
            ),
            120,
        )

    def test_ordinary_reversal_does_not_assert_a_refund(self):
        original = self.event("REPAYMENT", dict(principal="100"))
        reversal = self.event(
            "REVERSAL",
            dict(principal="100"),
            reversal=dict(original_event_kind="REPAYMENT"),
        )
        original.reversed_by_event = reversal
        self.assertIsNone(event_cash(original).received)
        self.assertIsNone(event_cash(reversal).paid)

    def test_mistaken_release_cash_requires_bound_nonreceipt_evidence(self):
        from apps.tenant_apps.loans.services.mistaken_closures import PROFILE

        original = self.event(
            "RELEASE_RECEIPT", dict(principal="100"), release=dict(is_full_release=True)
        )
        reversal = self.event(
            "REVERSAL",
            dict(principal="100"),
            reversal=dict(original_event_kind="RELEASE_RECEIPT"),
            mistaken_closure=dict(
                profile=PROFILE,
                source_event_id=original.pk,
                cash_received=False,
                collateral_never_left=True,
            ),
        )
        original.reversed_by_event = reversal
        original.loan_id = reversal.loan_id = 8
        original.workspace_id = reversal.workspace_id = 4
        original.effective_date = reversal.effective_date = datetime(2026, 7, 18).date()
        reversal.reversal_of = original
        reversal.reversal_of_id = original.pk

        for event in (original, reversal):
            cash = event_cash(event)
            self.assertEqual((cash.received, cash.paid, cash.principal), (0, 0, 0))

        for field, invalid in (
            ("profile", "unknown"),
            ("source_event_id", 999),
            ("cash_received", True),
            ("collateral_never_left", False),
        ):
            with self.subTest(field=field):
                detail = reversal.payload["mistaken_closure"]
                reversal.payload["mistaken_closure"] = detail | {field: invalid}
                self.assertIsNone(event_cash(original).received)
                self.assertIsNone(event_cash(reversal).received)
                reversal.payload["mistaken_closure"] = detail
        reversal.effective_date += timedelta(days=1)
        self.assertIsNone(event_cash(original).received)
        self.assertIsNone(event_cash(reversal).received)

    def test_unrecognized_correction_does_not_establish_cash(self):
        event = self.event(
            "REPAYMENT",
            dict(principal="100"),
            history_correction=dict(schema="future-profile/99"),
        )
        self.assertIsNone(event_cash(event).received)

    def test_supported_full_debt_auction_recovery_is_a_recorded_receipt(self):
        cash = event_cash(
            self.event(
                "AUCTION_RECOVERY",
                dict(principal="1000", interest="100", fees="5"),
                auction=dict(full_debt_recovery=True),
            )
        )
        self.assertEqual(
            (cash.received, cash.principal, cash.interest, cash.fees),
            (1105, 1000, 100, 5),
        )
        self.assertIsNone(
            event_cash(self.event("AUCTION_RECOVERY", dict(principal="1000"))).received
        )

    def test_opening_and_recognition_are_not_cash(self):
        for kind in (
            "MIGRATION_OPENING",
            "OPENING_CORRECTION",
            "INTEREST_ACCRUAL",
            "RENEWAL_OPENING",
            "INTEREST_CAPITALIZATION",
        ):
            cash = event_cash(self.event(kind, dict(principal="1000", interest="100")))
            self.assertEqual((cash.received, cash.paid), (0, 0))

    def test_recorded_renewal_uses_saved_cash_not_gross_carried_principal(self):
        evidence = dict(
            method="CARRY",
            source_principal="1000",
            successor_principal="900",
            interest_settled="20",
            cash_received="120",
            cash_paid="0",
            interest_offset="0",
        )
        cash = event_cash(
            self.event(
                "RENEWAL_SETTLEMENT",
                dict(principal="1000", interest="20"),
                renewal=dict(cash_evidence=evidence),
            )
        )
        self.assertEqual((cash.received, cash.paid), (120, 0))
        self.assertIsNone(cash.principal)
        evidence["cash_received"] = "1000"
        self.assertIsNone(
            event_cash(
                self.event("RENEWAL_SETTLEMENT", renewal=dict(cash_evidence=evidence))
            ).received
        )

    def test_native_renewal_confirms_net_handoff_once(self):
        cash = event_cash(
            self.event(
                "RENEWAL_SETTLEMENT",
                dict(principal="1000", interest="100", fees="10"),
                renewal=dict(
                    principal_paid="0",
                    top_up_amount="500",
                    successor_advance_interest="20",
                    successor_deducted_fees="5",
                ),
            )
        )
        self.assertEqual((cash.received, cash.paid), (0, 365))
        self.assertIsNone(cash.interest)

    def test_decimal_formatting_does_not_rewrite_textual_loan_numbers(self):
        from apps.tenant_apps.loans.templatetags.loans_display import report_value

        self.assertEqual(report_value("000123"), "000123")
        self.assertEqual(report_value(3), 3)
        self.assertIn("10,000", report_value(Decimal("10000")))

    def test_pdf_retains_tamil_names_with_the_shipped_report_font(self):
        import fitz
        from apps.tenant_apps.loans.services.report_exports import PawnLoanReportDataset

        name = "பர்வேஸ்"
        dataset = PawnLoanReportDataset(
            "borrowers", "Borrower review", ("Loan", "Borrower"), (("AA00051", name),)
        )
        content, _ = render_report_dataset(dataset, "pdf")
        document = fitz.open(stream=content, filetype="pdf")
        self.assertIn(name, document[0].get_text())


@override_settings(ROOT_URLCONF="django_project.workspace_urls")
class OwnerReportTests(WorkspaceTestCase):
    setup_tenant = classmethod(origin.RecordedOriginationTests.setup_tenant.__func__)
    make_snapshot = origin.RecordedOriginationTests.make_snapshot
    prepare_history = recorded.RecordedHistoryTests.prepare_history
    row = recorded.RecordedHistoryTests.row
    admit = recorded.RecordedHistoryTests.admit
    restricted = compact.CompactClosedPositionTests.restricted
    prepare_position = closed.ClosedPositionAdmissionTests.prepare_position
    admit_position = closed.ClosedPositionAdmissionTests.admit_position

    @classmethod
    def get_test_schema_name(cls):
        return "owner-reports"

    def setUp(self):
        super().setUp()
        # Current-month assertions need the eight-day-old fixture in this month.
        # Use a stable clock before creating both the trial and the loan history.
        self.enterContext(
            patch(
                "django.utils.timezone.now",
                return_value=datetime(2026, 10, 31, 12, tzinfo=timezone.utc),
            )
        )
        self.start_active_trial()
        self.prepare_history()
        # prepare_history retains its seed disbursal as a storage fixture. Give
        # the shared Party a nonmatching code so P- selects the admitted numbers.
        from apps.tenant_apps.party.models import Party

        Party.objects.filter(pk=self.data["borrower_id"]).update(
            party_code="OWNERREVIEW"
        )

    def report(self, section, **kwargs):
        kwargs.setdefault("query", "P-")
        return get_owner_report(section=section, as_of_date=self.today, **kwargs)

    def test_monthly_principal_rollforward_and_cash_are_separate(self):
        from apps.tenant_apps.loans.services.current_balance_shadow import (
            sync_current_balance_shadow,
        )

        self.data["events"] = [self.row(amount="500")]
        loan, _, _ = self.admit()
        rows = self.report("monthly_business")["rows"]
        # An unaccepted migration preview cannot replace or duplicate history.
        sync_current_balance_shadow(loan.pk, as_of_date=loan.loan_date)
        self.assertEqual(self.report("monthly_business")["rows"], rows)
        metrics = {row["cells"][0]: row["cells"][1] for row in rows}
        self.assertEqual(metrics["Principal outstanding at start"], 0)
        self.assertEqual(
            metrics["Principal opened, including renewals (net of reversals)"], 10000
        )
        self.assertEqual(
            metrics["Principal settled, including renewals (net of reversals)"], 300
        )
        self.assertEqual(metrics["Principal outstanding at end"], 9700)
        self.assertEqual(metrics["Actual cash received"], 500)
        self.assertEqual(metrics["Actual cash paid"], 10000)
        self.assertEqual(metrics["Interest component of cash receipts"], 200)
        self.assertIn(
            loan.pk, [r["loan_id"] for r in self.report("cash_daybook")["rows"]]
        )

    def test_daybook_reconciles_licence_period_on_screen_and_in_export(self):
        self.data["events"] = [self.row(amount="500")]
        loan, _, _ = self.admit()
        other_licence = self.make_snapshot(number="OTHER-1").loan
        client = self.make_workspace_client()
        client.force_login(self.actor)
        screen = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        export = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.tenant.slug, "cash_daybook", "csv"],
        )
        filters = dict(
            license=loan.license_id,
            from_date=(self.day - timedelta(days=45)).isoformat(),
            as_of=self.today.isoformat(),
        )
        response = client.get(screen, dict(section="cash_daybook", **filters))
        self.assertContains(response, "Period reconciliation")
        self.assertNotContains(response, other_licence.loan_number)
        report = response.context["owner_report"]
        self.assertEqual(
            {row["loan_id"] for row in report["rows"]} & {loan.pk, other_licence.pk},
            {loan.pk},
        )
        figures = {
            label: (amount, missing) for label, amount, missing in report["details"]
        }
        advances = "Known original principal backed by a confirmed payout (INR)"
        # prepare_history retains the original source event as well as the admitted pledge.
        self.assertEqual(figures[advances], (20000, 0))
        self.assertEqual(figures["Known principal received (INR)"], (300, 0))
        self.assertEqual(figures["Known interest received (INR)"], (200, 0))
        exported = client.get(export, filters)
        self.assertEqual(exported.status_code, 200)
        rows = list(csv.reader(io.StringIO(exported.content.decode("utf-8-sig"))))
        self.assertEqual(
            [Decimal(row[1]) for row in rows if row[0] == advances], [Decimal("20000")]
        )
        receipts = client.get(
            screen,
            dict(
                section="cash_daybook", **(filters | {"from_date": self.row()["date"]})
            ),
        )
        figures = {
            label: (amount, missing)
            for label, amount, missing in receipts.context["owner_report"]["details"]
        }
        self.assertEqual(figures[advances], (0, 0))
        self.assertEqual(figures["Known principal received (INR)"], (300, 0))

    def test_ageing_uses_existing_collection_reader_and_keeps_both_month_columns(self):
        loan, _, _ = self.admit()
        report = self.report("interest_ageing")
        row = report["rows"][0]
        self.assertEqual(row["loan_id"], loan.pk)
        self.assertEqual(
            row["cells"][2:7],
            (Decimal("10000"), Decimal("200"), Decimal("10200"), 0, 1),
        )
        self.assertIn("this page", report["scope"])
        self.assertEqual(sum(count for _, count, _ in report["details"]), 1)

    def test_renewal_reconciles_capital_and_does_not_fake_cash_inflow(self):
        self.data["events"] = [
            self.row(kind="RENEW", number="P-0011", rate="1.5", tenure=3)
        ]
        self.admit()
        report = self.report("cash_daybook", export=True)
        cash_in = sum(
            row["cells"][4] for row in report["rows"] if row["cells"][4] is not None
        )
        self.assertEqual(cash_in, 2000, report["rows"])
        figures = {
            label: (amount, missing) for label, amount, missing in report["details"]
        }
        self.assertEqual(figures["Known cash received at renewal (INR)"], (2000, 0))
        self.assertEqual(figures["Known principal received (INR)"], (0, 1))
        metrics = {
            r["cells"][0]: r["cells"][1]
            for r in self.report("monthly_business")["rows"]
        }
        self.assertEqual(metrics["Principal outstanding at end"], 8200)
        self.assertEqual(metrics["Actual cash received"], 2000)
        self.assertIsNone(metrics["Interest component of cash receipts"])

    def test_unknown_balance_withholds_complete_monthly_and_concentration_shares(self):
        self.admit()
        with (
            patch(
                "apps.tenant_apps.loans.selectors.owner_reports._balance",
                return_value=None,
            ),
            patch(
                "apps.tenant_apps.loans.selectors.portfolio_analysis.calculate_pawn_loan_balance",
                side_effect=ValueError("Unavailable balance"),
            ),
        ):
            monthly = self.report("monthly_business")
            concentration = self.report("borrower_concentration")
        self.assertIsNone(monthly["rows"][0]["cells"][1])
        self.assertIsNone(concentration["rows"][0]["cells"][4])
        self.assertTrue(monthly["warnings"])

    def test_maturity_uses_canonical_date_and_requested_horizon(self):
        self.admit()
        actual = SimpleNamespace(
            due_date=self.today + timedelta(days=30),
            principal_outstanding=Decimal("80"),
            interest_outstanding=Decimal("2"),
            total_due=Decimal("82"),
            is_overdue=False,
        )
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.calculate_pawn_loan_balance",
            return_value=actual,
        ):
            self.assertFalse(self.report("upcoming_maturities", horizon=7)["rows"])
            report = self.report("upcoming_maturities", horizon=30)
        self.assertEqual(report["rows"][0]["cells"][3:], (30, 80, 2, 82))

    def test_stale_missing_failed_coverage_never_displays_old_values(self):
        loan, _, _ = self.admit()
        self.assertEqual(
            self.report("collateral_exposure")["rows"][0]["cells"][2:6], (None,) * 4
        )
        m.LoanRiskSnapshot.objects.create(
            loan=loan,
            workspace=self.tenant,
            as_of_date=self.today - timedelta(days=1),
            assessment_fingerprint="a" * 64,
            status="CURRENT",
            exposure=10000,
            collateral_value=99999,
            ltv_ratio="0.1",
        )
        self.assertEqual(
            self.report("collateral_exposure")["rows"][0]["cells"][2:6], (None,) * 4
        )

    def test_all_reports_are_scoped_and_read_only_under_restricted_role(self):
        self.admit()
        before = list(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint"))
        count = m.LoanRiskSnapshot.objects.count()
        with self.restricted():
            for section, _ in OWNER_REPORT_SECTIONS:
                with self.subTest(section=section):
                    self.report(section)
        self.assertEqual(
            list(m.PawnLoanEvent.objects.values_list("pk", "payload_fingerprint")),
            before,
        )
        self.assertEqual(m.LoanRiskSnapshot.objects.count(), count)
        foreign = Company.all_objects.create(
            name="Other report workspace",
            slug="other-owner-reports",
            owner=self.actor,
            creator=self.actor,
        )
        with without_workspace_context(), workspace_context(foreign.pk):
            for section, _ in OWNER_REPORT_SECTIONS:
                report = self.report(section)
                if section != "monthly_business":
                    self.assertFalse(report["rows"])
        with without_workspace_context(), self.assertRaises(ValueError):
            self.report("cash_daybook")

    def test_filters_pagination_exports_and_context_are_shared(self):
        loan, _, _ = self.admit()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        route = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        for section, _ in OWNER_REPORT_SECTIONS:
            with self.subTest(section=section):
                response = client.get(
                    route,
                    dict(
                        section=section,
                        q=loan.loan_number,
                        as_of=self.today.isoformat(),
                    ),
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn("no-store", response["Cache-Control"])
                self.assertContains(response, dict(OWNER_REPORT_SECTIONS)[section])
                self.assertIn("q=P-0010", response.context["owner_downloads"][0][1])
                download = reverse(
                    "workspace_loans:pawn_loan_report_export",
                    args=[self.tenant.slug, section, "csv"],
                )
                exported = client.get(
                    download, dict(q=loan.loan_number, as_of=self.today.isoformat())
                )
                self.assertEqual(exported.status_code, 200)
                self.assertIn(b"Report context", exported.content)
        self.assertEqual(client.post(route).status_code, 405)
        current = client.get(route, {"section": "monthly_business"})
        self.assertIn(
            "as_of=" + self.today.isoformat(), current.context["owner_downloads"][0][1]
        )
        self.assertFalse(self.report("cash_daybook", query="does-not-exist")["rows"])

    def test_invalid_foreign_filters_and_dates_are_rejected(self):
        self.admit()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        route = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        for filters in (
            dict(license=99999999),
            dict(from_date=(self.today + timedelta(days=1)).isoformat()),
            dict(horizon="100"),
        ):
            self.assertEqual(
                client.get(route, dict(section="cash_daybook", **filters)).status_code,
                400,
            )
        with self.assertRaisesMessage(ValueError, "today"):
            get_owner_report(
                section="cash_daybook", as_of_date=self.today + timedelta(days=1)
            )
        with self.assertRaisesMessage(ValueError, "today"):
            get_owner_report(section="collateral_exposure", as_of_date=self.day)

    def test_exports_preserve_numeric_amounts_literal_text_and_warnings(self):
        loan, _, _ = self.admit()
        report = self.report("cash_daybook", export=True)
        report["rows"][0]["cells"] = ("=unsafe", *report["rows"][0]["cells"][1:])
        dataset = _owner_dataset("cash_daybook", report, self.today)
        self.assertEqual(dataset.rows[0][0], "'=unsafe")
        self.assertEqual(dataset.rows[0][5], Decimal("10000"))
        csv_data, _ = render_report_dataset(dataset, "csv")
        rows = list(csv.reader(io.StringIO(csv_data.decode("utf-8-sig"))))
        self.assertIn("Report context", [row[0] for row in rows])
        for kind in ("xlsx", "pdf"):
            content, _ = render_report_dataset(dataset, kind)
            self.assertTrue(content)

    def test_preceding_month_principal_is_carried_without_another_payout(self):
        from apps.tenant_apps.loans.selectors.owner_reports import _balance

        previous_end = self.today.replace(day=1) - timedelta(days=1)
        self.data["date"] = previous_end.replace(day=1).isoformat()
        loan, _, _ = self.admit()
        with patch(
            "apps.tenant_apps.loans.selectors.owner_reports._balance", wraps=_balance
        ) as reader:
            report = self.report("monthly_business")
        dates = [
            call.args[1]
            for call in reader.call_args_list
            if call.args[0].loan.pk == loan.pk
        ]
        self.assertEqual(len(dates), 3)
        self.assertEqual(len(set(dates)), 3)
        metrics = {r["cells"][0]: r["cells"][1:] for r in report["rows"]}
        self.assertEqual(metrics["Principal outstanding at start"], (10000, 0))
        self.assertEqual(metrics["Principal outstanding at end"], (10000, 10000))
        self.assertEqual(metrics["Actual cash paid"], (0, 10000))

    def test_download_caps_refuse_instead_of_truncating_and_ageing_is_paged(self):
        from apps.tenant_apps.loans.selectors.owner_reports import _paged

        selected, pagination = _paged(list(range(51)), page=2, export=False)
        self.assertEqual(list(selected), [50])
        self.assertEqual(pagination.paginator.count, 51)
        self.admit()
        with patch(
            "apps.tenant_apps.loans.selectors.owner_reports.AGEING_EXPORT_LIMIT", 0
        ):
            with self.assertRaisesMessage(ValueError, "Narrow"):
                self.report("interest_ageing", export=True)
        with patch(
            "apps.tenant_apps.loans.selectors.owner_reports.DETAIL_EXPORT_LIMIT", 0
        ):
            with self.assertRaisesMessage(ValueError, "10,000"):
                self.report("cash_daybook")

    def test_unknown_import_history_withholds_complete_principal_and_does_not_invent_cash(
        self,
    ):
        with (
            patch.object(self, "start_active_trial", return_value=None),
            patch.object(self, "prepare_history", return_value=None),
        ):
            self.prepare_position()
        self.admit_position()
        from apps.tenant_apps.loans.services.closed_position import read_closed_evidence

        with patch(
            "apps.tenant_apps.loans.services.closed_position.read_closed_evidence",
            wraps=read_closed_evidence,
        ) as validate:
            report = self.report("monthly_business", query="P-0010")
        self.assertEqual(validate.call_count, 1)
        self.assertIsNone(report["rows"][0]["cells"][1])
        self.assertTrue(report["warnings"])
        cash = self.report("cash_daybook", query="P-0010")
        self.assertEqual(sum(row["cells"][4] for row in cash["rows"]), 0)
        self.assertTrue(
            any("Opening position" in row["cells"][-1] for row in cash["rows"])
        )

    def test_exception_review_has_recorded_actor_and_reason(self):
        loan, _, _ = self.admit()
        change = m.LoanChangeLog.objects.create(
            loan=loan,
            actor=self.actor,
            event_kind="DRAFT_UPDATED",
            reason="Wrong person selected",
        )
        report = self.report("owner_exceptions")
        sources = [row["cells"][-1] for row in report["rows"]]
        self.assertIn(f"Change #{change.pk}", sources)
        self.assertTrue(
            any(row["cells"][5] == "Wrong person selected" for row in report["rows"])
        )

    def test_current_supported_coverage_is_used_without_refresh_and_errors_are_hidden(
        self,
    ):
        loan, _, _ = self.admit()
        from apps.tenant_apps.loans.selectors.risk_portfolio import SNAPSHOT_CONTRACT

        snapshot = m.LoanRiskSnapshot.objects.create(
            loan=loan,
            workspace=self.tenant,
            as_of_date=self.today,
            status="CURRENT",
            assessment_fingerprint="b" * 64,
            exposure=10000,
            collateral_value=20000,
            ltv_ratio="0.5",
            source_provenance=dict(
                calculation_contract=SNAPSHOT_CONTRACT,
                financial=dict(
                    recorded_total_due="10000",
                    projected_interest="0",
                    integrity_findings=[],
                    calculation_status="SUPPORTED",
                ),
                coverage=dict(
                    status="WITHIN_LIMIT", blockers=[], exposure="10000", shortfall="0"
                ),
                valuation={},
                transactions=dict(complete=True),
            ),
        )
        row = self.report("collateral_exposure")["rows"][0]
        self.assertEqual(row["cells"][2:6], (10000, 20000, 50, 0))
        # A worker failure is a supported derivative update; old amounts remain
        # stored but must never be represented as current report values.
        from apps.tenant_apps.loans.services.risk_scheduling import (
            invalidate_risk_snapshots,
        )

        invalidate_risk_snapshots(
            m.LoanRiskSnapshot.objects.filter(pk=snapshot.pk), message="Source changed"
        )
        self.assertEqual(
            self.report("collateral_exposure")["rows"][0]["cells"][2:6], (None,) * 4
        )

    def test_export_requires_its_separate_workspace_permission(self):
        from uuid import uuid4
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from apps.orgs.models import Membership, Role
        from apps.tenancy.testing import workspace_role_permissions

        self.admit()
        user = get_user_model().objects.create_user(username=uuid4().hex)
        role, _ = Role.objects.get_or_create(name="Member")
        Membership.objects.create(user=user, company=self.tenant, role=role)
        ct = ContentType.objects.get_for_model(Company)
        permission, _ = Permission.objects.get_or_create(
            content_type=ct, codename="data_view", defaults={"name": "View data"}
        )
        workspace_role_permissions(role, self.tenant).set([permission])
        client = self.make_workspace_client()
        client.force_login(user)
        screen = reverse("workspace_loans:pawn_loan_reports", args=[self.tenant.slug])
        download = reverse(
            "workspace_loans:pawn_loan_report_export",
            args=[self.tenant.slug, "cash_daybook", "csv"],
        )
        self.assertEqual(
            client.get(screen, {"section": "cash_daybook"}).status_code, 200
        )
        self.assertEqual(client.get(download).status_code, 403)
