from contextlib import nullcontext
from datetime import datetime, timezone
from io import StringIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError, OutputWrapper
from django.db import connection, transaction
from django.test import SimpleTestCase, TransactionTestCase

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans.models import LoanProduct, LoanProductVersion
from apps.tenant_apps.loans.selectors.mvp_configuration_inventory import (
    merge_mvp_configuration_inventories,
    mvp_configuration_inventory,
)


class MvpConfigurationInventoryContractTests(SimpleTestCase):
    databases = {"default"}

    def test_report_shape_excludes_identity_money_content_and_raw_evidence(self):
        queryset = MagicMock()
        queryset.annotate.return_value = queryset
        queryset.filter.return_value = queryset
        queryset.values.return_value.annotate.return_value.order_by.return_value = []
        queryset.count.return_value = 0
        manager_targets = (
            "LoanProduct",
            "LoanProductVersion",
            "PawnLoan",
            "PawnLoanEconomicPolicy",
            "PawnMetalInterestRatePolicy",
            "PawnLoanFeePolicy",
            "LoanDocumentLayout",
            "LoanDocumentLayoutRevision",
            "LoanDocumentLayoutAssignment",
            "LoanDocumentPrintProfile",
            "LoanDocumentPrintProfileRevision",
            "LoanDocumentPrintProfileAssignment",
            "LoanDocumentIssue",
        )
        patches = [
            patch(
                "apps.tenant_apps.loans.selectors.mvp_configuration_inventory."
                f"{name}.objects",
                queryset,
            )
            for name in manager_targets
        ]
        for context in patches:
            context.start()
            self.addCleanup(context.stop)

        report = mvp_configuration_inventory()

        self.assertEqual(report["contract"], "mvp-configuration-aggregate-inventory/1")
        self.assertEqual(set(report), {"contract", "products", "policies", "documents"})
        serialized_keys = {key.lower() for key in _all_keys(report)}
        for forbidden in (
            "account_number",
            "loan_number",
            "name",
            "address",
            "amount",
            "monthly_interest_rate",
            "maximum_ltv_ratio",
            "value",
            "definition",
            "payload",
            "source_snapshot",
            "artifact",
            "file",
            "created_by",
            "issued_by",
        ):
            self.assertNotIn(forbidden, serialized_keys)

    def test_merge_sums_equal_cohorts_and_keeps_latest_date(self):
        first = _empty_report()
        first["products"]["versions"] = [
            {
                "status": "ACTIVE",
                "repayment_structure": "BULLET",
                "count": 2,
                "latest_created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
            }
        ]
        first["products"]["unbound_loan_count"] = 3
        second = _empty_report()
        second["products"]["versions"] = [
            {
                "status": "ACTIVE",
                "repayment_structure": "BULLET",
                "count": 4,
                "latest_created_at": datetime(2026, 2, 1, tzinfo=timezone.utc),
            }
        ]
        second["products"]["unbound_loan_count"] = 5

        merged = merge_mvp_configuration_inventories((first, second))

        self.assertEqual(merged["workspace_count"], 2)
        self.assertEqual(merged["products"]["versions"][0]["count"], 6)
        self.assertEqual(
            merged["products"]["versions"][0]["latest_created_at"],
            datetime(2026, 2, 1, tzinfo=timezone.utc),
        )
        self.assertEqual(merged["products"]["unbound_loan_count"], 8)

    def test_operator_command_enforces_read_only_scoped_snapshot(self):
        from apps.tenant_apps.loans.management.commands.check_mvp_configuration_inventory import (
            Command,
        )

        cursor = MagicMock()
        cursor.__enter__.return_value = cursor
        connection = SimpleNamespace(
            vendor="postgresql",
            in_atomic_block=False,
            cursor=MagicMock(return_value=cursor),
        )
        companies = MagicMock()
        companies.exclude.return_value.values_list.return_value.get.return_value = 7
        command = Command()
        output = StringIO()
        command.stdout = OutputWrapper(output)
        report = _empty_report()

        with (
            patch(_COMMAND + ".connection", connection),
            patch(_COMMAND + ".transaction.atomic", return_value=nullcontext()),
            patch(_COMMAND + ".Company.all_objects", companies),
            patch(_COMMAND + ".current_workspace_id", return_value=None),
            patch(_COMMAND + ".workspace_context", return_value=nullcontext()) as scope,
            patch(_COMMAND + ".mvp_configuration_inventory", return_value=report),
        ):
            command.handle(workspace_id=7, all_workspaces=False)

        cursor.execute.assert_called_once_with(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
        )
        scope.assert_called_once_with(7)
        self.assertIn(
            '"contract": "mvp-configuration-aggregate-inventory/1"', output.getvalue()
        )

    def test_operator_all_workspace_mode_emits_one_merged_report(self):
        from apps.tenant_apps.loans.management.commands.check_mvp_configuration_inventory import (
            Command,
        )

        cursor = MagicMock()
        cursor.__enter__.return_value = cursor
        connection = SimpleNamespace(
            vendor="postgresql",
            in_atomic_block=False,
            cursor=MagicMock(return_value=cursor),
        )
        companies = MagicMock()
        companies.exclude.return_value.order_by.return_value.values_list.return_value = [
            2,
            7,
        ]
        command = Command()
        output = StringIO()
        command.stdout = OutputWrapper(output)
        merged = {**_empty_report(), "workspace_count": 2}

        with (
            patch(_COMMAND + ".connection", connection),
            patch(_COMMAND + ".transaction.atomic", return_value=nullcontext()),
            patch(_COMMAND + ".Company.all_objects", companies),
            patch(_COMMAND + ".current_workspace_id", return_value=None),
            patch(
                _COMMAND + ".workspace_context", side_effect=lambda _pk: nullcontext()
            ),
            patch(
                _COMMAND + ".mvp_configuration_inventory",
                side_effect=[_empty_report(), _empty_report()],
            ),
            patch(
                _COMMAND + ".merge_mvp_configuration_inventories", return_value=merged
            ) as merge,
        ):
            command.handle(workspace_id=None, all_workspaces=True)

        merge.assert_called_once()
        self.assertIn('"workspace_count": 2', output.getvalue())

    def test_operator_rejects_invalid_workspace_before_database_access(self):
        from apps.tenant_apps.loans.management.commands.check_mvp_configuration_inventory import (
            Command,
        )

        with self.assertRaisesMessage(CommandError, "positive integer"):
            Command().handle(workspace_id=0, all_workspaces=False)


