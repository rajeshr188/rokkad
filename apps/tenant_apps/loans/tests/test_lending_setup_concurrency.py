"""Current entry preference confirmations serialize and retry once."""

from datetime import date
from datetime import timedelta
from decimal import Decimal
from io import StringIO
import json
from unittest.mock import patch

from django.core.management import call_command
from django.db import connections
from django.test import TransactionTestCase
from django.utils import timezone
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
    save_current_lending_defaults,
)
from apps.tenant_apps.loans.services.economic_policy_reviews import (
    preview_economic_change,
    confirm_economic_change,
)
from apps.tenant_apps.loans.services.economic_policies import (
    create_pawn_loan_economic_policy,
    create_pawn_metal_interest_rate_policy,
)
from . import test_economic_policy_review_concurrency as fixtures


class EntryPreferenceConcurrencyTests(TransactionTestCase):
    setUp = fixtures.EconomicReviewConcurrencyTests.setUp
    race = fixtures.EconomicReviewConcurrencyTests.race

    def submission(self, purpose):
        from django.utils import timezone

        args = dict(
            workspace=self.workspace,
            actor=self.actor,
            kind="entry",
            values=dict(purpose=purpose, effective_from=timezone.localdate()),
        )
        with workspace_context(self.workspace.pk):
            _, token = preview_economic_change(**args)
        return args | dict(token=token, acknowledged=True)

    def test_identical_preference_confirmation_is_once_only(self):
        values = self.submission("PAPER")
        results = self.race([values, values])
        self.assertEqual(sorted(row["already_saved"] for row in results), [False, True])
        self.assertEqual(results[0]["policy_ids"], results[1]["policy_ids"])
        with workspace_context(self.workspace.pk):
            self.assertEqual(m.LoanEntryPreference.objects.count(), 1)
            self.assertFalse(m.PawnLoanEconomicPolicy.objects.exists())
            self.assertFalse(m.PawnMetalInterestRatePolicy.objects.exists())

    def test_competing_preferences_require_fresh_review(self):
        results = self.race([self.submission("PAPER"), self.submission("DIRECT")])
        self.assertEqual(sum(row is not None for row in results), 1)
        with workspace_context(self.workspace.pk):
            self.assertEqual(m.LoanEntryPreference.objects.count(), 1)


class LendingDefaultsCommandTests(TransactionTestCase):
    setUp = fixtures.EconomicReviewConcurrencyTests.setUp

    def test_reports_schedule_before_and_after_copying_defaults(self):
        day = timezone.localdate()
        tomorrow = day + timedelta(days=1)
        with workspace_context(self.workspace.pk):
            expiring = create_pawn_metal_interest_rate_policy(
                workspace=self.workspace,
                metal="GOLD",
                monthly_interest_rate=Decimal("2"),
                effective_from=day,
                effective_until=day,
                actor=self.actor,
            )
            scheduled = create_pawn_metal_interest_rate_policy(
                workspace=self.workspace,
                metal="GOLD",
                monthly_interest_rate=Decimal("3"),
                effective_from=tomorrow,
                actor=self.actor,
            )

        output = StringIO()
        call_command(
            "check_pawn_lending_defaults", workspace_id=self.workspace.pk, stdout=output
        )
        report = json.loads(output.getvalue())
        (scope,) = report["scopes"]
        self.assertEqual(report["workspace_id"], self.workspace.pk)
        self.assertFalse(scope["has_current_record"])
        self.assertEqual(scope["dated_fallback_fields"], ["gold_monthly_interest_rate"])
        self.assertEqual(
            Decimal(scope["effective_values"]["gold_monthly_interest_rate"]), 2
        )
        self.assertEqual(
            [row["id"] for row in report["scheduled_dated_changes"]],
            [expiring.pk, scheduled.pk],
        )
        self.assertTrue(
            all(
                not row["masked_by_current_settings"]
                for row in report["scheduled_dated_changes"]
            )
        )
        with workspace_context(self.workspace.pk):
            self.assertFalse(m.PawnLendingSettings.objects.exists())
            self.assertEqual(m.PawnMetalInterestRatePolicy.objects.count(), 2)
            create_pawn_loan_economic_policy(
                workspace=self.workspace,
                valuation_method="LATEST_APPRAISAL",
                maximum_ltv_ratio=Decimal("0.8"),
                effective_from=day,
                actor=self.actor,
            )
            create_pawn_loan_economic_policy(
                workspace=self.workspace,
                valuation_method="LATEST_APPRAISAL",
                maximum_ltv_ratio=Decimal("0.9"),
                effective_from=tomorrow,
                actor=self.actor,
            )
            scope = {"workspace_id": self.workspace.pk}
            today = resolve_current_lending_defaults(**scope)
            with patch.object(timezone, "localdate", return_value=tomorrow):
                day_after = resolve_current_lending_defaults(**scope)
            self.assertEqual(day_after.monthly_rate("GOLD"), Decimal("3"))
            self.assertEqual(day_after.values["maximum_ltv_ratio"], Decimal("0.9"))
            saved = save_current_lending_defaults(
                workspace=self.workspace,
                license_id=None,
                series_id=None,
                overrides=today.local_values,
                expected_revision=today.revision,
                actor=self.actor,
            )
            self.assertEqual(saved.values, today.values)
            with patch.object(timezone, "localdate", return_value=tomorrow):
                day_after = resolve_current_lending_defaults(**scope)
            self.assertEqual(day_after.monthly_rate("GOLD"), Decimal("2"))
            self.assertEqual(day_after.values["maximum_ltv_ratio"], Decimal("0.8"))

        output = StringIO()
        call_command(
            "check_pawn_lending_defaults", workspace_id=self.workspace.pk, stdout=output
        )
        report = json.loads(output.getvalue())
        self.assertEqual(len(report["scheduled_dated_changes"]), 3)
        self.assertTrue(
            all(
                row["masked_by_current_settings"]
                for row in report["scheduled_dated_changes"]
            )
        )
