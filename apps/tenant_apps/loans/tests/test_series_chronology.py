from datetime import date

from django.test import SimpleTestCase

from apps.tenant_apps.loans.domain.series_numbering import (
    TicketNumberError,
    TicketRegister,
    format_ticket_reference,
    number_from_current_format,
)


class SeriesChronologyFormatTests(SimpleTestCase):
    def test_printed_reference_round_trips_across_padding_boundary(self):
        for number, expected in ((9, "P009"), (999, "P999"), (1000, "P1000")):
            with self.subTest(number=number):
                reference = format_ticket_reference(number, "P", 3)
                self.assertEqual(reference, expected)
                self.assertEqual(number_from_current_format(reference, "P", 3), number)

    def test_legacy_live_width_is_minimum_padding(self):
        for reference, prefix, width, expected in (
            ("JCL-0009", "JCL-", 4, 9),
            ("JCL-10000", "JCL-", 4, 10000),
            ("0009", "", 4, 9),
            ("JCL-9", "JCL-", 4, None),
            ("JCL-00009", "JCL-", 4, None),
            ("JCL-0000", "JCL-", 4, None),
            ("JCL-௦௦௦௯", "JCL-", 4, None),
            ("OTHER-0009", "JCL-", 4, None),
        ):
            with self.subTest(reference=reference, prefix=prefix):
                self.assertEqual(
                    number_from_current_format(reference, prefix, width), expected
                )


class TicketRegisterTests(SimpleTestCase):
    today = date(2026, 11, 27)
    earlier = date(2026, 11, 20)

    def register(self, records=(), **overrides):
        return TicketRegister(
            records, **(dict(minimum=5, maximum=12, today=self.today) | overrides)
        )

    def test_f01_daily_issue_and_historical_gap_have_distinct_bounds(self):
        first, middle, last, later = (date(2026, 6, d) for d in range(1, 5))
        daily = self.register(
            [(20, first), (21, last)], minimum=20, maximum=100, today=later
        )
        self.assertEqual(daily.next_number(), 22)
        with self.assertRaises(TicketNumberError):
            daily.validate(22, middle)
        daily.validate(22, last)
        history = self.register(
            [(1, first), (3, last)], minimum=1, maximum=100, today=later
        )
        self.assertEqual(history.next_number(), 4)
        history.validate(2, middle)
        with self.assertRaises(TicketNumberError):
            history.validate(2, later)

    def test_empty_register_and_manual_jump_use_saved_identities(self):
        empty = self.register()
        self.assertEqual(empty.next_number(), 5)
        self.assertEqual(empty.first_number_for_date(self.today), 5)
        empty.validate(9, self.earlier)
        after_jump = self.register([(9, self.earlier)])
        self.assertEqual(after_jump.next_number(), 10)
        self.assertEqual(after_jump.availability()["earlier_gaps"], 4)

    def test_number_first_uses_inclusive_neighbours(self):
        register = self.register([(10, self.today), (6, self.earlier)])
        before = register.date_bounds(5)
        after = register.date_bounds(11)
        self.assertEqual((before.earliest, before.latest), (None, self.earlier))
        self.assertEqual((after.earliest, after.latest), (self.today, self.today))
        register.validate(8, self.earlier)
        register.validate(8, self.today)
        with self.assertRaisesMessage(TicketNumberError, "cannot precede"):
            register.validate(8, date(2026, 11, 19))
        with self.assertRaisesMessage(TicketNumberError, "cannot follow"):
            register.validate(5, self.today)
        with self.assertRaisesMessage(TicketNumberError, "already in use"):
            register.validate(6, self.earlier)

    def test_date_first_returns_lowest_compatible_unused_number(self):
        register = self.register(
            [(5, self.earlier), (6, self.earlier), (9, self.today), (12, self.today)]
        )
        for day, expected in (
            (self.earlier, 7),
            (date(2026, 11, 21), 7),
            (self.today, 7),
        ):
            with self.subTest(day=day):
                self.assertEqual(register.first_number_for_date(day), expected)
                register.validate(expected, day)
        with self.assertRaisesMessage(TicketNumberError, "No unused ticket"):
            register.first_number_for_date(date(2026, 11, 19))
        with self.assertRaisesMessage(TicketNumberError, "on or before today"):
            register.first_number_for_date(date(2026, 11, 28))

    def test_forward_cutoff_discards_earlier_gaps_for_new_issue(self):
        first, next_day = date(2026, 11, 22), date(2026, 11, 23)
        register = self.register([(5, first), (7, next_day)], cutoff=first)
        self.assertEqual(register.first_number_for_date(next_day), 8)
        self.assertEqual(register.availability()["earlier_gaps"], 0)
        self.assertEqual(register.availability()["unused"], 5)
        with self.assertRaisesMessage(TicketNumberError, "cannot precede"):
            register.first_number_for_date(first)
        with self.assertRaisesMessage(TicketNumberError, "cannot precede"):
            self.register(cutoff=first).validate(5, self.earlier)

    def test_future_cutoff_is_scheduled_until_the_business_date(self):
        cutoff = date(2026, 11, 28)
        scheduled = self.register(cutoff=cutoff)
        self.assertEqual(scheduled.availability()["status"], "scheduled")
        self.assertIsNone(scheduled.availability()["next_number"])
        with self.assertRaisesMessage(TicketNumberError, "starts on 28/11/2026"):
            scheduled.next_number()
        with self.assertRaisesMessage(TicketNumberError, "starts on 28/11/2026"):
            scheduled.date_bounds(5)
        self.assertEqual(self.register(cutoff=cutoff, today=cutoff).next_number(), 5)

    def test_exhausted_and_locked_registers_distinguish_available_gaps(self):
        records = [(5, self.today), (7, self.today)]
        gaps = self.register(records, maximum=7)
        self.assertEqual(gaps.availability()["status"], "sequentially_exhausted")
        self.assertEqual(gaps.first_number_for_date(self.today), 6)
        self.assertEqual(
            self.register([*records, (6, self.today)], maximum=7).availability()[
                "status"
            ],
            "fully_exhausted",
        )
        locked = self.register(records, maximum=7, locked=True)
        self.assertEqual(locked.availability()["status"], "locked")
        with self.assertRaisesMessage(TicketNumberError, "locked"):
            locked.first_number_for_date(self.today)

    def test_conflicting_saved_rows_require_reconciliation(self):
        for records in (
            [(5, self.today), (6, self.earlier)],
            [(5, self.today), (5, self.today)],
            [(5, None)],
        ):
            with self.subTest(records=records):
                with self.assertRaisesMessage(TicketNumberError, "Reconcile"):
                    self.register(records)
