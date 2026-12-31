"""Run the populated upgrade in a separate PostgreSQL database."""

from datetime import date
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from apps.orgs.models import Company, Membership, Role
from apps.tenancy.checks import check_workspace_rls
from apps.tenancy.context import workspace_context
from apps.tenancy.testing import historical_migration_database
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.tests.legacy_schedules import historical_schedules


class RepaymentTermsMigrationTests(TransactionTestCase):
    def test_all_schedules_and_unbound_earlier_position(self):
        owner = get_user_model().objects.create_user(username=uuid4().hex)
        workspace = Company.objects.create(
            name="Original agreements",
            schema_name=uuid4().hex,
            owner=owner,
            creator=owner,
        )
        membership = Membership.objects.create(
            company=workspace,
            user=owner,
            role=Role.objects.get_or_create(name="Owner")[0],
        )
        with workspace_context(workspace.pk):
            licence = m.LoanLicense.objects.create(
                workspace=workspace,
                name="Original",
                license_number="R",
                issued_on=date(2020, 1, 1),
                expires_on=date(2030, 1, 1),
            )
            series = m.LoanSeries.objects.create(
                workspace=workspace, license=licence, code="R"
            )
            borrower = Party.objects.create(display_name="Historical example")
            versions = historical_schedules()
            loans = []
            expected = {}
            for i, version in enumerate((*versions, None)):
                values = {}
                if version:
                    m.LegacyRepaymentTerms.objects.filter(pk=version.pk).update(
                        status="RETIRED" if i % 2 else "ACTIVE",
                        operational_grace_days=i,
                    )
                    version.refresh_from_db()
                else:
                    values["unknown_rules_recorded_on"] = date(2025, 1, 8)
                loan = m.PawnLoan.objects.create(
                    workspace=workspace,
                    license=licence,
                    series=series,
                    borrower=borrower,
                    loan_number=f"R-{i}",
                    loan_date=date(2025, 1, 1),
                    principal_amount=1000,
                    monthly_interest_rate=2,
                    tenure_months=3,
                    state="ACTIVE",
                    product_version=version,
                    **values,
                )
                loans.append(loan)
                expected[loan.pk] = (
                    {
                        key: getattr(version, key)
                        for key in (
                            "repayment_structure",
                            "amortisation_method",
                            "payment_frequency",
                            "extra_payment_rule",
                            "operational_grace_days",
                            "calculation_contract_version",
                        )
                    }
                    if version
                    else None
                )
                self.assertEqual(loan.agreed_repayment_terms, expected[loan.pk])

            # Stored upgrade fixtures, including a payment, its remaining debt,
            # a held packet with unknown measurements and a comparison-only row.
            day = date(2025, 1, 8)
            evidence = [
                m.PawnLoanCurrentBalance.objects.create(
                    workspace=workspace,
                    loan=loans[i],
                    source=source,
                    position_date=day,
                    principal_outstanding=amount,
                    interest_outstanding=15,
                    fees_outstanding=3,
                    revision=2,
                    updated_by=owner,
                )
                for i, (source, amount) in enumerate(
                    (("CURRENT_STATE", 900), ("LEGACY_SHADOW", 1000))
                )
            ]
            evidence.append(
                m.PawnLoanPayment.objects.create(
                    workspace=workspace,
                    loan=loans[0],
                    payment_date=day,
                    principal_paid=100,
                    interest_paid=5,
                    fees_paid=2,
                    recorded_by=owner,
                )
            )
            item = m.PawnCollateralItem(
                workspace=workspace,
                loan=loans[0],
                description="Held ring",
                metal="GOLD",
                custody_state="IN_VAULT",
                allocated_principal=1000,
            )
            item.save(historical_admission=True)
            evidence.append(item)

        before = [("loans", "0142_audit_controls")]
        with historical_migration_database(
            self, before, [membership, *loans, *evidence]
        ) as (
            target,
            old_apps,
        ):

            def evidence_rows(registry):
                return {
                    name: list(
                        registry.get_model("loans", name)
                        .objects.using(target.alias)
                        .order_by("pk")
                        .values()
                    )
                    for name in (
                        "PawnLoanCurrentBalance",
                        "PawnLoanPayment",
                        "PawnCollateralItem",
                    )
                }

            preserved = evidence_rows(old_apps)
            self.assertEqual(sum(map(len, preserved.values())), len(evidence))
            original = list(
                old_apps.get_model("loans", "PawnLoan")
                .objects.using(target.alias)
                .order_by("pk")
                .values()
            )
            self.assertEqual(len(original), len(loans))
            headers = {
                row["id"]: row
                for row in old_apps.get_model("loans", "LoanProduct")
                .objects.using(target.alias)
                .values()
            }
            schedules = list(
                old_apps.get_model("loans", "LoanProductVersion")
                .objects.using(target.alias)
                .order_by("pk")
                .values()
            )
            # The ordinary migrate command checks the current registry before
            # the rename. A bare MigrationExecutor would miss that failure.
            self.assertEqual(check_workspace_rls(None, databases=[target.alias]), [])
            executor = MigrationExecutor(target)
            # Exercise the forward-only consolidation and every later Loans migration.
            after = executor.loader.graph.leaf_nodes("loans")
            self.assertIn(
                ("loans", "0144_consolidate_legacy_schedules"),
                [
                    (step.app_label, step.name)
                    for step, reverse in executor.migration_plan(after)
                    if not reverse
                ],
            )
            executor.migrate(after)
            self.assertEqual(check_workspace_rls(None, databases=[target.alias]), [])
            self.assertEqual(
                evidence_rows(executor.loader.project_state(after).apps), preserved
            )
            model = executor.loader.project_state(after).apps.get_model(
                "loans", "PawnLoan"
            )
            upgraded = list(model.objects.using(target.alias).order_by("pk").values())
            for row in upgraded:
                self.assertEqual(row.pop("agreed_repayment_terms"), expected[row["id"]])
            self.assertEqual(upgraded, original)
            terms = executor.loader.project_state(after).apps.get_model(
                "loans", "LegacyRepaymentTerms"
            )
            rows = terms.objects.using(target.alias).order_by("pk").values()
            for version, row in zip(schedules, rows, strict=True):
                header = headers[version.pop("product_id")]
                for field in ("code", "name", "is_active"):
                    self.assertEqual(row.pop(field), header[field])
                self.assertEqual(row.pop("source_catalogue_id"), header["id"])
                for field in (
                    "created_at",
                    "updated_at",
                    "created_by_id",
                    "updated_by_id",
                ):
                    self.assertEqual(row.pop("source_" + field), header[field])
                self.assertEqual(row, version)
            with target.cursor() as cursor:
                cursor.execute("""
                    SELECT to_regclass('loans_loanproduct'), to_regclass('loans_loanproductversion'),
                           relrowsecurity, relforcerowsecurity
                    FROM pg_class WHERE oid='loans_legacyrepaymentterms'::regclass
                """)
                self.assertEqual(cursor.fetchone(), (None, None, True, True))
