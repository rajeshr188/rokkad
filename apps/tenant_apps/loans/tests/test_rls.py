import uuid
from datetime import date

from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection, transaction
from django.test import TransactionTestCase

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context

from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnMetalInterestRatePolicy,
    LoanOriginationSettings,
    PawnLendingSettings,
)


class LoansRLSIsolationTests(TransactionTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.runtime_role = f"rokkad_loans_rls_{uuid.uuid4().hex}"
        quoted_role = connection.ops.quote_name(cls.runtime_role)
        tables = ", ".join(
            connection.ops.quote_name(model._meta.db_table)
            for model in (
                LoanLicense,
                LoanSeries,
                PawnMetalInterestRatePolicy,
                LoanOriginationSettings,
                PawnLendingSettings,
            )
        )
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {quoted_role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {quoted_role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON {tables} TO {quoted_role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {quoted_role}"
            )

        suffix = uuid.uuid4().hex[:12]
        owner = get_user_model().objects.create_user(
            username=f"loans-rls-owner-{suffix}"
        )
        cls.first_workspace = Company.objects.create(
            schema_name=f"loans-rls-one-{suffix}",
            name=f"Loans RLS One {suffix}",
            owner=owner,
            creator=owner,
        )
        cls.second_workspace = Company.objects.create(
            schema_name=f"loans-rls-two-{suffix}",
            name=f"Loans RLS Two {suffix}",
            owner=owner,
            creator=owner,
        )
        with workspace_context(cls.first_workspace.pk):
            cls.first_license = LoanLicense.objects.create(
                workspace=cls.first_workspace,
                name="First License",
                license_number="RLS-FIRST",
                issued_on=date(2026, 1, 1),
                expires_on=date(2027, 1, 1),
            )
            cls.first_series_id = LoanSeries.objects.create(
                license=cls.first_license,
                name="First Series",
                code="FIRST",
            ).pk
        with workspace_context(cls.second_workspace.pk):
            cls.second_license = LoanLicense.objects.create(
                workspace=cls.second_workspace,
                name="Second License",
                license_number="RLS-SECOND",
                issued_on=date(2026, 1, 1),
                expires_on=date(2027, 1, 1),
            )

    def test_lending_defaults_guard_workspace_and_parent_scope(self):
        with workspace_context(self.first_workspace.pk):
            self._assume_runtime_role()
            settings = PawnLendingSettings.objects.create(
                workspace=self.first_workspace,
                license=self.first_license,
                series_id=self.first_series_id,
                overrides={"minimum_first_month": False},
            )
            with transaction.atomic():
                alternative = LoanLicense.objects.create(
                    workspace=self.first_workspace,
                    name="Another licence",
                    license_number="RLS-OTHER",
                    issued_on=self.first_license.issued_on,
                    expires_on=self.first_license.expires_on,
                )
                for workspace, license, series_id in (
                    (self.second_workspace, self.second_license, None),
                    (self.first_workspace, self.second_license, None),
                    (self.first_workspace, alternative, self.first_series_id),
                ):
                    with self.assertRaises(DatabaseError), transaction.atomic():
                        PawnLendingSettings.objects.bulk_create(
                            [
                                PawnLendingSettings(
                                    workspace=workspace,
                                    license=license,
                                    series_id=series_id,
                                )
                            ]
                        )
                transaction.set_rollback(True)
        with workspace_context(self.second_workspace.pk):
            self._assume_runtime_role()
            self.assertFalse(
                PawnLendingSettings.objects.filter(pk=settings.pk).exists()
            )
            self.assertEqual(
                PawnLendingSettings.objects.filter(pk=settings.pk).update(overrides={}),
                0,
            )

    def test_photo_settings_are_forced_workspace_scoped(self):
        with workspace_context(self.first_workspace.pk):
            self._assume_runtime_role()
            row = LoanOriginationSettings.objects.create(
                workspace=self.first_workspace, require_collateral_photos=True
            )
            with self.assertRaises(DatabaseError), transaction.atomic():
                LoanOriginationSettings.objects.bulk_create(
                    [LoanOriginationSettings(workspace=self.second_workspace)]
                )
        with workspace_context(self.second_workspace.pk):
            self._assume_runtime_role()
            self.assertFalse(LoanOriginationSettings.objects.filter(pk=row.pk).exists())
            self.assertEqual(
                LoanOriginationSettings.objects.filter(pk=row.pk).update(
                    require_collateral_photos=False
                ),
                0,
            )
        with transaction.atomic():
            self._assume_runtime_role()
            self.assertEqual(LoanOriginationSettings.objects.count(), 0)

    def test_bulk_series_rate_scope_guard_and_rls(self):
        with transaction.atomic():
            self._assume_runtime_role()
            self.assertEqual(PawnMetalInterestRatePolicy.objects.count(), 0)
        with workspace_context(self.first_workspace.pk):
            self._assume_runtime_role()
            for workspace, license in (
                (self.first_workspace, self.second_license),
                (self.second_workspace, self.first_license),
            ):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    PawnMetalInterestRatePolicy.objects.bulk_create(
                        [
                            PawnMetalInterestRatePolicy(
                                workspace=workspace,
                                license=license,
                                series_id=self.first_series_id,
                                metal="GOLD",
                                monthly_interest_rate="1.1",
                                effective_from=date(2026, 9, 25),
                            )
                        ]
                    )
            with transaction.atomic():
                row = PawnMetalInterestRatePolicy.objects.create(
                    workspace=self.first_workspace,
                    license=self.first_license,
                    series_id=self.first_series_id,
                    metal="GOLD",
                    monthly_interest_rate="1.1",
                    effective_from=date(2026, 9, 25),
                )
                self.assertTrue(
                    PawnMetalInterestRatePolicy.objects.filter(pk=row.pk).exists()
                )
                transaction.set_rollback(True)

    @classmethod
    def tearDownClass(cls):
        quoted_role = connection.ops.quote_name(cls.runtime_role)
        with connection.cursor() as cursor:
            cursor.execute(f"DROP OWNED BY {quoted_role}")
            cursor.execute(f"DROP ROLE {quoted_role}")
        super().tearDownClass()

    def _fixture_teardown(self):
        pass

    def _assume_runtime_role(self):
        quoted_role = connection.ops.quote_name(self.runtime_role)
        with connection.cursor() as cursor:
            cursor.execute(f"SET LOCAL ROLE {quoted_role}")

    def test_root_and_child_rows_are_hidden_without_context(self):
        with transaction.atomic():
            self._assume_runtime_role()
            self.assertEqual(LoanLicense.objects.count(), 0)
            self.assertEqual(LoanSeries.objects.count(), 0)

        with workspace_context(self.first_workspace.pk):
            self._assume_runtime_role()
            self.assertEqual(
                list(LoanLicense.objects.values_list("pk", flat=True)),
                [self.first_license.pk],
            )
            self.assertEqual(
                list(LoanSeries.objects.values_list("pk", flat=True)),
                [self.first_series_id],
            )

    def test_bulk_child_insert_cannot_spoof_another_workspace(self):
        with workspace_context(self.first_workspace.pk):
            self._assume_runtime_role()
            with self.assertRaises(DatabaseError):
                with transaction.atomic():
                    LoanSeries.objects.bulk_create(
                        [
                            LoanSeries(
                                workspace=self.second_workspace,
                                license=self.second_license,
                                name="Forbidden Series",
                                code="FORBIDDEN",
                            )
                        ]
                    )
