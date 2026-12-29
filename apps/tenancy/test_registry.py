from django.db import connection
from django.test import SimpleTestCase, TestCase
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from .registry import rls_protected_models, workspace_owned_models


class WorkspaceModelRegistryTests(SimpleTestCase):
    def test_registry_accounts_for_every_surviving_business_model(self):
        models = workspace_owned_models()

        self.assertEqual(len(models), 177)
        self.assertIn(
            "party.partysandboxkycusage", {model._meta.label_lower for model in models}
        )
        self.assertIn(
            "party.partysandboxkycsession",
            {model._meta.label_lower for model in models},
        )
        self.assertIn(
            "loans.loanreportjob", {model._meta.label_lower for model in models}
        )
        self.assertIn(
            "platform_whatsapp.privacyaction",
            {model._meta.label_lower for model in models},
        )
        self.assertEqual(
            {model._meta.app_label for model in models},
            {
                "party",
                "loans",
                "notify_v2",
                "rates",
                "jewellery",
                "orgs",
                "data_portability",
                "platform_whatsapp",
            },
        )
        for model in models:
            with self.subTest(model=model._meta.label):
                field = model._meta.get_field("workspace")
                self.assertFalse(field.null)
                self.assertEqual(
                    field.remote_field.model._meta.label_lower, "orgs.company"
                )

    def test_rls_rollout_registry_covers_every_surviving_model(self):
        labels = {model._meta.label_lower for model in rls_protected_models()}

        self.assertEqual(len(labels), 177)
        self.assertIn("loans.legacyrepaymentterms", labels)
        self.assertNotIn("loans.loanproduct", labels)
        self.assertNotIn("loans.loanproductversion", labels)
        self.assertIn("party.partysandboxkycusage", labels)
        self.assertIn("party.partysandboxkycsession", labels)
        self.assertIn("loans.loanreportjob", labels)
        self.assertIn("platform_whatsapp.attempt", labels)
        self.assertIn("platform_whatsapp.receiptlink", labels)
        self.assertIn("platform_whatsapp.setuprequest", labels)
        self.assertIn("platform_whatsapp.delivery", labels)
        self.assertIn("platform_whatsapp.preference", labels)
        self.assertIn("platform_whatsapp.consentevent", labels)
        self.assertIn("platform_whatsapp.privacyaction", labels)
        self.assertNotIn("platform_whatsapp.contact", labels)
        self.assertNotIn("platform_whatsapp.privacyidentity", labels)
        self.assertNotIn("platform_whatsapp.privacyevent", labels)
        self.assertIn("data_portability.businesspackagereceipt", labels)
        self.assertIn("data_portability.loanrestorebatch", labels)
        self.assertIn("data_portability.simplebusinessworkbookjob", labels)
        self.assertIn("loans.paperbacklogcheckpoint", labels)
        self.assertIn("loans.loantransactionreview", labels)
        self.assertIn("loans.khataseriesstatuschange", labels)
        self.assertIn("orgs.workspacestorageusage", labels)
        self.assertIn("loans.loanoriginationsettings", labels)
        self.assertIn("loans.loanentrypreference", labels)
        self.assertIn("loans.pawnlendingsettings", labels)
        self.assertEqual(
            {label.split(".", 1)[0] for label in labels},
            {
                "loans",
                "notify_v2",
                "party",
                "rates",
                "jewellery",
                "orgs",
                "data_portability",
                "platform_whatsapp",
            },
        )


