"""One current setup summary; reminders never claim lending authority."""

from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from apps.onboarding.services.setup_checklist import build_business_setup


class BusinessSetupCompositionTests(SimpleTestCase):
    def test_saved_lending_facts_supply_the_only_summary_without_portfolio_diagnostics(
        self,
    ):
        workspace = SimpleNamespace(pk=1, name="Fictional business")
        facts = {"steps": [{"key": "license", "complete": False}], "ready": False}
        with (
            patch(
                "apps.tenant_apps.loans.selectors.setup.get_pawn_setup_checklist",
                return_value=facts,
            ) as lending,
            patch(
                "apps.tenant_apps.loans.services.entry_purpose.new_loan_entry_purpose",
                return_value="PAPER",
            ),
            patch(
                "apps.tenant_apps.loans.selectors.monitoring_readiness.get_monitoring_readiness"
            ) as monitoring,
        ):
            setup = build_business_setup(workspace=workspace)
        lending.assert_called_once_with(workspace)
        monitoring.assert_not_called()
        self.assertEqual(setup["entry_purpose"], "PAPER")
        self.assertEqual(setup["total_count"], 2)
        self.assertEqual(setup["completed_count"], 1)
        self.assertEqual(setup["next_step"]["key"], "license")
        self.assertFalse(setup["ready"])

    def test_optional_staff_and_notification_setup_do_not_block_lending_summary(self):
        workspace = SimpleNamespace(pk=1, name="Solo business")
        with (
            patch(
                "apps.tenant_apps.loans.selectors.setup.get_pawn_setup_checklist",
                return_value={"steps": [], "ready": True},
            ),
            patch(
                "apps.tenant_apps.loans.services.entry_purpose.new_loan_entry_purpose",
                return_value="DIRECT",
            ),
        ):
            setup = build_business_setup(workspace=workspace)
        self.assertTrue(setup["ready"])
        self.assertIsNone(setup["next_step"])
