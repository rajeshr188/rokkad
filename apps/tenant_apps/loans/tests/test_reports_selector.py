from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.tenant_apps.loans.domain import (
    CollateralCustodyState,
    PawnLoanState,
    TransactionKind,
)
from apps.tenant_apps.loans.models import PawnLoanCurrentBalance
from apps.tenant_apps.loans.selectors import build_pawn_loan_reports
from apps.tenant_apps.loans.selectors import reports


class _Manager:
    def __init__(self, *values):
        self.values = values

    def all(self):
        return self.values

    def exists(self):
        return bool(self.values)


class PawnLoanReportsSelectorTests(SimpleTestCase):
    as_of = date(2026, 8, 3)

    def test_borrower_statement_reads_dated_events_without_full_report_rollups(self):
        earlier = SimpleNamespace(pk=3, effective_date=date(2026, 8, 1))
        first_today = SimpleNamespace(pk=4, effective_date=self.as_of)
        later_today = SimpleNamespace(pk=5, effective_date=self.as_of)
        future = SimpleNamespace(pk=6, effective_date=date(2026, 8, 4))
        loan = SimpleNamespace(
            pk=1,
            loan_events=_Manager(later_today, future, earlier, first_today),
            collateral_items=_Manager(),
        )
        party, row = object(), object()
        with (
            patch.object(reports, "current_tenant_workspace_id", return_value=1),
            patch.object(reports.Party.objects, "get", return_value=party),
            patch.object(reports, "_report_loans") as loans,
            patch.object(reports, "_portfolio_row", return_value=row) as portfolio,
            patch.object(reports, "build_pawn_loan_reports") as full_report,
        ):
            loans.return_value.filter.return_value.order_by.return_value = [loan]
            statement = reports.get_pawn_party_statement(
                party_id=2, as_of_date=self.as_of
            )

        full_report.assert_not_called()
        loans.assert_called_once_with(1, include_rollups=False)
        loans.return_value.filter.assert_called_once_with(borrower=party)
        portfolio.assert_called_once_with(
            loan,
            (later_today, future, earlier, first_today),
            (),
            as_of_date=self.as_of,
            include_evidence_quality=True,
        )
        self.assertEqual(statement.loans, (row,))
        self.assertEqual(statement.transactions, (earlier, first_today, later_today))

    def test_year_report_uses_original_date_and_keeps_all_states_and_unknown_balances(
        self,
    ):
        from unittest.mock import patch
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            build_year_analysis,
        )

        loans = [
            self._loan(state=state)
            for state in (
                PawnLoanState.ACTIVE,
                PawnLoanState.CLOSED,
                PawnLoanState.DRAFT,
                PawnLoanState.APPROVED,
                PawnLoanState.CANCELLED,
                PawnLoanState.ACTIVE,
            )
        ]
        for loan in loans:
            loan.loan_date = date(2020, 12, 31)
            loan.created_at = date(2026, 9, 23)
        loans[-1].loan_date = date(2021, 1, 1)
        undated = self._loan(state=PawnLoanState.CLOSED)
        undated.loan_date = None
        loans.append(undated)
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.calculate_pawn_loan_balance",
            side_effect=[
                SimpleNamespace(
                    principal_outstanding=Decimal("800"),
                    interest_outstanding=Decimal("0"),
                    total_due=Decimal("800"),
                    due_date=None,
                    is_overdue=False,
                ),
                ValueError("History unavailable"),
            ],
        ):
            result = build_year_analysis(loans, as_of_date=self.as_of)
        self.assertEqual(
            result["rows"][0]["cells"], ["2020", 5, 1, 1, 1, 2, Decimal("800"), 0]
        )
        self.assertEqual(
            result["rows"][-1]["cells"],
            ["Loan date unknown", 1, 0, 1, 0, 0, Decimal("0"), 0],
        )
        self.assertEqual(result["totals"], ["Total", 7, 2, 2, 1, 2, Decimal("800"), 1])
        self.assertEqual(
            result["rows"][0]["filters"],
            {
                "loan_date_from": "2020-01-01",
                "loan_date_to": "2020-12-31",
                "state": "",
                "records": "ordinary",
            },
        )
        self.assertEqual(
            result["charts"][0]["labels"], ["2020", "2021", "Loan date unknown"]
        )
        self.assertEqual(result["charts"][0]["values"], ["5", "1", "1"])

    def test_grouped_active_totals_preserve_repayments_and_distinct_series(self):
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            build_active_loan_analysis,
        )

        first = self._loan(
            events=(
                self._event(1, TransactionKind.DISBURSAL, principal="1000"),
                self._event(2, TransactionKind.REPAYMENT, principal="200"),
            )
        )
        second = self._loan(
            events=(self._event(3, TransactionKind.DISBURSAL, principal="300"),)
        )
        closed = self._loan(state=PawnLoanState.CLOSED)
        for index, loan in enumerate((first, second), 1):
            loan.license_id = index
            loan.license = SimpleNamespace(license_number=f"L{index}")
            loan.series_id = index
            loan.series = SimpleNamespace(code="A")
        result = build_active_loan_analysis(
            (first, second, closed), section="series_totals", as_of_date=self.as_of
        )
        self.assertEqual(len(result["rows"]), 2)
        self.assertEqual(result["totals"][1], 2)
        self.assertEqual(result["totals"][2], Decimal("1100"))
        self.assertEqual(result["rows"][0]["cells"][2], Decimal("800"))
        self.assertEqual(result["charts"][0]["labels"], ["L1 / A", "L2 / A"])

    def test_f15_unknown_maturity_and_paid_held_are_outside_overdue_principal(self):
        from unittest.mock import patch
        from datetime import timedelta
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            build_active_loan_analysis,
            RecordedPortfolioBalance,
        )

        values = [
            (
                self._loan(),
                RecordedPortfolioBalance(
                    Decimal(amount),
                    Decimal(0),
                    Decimal(amount),
                    self.as_of - timedelta(days=days) if days else None,
                    bool(amount and days),
                ),
            )
            for days, amount in ((2, 40000), (35, 30000), (None, 20000), (35, 0))
        ]
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.iter_recorded_portfolio_balances",
            return_value=values,
        ):
            report = build_active_loan_analysis(
                [], section="maturity", as_of_date=self.as_of
            )
        self.assertEqual(
            {r["cells"][0]: r["cells"][2] for r in report["rows"]},
            {
                "1-30 days past maturity": 40000,
                "31-90 days past maturity": 30000,
                "Maturity unknown": 20000,
                "No recorded amount due": 0,
            },
        )
        self.assertEqual(report["totals"][5], 2)

    def test_maturity_bands_and_unavailable_balances_are_not_zero_claims(self):
        from unittest.mock import patch
        from datetime import timedelta
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            build_active_loan_analysis,
        )

        days = (0, 1, 30, 31, 90, 91, 180, 181)
        balances = [
            SimpleNamespace(
                due_date=self.as_of - timedelta(days=day),
                principal_outstanding=Decimal("100"),
                interest_outstanding=Decimal("5"),
                total_due=Decimal("105"),
                is_overdue=day > 0,
            )
            for day in days
        ]
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.calculate_pawn_loan_balance",
            side_effect=balances + [ValueError("Unverifiable opening")],
        ):
            result = build_active_loan_analysis(
                [self._loan() for _ in range(9)],
                section="maturity",
                as_of_date=self.as_of,
            )
        self.assertEqual(
            [row["cells"][1] for row in result["rows"]], [1, 2, 2, 2, 1, 1]
        )
        self.assertEqual(result["totals"][2], Decimal("800"))
        self.assertEqual(result["incomplete_count"], 1)
        self.assertEqual(result["rows"][-1]["cells"][0], "Balance unavailable")

    def test_portfolio_and_transaction_reports_use_canonical_event_fold(self):
        event = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        repayment = self._event(
            2,
            TransactionKind.REPAYMENT,
            principal="200",
            interest="0",
        )
        loan = self._loan(events=(event, repayment))

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertEqual(report.active_count, 1)
        self.assertEqual(report.total_principal_outstanding, Decimal("800.00"))
        self.assertEqual(report.total_due, Decimal("800.00"))
        self.assertEqual(report.repayments, (repayment,))
        self.assertEqual(report.portfolio[0].status, "OVERDUE")
        self.assertEqual(report.issues, ())

    def test_pilot_views_are_derived_from_the_same_report_bundle(self):
        disbursal = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        repayment = self._event(2, TransactionKind.REPAYMENT, principal="200")
        disbursal.effective_date = self.as_of
        repayment.effective_date = self.as_of
        loan = self._loan(events=(disbursal, repayment))
        license_row = SimpleNamespace(status="EXPIRING")

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
            license_expiry=(license_row,),
        )

        self.assertEqual(report.active_loans[0].loan, loan)
        self.assertEqual(report.daily_disbursals, (disbursal,))
        self.assertEqual(report.daily_repayments, (repayment,))
        self.assertEqual(report.storage_inventory, tuple(loan.collateral_items.all()))
        self.assertEqual(report.license_expiry, (license_row,))

    def test_daily_activity_exposes_original_and_compensating_correction_evidence(self):
        disbursal = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        repayment = self._event(2, TransactionKind.REPAYMENT, principal="200")
        reversal = self._event(3, TransactionKind.REVERSAL, principal="200")
        for event in (disbursal, repayment, reversal):
            event.effective_date = self.as_of
        reversal.reversal_of_id = repayment.pk
        reversal.reversal_of = repayment
        reversal.payload["reversal"] = {
            "original_event_kind": TransactionKind.REPAYMENT.value,
            "reason": "Duplicate receipt",
        }
        repayment.reversed_by_event = reversal
        loan = self._loan(events=(disbursal, repayment, reversal))

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertEqual(
            [row.correction_status for row in report.daily_activity],
            ["CURRENT", "REVERSED", "COMPENSATION"],
        )
        self.assertEqual(report.daily_activity[1].correction_event_id, reversal.pk)
        self.assertEqual(report.daily_activity[2].correction_event_id, repayment.pk)
        self.assertEqual(report.daily_activity[2].amount, Decimal("-200"))
        self.assertEqual(report.daily_activity[2].principal, Decimal("-200"))

    def test_duplicate_intent_and_impossible_custody_are_categorized(self):
        first = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        duplicate = self._event(2, TransactionKind.DISBURSAL, principal="1000")
        duplicate.payload_fingerprint = first.payload_fingerprint
        item = self._collateral(CollateralCustodyState.IN_VAULT)
        loan = self._loan(
            state=PawnLoanState.CLOSED,
            events=(first, duplicate),
            collateral=(item,),
        )

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        codes = {issue.code for issue in report.issues}
        self.assertIn("DUPLICATE_EVENT_INTENT", codes)
        self.assertIn("IMPOSSIBLE_CUSTODY", codes)
        self.assertIn("CLOSED_LOAN_NOT_RECONCILED", codes)

    def test_accepted_closed_position_distinguishes_resolved_and_unknown_custody(self):
        for custody in (
            CollateralCustodyState.AUCTION_DISPOSED,
            CollateralCustodyState.RENEWAL_TRANSFERRED,
            CollateralCustodyState.PAPER_CLOSED,
            CollateralCustodyState.IN_VAULT,
        ):
            with self.subTest(custody=custody):
                loan = self._loan(
                    state=PawnLoanState.CLOSED,
                    collateral=(self._collateral(custody),),
                )
                loan.workspace_id = 1
                loan.agreed_repayment_terms = None
                loan.principal_amount = Decimal("1000")
                loan.current_balance = SimpleNamespace(
                    loan=loan,
                    workspace_id=loan.workspace_id,
                    source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
                    position_date=self.as_of,
                    principal_outstanding=Decimal("0"),
                    interest_outstanding=Decimal("0"),
                    fees_outstanding=Decimal("0"),
                    total_due=Decimal("0"),
                )

                with patch(
                    "apps.tenant_apps.loans.selectors.current_position.current_tenant_workspace_id",
                    return_value=loan.workspace_id,
                ):
                    report = build_pawn_loan_reports((loan,), as_of_date=self.as_of)

                still_held = custody == CollateralCustodyState.IN_VAULT
                paper_closure = custody == CollateralCustodyState.PAPER_CLOSED
                self.assertEqual(
                    report.portfolio[0].balance.closure_ready,
                    not (still_held or paper_closure),
                )
                codes = {issue.code for issue in report.issues}
                self.assertEqual("CLOSED_LOAN_NOT_RECONCILED" in codes, still_held)
                self.assertEqual("IMPOSSIBLE_CUSTODY" in codes, still_held)
                self.assertEqual(
                    "PAPER_CLOSURE_HANDOVER_UNCONFIRMED" in codes, paper_closure
                )

    def test_interest_accrual_is_valid_operational_history(self):
        disbursal = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        accrual = self._event(
            2,
            TransactionKind.INTEREST_ACCRUAL,
            interest="100",
        )
        loan = self._loan(events=(disbursal, accrual))

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertEqual(report.issues, ())

    def test_itemized_renewal_opening_without_lines_is_reconciliation_error(self):
        opening = self._event(
            1,
            TransactionKind.RENEWAL_OPENING,
            principal="800",
            capitalized_interest_principal="0",
        )
        opening.principal_opening_lines = _Manager()
        item = self._collateral(CollateralCustodyState.IN_VAULT)
        item.allocated_principal = Decimal("800")
        item.monthly_interest_rate = Decimal("2")
        item.renewed_from_id = 400
        loan = self._loan(events=(opening,), collateral=(item,))

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertIn(
            "MISSING_ITEM_PRINCIPAL_EVIDENCE",
            {issue.code for issue in report.issues},
        )

    def test_report_exposes_release_and_renew_once_from_source_loan(self):
        event = self._event(1, TransactionKind.DISBURSAL, principal="1000")
        renewal = SimpleNamespace(pk=91, renewal_number="REN-PL-A-00001")
        loan = self._loan(events=(event,))
        loan.renewal_as_source = renewal

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertEqual(report.renewals, (renewal,))

    def test_itemized_opening_mismatch_is_reconciliation_error(self):
        opening = self._event(
            1,
            TransactionKind.RENEWAL_OPENING,
            principal="800",
            capitalized_interest_principal="0",
        )
        item = self._collateral(CollateralCustodyState.IN_VAULT)
        item.allocated_principal = Decimal("800")
        item.monthly_interest_rate = Decimal("2")
        item.renewed_from_id = 400
        opening.principal_opening_lines = _Manager(
            SimpleNamespace(
                collateral_item_id=item.pk,
                principal_opened=Decimal("700"),
                monthly_interest_rate=Decimal("2"),
                predecessor_collateral_item_id=400,
            )
        )
        loan = self._loan(events=(opening,), collateral=(item,))

        report = build_pawn_loan_reports(
            (loan,),
            as_of_date=self.as_of,
        )

        self.assertIn(
            "ITEM_PRINCIPAL_EVIDENCE_MISMATCH",
            {issue.code for issue in report.issues},
        )

    def test_migration_opening_is_a_valid_origin_but_missing_origin_is_reported(self):
        from apps.tenant_apps.loans.selectors.reports import _loan_issues

        opening = self._event(1, TransactionKind.MIGRATION_OPENING)
        loan = self._loan(events=(opening,))
        codes = {issue.code for issue in _loan_issues(loan, (opening,), (), None)}
        self.assertNotIn("MISSING_DISBURSAL_EVENT", codes)
        codes = {issue.code for issue in _loan_issues(self._loan(), (), (), None)}
        self.assertIn("MISSING_DISBURSAL_EVENT", codes)

    def test_opening_balance_validation_errors_are_still_reported(self):
        from unittest.mock import patch

        opening = self._event(1, TransactionKind.MIGRATION_OPENING)
        with patch(
            "apps.tenant_apps.loans.selectors.reports.calculate_pawn_loan_balance",
            side_effect=ValueError("Invalid opening evidence"),
        ):
            report = build_pawn_loan_reports(
                (self._loan(events=(opening,)),), as_of_date=self.as_of
            )
        self.assertIn(
            "BALANCE_DERIVATION_ERROR", {issue.code for issue in report.issues}
        )
        self.assertEqual(report.portfolio[0].balance_error, "Invalid opening evidence")

    def _loan(
        self,
        *,
        state=PawnLoanState.ACTIVE,
        events=(),
        collateral=None,
    ):
        if collateral is None:
            collateral = (self._collateral(CollateralCustodyState.IN_VAULT),)
        loan = SimpleNamespace(
            pk=71,
            policy_snapshot_id=None,
            policy_snapshot=None,
            _prefetched_objects_cache={
                "transaction_reviews": (),
                "loan_events": events,
            },
            loan_number="PL-A-00001",
            state=state.value,
            loan_date=date(2026, 1, 1),
            tenure_months=3,
            borrower=SimpleNamespace(display_name="Asha Devi"),
            loan_events=_Manager(*events),
            collateral_items=_Manager(*collateral),
            interest_accruals=_Manager(),
            releases=_Manager(),
        )
        for event in events:
            event.loan = loan
        for item in collateral:
            item.loan = loan
        return loan

    def _event(
        self,
        pk,
        kind,
        **values,
    ):
        event = SimpleNamespace(
            pk=pk,
            event_kind=kind.value,
            effective_date=date(2026, 2, 1),
            payload={"values": values, "reversal": None},
            payload_fingerprint=f"fingerprint-{pk}",
            idempotency_key=f"event-{pk}",
            reversal_of_id=None,
        )
        return event

    def _collateral(self, state):
        return SimpleNamespace(
            pk=501,
            custody_state=state.value,
            custody_history=_Manager(),
            release_items=_Manager(),
        )
