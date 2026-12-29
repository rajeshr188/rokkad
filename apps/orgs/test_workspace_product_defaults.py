"""Workspace creation is independent of lending configuration under RLS."""

from types import SimpleNamespace
from unittest.mock import patch
import uuid

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import RequestFactory, TestCase

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company, Domain, Membership, Role
from apps.orgs.services import control_plane
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.loans.models import LegacyRepaymentTerms


class WorkspaceProductDefaultsTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(
            username="product-onboarding-owner"
        )
        Role.objects.get_or_create(name="Owner")
        self.request = RequestFactory().post(
            "/onboarding/company/", HTTP_HOST="testserver"
        )
        self.request.user = self.owner
        # All creation and adversarial reads execute as a restricted runtime role.
        role = connection.ops.quote_name("products_test_" + uuid.uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}"
            )
            cursor.execute(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {role}"
            )
            cursor.execute(f"SET LOCAL ROLE {role}")
        # TestCase rolls back the role definition and grants along with its rows.

    def create_workspace(self, creator, name):
        form = SimpleNamespace(save=lambda commit: Company(name=name))
        result = creator(form=form, user=self.owner, request=self.request)
        return result[0] if isinstance(result, tuple) else result

    def test_creation_never_initializes_a_catalogue(self):
        from django.test.utils import CaptureQueriesContext

        for enabled in (False, True):
            with self.settings(
                CURRENT_STATE_LENDING_ENABLED=enabled,
                CURRENT_STATE_LENDING_WORKSPACE_SLUGS=["*"],
            ):
                for creator in (
                    control_plane.create_workspace_from_form,
                    control_plane.create_onboarding_workspace_from_form,
                ):
                    with CaptureQueriesContext(connection) as queries:
                        workspace = self.create_workspace(
                            creator, "Lending " + uuid.uuid4().hex
                        )
                    self.assertFalse(
                        any(
                            (
                                "loans_loanproduct" in q["sql"]
                                or "loans_legacyrepaymentterms" in q["sql"]
                            )
                            for q in queries
                        )
                    )
                    self.assertIsNone(current_workspace_id())
                    with workspace_context(workspace.pk):
                        self.assertFalse(LegacyRepaymentTerms.objects.exists())

    def test_membership_failure_rolls_back_workspace_domain_membership_and_audit(self):
        before = {
            model: model.objects.count()
            for model in (Company, Domain, Membership, AuditLog)
        }

        create_membership = Membership.objects.create

        def fail_after_membership(**kwargs):
            create_membership(**kwargs)
            raise RuntimeError("Membership failed")

        for creator in (
            control_plane.create_workspace_from_form,
            control_plane.create_onboarding_workspace_from_form,
        ):
            with patch(
                "apps.orgs.services.control_plane.Membership.objects.create",
                side_effect=fail_after_membership,
            ):
                with self.assertRaisesMessage(RuntimeError, "Membership failed"):
                    self.create_workspace(creator, "Failed membership")
            self.assertIsNone(current_workspace_id())
            for model, count in before.items():
                self.assertEqual(model.objects.count(), count)
