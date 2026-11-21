from io import BytesIO

from openpyxl import load_workbook
from openpyxl import Workbook

from apps.tenant_apps.data_portability.simple_business_data import (
    SHEETS,
    export_simple_business_data,
)
from apps.tenant_apps.data_portability.simple_business_import import (
    SimpleBusinessImportError,
    preview_simple_business_data,
)
from apps.tenant_apps.loans.models import PawnLoanCurrentBalance
from apps.tenant_apps.loans.services.current_balance_shadow import sync_current_balance_shadow
from apps.tenancy.testing import WorkspaceTestCase

from apps.tenant_apps.loans.tests import test_collateral_reappraisal as native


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
            self.assertFalse(any(cell.data_type == "f" for row in sheet for cell in row))

    def test_current_state_balance_overrides_legacy_read_without_mutation(self):
        balance = sync_current_balance_shadow(
            self.loan.pk, as_of_date=self.today, actor=self.actor
        )
        PawnLoanCurrentBalance.objects.filter(pk=balance.pk).update(
            source="CURRENT_STATE",
            principal_outstanding="321.00",
            interest_outstanding="12.00",
            fees_outstanding="3.00",
        )
        workbook = self.workbook()
        loans = workbook["Loans"]
        values = {cell.value: index for index, cell in enumerate(loans[1])}
        row = list(loans.iter_rows(min_row=2, max_row=2, values_only=True))[0]
        self.assertEqual(row[values["principal_outstanding"]], 321)
        self.assertEqual(row[values["interest_outstanding"]], 12)
        self.assertEqual(row[values["fees_outstanding"]], 3)
        self.assertEqual(PawnLoanCurrentBalance.objects.get(pk=balance.pk).revision, 1)

    def test_owner_text_cannot_become_a_spreadsheet_formula(self):
        self.loan.borrower.display_name = "=2+2"
        self.loan.borrower.save(update_fields=("display_name", "updated_at"))
        workbook = self.workbook()
        cell = workbook["Customers"]["D2"]
        self.assertEqual(cell.value, "'=2+2")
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