class MvpConfigurationInventoryQueryTests(WorkspaceTestCase):
    @classmethod
    def get_test_schema_name(cls):
        return "mvp-configuration-inventory"

    @classmethod
    def setup_tenant(cls, tenant):
        cls.owner = get_user_model().objects.create_user(
            username="mvp-configuration-inventory-owner"
        )
        tenant.owner = tenant.creator = cls.owner

    def test_real_scoped_query_groups_product_contract_without_identity_or_terms(self):
        product = LoanProduct.objects.create(
            workspace=self.tenant,
            code="PRIVATE-CODE",
            name="Private product name",
        )
        LoanProductVersion.objects.create(
            workspace=self.tenant,
            product=product,
            version=1,
            status="DRAFT",
            repayment_structure="FLEXIBLE_PARTIAL_PAYMENT",
            amortisation_method="NONE",
            payment_frequency="FLEXIBLE",
            minimum_tenor_months=1,
            maximum_tenor_months=12,
            operational_grace_days=3,
            extra_payment_rule="REDUCE_PRINCIPAL",
            calculation_contract_version="LOAN-PRODUCT-1",
        )

        report = mvp_configuration_inventory()

        self.assertEqual(report["products"]["catalog"][0]["count"], 1)
        self.assertEqual(
            report["products"]["versions"][0]["repayment_structure"],
            "FLEXIBLE_PARTIAL_PAYMENT",
        )
        rendered = str(report)
        self.assertNotIn("PRIVATE-CODE", rendered)
        self.assertNotIn("Private product name", rendered)


class MvpConfigurationInventoryRlsTests(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        suffix = uuid4().hex[:12]
        cls.role = f"mvp_inventory_{suffix}"
        quoted_role = connection.ops.quote_name(cls.role)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {quoted_role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {quoted_role}")
            cursor.execute(
                f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {quoted_role}"
            )
        owner = get_user_model().objects.create_user(username=f"mvp-rls-{suffix}")
        cls.first = Company.objects.create(
            name="First private workspace",
            schema_name=f"mvp-inventory-one-{suffix}",
            owner=owner,
            creator=owner,
        )
        cls.second = Company.objects.create(
            name="Second private workspace",
            schema_name=f"mvp-inventory-two-{suffix}",
            owner=owner,
            creator=owner,
        )
        for workspace, code in (
            (cls.first, "FIRST-PRIVATE"),
            (cls.second, "SECOND-PRIVATE"),
        ):
            with workspace_context(workspace.pk):
                LoanProduct.objects.create(
                    workspace=workspace, code=code, name=f"{code} name"
                )

    def test_restricted_role_reports_only_active_workspace_and_merge_is_anonymous(self):
        reports = []
        for workspace in (self.first, self.second):
            with workspace_context(workspace.pk):
                self._assume_runtime_role()
                report = mvp_configuration_inventory()
                self.assertEqual(report["products"]["catalog"][0]["count"], 1)
                self.assertNotIn("PRIVATE", str(report))
                reports.append(report)

        merged = merge_mvp_configuration_inventories(reports)
        self.assertEqual(merged["workspace_count"], 2)
        self.assertEqual(merged["products"]["catalog"][0]["count"], 2)
        self.assertNotIn("workspace_id", {key.lower() for key in _all_keys(merged)})

    def _assume_runtime_role(self):
        with connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {connection.ops.quote_name(self.role)}")

    @classmethod
    def tearDownClass(cls):
        quoted_role = connection.ops.quote_name(cls.role)
        with connection.cursor() as cursor:
            cursor.execute("RESET ROLE")
            cursor.execute(f"DROP OWNED BY {quoted_role}")
            cursor.execute(f"DROP ROLE {quoted_role}")
        super().tearDownClass()

    def _fixture_teardown(self):
        pass


_COMMAND = (
    "apps.tenant_apps.loans.management.commands.check_mvp_configuration_inventory"
)


def _empty_report():
    return {
        "contract": "mvp-configuration-aggregate-inventory/1",
        "products": {
            "catalog": [],
            "versions": [],
            "loan_bindings": [],
            "unbound_loan_count": 0,
        },
        "policies": {"economic": [], "metal_rates": [], "fees": []},
        "documents": {
            "layouts": [],
            "layout_revisions": [],
            "layout_assignments": [],
            "print_profiles": [],
            "print_profile_revisions": [],
            "print_profile_assignments": [],
            "issues": [],
            "assigned_layout_issue_count": 0,
            "assigned_profile_issue_count": 0,
        },
    }


def _all_keys(value):
    if isinstance(value, dict):
        for key, nested in value.items():
            yield str(key)
            yield from _all_keys(nested)
    elif isinstance(value, (list, tuple)):
        for nested in value:
            yield from _all_keys(nested)
