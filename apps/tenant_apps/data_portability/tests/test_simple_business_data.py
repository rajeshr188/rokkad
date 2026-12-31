from io import BytesIO
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
from types import SimpleNamespace
import uuid

from openpyxl import load_workbook
from openpyxl import Workbook
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from apps.tenant_apps.data_portability.simple_business_data import (
    LOAN_INTEREST_POSITION_COLUMNS,
    LOAN_BORROWER_HANDOVER_COLUMNS,
    LOAN_AGENT_HANDOVER_COLUMNS,
    LOAN_LOST_TICKET_HANDOVER_COLUMNS,
    LOAN_REPRESENTATIVE_HANDOVER_COLUMNS,
    LOAN_ASSIGNMENT_HANDOVER_COLUMNS,
    LOAN_OWNERSHIP_HANDOVER_COLUMN,
    LOAN_RELEASE_HOLD_COLUMNS,
    LOAN_PAYOUT_COLUMNS,
    LOAN_CONFIRMED_PAYOUT_COLUMNS,
    SHEETS,
    SimpleBusinessExportError,
    export_simple_business_data,
)
from apps.tenant_apps.data_portability.models import SimpleBusinessWorkbookJob
from apps.tenant_apps.data_portability.simple_business_jobs import process_workbook_pass
from apps.tenant_apps.data_portability.simple_business_import import (
    SimpleBusinessImportConfig,
    SimpleBusinessImportError,
    _chronological_workbook_numbers,
    _worksheet_handover,
    apply_simple_business_data,
    preview_business_import,
    preview_simple_business_data,
)
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanLicense,
    LoanNumberSequence,
    LoanSeries,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.domain.series_numbering import TicketRegister
from apps.tenant_apps.loans.selectors.portfolio_summary import (
    get_pawn_portfolio_summary,
)
from apps.tenant_apps.loans.services.current_balance_shadow import (
    sync_current_balance_shadow,
)
from apps.tenant_apps.loans.tests.legacy_schedules import historical_schedules
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.rates.models import Rate
from apps.tenancy.testing import WorkspaceTestCase

from apps.tenant_apps.loans.tests import test_collateral_reappraisal as native


class WorkbookCollectorTests(SimpleTestCase):
    evidence = (
        {"release_ownership_handover": "{}"},
        {"release_assignment_name": "Assignee"},
        {
            "release_representative_name": "Representative",
            "release_representative_court_order_reference": "Order 1",
        },
    )

    def test_rejects_multiple_collectors_before_reading_individual_evidence(self):
        for index, fields in enumerate(self.evidence):
            for other in (
                *self.evidence[index + 1 :],
                {"release_borrower_collector_code": "C1"},
                {"release_agent_name": "Agent"},
                {"release_lost_ticket_security_reference": "Security 1"},
            ):
                with (
                    self.subTest(fields=fields, other=other),
                    self.assertRaisesRegex(
                        SimpleBusinessImportError, "more than one collector"
                    ),
                ):
                    _worksheet_handover({"loan_id": "L1", **fields, **other})

    def test_each_collector_needs_a_release_number_and_date(self):
        for fields in self.evidence:
            for partial in ({"release_number": "R1"}, {"release_date": "2026-01-01"}):
                with (
                    self.subTest(fields=fields, partial=partial),
                    self.assertRaisesRegex(
                        SimpleBusinessImportError, "requires a recorded release"
                    ),
                ):
                    _worksheet_handover({"loan_id": "L1", **fields, **partial})


class ForwardRegisterWorkbookTests(SimpleTestCase):
    def test_workbook_keeps_retained_numbers_outside_the_governed_sequence(self):
        cutoff = date(2026, 12, 2)
        register = TicketRegister(
            [(5, cutoff)], minimum=5, maximum=12, today=cutoff, cutoff=cutoff
        )
        series = SimpleNamespace(pk=1, workspace_id=1, code="P")
        sequence = SimpleNamespace(prefix="P", width=3, skipped_earlier_numbers=[])
        old = dict(loan_id="old", loan_number="P004", loan_date=cutoff, status="CLOSED")
        new = dict(loan_id="new", loan_number="P006", loan_date=cutoff, status="ACTIVE")
        module = "apps.tenant_apps.data_portability.simple_business_import"
        with (
            patch(f"{module}.read_ticket_register", return_value=register),
            patch(f"{module}.ticket_reference_index", side_effect=lambda *_: set()),
            patch(f"{module}.reviewed_retained_ticket_numbers", return_value=set()),
        ):
            self.assertEqual(
                _chronological_workbook_numbers([new, old], series, sequence),
                {"new": 6},
            )
            with self.assertRaisesMessage(SimpleBusinessImportError, "without gaps"):
                _chronological_workbook_numbers(
                    [dict(new, loan_number="P007")], series, sequence
                )
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "on or before the cutoff"
            ):
                _chronological_workbook_numbers(
                    [dict(old, loan_date=cutoff + timedelta(days=1))], series, sequence
                )


class SimpleBusinessDataExportTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "simple-business-export")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        native.CollateralReappraisalTests.make_loan(self, method="LATEST_APPRAISAL")

    def workbook(self):
        content = export_simple_business_data(
            workspace_id=self.tenant.pk,
            as_of_date=self.today,
        )
        return load_workbook(BytesIO(content), data_only=False)

    def test_export_has_only_the_five_plain_contract_sheets(self):
        workbook = self.workbook()
        self.assertEqual(workbook.sheetnames, list(SHEETS))
        for name, headers in SHEETS.items():
            sheet = workbook[name]
            self.assertEqual(tuple(cell.value for cell in sheet[1]), headers)
            self.assertFalse(
                any(cell.data_type == "f" for row in sheet for cell in row)
            )

    def test_legacy_export_matches_recorded_debt_without_projecting_interest(self):
        from apps.tenant_apps.loans.selectors.current_position import (
            get_current_loan_position,
        )

        position = get_current_loan_position(self.loan.pk, as_of_date=self.today)
        self.assertGreater(position.projected_interest, 0)
        with patch(
            "apps.tenant_apps.loans.services.pawn_interest.preview_pawn_loan_accruals",
            side_effect=AssertionError("Excel needs recorded amounts only"),
        ):
            data = export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        loan = preview_simple_business_data(data).rows["Loans"][0]
        self.assertEqual(loan["principal_outstanding"], position.principal_outstanding)
        self.assertEqual(
            loan["interest_outstanding"], position.recorded_interest_outstanding
        )
        self.assertEqual(loan["fees_outstanding"], position.fees_outstanding)

    def test_current_state_balance_overrides_legacy_read_without_mutation(self):
        def exported_position():
            content = export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
            return preview_simple_business_data(content).rows["Loans"][0]

        balance = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        PawnLoanCurrentBalance.objects.filter(pk=balance.pk).update(
            principal_outstanding="321.00",
            interest_outstanding="12.00",
            fees_outstanding="3.00",
        )
        report = get_pawn_portfolio_summary(as_of_date=self.today)
        row = exported_position()
        self.assertNotEqual(report.total_principal_outstanding, 321)
        self.assertEqual(
            row["principal_outstanding"], report.total_principal_outstanding
        )

        PawnLoanCurrentBalance.objects.filter(pk=balance.pk).update(
            source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        )
        report = get_pawn_portfolio_summary(as_of_date=self.today)
        row = exported_position()
        self.assertEqual(
            row["principal_outstanding"], report.total_principal_outstanding
        )
        self.assertEqual(row["principal_outstanding"], 321)
        self.assertEqual(row["interest_outstanding"], 12)
        self.assertEqual(row["fees_outstanding"], 3)
        self.assertEqual(PawnLoanCurrentBalance.objects.get(pk=balance.pk).revision, 1)

    def test_export_requests_retry_if_payment_changes_balance_during_export(self):
        balance = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )

        def change_balance(_workspace_id):
            PawnLoanCurrentBalance.objects.filter(pk=balance.pk).update(
                revision=balance.revision + 1,
            )
            return ()

        with (
            patch(
                "apps.tenant_apps.data_portability.simple_business_data._payment_rows",
                side_effect=change_balance,
            ),
            self.assertRaisesMessage(
                SimpleBusinessExportError, "A loan balance changed"
            ),
        ):
            self.workbook()

    def test_export_rejects_rows_or_bytes_beyond_the_import_limits(self):
        module = "apps.tenant_apps.data_portability.simple_business_import"
        for limit, message in (
            ("MAX_ROWS_PER_SHEET", "Customers exceeds"),
            ("MAX_FILE_BYTES", "exceeds Excel exchange limits"),
            ("MAX_EXPANDED_BYTES", "exceeds Excel exchange limits"),
        ):
            with (
                self.subTest(limit=limit),
                patch(f"{module}.{limit}", 0),
                self.assertRaisesMessage(SimpleBusinessExportError, message),
            ):
                self.workbook()

    def test_owner_text_cannot_become_a_spreadsheet_formula(self):
        self.loan.borrower.display_name = "=2+2"
        self.loan.borrower.save(update_fields=("display_name", "updated_at"))
        workbook = self.workbook()
        cell = workbook["Customers"]["D2"]
        self.assertEqual(cell.value, "=2+2")
        self.assertEqual(cell.data_type, "s")

    def test_export_round_trips_through_read_only_preview(self):
        content = export_simple_business_data(
            workspace_id=self.tenant.pk, as_of_date=self.today
        )
        preview = preview_simple_business_data(content)
        self.assertEqual(preview.counts["Customers"], 1)
        self.assertEqual(preview.counts["Loans"], 1)
        self.assertEqual(preview.counts["Collateral"], 1)
        self.assertEqual(preview.counts["Payments"], 0)
        self.assertEqual(preview.counts["Rates"], 1)
        self.loan.refresh_from_db()
        self.assertIsNone(self.loan.agreed_interest_terms)
        self.assertIsNone(self.loan.advance_interest_deducted)
        row = preview.rows["Loans"][0]
        self.assertEqual(
            row["interest_method"], self.loan.policy_snapshot.interest_method
        )
        self.assertEqual(
            row["advance_interest_periods"],
            self.loan.disbursal_snapshot.advance_interest_periods,
        )
        self.assertEqual(
            row["advance_interest_deducted"],
            self.loan.disbursal_snapshot.advance_interest,
        )
        self.assertEqual(
            row["fees_deducted_at_payout"], self.loan.disbursal_snapshot.deducted_fees
        )

    def test_preview_rejects_formulas_and_missing_references(self):
        workbook = Workbook()
        workbook.remove(workbook.active)
        for name, headers in SHEETS.items():
            sheet = workbook.create_sheet(name)
            sheet.append(headers)
        workbook["Customers"].append(["C-1", "C-1", "INDIVIDUAL", "Customer"])
        workbook["Loans"].append(["L-1", "L-1", "missing", "ACTIVE"])
        output = BytesIO()
        workbook.save(output)
        with self.assertRaisesMessage(SimpleBusinessImportError, "missing customer"):
            preview_simple_business_data(output.getvalue())

        workbook["Loans"]["C2"] = "C-1"
        workbook["Customers"]["D2"] = "=2+2"
        output = BytesIO()
        workbook.save(output)
        with self.assertRaisesMessage(SimpleBusinessImportError, "contains a formula"):
            preview_simple_business_data(output.getvalue())


