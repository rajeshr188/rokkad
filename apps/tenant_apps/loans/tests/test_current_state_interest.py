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

    def test_f03_preserves_existing_reducing_principal_contract(self):
        issued = date(2026, 1, 10)
        tranche = InterestTranche(
            Decimal("50000"), Decimal("1"), Decimal("50000"), Decimal("0")
        )
        amount, position = project_simple_interest(
            loan_date=issued,
            payoff_date=date(2026, 2, 10),
            terms=self.terms,
            position=SimpleInterestPosition(None, (tranche,)),
        )
        self.assertEqual(amount, Decimal("500"))
        reduced = replace(position.tranches[0], principal=Decimal("40000"))
        amount, _ = project_simple_interest(
            loan_date=issued,
            payoff_date=date(2026, 4, 10),
            terms=self.terms,
            position=replace(position, tranches=(reduced,)),
        )
        self.assertEqual(amount, Decimal("800"))

    def test_partial_payments_reduce_only_following_periods(self):
        issued = date(2026, 1, 10)
        principal = Decimal("100000")
        opening = InterestTranche(principal, Decimal("2"), principal, Decimal("0"))
        position = SimpleInterestPosition(None, (opening,))
        for month, expected, remaining in (
            (3, 4000, 70000),
            (5, 2800, 50000),
            (6, 1000, 50000),
        ):
            amount, position = project_simple_interest(
                loan_date=issued,
                payoff_date=date(2026, month, 10),
                terms=self.terms,
                position=position,
            )
            self.assertEqual(amount, Decimal(expected))
            position = replace(
                position,
                tranches=(replace(position.tranches[0], principal=Decimal(remaining)),),
            )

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

    def test_first_period_worked_amounts_for_each_saved_convention(self):
        principal = Decimal("1000")
        opening = SimpleInterestPosition(
            None, (InterestTranche(principal, Decimal("3"), principal, Decimal("0")),)
        )
        for method, expected in (
            ("FULL_MONTH", "30.00"),
            ("SLAB", "15.00"),
            ("STARTED_WEEKS", "14.00"),
            ("ACTUAL_DAYS", "10.00"),
        ):
            with self.subTest(method=method):
                amount, _ = self.project(
                    opening, date(2024, 2, 9), partial_month_method=method
                )
                self.assertEqual(amount, Decimal(expected))
                minimum, _ = self.project(
                    opening,
                    date(2024, 2, 9),
                    partial_month_method=method,
                    minimum_first_month=True,
                )
                self.assertEqual(minimum, Decimal("30.00"))
        for day, expected in ((14, "15.00"), (15, "30.00"), (29, "30.00")):
            with self.subTest(day=day):
                amount, _ = self.project(opening, date(2024, 2, day))
                self.assertEqual(amount, Decimal(expected))

    def test_round_each_item_before_adding_the_full_month(self):
        items = (
            InterestTranche(
                Decimal("123"), Decimal("1.5"), Decimal("123"), Decimal("0")
            ),
            InterestTranche(Decimal("84"), Decimal("2.5"), Decimal("84"), Decimal("0")),
        )
        opening = SimpleInterestPosition(None, items)
        for currency_quantum, expected in (("0.01", "3.95"), ("1", "4.00")):
            with self.subTest(currency_quantum=currency_quantum):
                amount, _ = self.project(
                    opening, date(2024, 2, 29), currency_quantum=currency_quantum
                )
                self.assertEqual(amount, Decimal(expected))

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