class WorkspaceDataPlaneMetadataTests(TestCase):
    def test_runtime_deploy_check_detects_missing_table_and_sequence_grants(self):
        from apps.tenant_apps.loans.models import PawnLendingSettings
        from .checks import check_runtime_workspace_grants

        name = PawnLendingSettings._meta.db_table
        table = connection.ops.quote_name(name)
        role = connection.ops.quote_name(f"tenancy_grants_{uuid4().hex}")
        with (
            connection.cursor() as cursor,
            patch(
                "apps.tenancy.checks.rls_protected_models",
                return_value=[PawnLendingSettings],
            ),
        ):
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(f"SET LOCAL ROLE {role}")
            try:
                errors = check_runtime_workspace_grants(None, databases=["default"])
                self.assertEqual([error.id for error in errors], ["tenancy.E021"])
                self.assertIn(f"SELECT on {name}", errors[0].hint)
                self.assertIn(f"INSERT on {name}", errors[0].hint)
            finally:
                cursor.execute("RESET ROLE")

            cursor.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {role}")
            cursor.execute(f"SET LOCAL ROLE {role}")
            try:
                errors = check_runtime_workspace_grants(None, databases=["default"])
                self.assertEqual([error.id for error in errors], ["tenancy.E021"])
                self.assertIn(f"USAGE on {name}_id_seq", errors[0].hint)
                self.assertNotIn(f"SELECT on {name}", errors[0].hint)
            finally:
                cursor.execute("RESET ROLE")

            sequence = connection.ops.quote_name(f"{name}_id_seq")
            cursor.execute(f"GRANT USAGE ON SEQUENCE {sequence} TO {role}")
            cursor.execute(f"SET LOCAL ROLE {role}")
            try:
                self.assertEqual(
                    check_runtime_workspace_grants(None, databases=["default"]), []
                )
            finally:
                cursor.execute("RESET ROLE")

    def test_model_specific_rls_migration_does_not_need_an_app_fallback(self):
        from .checks import check_workspace_rls

        model = SimpleNamespace(
            _meta=SimpleNamespace(
                app_label="registered_control",
                label_lower="registered_control.position",
                db_table="missing_registered_position",
            )
        )
        with (
            patch("apps.tenancy.checks.rls_protected_models", return_value=[model]),
            patch.dict(
                "apps.tenancy.checks.RLS_MIGRATION_BY_MODEL",
                {"registered_control.position": "0001_initial"},
            ),
            patch(
                "apps.tenancy.checks.MigrationRecorder.applied_migrations",
                return_value={("registered_control", "0001_initial")},
            ),
        ):
            # A registered model without an app-wide fallback must reach the
            # actual table/isolation check, rather than crash or skip it.
            self.assertEqual(
                [
                    error.id
                    for error in check_workspace_rls(None, databases=["default"])
                ],
                ["tenancy.E011"],
            )

    def test_new_model_rls_check_waits_for_its_migration_and_reports_missing_table(
        self,
    ):
        from .checks import check_workspace_rls
        from .registry import RLS_MIGRATION_BY_MODEL

        model = SimpleNamespace(
            _meta=SimpleNamespace(
                app_label="loans",
                label_lower="loans.pawnreleasebatch",
                db_table="missing_release_batch_table",
            )
        )
        applied = {("loans", "0003_enable_workspace_rls")}
        with (
            patch("apps.tenancy.checks.rls_protected_models", return_value=[model]),
            patch(
                "apps.tenancy.checks.MigrationRecorder.applied_migrations",
                return_value=applied,
            ),
        ):
            self.assertEqual(check_workspace_rls(None, databases=["default"]), [])
            applied.add(("loans", RLS_MIGRATION_BY_MODEL[model._meta.label_lower]))
            self.assertEqual(
                [
                    error.id
                    for error in check_workspace_rls(None, databases=["default"])
                ],
                ["tenancy.E011"],
            )

    def test_every_registered_model_has_canonical_forced_rls_metadata(self):
        models = rls_protected_models()
        expected_tables = {model._meta.db_table for model in models}

        for model in models:
            with self.subTest(model=model._meta.label):
                field = model._meta.get_field("workspace")
                self.assertFalse(field.null)
                self.assertEqual(
                    field.remote_field.model._meta.label_lower,
                    "orgs.company",
                )

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                       p.polname, pg_get_expr(p.polqual, p.polrelid),
                       pg_get_expr(p.polwithcheck, p.polrelid)
                FROM pg_class c
                LEFT JOIN pg_policy p
                  ON p.polrelid = c.oid AND p.polname = 'workspace_isolation'
                WHERE c.relnamespace = 'public'::regnamespace
                  AND c.relname = ANY(%s)
                ORDER BY c.relname
                """,
                [sorted(expected_tables)],
            )
            metadata = {row[0]: row[1:] for row in cursor.fetchall()}

        self.assertEqual(set(metadata), expected_tables)
        for table, row in metadata.items():
            with self.subTest(table=table):
                enabled, forced, policy_name, using, with_check = row
                self.assertTrue(enabled)
                self.assertTrue(forced)
                self.assertEqual(policy_name, "workspace_isolation")
                self.assertIn("app.workspace_id", using)
                self.assertIn("app.workspace_id", with_check)