class SimpleBusinessDataApplyTests(WorkspaceTestCase):
    get_test_schema_name = classmethod(lambda cls: "simple-business-apply")
    setup_tenant = classmethod(native.CollateralReappraisalTests.setup_tenant.__func__)

    def setUp(self):
        self.today = native.timezone.localdate()
        self.start_active_trial()
        self.license = LoanLicense.objects.create(
            workspace=self.tenant,
            name="Main",
            license_number="IMPORT",
            issued_on=self.today,
            expires_on=self.today + timedelta(days=365),
        )
        self.series = LoanSeries.objects.create(
            workspace=self.tenant, license=self.license, name="Main", code="A"
        )
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=self.series,
            document_kind="PAWN_LOAN",
            prefix="PL-",
            width=5,
            maximum_number=10000,
        )
        self.product = historical_schedules()[0]
        type(self.product).objects.filter(pk=self.product.pk).update(status="ACTIVE")
        self.config = SimpleBusinessImportConfig(
            workspace_id=self.tenant.pk,
            license_id=self.license.pk,
            series_id=self.series.pk,
            product_version_id=self.product.pk,
        )

    def workbook(
        self, *, broken_payment=False, loan_number="PL-00007", historical=False
    ):
        workbook = Workbook()
        workbook.remove(workbook.active)
        for name, headers in SHEETS.items():
            workbook.create_sheet(name).append(headers)
        workbook["Customers"].append(
            [
                "C-1",
                "C-1",
                "INDIVIDUAL",
                "Customer",
                "",
                "",
                "",
                "9999999999",
                "",
                "",
                "",
                "LOW",
                False,
                "ACTIVE",
                "1 Main Road",
                "",
                "",
                "Pune",
                "MH",
                "411001",
                "IN",
            ]
        )
        workbook["Loans"].append(
            [
                "L-1",
                loan_number,
                "C-1",
                "ACTIVE",
                self.today,
                500,
                2,
                6,
                450,
                10,
                5,
                self.today,
                "",
                "",
            ]
        )
        collateral_id = str(uuid.uuid4())
        workbook["Collateral"].append(
            [
                collateral_id,
                "L-1",
                "Gold chain",
                1,
                "GOLD",
                10,
                9,
                91.6,
                1000,
                "IN_VAULT",
            ]
        )
        workbook["Payments"].append(
            [
                "" if broken_payment else str(uuid.uuid4()),
                "L-1",
                self.today,
                50,
                0,
                0,
                "RECORDED",
                "Cash",
                "",
            ]
        )
        workbook["Rates"].append(
            [
                "rate:1",
                "Gold",
                "24k",
                "INR",
                7000,
                7100,
                native.timezone.make_naive(native.timezone.now()),
                "Market",
                "Pune",
                True,
                "AVAILABLE",
                "",
            ]
        )
        if historical:
            workbook["Rates"].delete_rows(2)
        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def test_historical_boundary_is_checked_in_preview_and_apply(self):
        config = replace(self.config, historical=True)
        with self.assertRaisesMessage(
            SimpleBusinessImportError, "verified live starting number"
        ):
            preview_business_import(
                self.workbook(historical=True), config=config, actor=self.actor
            )
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 8
        sequence.live_start_date = self.today
        sequence.skipped_earlier_numbers = [5]
        sequence.save()
        invalid = self.workbook(loan_number="PL-00008", historical=True)
        skipped = self.workbook(loan_number="PL-00005", historical=True)
        for action in (preview_business_import, apply_simple_business_data):
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "not below the live starting number 8"
            ):
                action(invalid, config=config, actor=self.actor)
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "marked as skipped"
            ):
                action(skipped, config=config, actor=self.actor)
        self.assertFalse(PawnLoan.objects.exists())
        with self.assertRaisesMessage(SimpleBusinessImportError, "requires payment_id"):
            preview_business_import(
                self.workbook(historical=True, broken_payment=True),
                config=config,
                actor=self.actor,
            )
        self.assertFalse(Party.objects.exists())
        self.assertEqual(
            preview_business_import(
                self.workbook(historical=True), config=config, actor=self.actor
            ).counts["Loans"],
            1,
        )
        first = self.workbook(historical=True)
        apply_simple_business_data(first, config=config, actor=self.actor)
        second = self.workbook(loan_number="PL-00006", historical=True)
        apply_simple_business_data(second, config=config, actor=self.actor)
        with self.assertRaisesMessage(SimpleBusinessImportError, "already recorded"):
            apply_simple_business_data(second, config=config, actor=self.actor)
        self.assertEqual(PawnLoan.objects.count(), 2)
        self.assertEqual(Party.objects.count(), 1)
        self.assertFalse(Rate.objects.exists())
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 8)

    def test_apply_creates_current_rows_without_advancing_loan_sequence(self):
        result = apply_simple_business_data(
            self.workbook(), config=self.config, actor=self.actor
        )
        self.assertEqual(result.counts["Loans"], 1)
        loan = PawnLoan.objects.get(loan_number="PL-00007")
        self.assertEqual(loan.current_balance.source, "CURRENT_STATE")
        self.assertEqual(loan.current_balance.total_due, Decimal("465"))
        self.assertEqual(
            PawnLoanPayment.objects.get(loan=loan).total_paid, Decimal("50")
        )
        self.assertEqual(Party.objects.get().display_name, "Customer")
        self.assertEqual(Rate.objects.get().buying_rate, Decimal("7000"))
        self.assertEqual(
            LoanNumberSequence.objects.get(document_kind="PAWN_LOAN").next_number, 1
        )

    def test_historical_import_accepts_ticket_numbers_longer_than_padding(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.width = 2
        sequence.starting_number = sequence.next_number = 120
        sequence.live_start_date = self.today
        sequence.save()
        config = replace(self.config, historical=True)
        for action in (preview_business_import, apply_simple_business_data):
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "does not match the selected series"
            ):
                action(
                    self.workbook(loan_number="PL-0105", historical=True),
                    config=config,
                    actor=self.actor,
                )
        content = self.workbook(loan_number="PL-105", historical=True)
        self.assertEqual(
            preview_business_import(content, config=config, actor=self.actor).counts[
                "Loans"
            ],
            1,
        )
        apply_simple_business_data(content, config=config, actor=self.actor)
        self.assertEqual(PawnLoan.objects.get().loan_number, "PL-105")
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 120)

    def test_workbook_restores_numeric_ticket_without_advancing_legacy_counter(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.chronological = True
        sequence.save(update_fields=("chronological",))
        apply_simple_business_data(
            self.workbook(), config=self.config, actor=self.actor
        )
        loan = PawnLoan.objects.get()
        self.assertEqual((loan.loan_number, loan.sequence_number), ("PL-00007", 7))
        self.assertEqual(loan.loan_date, self.today)
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        exported_loan = exported.rows["Loans"][0]
        self.assertEqual(exported_loan["loan_number"], loan.loan_number)
        workbook_key = f"loan:{loan.pk}"
        self.assertEqual(exported_loan["loan_id"], workbook_key)
        self.assertEqual(exported.rows["Collateral"][0]["loan_id"], workbook_key)
        self.assertEqual(exported.rows["Payments"][0]["loan_id"], workbook_key)
        self.assertEqual(exported_loan["loan_date"].date(), loan.loan_date)
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 1)

    def test_chronological_historical_preview_and_apply_reject_batch_inversions(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.chronological = True
        sequence.save(update_fields=("chronological",))
        config = replace(self.config, historical=True)
        valid = self.workbook(historical=True)
        workbook = load_workbook(BytesIO(valid))
        first = [cell.value for cell in workbook["Loans"][2]]
        first[0:2] = ["L-2", "PL-00008"]
        first[4] = self.today - timedelta(days=1)
        workbook["Loans"].append(first)
        output = BytesIO()
        workbook.save(output)
        for action in (preview_business_import, apply_simple_business_data):
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "Reconcile tickets 7 and 8"
            ):
                action(output.getvalue(), config=config, actor=self.actor)
        self.assertFalse(PawnLoan.objects.exists())
        self.assertFalse(Party.objects.exists())
        preview_business_import(valid, config=config, actor=self.actor)
        apply_simple_business_data(valid, config=config, actor=self.actor)
        self.assertEqual(PawnLoan.objects.get().sequence_number, 7)
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 1)

    @override_settings(
        CURRENT_STATE_LENDING_ENABLED=True, CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"]
    )
    def test_forward_only_import_preserves_reviewed_paper_slots(self):
        from apps.tenant_apps.loans.services.chronological_issuance import (
            apply_forward_ticket_cutoff,
            review_forward_ticket_cutoff,
        )

        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 8
        sequence.live_start_date = self.today
        sequence.skipped_earlier_numbers = [5]
        sequence.save()
        original = PawnLoan.objects.create(
            workspace=self.tenant,
            license=self.license,
            series=self.series,
            product_version=self.product,
            borrower=Party.objects.create(display_name="Earlier paper borrower"),
            loan_number="BOOK-07",
            loan_date=self.today,
            state="CLOSED",
            principal_amount=500,
            monthly_interest_rate=2,
        )
        reviewed = {"BOOK-07": 7}
        boundary = dict(minimum=10, cutoff=self.today, retained_numbers=reviewed)
        review = review_forward_ticket_cutoff(self.series, **boundary)
        apply_forward_ticket_cutoff(
            self.series, expected_digest=review["digest"], actor=self.actor, **boundary
        )
        historical = replace(self.config, historical=True)
        duplicate = self.workbook(loan_number="PL-00007", historical=True)
        skipped = self.workbook(loan_number="PL-00005", historical=True)
        for action in (preview_business_import, apply_simple_business_data):
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "reserved by the register's cutoff review"
            ):
                action(duplicate, config=historical, actor=self.actor)
            with self.assertRaisesMessage(
                SimpleBusinessImportError, "marked as skipped"
            ):
                action(skipped, config=historical, actor=self.actor)
        self.assertEqual(PawnLoan.objects.count(), 1)
        original.refresh_from_db()
        self.assertEqual(original.loan_number, "BOOK-07")
        self.assertIsNone(original.sequence_number)

        unused = self.workbook(loan_number="PL-00006", historical=True)
        self.assertEqual(
            preview_business_import(unused, config=historical, actor=self.actor).counts[
                "Loans"
            ],
            1,
        )
        apply_simple_business_data(unused, config=historical, actor=self.actor)
        self.assertIsNone(PawnLoan.objects.get(loan_number="PL-00006").sequence_number)

    def test_apply_allocates_public_ids_independently_of_workbook_row_ids(self):
        content = self.workbook()
        preview = preview_simple_business_data(content)
        apply_simple_business_data(content, config=self.config, actor=self.actor)

        loan = PawnLoan.objects.get()
        self.assertNotEqual(
            str(loan.collateral_items.get().public_id),
            preview.rows["Collateral"][0]["collateral_id"],
        )
        self.assertNotEqual(
            str(PawnLoanPayment.objects.get(loan=loan).public_id),
            preview.rows["Payments"][0]["payment_id"],
        )

    def test_restore_preserves_blank_numbers_on_cancelled_loans(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        loans = workbook["Loans"]
        loans.append(
            [
                "L-2",
                "",
                "C-1",
                "CANCELLED",
                self.today,
                500,
                2,
                6,
                0,
                0,
                0,
                self.today,
                "",
                "",
            ]
        )
        loans.append(
            [
                "L-3",
                "",
                "C-1",
                "CANCELLED",
                self.today,
                600,
                2,
                6,
                0,
                0,
                0,
                self.today,
                "",
                "",
            ]
        )
        output = BytesIO()
        workbook.save(output)
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 5
        sequence.live_start_date = self.today
        sequence.save()

        apply_simple_business_data(
            output.getvalue(), config=self.config, actor=self.actor
        )

        self.assertEqual(PawnLoan.objects.filter(state="CANCELLED").count(), 2)
        self.assertEqual(PawnLoan.objects.filter(loan_number__isnull=True).count(), 2)
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 8)

    def test_restore_keeps_imported_closed_positions_without_agreement_or_release(self):
        from apps.tenant_apps.loans.selectors.series_chronology import (
            inventory_series_chronology,
        )

        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        archived = dict.fromkeys(SHEETS["Loans"])
        archived.update(
            loan_id="L-2",
            loan_number="PL-00006",
            customer_id="C-1",
            status="CLOSED",
            principal_outstanding=0,
            interest_outstanding=0,
            fees_outstanding=0,
            position_date=self.today,
            imported_closed_position=True,
        )
        sheet.append([archived[column] for column in SHEETS["Loans"]])
        content = BytesIO()
        workbook.save(content)

        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )

        loan = PawnLoan.objects.get(loan_number="PL-00006")
        self.assertTrue(loan.is_imported_closed_position)
        self.assertIsNone(loan.product_version_id)
        self.assertIsNone(loan.loan_date)
        inventory = inventory_series_chronology(self.tenant.pk)
        self.assertEqual(inventory["counts"]["missing_issue_date"], 1)
        self.assertIn(
            {
                "kind": "missing_issue_date",
                "series_id": loan.series_id,
                "loan_id": loan.pk,
            },
            inventory["issues"],
        )
        self.assertIsNone(loan.principal_amount)
        self.assertIsNone(loan.monthly_interest_rate)
        self.assertIsNone(loan.tenure_months)
        self.assertEqual(loan.current_balance.total_due, Decimal("0"))
        self.assertFalse(loan.releases.exists())
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        restored_row = next(
            row
            for row in exported.rows["Loans"]
            if row["loan_number"] == loan.loan_number
        )
        self.assertTrue(restored_row["imported_closed_position"])
        self.assertIsNone(restored_row["release_number"])

    def test_historical_preview_reports_customer_conflict_and_invalid_loan_terms(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 8
        sequence.live_start_date = self.today
        sequence.save()
        config = replace(self.config, historical=True)
        apply_simple_business_data(
            self.workbook(historical=True), config=config, actor=self.actor
        )
        workbook = load_workbook(
            BytesIO(self.workbook(loan_number="PL-00006", historical=True))
        )
        for sheet, field, value in (
            ("Customers", "display_name", "Different customer"),
            ("Loans", "tenure_months", -1),
        ):
            headers = [cell.value for cell in workbook[sheet][1]]
            workbook[sheet].cell(row=2, column=headers.index(field) + 1, value=value)
        output = BytesIO()
        workbook.save(output)
        with self.assertRaises(SimpleBusinessImportError) as caught:
            preview_business_import(output.getvalue(), config=config, actor=self.actor)
        self.assertIn("belongs to a different customer", str(caught.exception))
        self.assertIn("tenure must be a whole number", str(caught.exception))
        self.assertEqual(PawnLoan.objects.count(), 1)

    def test_restore_preserves_collateral_terms_and_unknown_measurements(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Collateral"]
        columns = SHEETS["Collateral"]
        values = {
            "quantity": None,
            "gross_weight_g": None,
            "net_weight_g": None,
            "allocated_principal": 300,
            "monthly_interest_rate": 3,
            "interest_rate_override": 4,
            "interest_override_reason": "Agreed for this item",
        }
        for field, value in values.items():
            sheet.cell(row=2, column=columns.index(field) + 1).value = value
        content = BytesIO()
        workbook.save(content)

        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )

        item = PawnLoan.objects.get().collateral_items.get()
        self.assertIsNone(item.quantity)
        self.assertIsNone(item.gross_weight)
        self.assertEqual(item.allocated_principal, Decimal("300"))
        self.assertEqual(item.monthly_interest_rate, Decimal("3"))
        self.assertEqual(item.interest_rate_override, Decimal("4"))
        self.assertEqual(item.interest_override_reason, "Agreed for this item")
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        row = exported.rows["Collateral"][0]
        self.assertIsNone(row["gross_weight_g"])
        self.assertIsNone(row["net_weight_g"])
        self.assertIsNotNone(row["purity_percent"])
        self.assertEqual(row["allocated_principal"], 300)
        self.assertEqual(row["monthly_interest_rate"], 3)

    def test_current_pawn_restore_without_product_preserves_agreed_rates(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        columns = SHEETS["Loans"]
        facts = {
            "license_number": self.license.license_number,
            "series_code": self.series.code,
            "current_pawn_terms": True,
            "interest_method": "SIMPLE",
            "minimum_first_month": False,
            "partial_month_method": "SLAB",
            "partial_month_cutoff_days": 12,
            "partial_month_lower_fraction": "0.5",
            "capitalization_interval_periods": None,
            "rounding_method": "PER_ACCRUAL_PERIOD",
            "currency_quantum": "0.01",
            "advance_interest_periods": 0,
        }
        for key, value in facts.items():
            sheet.cell(row=2, column=columns.index(key) + 1).value = value
        content = BytesIO()
        workbook.save(content)
        apply_simple_business_data(
            content.getvalue(),
            config=SimpleBusinessImportConfig(workspace_id=self.tenant.pk),
            actor=self.actor,
        )
        loan = PawnLoan.objects.get()
        self.assertIsNone(loan.product_version_id)
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        row = exported.rows["Loans"][0]
        self.assertEqual({key: row[key] for key in facts}, facts)
        self.assertIsNone(row["product_code"])
        self.assertIsNone(row["product_version"])
        sheet.cell(row=2, column=columns.index("product_version") + 1).value = 1
        invalid = BytesIO()
        workbook.save(invalid)
        with self.assertRaisesMessage(SimpleBusinessImportError, "no product mapping"):
            preview_simple_business_data(invalid.getvalue())

    def test_earlier_unknown_rules_restore_requires_explicit_evidence(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        columns = SHEETS["Loans"]

        def content():
            result = BytesIO()
            workbook.save(result)
            return result.getvalue()

        def set_value(name, value):
            sheet.cell(row=2, column=columns.index(name) + 1).value = value

        set_value("license_number", self.license.license_number)
        set_value("series_code", self.series.code)
        set_value("current_pawn_terms", True)
        with self.assertRaisesMessage(SimpleBusinessImportError, "saved pawn terms"):
            preview_simple_business_data(content())
        set_value("unknown_rules_recorded_on", self.today)
        with self.assertRaisesMessage(
            SimpleBusinessImportError, "earlier pawn agreement"
        ):
            preview_simple_business_data(content())
        set_value("loan_date", self.today - timedelta(days=1))
        apply_simple_business_data(
            content(),
            config=SimpleBusinessImportConfig(workspace_id=self.tenant.pk),
            actor=self.actor,
        )
        loan = PawnLoan.objects.get()
        self.assertIsNone(loan.product_version_id)
        self.assertIsNone(loan.agreed_interest_terms)
        self.assertEqual(loan.unknown_rules_recorded_on, self.today)
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        row = exported.rows["Loans"][0]
        self.assertIsNone(row["interest_method"])
        self.assertTrue(row["unknown_rules_recorded_on"])

    def test_workbook_validates_and_restores_agreed_interest_rules(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        columns = SHEETS["Loans"]
        terms = {
            "interest_method": "COMPOUND",
            "minimum_first_month": False,
            "partial_month_method": "SLAB",
            "partial_month_cutoff_days": 12,
            "partial_month_lower_fraction": "0.5",
            "capitalization_interval_periods": 6,
            "rounding_method": "PER_ACCRUAL_PERIOD",
            "currency_quantum": "0.01",
            "advance_interest_periods": 0,
        }
        for key, value in terms.items():
            sheet.cell(row=2, column=columns.index(key) + 1).value = value
        sheet.cell(
            row=2, column=columns.index("advance_interest_deducted") + 1
        ).value = 0
        sheet.cell(row=2, column=columns.index("fees_deducted_at_payout") + 1).value = (
            1.2345
        )
        period_cell = sheet.cell(
            row=2, column=columns.index("advance_interest_periods") + 1
        )
        period_cell.value = 1.5
        invalid = BytesIO()
        workbook.save(invalid)
        with self.assertRaisesMessage(
            SimpleBusinessImportError, "must be a whole number"
        ):
            preview_simple_business_data(invalid.getvalue())
        self.assertFalse(PawnLoan.objects.exists())

        period_cell.value = 0
        content = BytesIO()
        workbook.save(content)
        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )
        loan = PawnLoan.objects.get()
        self.assertEqual(loan.agreed_interest_terms, terms)
        self.assertEqual(loan.advance_interest_deducted, 0)
        self.assertEqual(loan.fees_deducted_at_payout, Decimal("1.2345"))
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        self.assertEqual({key: exported.rows["Loans"][0][key] for key in terms}, terms)
        self.assertEqual(exported.rows["Loans"][0]["advance_interest_deducted"], 0)
        self.assertEqual(exported.rows["Loans"][0]["fees_deducted_at_payout"], 1.2345)

    def test_previous_workbook_leaves_calculation_rules_unknown(self):
        from apps.tenant_apps.loans.domain.agreed_interest import INTEREST_TERM_FIELDS

        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        sheet.delete_cols(len(SHEETS["Loans"]))
        previous = BytesIO()
        workbook.save(previous)
        row = preview_simple_business_data(previous.getvalue()).rows["Loans"][0]
        self.assertIn("current_pawn_terms", row)
        self.assertNotIn("unknown_rules_recorded_on", row)
        sheet.delete_cols(sheet.max_column)
        sheet.delete_cols(
            sheet.max_column - len(LOAN_CONFIRMED_PAYOUT_COLUMNS) + 1,
            len(LOAN_CONFIRMED_PAYOUT_COLUMNS),
        )
        preceding_workbook = BytesIO()
        workbook.save(preceding_workbook)
        row = preview_simple_business_data(preceding_workbook.getvalue()).rows["Loans"][
            0
        ]
        self.assertNotIn("confirmed_payout_date", row)
        added_columns = (
            len(INTEREST_TERM_FIELDS)
            + len(LOAN_PAYOUT_COLUMNS)
            + len(LOAN_INTEREST_POSITION_COLUMNS)
            + len(LOAN_RELEASE_HOLD_COLUMNS)
            + len(LOAN_BORROWER_HANDOVER_COLUMNS)
            + len(LOAN_AGENT_HANDOVER_COLUMNS)
            + len(LOAN_LOST_TICKET_HANDOVER_COLUMNS)
            + len(LOAN_REPRESENTATIVE_HANDOVER_COLUMNS)
            + len(LOAN_ASSIGNMENT_HANDOVER_COLUMNS)
            + 1
        )
        sheet.delete_cols(sheet.max_column - added_columns + 1, added_columns)
        workbook["Payments"].delete_cols(len(SHEETS["Payments"]))
        content = BytesIO()
        workbook.save(content)
        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )
        self.assertIsNone(PawnLoan.objects.get().agreed_interest_terms)
        self.assertEqual(PawnLoanPayment.objects.get().paid_by, "")

    def test_restored_part_paid_loan_keeps_payoff_and_item_priority(self):
        from apps.tenant_apps.loans.domain.monthly_contract import anniversary
        from apps.tenant_apps.loans.services.current_state_payoff import (
            suggest_current_state_interest,
        )

        workbook = load_workbook(BytesIO(self.workbook()))
        workbook["Payments"].cell(
            2, SHEETS["Payments"].index("paid_by") + 1, "Recorded payer"
        )
        for key, value in {
            "interest_method": "SIMPLE",
            "minimum_first_month": True,
            "partial_month_method": "FULL_MONTH",
            "rounding_method": "PER_ACCRUAL_PERIOD",
            "currency_quantum": "0.01",
            "advance_interest_periods": 2,
            "advance_interest_deducted": 28,
            "interest_recognized_through": self.today,
            "interest_rounding_carry": "0",
        }.items():
            workbook["Loans"].cell(2, SHEETS["Loans"].index(key) + 1, value)

        sheet = workbook["Collateral"]
        first = dict(
            zip(
                SHEETS["Collateral"],
                next(sheet.iter_rows(min_row=2, values_only=True)),
                strict=True,
            )
        )
        gold = first | {
            "allocated_principal": 300,
            "monthly_interest_rate": 2,
            "principal_allocation_order": 1,
            "remaining_principal": 300,
            "period_start_principal": 300,
            "advance_interest_remaining": 6,
        }
        silver = gold | {
            "collateral_id": str(uuid.uuid4()),
            "description": "Silver chain",
            "metal": "SILVER",
            "allocated_principal": 200,
            "monthly_interest_rate": 4,
            "principal_allocation_order": 2,
            "remaining_principal": 150,
            "period_start_principal": 200,
            "advance_interest_remaining": 8,
        }
        sheet.delete_rows(2)
        for item in (silver, gold):
            sheet.append([item[name] for name in SHEETS["Collateral"]])
        remaining = sheet.cell(2, SHEETS["Collateral"].index("remaining_principal") + 1)
        remaining.value = 149
        invalid = BytesIO()
        workbook.save(invalid)
        with self.assertRaisesMessage(SimpleBusinessImportError, "do not reconcile"):
            apply_simple_business_data(
                invalid.getvalue(), config=self.config, actor=self.actor
            )
        self.assertFalse(PawnLoan.objects.exists())
        remaining.value = 150
        content = BytesIO()
        workbook.save(content)
        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )

        loan = PawnLoan.objects.get()
        self.assertEqual(
            list(loan.collateral_items.order_by("pk").values_list("metal", flat=True)),
            ["GOLD", "SILVER"],
        )
        balance = loan.current_balance
        self.assertEqual(
            suggest_current_state_interest(
                loan, balance, payoff_date=anniversary(self.today, 3)
            ),
            Decimal("10"),
        )
        self.assertEqual(loan.current_state_payments.get().principal_paid, 50)
        self.assertEqual(loan.current_state_payments.get().paid_by, "Recorded payer")
        exported = preview_simple_business_data(
            export_simple_business_data(workspace_id=self.tenant.pk)
        )
        original_position, _ = preview_simple_business_data(
            content.getvalue()
        ).interest_positions["L-1"]
        restored_position, _ = exported.interest_positions[f"loan:{loan.pk}"]
        self.assertEqual(restored_position, original_position)
        self.assertEqual(exported.rows["Payments"][0]["paid_by"], "Recorded payer")

    def test_restore_preserves_pending_interest_review(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        index = SHEETS["Loans"].index("interest_review_required") + 1
        workbook["Loans"].cell(2, index, True)
        workbook["Loans"].cell(
            2, SHEETS["Loans"].index("release_hold_reference") + 1, "Authority order 17"
        )
        workbook["Loans"].cell(
            2, SHEETS["Loans"].index("release_hold_reason") + 1, "Delivery restricted"
        )
        content = BytesIO()
        workbook.save(content)
        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )
        balance = PawnLoanCurrentBalance.objects.get()
        self.assertTrue(balance.interest_review_required)
        self.assertEqual(balance.release_hold_reference, "Authority order 17")
        self.assertIsNone(balance.interest_position)
        exported = preview_simple_business_data(
            export_simple_business_data(workspace_id=self.tenant.pk)
        )
        self.assertIs(exported.rows["Loans"][0]["interest_review_required"], True)
        self.assertEqual(
            exported.rows["Loans"][0]["release_hold_reason"], "Delivery restricted"
        )

    def test_restore_can_save_a_release_with_no_valuation_snapshot(self):
        self._assert_release_round_trip(returned_at=native.timezone.now())

    def test_restore_retains_release_reference_beyond_minimum_padding(self):
        self._assert_release_round_trip(
            returned_at=native.timezone.now(), release_number="R-105", release_width=2
        )
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN_RELEASE")
        self.assertEqual(sequence.next_number, 106)

    def test_restore_preserves_date_only_collateral_return(self):
        self._assert_release_round_trip(returned_at=None)

    def test_restore_preserves_agent_declaration_reference(self):
        self._assert_release_round_trip(returned_at=None, agent=True)

    def test_restore_preserves_lost_ticket_declaration_and_security(self):
        self._assert_release_round_trip(returned_at=None, lost_ticket=True)

    def test_restore_preserves_representative_court_order(self):
        self._assert_release_round_trip(
            returned_at=None,
            representative={
                "name": "Legal collector",
                "court_order_reference": "Order R-23",
            },
        )

    def test_restore_preserves_representative_declaration_and_bond(self):
        self._assert_release_round_trip(
            returned_at=None,
            representative={
                "name": "Legal collector",
                "declaration_reference": "Declaration R-24",
                "bond_reference": "Bond R-25",
            },
        )

    def test_restore_preserves_assignment_confirmation(self):
        self._assert_release_round_trip(
            returned_at=None,
            assignment={
                "name": "Assignee",
                "assignment_notice_reference": "Assignment A-20",
                "borrower_confirmation_reference": "Confirmation A-21",
            },
        )

    def test_restore_preserves_assignment_registered_post(self):
        self._assert_release_round_trip(
            returned_at=None,
            assignment={
                "name": "Assignee",
                "assignment_notice_reference": "Assignment A-20",
                "registered_post_reference": "Postal receipt A-22",
                "posted_on": (self.today - timedelta(days=17)).isoformat(),
                "expected_delivery_on": (self.today - timedelta(days=15)).isoformat(),
            },
        )

    def test_restore_preserves_ownership_notices(self):
        self._assert_release_round_trip(
            returned_at=None,
            ownership={
                "name": "Ownership claimant",
                "declaration_reference": "Declaration O-21",
                "borrower_notice": {
                    "registered_post_reference": "Post O-22",
                    "posted_on": (self.today - timedelta(days=24)).isoformat(),
                    "expected_delivery_on": (
                        self.today - timedelta(days=22)
                    ).isoformat(),
                },
                "claimant_notices": [
                    {
                        "recipient": "Other claimant",
                        "registered_post_reference": "Post O-23",
                        "posted_on": (self.today - timedelta(days=17)).isoformat(),
                        "expected_delivery_on": (
                            self.today - timedelta(days=15)
                        ).isoformat(),
                    }
                ],
            },
        )

    def _assert_release_round_trip(
        self,
        *,
        returned_at,
        agent=False,
        lost_ticket=False,
        representative=None,
        assignment=None,
        ownership=None,
        release_number="R-00002",
        release_width=5,
    ):
        import json

        workbook = load_workbook(BytesIO(self.workbook()))
        loan_columns = SHEETS["Loans"]
        values = {
            "status": "CLOSED",
            "principal_outstanding": 0,
            "interest_outstanding": 0,
            "fees_outstanding": 0,
            "release_number": release_number,
            "release_date": self.today,
            "release_is_full_release": True,
            "release_settlement_amount": 468,
            "release_principal_amount": 450,
            "release_interest_amount": 13,
            "release_fee_amount": 5,
        }
        if ownership:
            values.update(
                {
                    LOAN_OWNERSHIP_HANDOVER_COLUMN: json.dumps(ownership),
                    "loan_date": self.today - timedelta(days=25),
                }
            )
        elif assignment:
            values.update(
                {
                    f"release_assignment_{field}": value
                    for field, value in assignment.items()
                }
            )
        elif representative:
            values.update(
                {
                    f"release_representative_{field}": value
                    for field, value in representative.items()
                }
            )
        elif agent:
            values |= {
                "release_agent_name": "Recorded agent",
                "release_agent_declaration_reference": "Paper declaration 22",
            }
        elif returned_at is None:
            values |= {
                "release_borrower_collector_name": "Borrower when released",
                "release_borrower_collector_code": "C-1",
            }
        if lost_ticket:
            values |= {
                "release_lost_ticket_declaration_reference": "Declaration L-20",
                "release_lost_ticket_security_reference": "Security L-21",
            }
        for field, value in values.items():
            workbook["Loans"].cell(
                row=2, column=loan_columns.index(field) + 1
            ).value = value
        collateral_columns = SHEETS["Collateral"]
        for field, value in {
            "custody_state": "WITH_CUSTOMER",
            "release_item_number": release_number,
            "returned_at": returned_at.isoformat() if returned_at else None,
        }.items():
            workbook["Collateral"].cell(
                row=2, column=collateral_columns.index(field) + 1
            ).value = value
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=self.series,
            document_kind="PAWN_LOAN_RELEASE",
            prefix="R-",
            width=release_width,
            maximum_number=10000,
        )
        content = BytesIO()
        workbook.save(content)

        apply_simple_business_data(
            content.getvalue(), config=self.config, actor=self.actor
        )

        loan = PawnLoan.objects.get()
        release = loan.releases.get()
        self.assertEqual(release.release_number, release_number)
        borrower = {"name": "Borrower when released", "party_code": "C-1"}
        if lost_ticket:
            borrower.update(
                lost_ticket_declaration_reference="Declaration L-20",
                lost_ticket_security_reference="Security L-21",
            )
        snapshot = {}
        if returned_at is None:
            snapshot.update(
                profile="simple-business-data-release/1", date_precision="DAY"
            )
            if ownership:
                snapshot["ownership_handover"] = ownership
            elif assignment:
                snapshot["assignment_handover"] = assignment
            elif representative:
                snapshot["representative_handover"] = representative
            elif agent:
                snapshot["agent_handover"] = {
                    "name": "Recorded agent",
                    "declaration_reference": "Paper declaration 22",
                }
            else:
                snapshot["borrower_handover"] = borrower
        self.assertEqual(release.valuation_snapshot, snapshot)
        self.assertEqual(release.items.get().valuation_snapshot, {})
        self.assertEqual(release.items.get().returned_at, returned_at)
        self.assertEqual(release.settlement_amount, Decimal("468"))
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        row = exported.rows["Loans"][0]
        self.assertTrue(row["release_is_full_release"])
        self.assertEqual(row["release_settlement_amount"], 468)
        self.assertEqual(row["release_principal_amount"], 450)
        self.assertEqual(row["release_interest_amount"], 13)
        self.assertEqual(row["release_fee_amount"], 5)
        self.assertEqual(
            row.get("release_borrower_collector_name"),
            "Borrower when released" if "borrower_handover" in snapshot else None,
        )
        self.assertEqual(
            row.get("release_agent_declaration_reference"),
            "Paper declaration 22" if agent else None,
        )
        self.assertEqual(
            row.get("release_lost_ticket_declaration_reference"),
            "Declaration L-20" if lost_ticket else None,
        )
        self.assertEqual(
            row.get("release_lost_ticket_security_reference"),
            "Security L-21" if lost_ticket else None,
        )
        for column in (
            *LOAN_REPRESENTATIVE_HANDOVER_COLUMNS,
            *LOAN_ASSIGNMENT_HANDOVER_COLUMNS,
        ):
            self.assertEqual(row.get(column), values.get(column))
        if ownership:
            self.assertEqual(json.loads(row[LOAN_OWNERSHIP_HANDOVER_COLUMN]), ownership)
        else:
            self.assertIsNone(row.get(LOAN_OWNERSHIP_HANDOVER_COLUMN))
        collateral_row = exported.rows["Collateral"][0]
        self.assertEqual(collateral_row["release_item_number"], release_number)
        self.assertEqual(
            collateral_row.get("returned_at"),
            returned_at.isoformat() if returned_at else None,
        )

    def test_f12_dated_movements_and_paid_held_are_scoped_after_restore(self):
        from datetime import date
        from apps.tenant_apps.loans.selectors.owner_reports import (
            get_current_counter_cash,
        )
        from apps.tenant_apps.loans.selectors.current_position import (
            get_current_state_position_overrides,
        )
        from apps.tenant_apps.loans.selectors.series_chronology import (
            inventory_series_chronology,
        )
        from apps.tenant_apps.loans.models import PawnCollateralItem

        def jan(day):
            return date(2026, 1, day)

        self.license.issued_on = jan(1)
        self.license.save(update_fields=["issued_on"])
        second = LoanLicense.objects.create(
            workspace=self.tenant,
            name="Second",
            license_number="SECOND",
            issued_on=jan(1),
            expires_on=self.today + timedelta(days=365),
        )
        series = LoanSeries.objects.create(
            workspace=self.tenant, license=second, name="Other", code="A"
        )
        LoanNumberSequence.objects.filter(series=self.series).update(
            prefix="A", width=4, chronological=True
        )
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=series,
            document_kind="PAWN_LOAN",
            prefix="A",
            width=4,
            maximum_number=10000,
            chronological=True,
        )
        book = load_workbook(BytesIO(self.workbook()))
        for sheet in ("Loans", "Collateral", "Payments"):
            book[sheet].delete_rows(2)

        def add(sheet, **values):
            book[sheet].append([values.get(name) for name in SHEETS[sheet]])

        for key, number, day, principal, outstanding, metal, weight in (
            ("L1", "A0001", 1, 50000, 35000, "GOLD", 8),
            ("L2", "A0002", 2, 10000, 0, "SILVER", 50),
            ("L3", "A0003", 10, 30000, 30000, "SILVER", 100),
            ("L4", "A0001", 10, 20000, 20000, "GOLD", None),
        ):
            add(
                "Loans",
                loan_id=key,
                loan_number=number,
                customer_id="C-1",
                status="ACTIVE",
                loan_date=jan(day),
                principal_amount=principal,
                monthly_interest_rate=1,
                tenure_months=6,
                principal_outstanding=outstanding,
                interest_outstanding=0,
                fees_outstanding=0,
                position_date=jan(10),
                license_number="SECOND" if key == "L4" else "IMPORT",
                series_code="A",
                product_code=self.product.code,
                product_version=self.product.version,
                confirmed_payout_date=jan(day),
                confirmed_payout_principal=principal,
                confirmed_payout_advance_interest=0,
                confirmed_payout_deducted_fees=0,
                confirmed_payout_net_cash=principal,
            )
            add(
                "Collateral",
                collateral_id=str(uuid.uuid4()),
                loan_id=key,
                description="Ring",
                quantity=1,
                metal=metal,
                gross_weight_g=weight,
                net_weight_g=weight,
                purity_percent=None if key == "L4" else 90,
                custody_state="IN_VAULT",
            )
        for key, day, principal, interest in (
            ("L1", 3, 10000, 500),
            ("L1", 10, 5000, 500),
            ("L2", 9, 10000, 0),
        ):
            add(
                "Payments",
                payment_id=str(uuid.uuid4()),
                loan_id=key,
                payment_date=jan(day),
                principal_paid=principal,
                interest_paid=interest,
                fees_paid=0,
                status="RECORDED",
            )
        output = BytesIO()
        book.save(output)
        config = SimpleBusinessImportConfig(workspace_id=self.tenant.pk)
        # Blank is unknown. A supplied zero is not valid measurement evidence.
        book["Collateral"].cell(
            5, SHEETS["Collateral"].index("net_weight_g") + 1
        ).value = 0
        invalid = BytesIO()
        book.save(invalid)
        with self.assertRaisesMessage(SimpleBusinessImportError, "net weight"):
            apply_simple_business_data(
                invalid.getvalue(), config=config, actor=self.actor
            )
        self.assertFalse(PawnLoan.objects.exists())
        from datetime import datetime, timezone
        from apps.tenant_apps.loans.selectors.pledge_activity import daily_activity

        first_book = load_workbook(BytesIO(output.getvalue()))
        late_book = load_workbook(BytesIO(output.getvalue()))
        for name in ("Loans", "Collateral"):
            first_book[name].delete_rows(5)
            late_book[name].delete_rows(2, 3)
        for name in ("Payments", "Rates"):
            late_book[name].delete_rows(2, late_book[name].max_row)
        source, late_input = BytesIO(), BytesIO()
        first_book.save(source)
        late_book.save(late_input)
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 1, 10, 6, tzinfo=timezone.utc),
        ):
            apply_simple_business_data(
                source.getvalue(), config=config, actor=self.actor
            )
        late_config = replace(
            self.config, license_id=second.pk, series_id=series.pk, historical=True
        )
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 1, 12, 6, tzinfo=timezone.utc),
        ):
            apply_simple_business_data(
                late_input.getvalue(), config=late_config, actor=self.actor
            )
            with self.assertRaises(SimpleBusinessImportError):
                apply_simple_business_data(
                    late_input.getvalue(), config=late_config, actor=self.actor
                )
        self.assertEqual(PawnLoan.objects.count(), 4)
        recorded = daily_activity(
            SimpleNamespace(workspace=self.tenant, series=self.series),
            actor=self.actor,
            start=jan(10),
            end=jan(10),
        )
        self.assertEqual(
            sum(
                r["event"].loan.loan_number == "A0003" and not r["late"]
                for r in recorded
            ),
            1,
        )
        register = SimpleNamespace(workspace=self.tenant, series=series)

        def activity(day, basis):
            return daily_activity(
                register, actor=self.actor, start=jan(day), end=jan(day), basis=basis
            )

        (late,) = activity(12, "recorded")
        self.assertTrue(late["late"])
        self.assertIn("Imported payout", late["detail"])
        self.assertEqual(late["event"].effective_date, jan(10))
        self.assertEqual(late["event"].loan.loan_number, "A0001")
        self.assertEqual(activity(12, "business"), [])
        self.assertEqual(activity(10, "recorded"), [])
        self.assertEqual(
            activity(10, "business")[0]["event"].loan_id, late["event"].loan_id
        )
        self.assertEqual(
            inventory_series_chronology(self.tenant.pk, summary_only=True)[
                "duplicate_licence_ticket"
            ],
            0,
        )
        loans = PawnLoan.objects.filter(workspace=self.tenant)
        positions = get_current_state_position_overrides(
            loans.values_list("pk", flat=True), as_of_date=jan(10)
        )
        self.assertFalse(positions.errors)
        self.assertEqual(
            sum(p.principal_outstanding for p in positions.positions.values()), 85000
        )
        self.assertEqual(
            sum(
                p.principal_outstanding
                for p in positions.positions.values()
                if p.loan.license_id == self.license.pk
            ),
            65000,
        )
        cash = get_current_counter_cash(loans=loans, start=jan(10), end=jan(10))
        self.assertEqual(
            (
                cash["new_loan_cash"],
                cash["receipts"]["principal"],
                cash["receipts"]["interest"],
            ),
            (50000, 5000, 500),
        )
        self.assertEqual(
            get_current_counter_cash(loans=loans, start=jan(12), end=jan(12))[
                "new_loan_cash"
            ],
            0,
        )
        held = PawnCollateralItem.objects.filter(custody_state="IN_VAULT")
        self.assertEqual(held.count(), 4)
        self.assertEqual(
            held.filter(loan__current_balance__principal_outstanding=0).count(), 1
        )
        self.assertCountEqual(
            held.filter(metal="GOLD").values_list("net_weight", flat=True), [8, None]
        )
        self.assertEqual(
            sum(held.filter(metal="SILVER").values_list("net_weight", flat=True)), 150
        )

        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report

        def daily(licence=None):
            report = get_owner_report(
                section="daily", as_of_date=jan(10), license_id=licence, export=True
            )
            return {label: value for label, value, _ in report["details"]}

        from apps.tenant_apps.loans.selectors.collateral_metrics import (
            held_metal_weights,
        )

        def weights():
            return {r["metal"]: r for r in held_metal_weights(held)}

        self.assertEqual(weights()["GOLD"]["gross_grams"], 8)
        self.assertEqual(weights()["GOLD"]["gross_unknown"], 1)
        self.assertEqual(weights()["GOLD"]["net_grams"], 8)
        self.assertEqual(weights()["GOLD"]["net_unknown"], 1)
        self.assertEqual(weights()["GOLD"]["unknown_count"], 1)
        missing = held.get(loan__license=second)
        self.assertIsNone(missing.purity_percentage)
        client = self.make_workspace_client()
        client.force_login(self.actor)
        directory = reverse("workspace_loans:pawn_loan_list", args=[self.tenant.slug])
        filters = {
            "ticket": "a0001",
            "metal": "GOLD",
            "loan_date_from": jan(1),
            "loan_date_to": jan(10),
            "state": "ACTIVE",
        }
        self.assertEqual(
            client.get(directory, filters).context["page_obj"].paginator.count, 2
        )
        scoped = filters | {"license": second.pk, "series": series.pk}
        result = client.get(directory, scoped)
        self.assertEqual(result.context["page_obj"].paginator.count, 1)
        self.assertContains(result, "A0001")
        for narrowing in (
            {"metal": "SILVER"},
            {"ticket": "A000"},
            {"loan_date_to": jan(9)},
        ):
            self.assertEqual(
                client.get(directory, scoped | narrowing)
                .context["page_obj"]
                .paginator.count,
                0,
            )
        from apps.tenant_apps.loans.selectors.pledge_book import pledge_book_report

        for licence, register, expected in (
            (self.license, self.series, 3),
            (second, series, 1),
        ):
            entries = pledge_book_report(
                workspace=self.tenant,
                actor=self.actor,
                license_id=licence.pk,
                series_id=register.pk,
                start=jan(1),
                end=jan(10),
                cutoff=jan(12),
            ).entries
            self.assertEqual(
                {e["loan_id"] for e in entries},
                set(loans.filter(license=licence).values_list("pk", flat=True)),
            )
            self.assertEqual(len(entries), expected)
        from apps.tenant_apps.loans.selectors.collateral_valuation import (
            calculated_monitoring_metal_value,
        )

        self.assertIsNone(
            calculated_monitoring_metal_value(missing, Decimal(1000), Decimal("0.01"))
        )
        from apps.tenant_apps.loans.services.loan_collateral_label import (
            loan_collateral_label_pdf,
        )

        self.assertTrue(
            loan_collateral_label_pdf(missing.loan, [missing], "test").startswith(
                b"%PDF"
            )
        )
        self.assertEqual(weights()["SILVER"]["net_grams"], 150)
        # The maturity subcase supplies independent dates at the reporting
        # boundary. Never change the six-month contracts to force these dates.
        from apps.tenant_apps.loans.selectors.portfolio_analysis import (
            build_active_loan_analysis,
            RecordedPortfolioBalance,
        )

        due = {"A0001": jan(8), "A0002": jan(12), "A0003": jan(12)}
        supplied = []
        for pledge in loans:
            principal = pledge.current_balance.principal_outstanding
            maturity = (
                due[pledge.loan_number]
                if pledge.license_id == self.license.pk
                else None
            )
            supplied.append(
                (
                    pledge,
                    RecordedPortfolioBalance(
                        principal,
                        Decimal(0),
                        principal,
                        maturity,
                        bool(principal and maturity and maturity < jan(10)),
                    ),
                )
            )
        with patch(
            "apps.tenant_apps.loans.selectors.portfolio_analysis.iter_recorded_portfolio_balances",
            return_value=supplied,
        ):
            bands = build_active_loan_analysis(
                [], section="maturity", as_of_date=jan(10)
            )
            self.assertEqual(
                {r["cells"][0]: r["cells"][2] for r in bands["rows"]},
                {
                    "Maturity unknown": 20000,
                    "1-30 days past maturity": 35000,
                    "Not past maturity": 30000,
                    "No recorded amount due": 0,
                },
            )
        with patch(
            "apps.tenant_apps.loans.selectors.owner_reports.iter_recorded_portfolio_balances",
            return_value=supplied,
        ):
            upcoming = get_owner_report(
                section="upcoming_maturities", as_of_date=jan(10)
            )
            (next_row,) = upcoming["rows"]
            self.assertEqual(next_row["cells"][2:5], (jan(12), 2, 30000))
            self.assertEqual(next_row["loan_id"], loans.get(loan_number="A0003").pk)
            self.assertTrue(upcoming["warnings"])
        before = daily()
        self.assertEqual(before["Net recorded loan cash movement"], -44500)
        self.assertEqual(before["Physical handovers recorded"], 0)
        self.assertEqual(
            [
                before[k]
                for k in (
                    "Opening principal",
                    "Principal originated",
                    "Principal settled",
                    "Other principal movements",
                    "Closing principal",
                )
            ],
            [40000, 50000, 5000, 0, 85000],
        )
        self.assertEqual(daily(self.license.pk)["Closing principal"], 65000)
        self.assertEqual(daily(second.pk)["Closing principal"], 20000)

        from apps.tenant_apps.loans.services.current_state_closure import (
            close_current_state_loan,
        )
        from apps.tenant_apps.loans.services.current_state_corrections import (
            correct_current_state_position,
            CurrentStateCorrectionError,
        )
        from apps.tenant_apps.loans.models import PawnCollateralCustodyEvent

        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=self.series,
            document_kind="PAWN_LOAN_RELEASE",
            prefix="R",
            width=4,
            maximum_number=10000,
        )
        paid = loans.get(loan_number="A0002")
        payments = list(PawnLoanPayment.objects.order_by("pk").values())
        close_args = dict(
            actor=self.actor,
            effective_date=jan(11),
            request_key="F12-return",
            expected_revision=paid.current_balance.revision,
            confirmed_borrower_id=paid.borrower_id,
        )
        result = close_current_state_loan(paid.pk, **close_args)
        self.assertEqual(result.release.settlement_amount, 0)
        self.assertTrue(close_current_state_loan(paid.pk, **close_args).already_closed)
        self.assertEqual(
            PawnCollateralCustodyEvent.objects.get(
                release=result.release
            ).effective_date,
            jan(11),
        )
        self.assertEqual(held.count(), 3)
        self.assertEqual(weights()["SILVER"]["net_grams"], 100)
        handover = get_owner_report(section="daily", as_of_date=jan(11))
        self.assertIn(("Physical handovers recorded", 1, 0), handover["details"])
        self.assertIn(("Net recorded loan cash movement", 0, 0), handover["details"])
        self.assertEqual(
            sum(held.filter(metal="SILVER").values_list("net_weight", flat=True)), 100
        )
        self.assertEqual(loans.values("borrower_id").distinct().order_by().count(), 1)

        first = loans.get(license=self.license, loan_number="A0001")
        correction = dict(
            actor=self.actor,
            reason="Verified original principal from the issued paper agreement",
            expected_revision=first.current_balance.revision,
            loan_date=jan(1),
            principal_amount=48000,
            monthly_interest_rate=first.monthly_interest_rate,
            tenure_months=first.tenure_months,
            principal_outstanding=33000,
            interest_outstanding=0,
            fees_outstanding=0,
            position_date=jan(10),
        )
        with self.assertRaises(CurrentStateCorrectionError):
            correct_current_state_position(
                first.pk, **dict(correction, principal_outstanding=50000)
            )
        with patch(
            "django.utils.timezone.now",
            return_value=datetime(2026, 1, 13, 6, tzinfo=timezone.utc),
        ):
            correct_current_state_position(first.pk, **correction)
        change = first.change_log.get(event_kind="CURRENT_STATE_CORRECTED")
        self.assertEqual(change.created_at.date(), jan(13))
        self.assertEqual(change.metadata["after"]["loan_date"], jan(1).isoformat())
        self.assertEqual(change.reason, correction["reason"])
        self.assertEqual(
            daily(),
            dict(before, **{"Opening principal": 38000, "Closing principal": 83000}),
        )
        self.assertEqual(daily(self.license.pk)["Closing principal"], 63000)
        from apps.tenant_apps.loans.web.reports import _owner_dataset

        report = get_owner_report(section="daily", as_of_date=jan(10), export=True)
        dataset = _owner_dataset("daily", report, jan(10))
        self.assertIn(("Closing principal", 83000), [row[:2] for row in dataset.rows])
        from apps.tenant_apps.loans.selectors.reports import get_pawn_party_statement
        from apps.tenant_apps.loans.services.report_exports import (
            build_party_statement_dataset,
            render_report_dataset,
        )

        statement = get_pawn_party_statement(
            party_id=first.borrower_id, as_of_date=jan(13)
        )
        self.assertEqual(statement.total_principal_outstanding, 83000)
        self.assertEqual(len(statement.payments), 3)
        self.assertEqual(statement.corrections, (change,))
        early = get_pawn_party_statement(party_id=first.borrower_id, as_of_date=jan(9))
        self.assertEqual(len(early.payments), 2)
        self.assertFalse(early.corrections)
        sheet = build_party_statement_dataset(statement)
        self.assertEqual(
            {row[-2] for row in sheet.rows if row[0] == "LOAN POSITION"},
            {"Licence IMPORT / A", "Licence SECOND / A"},
        )
        self.assertEqual(
            sum(row[4] for row in sheet.rows if row[0] == "RECEIPT"), 25000
        )
        self.assertTrue(all(len(row) == len(sheet.columns) for row in sheet.rows))
        for fmt in ("csv", "xlsx", "pdf"):
            self.assertTrue(render_report_dataset(sheet, fmt)[0])
        unsafe = replace(sheet, rows=(("=1+2", " @ref", -100),))
        self.assertIn(b"'=1+2", render_report_dataset(unsafe, "csv")[0])
        book = load_workbook(BytesIO(render_report_dataset(unsafe, "xlsx")[0]))
        self.assertEqual(tuple(book.active.values)[1][:3], ("'=1+2", "' @ref", -100))
        self.assertEqual(Decimal(change.metadata["before"]["principal_amount"]), 50000)
        self.assertEqual(Decimal(change.metadata["after"]["principal_amount"]), 48000)
        self.assertEqual(
            list(PawnLoanPayment.objects.order_by("pk").values()), payments
        )
        self.assertEqual(
            get_current_counter_cash(loans=loans, start=jan(10), end=jan(10)), cash
        )
        self.assertEqual(
            get_current_counter_cash(loans=loans, start=jan(13), end=jan(13))[
                "new_loan_cash"
            ],
            0,
        )

        # Later servicing and actual handover do not need an invented valuation.
        from apps.tenant_apps.loans.services.current_state_payments import (
            record_current_state_payment,
        )

        unknown = missing.loan
        record_current_state_payment(
            unknown.pk,
            actor=self.actor,
            payment_date=jan(14),
            principal_paid=20000,
            expected_revision=unknown.current_balance.revision,
            recognize_interest=False,
        )
        unknown.refresh_from_db()
        missing.refresh_from_db()
        self.assertEqual(missing.custody_state, "IN_VAULT")
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=series,
            document_kind="PAWN_LOAN_RELEASE",
            prefix="S",
            width=4,
            maximum_number=10000,
        )
        close_current_state_loan(
            unknown.pk,
            actor=self.actor,
            effective_date=jan(15),
            request_key="unknown-return",
            expected_revision=unknown.current_balance.revision,
            confirmed_borrower_id=unknown.borrower_id,
        )
        missing.refresh_from_db()
        self.assertEqual(missing.custody_state, "WITH_CUSTOMER")
        self.assertIsNone(missing.net_weight)
        self.assertIsNone(missing.purity_percentage)
        self.assertEqual(unknown.current_state_payments.count(), 1)
        from apps.tenant_apps.loans.tests.test_pawn_recovery import PawnRecoveryTests

        PawnRecoveryTests.export(self)
        PawnRecoveryTests.empty(self)
        self.assertTrue(PawnRecoveryTests.restore(self, commit=True)["committed"])
        missing.refresh_from_db()
        self.assertIsNone(missing.net_weight)
        self.assertIsNone(missing.purity_percentage)
        self.assertEqual(missing.custody_state, "WITH_CUSTOMER")

    def test_restore_maps_each_loan_to_its_own_licence_and_series(self):
        second_licence = LoanLicense.objects.create(
            workspace=self.tenant,
            name="Second",
            license_number="SECOND",
            issued_on=self.today,
            expires_on=self.today + timedelta(days=365),
        )
        second_series = LoanSeries.objects.create(
            workspace=self.tenant, license=second_licence, name="Second", code="A"
        )
        second_sequence = LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=second_series,
            document_kind="PAWN_LOAN",
            prefix="ALT-",
            width=5,
            maximum_number=10000,
        )
        workbook = load_workbook(BytesIO(self.workbook()))
        sheet = workbook["Loans"]
        columns = SHEETS["Loans"]
        first = dict(zip(columns, (cell.value for cell in sheet[2])))
        first.update(
            license_number=self.license.license_number,
            series_code=self.series.code,
            product_code=self.product.code,
            product_version=self.product.version,
        )
        for column, name in enumerate(columns, 1):
            sheet.cell(row=2, column=column, value=first[name])
        second = {
            **first,
            "loan_id": "L-2",
            "loan_number": "ALT-00012",
            "license_number": second_licence.license_number,
        }
        sheet.append([second[name] for name in columns])
        closed = {
            **second,
            "loan_id": "L-3",
            "loan_number": "OLD-2010",
            "status": "CLOSED",
            "principal_outstanding": 0,
            "interest_outstanding": 0,
            "fees_outstanding": 0,
        }
        sheet.append([closed[name] for name in columns])
        content = BytesIO()
        workbook.save(content)

        apply_simple_business_data(
            content.getvalue(),
            config=SimpleBusinessImportConfig(workspace_id=self.tenant.pk),
            actor=self.actor,
        )

        first_loan = PawnLoan.objects.get(loan_number="PL-00007")
        second_loan = PawnLoan.objects.get(loan_number="ALT-00012")
        self.assertEqual(first_loan.series, self.series)
        self.assertEqual(second_loan.series, second_series)
        closed_loan = PawnLoan.objects.get(loan_number="OLD-2010", state="CLOSED")
        self.assertEqual(closed_loan.series, second_series)
        closed_loan.current_balance.delete()
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        closed_row = next(
            row for row in exported.rows["Loans"] if row["loan_number"] == "OLD-2010"
        )
        self.assertEqual(closed_row["principal_outstanding"], 0)
        self.assertEqual(closed_row["interest_outstanding"], 0)
        self.assertEqual(closed_row["fees_outstanding"], 0)
        self.assertIsNone(closed_row["release_number"])
        self.assertEqual(first_loan.borrower_id, second_loan.borrower_id)
        self.assertEqual(second_loan.product_version, self.product)
        self.assertEqual(second_loan.current_balance.total_due, Decimal("465"))
        self.assertEqual(
            LoanNumberSequence.objects.get(
                series=self.series, document_kind="PAWN_LOAN"
            ).next_number,
            8,
        )
        second_sequence.refresh_from_db()
        self.assertEqual(second_sequence.next_number, 13)

    def test_restore_matches_equal_printed_tickets_to_their_own_collateral_and_payments(
        self,
    ):
        second_series = LoanSeries.objects.create(
            workspace=self.tenant, license=self.license, name="Second", code="B"
        )
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.chronological = True
        sequence.save(update_fields=("chronological",))
        LoanNumberSequence.objects.create(
            workspace=self.tenant,
            series=second_series,
            document_kind="PAWN_LOAN",
            prefix=sequence.prefix,
            width=sequence.width,
            maximum_number=sequence.maximum_number,
            chronological=True,
        )
        workbook = load_workbook(BytesIO(self.workbook()))
        columns = SHEETS["Loans"]
        first = dict(zip(columns, (cell.value for cell in workbook["Loans"][2])))
        first.update(
            license_number=self.license.license_number,
            series_code=self.series.code,
            product_code=self.product.code,
            product_version=self.product.version,
        )
        for column, name in enumerate(columns, 1):
            workbook["Loans"].cell(2, column).value = first[name]
        second = first | {
            "loan_id": "L-2",
            "series_code": second_series.code,
            "principal_outstanding": 475,
        }
        workbook["Loans"].append([second[name] for name in columns])
        for sheet, description, value in (
            ("Collateral", "description", "Second register ring"),
            ("Payments", "principal_paid", 25),
        ):
            columns = SHEETS[sheet]
            second_row = dict(zip(columns, (cell.value for cell in workbook[sheet][2])))
            second_row.update(
                {columns[0]: str(uuid.uuid4()), "loan_id": "L-2", description: value}
            )
            workbook[sheet].append([second_row[name] for name in columns])

        output = BytesIO()
        workbook.save(output)
        apply_simple_business_data(
            output.getvalue(),
            config=SimpleBusinessImportConfig(workspace_id=self.tenant.pk),
            actor=self.actor,
        )
        loan = PawnLoan.objects.get(series=second_series)
        original = PawnLoan.objects.get(series=self.series)
        self.assertEqual(loan.sequence_number, 7)
        self.assertEqual(loan.loan_number, original.loan_number)
        from apps.tenant_apps.loans.selectors.series_chronology import (
            inventory_series_chronology,
        )

        summary = inventory_series_chronology(self.tenant.pk, by_series=True)
        self.assertEqual(summary["counts"]["duplicate_licence_ticket"], 2)
        from apps.tenant_apps.loans.services.chronological_issuance import (
            enable_chronological_tickets,
        )
        from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError

        with override_settings(
            CURRENT_STATE_LENDING_ENABLED=True,
            CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
        ):
            with self.assertRaisesMessage(TicketNumberError, "Reconcile duplicate"):
                enable_chronological_tickets(second_series, minimum=1, actor=self.actor)
        report = inventory_series_chronology(self.tenant.pk, series_id=second_series.pk)
        self.assertEqual(
            report["issues"],
            [
                {
                    "kind": "duplicate_licence_ticket",
                    "series_id": second_series.pk,
                    "loan_id": loan.pk,
                    "conflicting_loan_id": original.pk,
                }
            ],
        )
        self.assertEqual(
            loan.collateral_items.get().description, "Second register ring"
        )
        self.assertEqual(PawnLoanPayment.objects.get(loan=loan).principal_paid, 25)
        self.assertEqual(PawnLoanPayment.objects.get(loan=original).total_paid, 50)
        exported = preview_simple_business_data(
            export_simple_business_data(
                workspace_id=self.tenant.pk, as_of_date=self.today
            )
        )
        self.assertEqual(len({row["loan_id"] for row in exported.rows["Loans"]}), 2)

    def test_representative_workbook_round_trips_between_prepared_workspaces(self):
        from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report
        from apps.orgs.models import Company, Membership
        from apps.tenant_apps.loans.selectors.series_chronology import (
            read_ticket_register,
        )
        from apps.tenancy.context import without_workspace_context, workspace_context

        def prepare_registers(workspace, license):
            for code in ("A", "B"):
                series, _ = LoanSeries.objects.get_or_create(
                    workspace=workspace,
                    license=license,
                    code=code,
                    defaults={"name": f"Register {code}"},
                )
                for kind, prefix in (("PAWN_LOAN", "PL-"), ("PAWN_LOAN_RELEASE", "R-")):
                    LoanNumberSequence.objects.update_or_create(
                        workspace=workspace,
                        series=series,
                        document_kind=kind,
                        defaults={
                            "prefix": prefix,
                            "width": 5,
                            "maximum_number": 10000,
                            "chronological": kind == "PAWN_LOAN" and code == "B",
                        },
                    )

        def append(sheet, values):
            workbook[sheet].append([values.get(field) for field in SHEETS[sheet]])

        prepare_registers(self.tenant, self.license)
        workbook = load_workbook(BytesIO(self.workbook()))

        def first_row(sheet):
            return dict(
                zip(
                    SHEETS[sheet],
                    next(workbook[sheet].iter_rows(min_row=2, values_only=True)),
                )
            )

        append(
            "Customers",
            first_row("Customers")
            | {
                "customer_id": "C-2",
                "customer_code": "C-2",
                "display_name": "Second borrower",
                "primary_phone": "9999999998",
            },
        )
        active = first_row("Loans") | {
            "license_number": self.license.license_number,
            "series_code": "A",
            "product_code": self.product.code,
            "product_version": self.product.version,
        }
        workbook["Loans"].delete_rows(2)
        append("Loans", active)
        earlier = self.today - timedelta(days=3)
        payout_day = earlier + timedelta(days=1)
        append(
            "Loans",
            active
            | {
                "loan_id": "L-2",
                "series_code": "B",
                "customer_id": "C-2",
                "loan_date": earlier,
                "monthly_interest_rate": 3,
                "principal_outstanding": 475,
                "confirmed_payout_date": payout_day,
                "confirmed_payout_principal": 510,
                "confirmed_payout_advance_interest": 5,
                "confirmed_payout_deducted_fees": 15,
                "confirmed_payout_net_cash": 490,
            },
        )
        append(
            "Loans",
            active
            | {
                "loan_id": "L-3",
                "series_code": "B",
                "loan_number": "PL-00008",
                "status": "CLOSED",
                "principal_outstanding": 0,
                "interest_outstanding": 0,
                "fees_outstanding": 0,
                "release_number": "R-00002",
                "release_date": self.today,
                "release_is_full_release": True,
                "release_settlement_amount": 500,
                "release_principal_amount": 500,
                "release_interest_amount": 0,
                "release_fee_amount": 0,
            },
        )
        append(
            "Loans",
            {
                "loan_id": "L-4",
                "license_number": self.license.license_number,
                "series_code": "A",
                "loan_number": "PL-00006",
                "status": "CLOSED",
                "customer_id": "C-1",
                "principal_outstanding": 0,
                "interest_outstanding": 0,
                "fees_outstanding": 0,
                "position_date": self.today,
                "imported_closed_position": True,
            },
        )
        item = first_row("Collateral")
        append(
            "Collateral",
            item
            | {
                "collateral_id": str(uuid.uuid4()),
                "loan_id": "L-2",
                "description": "Silver ring",
                "metal": "SILVER",
            },
        )
        append(
            "Collateral",
            item
            | {
                "collateral_id": str(uuid.uuid4()),
                "loan_id": "L-3",
                "custody_state": "WITH_CUSTOMER",
                "release_item_number": "R-00002",
            },
        )
        payment = first_row("Payments")
        append(
            "Payments",
            payment
            | {
                "payment_id": str(uuid.uuid4()),
                "loan_id": "L-2",
                "principal_paid": 25,
            },
        )
        append(
            "Payments",
            payment
            | {
                "payment_id": str(uuid.uuid4()),
                "loan_id": "L-3",
                "principal_paid": 500,
            },
        )
        buffer = BytesIO()
        workbook.save(buffer)
        apply_simple_business_data(
            buffer.getvalue(), config=self.config, actor=self.actor
        )

        def exported(workspace):
            return export_simple_business_data(
                workspace_id=workspace.pk, as_of_date=self.today
            )

        source = exported(self.tenant)
        owner_role = self.actor.memberships.get(company=self.tenant).role
        with without_workspace_context():
            target = Company.objects.create(
                name="Workbook rehearsal target",
                owner=self.actor,
                creator=self.actor,
                schema_name="workbook-rehearsal-target",
            )
            Membership.objects.create(user=self.actor, company=target, role=owner_role)
            with workspace_context(target.pk):
                license = LoanLicense.objects.create(
                    workspace=target,
                    name="Main",
                    license_number=self.license.license_number,
                    issued_on=earlier,
                    expires_on=self.today + timedelta(days=365),
                )
                prepare_registers(target, license)
                product = historical_schedules()[0]
                type(product).objects.filter(pk=product.pk).update(status="ACTIVE")
                config = SimpleBusinessImportConfig(workspace_id=target.pk)
                legacy_sequence = LoanNumberSequence.objects.get(
                    workspace=target, series__code="A", document_kind="PAWN_LOAN"
                )
                legacy_sequence.chronological = True
                legacy_sequence.save(update_fields=("chronological",))
                with self.assertRaisesMessage(
                    SimpleBusinessImportError,
                    "The original issue date is required in a chronological register.",
                ):
                    apply_simple_business_data(source, config=config, actor=self.actor)
                self.assertFalse(PawnLoan.objects.filter(workspace=target).exists())
                self.assertFalse(Party.objects.filter(workspace=target).exists())
                legacy_sequence.chronological = False
                legacy_sequence.save(update_fields=("chronological",))
                apply_simple_business_data(source, config=config, actor=self.actor)
                restored = exported(target)
                with self.assertRaises(SimpleBusinessImportError):
                    apply_simple_business_data(source, config=config, actor=self.actor)
                self.assertEqual(PawnLoan.objects.filter(workspace=target).count(), 4)
                records = PawnLoan.objects.filter(workspace=target)
                self.assertIsNone(records.get(loan_number="PL-00006").loan_date)
                earlier_loan = records.get(series__code="B", loan_number="PL-00007")
                self.assertEqual(earlier_loan.sequence_number, 7)
                payout = earlier_loan.change_log.get(
                    event_kind="CURRENT_STATE_ORIGINATED"
                ).metadata["payout"]
                self.assertEqual(payout["date"], payout_day.isoformat())
                self.assertEqual(Decimal(payout["principal"]), 510)
                self.assertEqual(earlier_loan.principal_amount, 500)
                report = get_owner_report(
                    section="cash_daybook",
                    as_of_date=payout_day,
                    start_date=payout_day,
                    series_id=earlier_loan.series_id,
                    query=earlier_loan.loan_number,
                )
                self.assertEqual(report["totals"][5], Decimal("490"))
                self.assertEqual(report["rows"][0]["cells"][1], payout_day)
                self.assertEqual(
                    LoanChangeLog.objects.filter(
                        workspace_id=target.pk, metadata__has_key="payout"
                    ).count(),
                    1,
                )
                register = read_ticket_register(
                    workspace_id=target.pk, series_id=earlier_loan.series_id
                )
                self.assertEqual(register.availability()["next_number"], 9)

        def normalized(content):
            rows = preview_simple_business_data(content).rows
            borrowers = {
                r["customer_id"]: r["customer_code"] for r in rows["Customers"]
            }
            loans = {
                r["loan_id"]: (r["license_number"], r["series_code"], r["loan_number"])
                for r in rows["Loans"]
            }
            for row in rows["Customers"]:
                row.pop("customer_id")
            for row in rows["Loans"]:
                row["loan_id"] = loans[row["loan_id"]]
                row["customer_id"] = borrowers[row["customer_id"]]
            for sheet, key in (
                ("Collateral", "collateral_id"),
                ("Payments", "payment_id"),
                ("Rates", "rate_id"),
            ):
                for row in rows[sheet]:
                    row.pop(key)
                    if "loan_id" in row:
                        row["loan_id"] = loans[row["loan_id"]]
            return {sheet: sorted(records, key=repr) for sheet, records in rows.items()}

        source_rows = normalized(source)
        self.assertEqual(
            {sheet: len(records) for sheet, records in source_rows.items()},
            {"Customers": 2, "Loans": 4, "Collateral": 3, "Payments": 3, "Rates": 1},
        )
        self.assertEqual(
            sum(row["principal_outstanding"] for row in source_rows["Loans"]), 925
        )
        self.assertEqual(
            sum(row["principal_paid"] for row in source_rows["Payments"]), 575
        )
        self.assertEqual(source_rows, normalized(restored))

    def test_workbook_rejects_partial_or_unbalanced_confirmed_payout(self):
        values = (
            (None, 500, 10, 15, 475),
            (self.today, 500, None, 15, 475),
            (self.today, 500, 10, 15, 474),
            (self.today + timedelta(days=1), 500, 10, 15, 475),
        )
        for payout in values:
            with self.subTest(payout=payout):
                workbook = load_workbook(BytesIO(self.workbook()))
                for column, amount in zip(
                    LOAN_CONFIRMED_PAYOUT_COLUMNS, payout, strict=True
                ):
                    workbook["Loans"].cell(2, SHEETS["Loans"].index(column) + 1, amount)
                content = BytesIO()
                workbook.save(content)
                with self.assertRaisesMessage(
                    SimpleBusinessImportError, "confirmed payout"
                ):
                    apply_simple_business_data(
                        content.getvalue(), config=self.config, actor=self.actor
                    )
                self.assertFalse(PawnLoan.objects.exists())
                self.assertFalse(Party.objects.exists())
                self.assertFalse(LoanChangeLog.objects.exists())

    def test_restore_continues_after_the_highest_issued_live_number(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 5
        sequence.live_start_date = self.today
        sequence.save()
        apply_simple_business_data(
            self.workbook(), config=self.config, actor=self.actor
        )
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 8)
        self.assertEqual(sequence.starting_number, 5)

    def test_flexible_excel_preview_and_apply_share_the_same_rules(self):
        workbook = load_workbook(BytesIO(self.workbook()))
        del workbook["Rates"]
        workbook.move_sheet("Loans", offset=-1)
        workbook["Payments"]["A2"] = "receipt-1"
        workbook["Collateral"].delete_cols(1)
        customers = workbook["Customers"]
        for index in (1, 2):
            a, b = customers.cell(index, 1), customers.cell(index, 4)
            a.value, b.value = b.value, a.value
        customers["A1"] = "Display Name"
        output = BytesIO()
        workbook.save(output)
        content = output.getvalue()
        result = preview_business_import(content, config=self.config, actor=self.actor)
        self.assertFalse(Party.objects.exists())
        self.assertEqual(
            result.counts,
            apply_simple_business_data(
                content, config=self.config, actor=self.actor
            ).counts,
        )
        self.assertEqual(PawnLoan.objects.get().borrower.display_name, "Customer")
        self.assertEqual(PawnLoanPayment.objects.count(), 1)
        with self.assertRaises(SimpleBusinessImportError):
            preview_business_import(content, config=self.config, actor=self.actor)

    @override_settings(
        SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
    )
    def test_owner_can_apply_exact_excel_preview_without_reupload(self):
        client = self.make_workspace_client()
        client.force_login(self.actor)
        url = reverse(
            "workspace_portability:simple_business_exchange", args=[self.tenant.slug]
        )
        response = client.post(
            url,
            dict(
                action="preview",
                license=self.license.pk,
                series=self.series.pk,
                product_version=self.product.pk,
                file=SimpleUploadedFile("test.xlsx", self.workbook()),
            ),
        )
        self.assertEqual(response.status_code, 302)
        self._process_workbook()
        preview = client.get(response.url)
        self.assertContains(preview, "Confirm Excel import")
        self.assertFalse(PawnLoan.objects.exists())
        payload = dict(action="confirm", review=preview.context["job"].public_id)
        self.assertEqual(client.post(url, payload).status_code, 302)
        self._process_workbook()
        self.assertEqual(PawnLoan.objects.count(), 1)
        self.assertEqual(client.post(url, payload).status_code, 409)
        self.assertFalse(SimpleBusinessWorkbookJob.objects.get().workbook)

    def test_apply_rolls_back_every_row_when_any_row_is_invalid(self):
        with self.assertRaisesMessage(SimpleBusinessImportError, "requires payment_id"):
            apply_simple_business_data(
                self.workbook(broken_payment=True), config=self.config, actor=self.actor
            )
        self.assertFalse(Party.objects.exists())
        self.assertFalse(PawnLoan.objects.exists())
        self.assertFalse(Rate.objects.exists())
        self.assertEqual(
            LoanNumberSequence.objects.get(document_kind="PAWN_LOAN").next_number, 1
        )

    def test_historical_preview_reports_address_and_release_errors(self):
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 8
        sequence.live_start_date = self.today
        sequence.save()
        workbook = load_workbook(BytesIO(self.workbook(historical=True)))
        for sheet, field, value in (
            ("Customers", "address_line_1", "Market Road"),
            ("Customers", "city", ""),
            ("Loans", "release_number", "invalid"),
            ("Loans", "release_date", "invalid"),
        ):
            headers = [cell.value for cell in workbook[sheet][1]]
            workbook[sheet].cell(row=2, column=headers.index(field) + 1, value=value)
        output = BytesIO()
        workbook.save(output)
        with self.assertRaises(SimpleBusinessImportError) as caught:
            preview_business_import(
                output.getvalue(),
                config=replace(self.config, historical=True),
                actor=self.actor,
            )
        self.assertIn("requires both address line 1 and city", str(caught.exception))
        self.assertIn("release date must be an ISO date", str(caught.exception))
        self.assertFalse(PawnLoan.objects.exists())

    def test_exchange_route_is_hidden_by_default(self):
        client = self.make_workspace_client()
        client.force_login(self.actor)
        response = client.get(
            reverse(
                "workspace_portability:simple_business_exchange",
                kwargs={"workspace_slug": self.tenant.slug},
            )
        )
        self.assertEqual(response.status_code, 404)

    @override_settings(
        SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["simple-business-apply"],
    )
    def test_enabled_owner_route_exports_and_applies_the_workbook(self):
        client = self.make_workspace_client()
        client.force_login(self.actor)
        export_url = reverse(
            "workspace_portability:simple_business_export",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        self.assertEqual(client.get(export_url).status_code, 405)
        response = client.post(export_url, {"form_e_review": "1"})
        self.assertEqual(response.status_code, 302)
        export_job = SimpleBusinessWorkbookJob.objects.get(operation="EXPORT")
        self.assertEqual(
            export_job.parameters, {"auction_evidence": True, "form_e_review": True}
        )
        status_url = response.url
        self.assertContains(client.get(status_url), 'hx-trigger="every 3s"')
        poll = {"HTTP_HX_TRIGGER": "export-progress"}
        self.assertEqual(client.get(status_url, **poll).status_code, 204)
        SimpleBusinessWorkbookJob.objects.filter(pk=export_job.pk).update(
            created_at=export_job.created_at - timedelta(minutes=2)
        )
        pending = client.get(status_url, **poll)
        self.assertContains(pending, "still pending")
        self.assertNotContains(pending, 'hx-trigger="every 3s"')
        download_url = reverse(
            "workspace_portability:simple_business_download",
            args=[self.tenant.slug, export_job.public_id],
        )
        self.assertEqual(client.get(download_url).status_code, 404)
        self._process_workbook()
        ready = client.get(status_url, **poll)
        self.assertContains(ready, "Download Excel workbook")
        self.assertNotContains(ready, 'hx-trigger="every 3s"')
        download = client.get(download_url)
        self.assertEqual(download.status_code, 200)
        workbook = load_workbook(BytesIO(download.content))
        try:
            self.assertEqual(
                workbook.sheetnames[-2:], ["Form E review", "Form E scope"]
            )
            self.assertEqual(
                preview_simple_business_data(download.content).counts["Loans"], 0
            )
        finally:
            workbook.close()
        exchange_url = reverse(
            "workspace_portability:simple_business_exchange",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        content = self.workbook()
        workbook = load_workbook(BytesIO(content))
        try:
            workbook.create_sheet("Form E review").append(
                ["Edited pledge text", 999999]
            )
            workbook.create_sheet("Form E scope")
            output = BytesIO()
            workbook.save(output)
            self.assertEqual(
                preview_simple_business_data(output.getvalue()).rows,
                preview_simple_business_data(content).rows,
            )
        finally:
            workbook.close()
        response = client.post(
            exchange_url,
            {
                "file": SimpleUploadedFile(
                    "business.xlsx",
                    output.getvalue(),
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
                "license": self.license.pk,
                "series": self.series.pk,
                "product_version": self.product.pk,
                "confirmed_empty": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(PawnLoan.objects.exists())
        self._process_workbook()
        # Even an old upload with confirmed_empty must stop at preview.
        self.assertFalse(PawnLoan.objects.exists())
        preview = SimpleBusinessWorkbookJob.objects.get(operation="PREVIEW")
        confirm = {"action": "confirm", "review": str(preview.public_id)}
        response = client.post(exchange_url, confirm)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(client.post(exchange_url, confirm).status_code, 409)
        self._process_workbook()
        self.assertContains(client.get(response.url), "Business data imported")
        self.assertEqual(
            bytes(SimpleBusinessWorkbookJob.objects.get(operation="IMPORT").workbook),
            b"",
        )
        self.assertTrue(PawnLoan.objects.filter(loan_number="PL-00007").exists())
        with override_settings(CURRENT_STATE_LENDING_ENABLED=False):
            self.assertContains(client.get(exchange_url), f'href="{exchange_url}"')
            archive_url = reverse(
                "workspace_portability:archive_upload", args=[self.tenant.slug]
            )
            self.assertRedirects(client.get(archive_url), exchange_url)
            self.assertEqual(client.post(archive_url).status_code, 405)
            restore = client.post(
                exchange_url,
                {
                    "file": SimpleUploadedFile("business.xlsx", self.workbook()),
                    "license": self.license.pk,
                    "series": self.series.pk,
                    "product_version": self.product.pk,
                    "confirmed_empty": "on",
                },
            )
            self.assertEqual(restore.status_code, 302)
            self._process_workbook()
            self.assertContains(
                client.get(restore.url), "with no customers, loans or rates"
            )
            self.assertEqual(PawnLoan.objects.count(), 1)

    def _process_workbook(self):
        # View tests use the default test connection; exercise the role guard separately.
        with patch(
            "apps.tenant_apps.data_portability.simple_business_jobs._require_runtime_role"
        ):
            self.assertTrue(process_workbook_pass(workspace_id=self.tenant.pk))

    @override_settings(
        SIMPLE_BUSINESS_EXCHANGE_ENABLED=True,
        CURRENT_STATE_LENDING_ENABLED=True,
        CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["simple-business-apply"],
    )
    def test_owner_can_preview_and_apply_historical_import_into_stopped_series(self):
        LoanSeries.objects.filter(pk=self.series.pk).update(is_active=False)
        sequence = LoanNumberSequence.objects.get(document_kind="PAWN_LOAN")
        sequence.starting_number = sequence.next_number = 8
        sequence.live_start_date = self.today
        sequence.save()
        client = self.make_workspace_client()
        client.force_login(self.actor)
        exchange_url = reverse(
            "workspace_portability:simple_business_exchange",
            kwargs={"workspace_slug": self.tenant.slug},
        )
        historical_book = load_workbook(BytesIO(self.workbook(historical=True)))
        historical_book["Collateral"].cell(
            2, SHEETS["Collateral"].index("purity_percent") + 1
        ).value = None
        data = BytesIO()
        historical_book.save(data)
        content = data.getvalue()
        response = client.post(
            exchange_url,
            {
                "file": SimpleUploadedFile("historical.xlsx", content),
                "license": self.license.pk,
                "series": self.series.pk,
                "product_version": self.product.pk,
                "import_mode": "historical",
                "action": "apply",
            },
        )
        self.assertEqual(response.status_code, 302)
        self._process_workbook()
        self.assertContains(
            client.get(response.url), "Historical workbook and series boundary checked"
        )
        self.assertFalse(PawnLoan.objects.exists())
        self.assertFalse(Party.objects.exists())
        preview = SimpleBusinessWorkbookJob.objects.get(operation="PREVIEW")
        response = client.post(
            exchange_url, {"action": "confirm", "review": str(preview.public_id)}
        )
        self.assertEqual(response.status_code, 302)
        self._process_workbook()
        self.assertContains(client.get(response.url), "Business data imported")
        restored = PawnLoan.objects.get(loan_number="PL-00007").collateral_items.get()
        self.assertIsNone(restored.purity_percentage)
        self.assertIsNotNone(restored.net_weight)
        sequence.refresh_from_db()
        self.assertEqual(sequence.next_number, 8)
