from apps.tenancy.testing import workspace_role_permissions
import uuid

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from apps.orgs.models import Membership, Role
from apps.tenancy.testing import WorkspaceTestCase

from apps.tenant_apps.loans.models import LegacyRepaymentTerms
from apps.tenant_apps.loans.forms import PawnDraftForm
from apps.tenant_apps.loans.tests.legacy_schedules import historical_schedules
from apps.tenant_apps.loans.services.legacy_repayment import (
    enable_legacy_repayment,
)


class LoanProductCatalogTests(WorkspaceTestCase):
    test_schema_name = f"loan_products_{uuid.uuid4().hex[:8]}"
    test_domain = f"loan-products-{uuid.uuid4().hex[:8]}.test.com"

    @classmethod
    def get_test_schema_name(cls):
        return cls.test_schema_name

    @classmethod
    def get_test_tenant_domain(cls):
        return cls.test_domain

    @classmethod
    def setup_tenant(cls, tenant):
        owner, _ = get_user_model().objects.get_or_create(
            username="loan-product-owner",
            defaults={"email": "loan-product-owner@example.com"},
        )
        tenant.name = f"Loan Products {uuid.uuid4().hex[:8]}"
        tenant.owner = owner
        tenant.creator = owner

    def setUp(self):
        super().setUp()
        self.actor = self.tenant.owner
        role, _ = Role.objects.get_or_create(name="Admin")
        Membership.objects.get_or_create(
            user=self.actor, company=self.tenant, defaults={"role": role}
        )

    def test_product_version_cannot_be_updated_or_deleted(self):
        version = historical_schedules(actor=self.actor)[0]
        version.operational_grace_days = 4

        with self.assertRaisesMessage(ValidationError, "immutable"):
            version.save()
        with self.assertRaisesMessage(ValidationError, "immutable"):
            version.delete()

    def test_only_eligible_schedules_are_available_for_legacy_entry(self):
        version = historical_schedules(actor=self.actor)[0]
        for state in ("ACTIVE", "RETIRED"):
            version.status = state
            version.save(update_fields=["status"])
            form = PawnDraftForm(workspace=self.tenant)
            self.assertEqual(
                form.fields["product_version"].queryset.filter(pk=version.pk).exists(),
                state == "ACTIVE",
            )
        version.status = "ACTIVE"
        with self.assertRaises(ValidationError):
            version.save()

    def test_legacy_setup_cannot_override_existing_active_terms(self):
        versions = historical_schedules(actor=self.actor)
        active, retired = versions[:2]
        LegacyRepaymentTerms.objects.filter(pk=active.pk).update(status="ACTIVE")
        LegacyRepaymentTerms.objects.filter(pk=retired.pk).update(status="RETIRED")
        versions_before = list(LegacyRepaymentTerms.objects.order_by("pk").values())
        with self.assertRaisesMessage(ValueError, "already available"):
            enable_legacy_repayment(
                workspace=self.tenant, actor=self.actor, request=None, reviewed_id=None
            )
        self.assertEqual(
            list(LegacyRepaymentTerms.objects.order_by("pk").values()), versions_before
        )

    def test_setup_families_reject_missing_unprivileged_and_removed_actors(self):
        from functools import partial
        from datetime import date
        from django.core.exceptions import PermissionDenied
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.tenant_apps.loans.services.license_series import create_license
        from apps.tenant_apps.loans.services.economic_policies import (
            create_pawn_economic_configuration,
        )
        from apps.tenant_apps.loans.services.document_layouts import (
            LoanDocumentLayoutService,
        )
        from apps.tenant_apps.loans.services.print_profiles import (
            LoanDocumentPrintProfileService,
        )
        from apps.tenant_apps.loans.services.monitoring_policies import (
            create_loan_monitoring_policy,
        )
        from apps.tenant_apps.loans.services.communication_policy import (
            set_pawn_loan_communication_policy,
        )

        commands = (
            partial(
                enable_legacy_repayment,
                workspace=self.tenant,
                request=None,
                reviewed_id=None,
            ),
            partial(
                create_license,
                workspace=self.tenant,
                name="Denied",
                license_number="DENIED",
                issued_on=date(2026, 1, 1),
                expires_on=date(2027, 1, 1),
            ),
            partial(
                create_pawn_economic_configuration,
                workspace=self.tenant,
                gold_monthly_interest_rate=2,
                silver_monthly_interest_rate=4,
            ),
            partial(
                LoanDocumentLayoutService.create_layout,
                workspace=self.tenant,
                document_type="PAWN_TICKET",
                name="Denied",
                definition={},
            ),
            partial(
                LoanDocumentPrintProfileService.create_profile,
                workspace=self.tenant,
                document_type="PAWN_TICKET",
                name="Denied",
                definition={},
            ),
            partial(create_loan_monitoring_policy, workspace=self.tenant),
            set_pawn_loan_communication_policy,
        )
        for role_name in ("Member", "Viewer", None):
            membership = Membership.objects.filter(user=self.actor, company=self.tenant)
            if role_name:
                role, _ = Role.objects.get_or_create(name=role_name)
                membership.update(role=role)
            else:
                membership.delete()
            for actor in (None, self.actor):
                for command in commands:
                    with self.subTest(role=role_name, actor=actor, command=command):
                        with CaptureQueriesContext(connection) as queries:
                            with self.assertRaises(PermissionDenied):
                                command(actor=actor)
                        writes = [
                            q["sql"]
                            for q in queries
                            if q["sql"]
                            .lstrip()
                            .upper()
                            .startswith(("INSERT ", "UPDATE ", "DELETE "))
                        ]
                        self.assertEqual(writes, [])

    def test_settings_only_delegate_and_revoked_setup_replay(self):
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from django.core.exceptions import PermissionDenied
        from apps.orgs.models import Company

        role = Role.objects.create(name="SetupDelegate-" + uuid.uuid4().hex[:8])
        permission, _ = Permission.objects.get_or_create(
            content_type=ContentType.objects.get_for_model(Company),
            codename="workspace_settings",
            defaults={"name": "Manage workspace settings"},
        )
        workspace_role_permissions(role, self.tenant).add(permission)
        Membership.objects.filter(user=self.actor, company=self.tenant).update(
            role=role
        )
        enable_legacy_repayment(
            workspace=self.tenant, actor=self.actor, request=None, reviewed_id=None
        )
        version = LegacyRepaymentTerms.objects.get()
        enable_legacy_repayment(
            workspace=self.tenant,
            actor=self.actor,
            request=None,
            reviewed_id=str(version.pk),
        )
        workspace_role_permissions(role, self.tenant).clear()
        with self.assertRaises(PermissionDenied):
            enable_legacy_repayment(
                workspace=self.tenant, actor=self.actor, request=None, reviewed_id=None
            )
        with self.assertRaises(PermissionDenied):
            enable_legacy_repayment(
                workspace=self.tenant,
                actor=self.actor,
                request=None,
                reviewed_id=str(version.pk),
            )
        self.assertEqual(LegacyRepaymentTerms.objects.count(), 1)
