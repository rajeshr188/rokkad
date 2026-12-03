"""Inputs shared by lending defaults, dated rules and earlier agreements."""

from copy import deepcopy
from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.tenant_apps.loans.domain import (
    InterestMethod,
    PartialMonthMethod,
    RoundingMethod,
    ValuationMethod,
)

_FIELDS = {
    "valuation_method": forms.ChoiceField(
        choices=[
            (ValuationMethod.CALCULATED_METAL_VALUE.value, _("Calculated Metal Value")),
            (ValuationMethod.LATEST_APPRAISAL.value, _("Latest Appraisal")),
            (
                ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL.value,
                _("Lower Of Calculated And Appraisal"),
            ),
        ],
        initial=ValuationMethod.LOWER_OF_CALCULATED_AND_APPRAISAL.value,
        help_text=_(
            "Metal value uses buying prices, weight and purity. Appraisal uses staff's approved value. Lower-of requires both and uses the smaller value."
        ),
    ),
    "maximum_ltv_ratio": forms.DecimalField(
        max_digits=7,
        decimal_places=6,
        min_value=0.000001,
        max_value=1,
        initial="0.80",
        help_text=_("Enter 0.80 for 80%, or 0.95 for 95%."),
    ),
    "advance_interest_periods": forms.IntegerField(
        min_value=0, max_value=12, initial=1
    ),
    "default_tenure_months": forms.IntegerField(
        min_value=1,
        max_value=600,
        required=False,
        help_text=_(
            "Used for new loan entry in this scope. Leave blank to choose tenure per agreement. Existing loans keep their saved tenure."
        ),
    ),
    "interest_method": forms.ChoiceField(
        choices=[
            (InterestMethod.SIMPLE.value, _("Simple")),
            (InterestMethod.COMPOUND.value, _("Compound")),
        ],
        initial=InterestMethod.SIMPLE.value,
    ),
    "partial_month_method": forms.ChoiceField(
        choices=[
            (PartialMonthMethod.FULL_MONTH.value, _("Always charge a full month")),
            (PartialMonthMethod.SLAB.value, _("Use part-month slab")),
            (
                PartialMonthMethod.STARTED_WEEKS.value,
                _("Started weeks (seven-day blocks, capped at one month)"),
            ),
            (
                PartialMonthMethod.ACTUAL_DAYS.value,
                _("Actual days in the monthly period"),
            ),
        ],
        initial=PartialMonthMethod.FULL_MONTH.value,
        help_text=_(
            "Applies after the full first month minimum. Open the policy guide for examples."
        ),
    ),
    "partial_month_cutoff_days": forms.IntegerField(
        min_value=1,
        max_value=30,
        initial=15,
        help_text=_("For slab mode, days up to this cutoff use the lower fraction."),
    ),
    "partial_month_lower_fraction": forms.DecimalField(
        max_digits=5,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        max_value=Decimal("1"),
        initial=Decimal("0.5"),
        help_text=_("Enter 0.5 for half a month."),
    ),
    "capitalization_interval_periods": forms.IntegerField(
        min_value=1,
        max_value=120,
        initial=12,
        help_text=_("Compound loans may capitalize after this many monthly periods."),
    ),
    "rounding_method": forms.ChoiceField(
        choices=[
            (
                RoundingMethod.PER_ACCRUAL_PERIOD.value,
                _("Round each monthly accrual row"),
            )
        ],
        initial=RoundingMethod.PER_ACCRUAL_PERIOD.value,
    ),
    "currency_quantum": forms.DecimalField(
        max_digits=8,
        decimal_places=4,
        min_value=Decimal("0.0001"),
        initial=Decimal("0.01"),
        help_text=_("Use 0.01 for paise-level currency rounding."),
    ),
    "gold_monthly_interest_rate": forms.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        required=False,
        initial=Decimal("2"),
        help_text=_(
            "Monthly percentage. Starts at 2%; change before saving if needed."
        ),
    ),
    "silver_monthly_interest_rate": forms.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        required=False,
        initial=Decimal("4"),
        help_text=_(
            "Monthly percentage. Starts at 4%; change before saving if needed."
        ),
    ),
    "bronze_monthly_interest_rate": forms.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=0,
        max_value=100,
        required=False,
        help_text=_(
            "Enter only when offering bronze loans. Leave blank to keep existing bronze rates unchanged; no gold or silver rate is substituted."
        ),
    ),
}


def lending_rule_field(name):
    return deepcopy(_FIELDS[name])
