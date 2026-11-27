from dataclasses import replace
from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from apps.tenant_apps.loans.domain.current_state_interest import (
    InterestTranche,
    SimpleInterestPosition,
    allocate_principal_by_rate,
    project_simple_interest,
)


class CurrentStateInterestTests(SimpleTestCase):
    issued = date(2024, 1, 31)
    terms = {
        "interest_method": "SIMPLE",
        "currency_quantum": "0.01",
        "partial_month_method": "SLAB",
        "partial_month_cutoff_days": 15,
        "partial_month_lower_fraction": "0.5",
        "minimum_first_month": False,
    }

    def opening(self, *, advance=False):
        gold = InterestTranche(
            Decimal("300"),
            Decimal("2"),
            Decimal("300"),
            Decimal("12" if advance else "0"),
        )
        silver = InterestTranche(
            Decimal("200"),
            Decimal("4"),
            Decimal("200"),
            Decimal("16" if advance else "0"),
        )
        return SimpleInterestPosition(None, (gold, silver))

    def project(self, position, on, **overrides):
        return project_simple_interest(
            loan_date=self.issued,
            payoff_date=on,
            terms=self.terms | overrides,
            position=position,
        )

    def test_paid_principal_changes_next_period_and_preserves_unrecognized_interest(
        self,
    ):
        first, position = self.project(self.opening(), date(2024, 2, 14))
        self.assertEqual(first, Decimal("7"))
        gold, silver = position.tranches
        position = replace(
            position, tranches=(gold, replace(silver, principal=Decimal("100")))
        )
        repeated, position = self.project(position, date(2024, 2, 14))
        self.assertEqual(repeated, 0)
        delta, position = self.project(position, date(2024, 2, 29))
        self.assertEqual(delta, Decimal("7"))
        next_period, position = self.project(position, date(2024, 3, 1))
        self.assertEqual(next_period, Decimal("5"))
        self.assertEqual(position.tranches[1].period_principal, 100)

    def test_remaining_advance_stays_with_the_item_it_prepaid(self):
        first, position = self.project(self.opening(advance=True), date(2024, 2, 29))
        self.assertEqual(first, 0)
        gold, silver = position.tranches
        position = replace(
            position, tranches=(gold, replace(silver, principal=Decimal("0")))
        )
        next_period, position = self.project(position, date(2024, 3, 31))
        self.assertEqual(next_period, 0)
        third_period, position = self.project(position, date(2024, 4, 30))
        self.assertEqual(third_period, Decimal("6"))
        self.assertEqual(position.tranches[1].advance_remaining, Decimal("8"))

    def test_multiple_periods_after_checkpoint_agree_with_incremental_estimates(self):
        start = self.opening()
        earlier, checkpoint = self.project(
            start, date(2024, 2, 14), partial_month_method="ACTUAL_DAYS"
        )
        later, _ = self.project(
            checkpoint, date(2024, 5, 10), partial_month_method="ACTUAL_DAYS"
        )
        all_at_once, _ = self.project(
            start, date(2024, 5, 10), partial_month_method="ACTUAL_DAYS"
        )
        self.assertEqual(earlier + later, all_at_once)

    def test_sub_paise_recognition_preserves_total(self):
        item = InterestTranche(Decimal("1"), Decimal("0.5"), Decimal("1"), Decimal("0"))
        start = SimpleInterestPosition(None, (item,))
        first, checkpoint = self.project(
            start, date(2024, 2, 29), currency_quantum="0.001"
        )
        same_day, checkpoint = self.project(
            checkpoint, date(2024, 2, 29), currency_quantum="0.001"
        )
        second, _ = self.project(
            checkpoint, date(2024, 3, 31), currency_quantum="0.001"
        )
        self.assertEqual((first, same_day, second), (Decimal("0.01"), 0, 0))

    def test_estimate_cannot_precede_accepted_interest_date(self):
        _, checkpoint = self.project(self.opening(), date(2024, 2, 29))
        with self.assertRaisesMessage(ValueError, "precede recognized interest"):
            self.project(checkpoint, date(2024, 2, 28))

    def test_principal_payment_clears_highest_rate_first_and_breaks_ties_stably(self):
        tranches = (
            (Decimal("300"), Decimal("2")),
            (Decimal("20"), Decimal("4")),
            (Decimal("200"), Decimal("4")),
        )
        self.assertEqual(
            allocate_principal_by_rate(Decimal("100"), tranches),
            ((1, Decimal("20")), (2, Decimal("80")), (0, Decimal("0"))),
        )
