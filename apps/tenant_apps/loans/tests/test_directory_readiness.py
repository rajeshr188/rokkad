"""The directory needs the same blocking setup facts with bounded query growth."""

from unittest.mock import patch

from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.tenancy.testing import WorkspaceTestCase
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.selectors.setup import (
    get_pawn_setup_checklist,
    get_pawn_setup_requirements,
)
from apps.tenant_apps.loans.services.product_catalog import _seed_default_loan_products
from apps.tenant_apps.loans.web.pawn_draft_actions import get_pawn_draft_readiness
from apps.tenant_apps.party.models import Party
from . import test_pawn_draft_ui as fixtures


class DirectoryReadinessTests(WorkspaceTestCase):
    setup_tenant = classmethod(fixtures.PawnDraftUiTests.setup_tenant.__func__)
    _configured_setup = fixtures.PawnDraftUiTests._configured_setup

    @classmethod
    def get_test_schema_name(cls):
        return "directory-readiness"

    def setUp(self):
        super().setUp()
        self.owner = self.tenant.owner
        self.product_version = _seed_default_loan_products()[0]
        m.LoanProductVersion.objects.filter(pk=self.product_version.pk).update(
            status="ACTIVE"
        )
        Party.objects.create(display_name="Readiness customer")

    def assert_same_requirements(self):
        complete = get_pawn_setup_checklist(self.tenant)
        expected = [step for step in complete["steps"] if step.get("blocking", True)]
        self.assertEqual(get_pawn_setup_requirements(self.tenant), expected)

    def test_unconfigured_and_configured_requirements_match_detailed_checklist(self):
        self.assert_same_requirements()
        self._configured_setup()
        before = list(
            m.LoanNumberSequence.objects.order_by("pk").values_list("pk", "next_number")
        )
        self.assert_same_requirements()
        self.assertEqual(get_pawn_draft_readiness(self.tenant), {"ready": True})
        self.assertEqual(
            before,
            list(
                m.LoanNumberSequence.objects.order_by("pk").values_list(
                    "pk", "next_number"
                )
            ),
        )

    def test_missing_product_remains_a_blocker(self):
        self._configured_setup()
        m.LoanProductVersion.objects.filter(pk=self.product_version.pk).update(
            status="DRAFT"
        )
        self.assert_same_requirements()
        self.assertFalse(get_pawn_draft_readiness(self.tenant)["ready"])

    def test_directory_does_not_load_quote_or_monitoring_guidance(self):
        self._configured_setup()
        with (
            patch(
                "apps.tenant_apps.loans.selectors.setup.get_metal_rate_readiness",
                side_effect=AssertionError("Unneeded quotes"),
            ),
            patch(
                "apps.tenant_apps.loans.selectors.setup.resolve_monitoring_policy",
                side_effect=AssertionError("Unneeded monitoring"),
            ),
        ):
            self.assertEqual(get_pawn_draft_readiness(self.tenant), {"ready": True})

    def test_ready_requirements_do_not_repeat_policy_queries_for_later_series(self):
        license, _ = self._configured_setup()
        with CaptureQueriesContext(connection) as first:
            self.assertTrue(
                all(
                    step["complete"]
                    for step in get_pawn_setup_requirements(self.tenant)
                )
            )
        for index in range(4):
            m.LoanSeries.objects.create(
                license=license, code=f"X{index}", name=f"Later {index}"
            )
        with CaptureQueriesContext(connection) as later:
            self.assertTrue(
                all(
                    step["complete"]
                    for step in get_pawn_setup_requirements(self.tenant)
                )
            )
        self.assertEqual(len(first), len(later))

    def test_requirements_reject_another_workspace_before_reading(self):
        from apps.orgs.models import Company

        with self.assertRaisesMessage(ValueError, "active Workspace"):
            get_pawn_setup_requirements(Company(pk=self.tenant.pk + 1))

    def test_requirements_do_not_hide_unexpected_policy_failures(self):
        self._configured_setup()
        with patch(
            "apps.tenant_apps.loans.selectors.setup.resolve_pawn_loan_economic_policy",
            side_effect=ValueError("unexpected resolver failure"),
        ):
            with self.assertRaisesMessage(ValueError, "unexpected resolver failure"):
                get_pawn_setup_requirements(self.tenant)
