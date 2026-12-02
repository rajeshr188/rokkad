from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.tenant_apps.loans.domain.policies import WorkspacePolicyDefaults
from apps.tenant_apps.loans.services.current_lending_settings import (
    _clean_values,
    _validate_effective_policy,
)


class CurrentLendingValidationTests(SimpleTestCase):
    def test_preserves_explicit_zero_and_false(self):
        values = _clean_values(
            {
                "minimum_first_month": False,
                "advance_interest_periods": 0,
                "gold_monthly_interest_rate": "0",
                "silver_monthly_interest_rate": "",
            }
        )
        self.assertIs(values["minimum_first_month"], False)
        self.assertEqual(values["advance_interest_periods"], 0)
        self.assertEqual(values["gold_monthly_interest_rate"], 0)
        self.assertNotIn("silver_monthly_interest_rate", values)

    def test_effective_policy_checks_calculation_and_operational_bounds(self):
        values = {
            **vars(WorkspacePolicyDefaults()),
            "default_tenure_months": 600,
            "advance_interest_periods": 12,
        }
        _validate_effective_policy(values)
        for field, invalid in (
            ("default_tenure_months", 601),
            ("advance_interest_periods", 13),
            ("partial_month_cutoff_days", 31),
            ("currency_quantum", "0"),
        ):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                _validate_effective_policy({**values, field: invalid})

    def test_current_inputs_reject_unknown_choices_and_excess_precision(self):
        for field, invalid in (
            ("interest_method", "UNKNOWN"),
            ("gold_monthly_interest_rate", "1.0000001"),
            ("gold_monthly_interest_rate", "101"),
            ("capitalization_interval_periods", -1),
        ):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                _clean_values({field: invalid})
