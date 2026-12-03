"""Number and date rules for a reconciled pawn register."""

from bisect import bisect_left
from dataclasses import dataclass
from datetime import date
from itertools import pairwise


class TicketNumberError(ValueError):
    """A ticket number or issue date conflicts with the register."""


def format_ticket_reference(number, prefix, width):
    """Render a ticket number using width as minimum padding."""
    return f"{prefix}{number:0{width}d}"


def number_from_current_format(reference, prefix, width):
    suffix = reference.removeprefix(prefix)
    if (
        not reference.startswith(prefix)
        or not suffix.isascii()
        or not suffix.isdecimal()
    ):
        return None
    number = int(suffix)
    if number > 0 and reference == format_ticket_reference(number, prefix, width):
        return number
    return None


@dataclass(frozen=True)
class IssueDateBounds:
    earliest: date | None
    latest: date


class TicketRegister:
    def __init__(self, records, *, minimum, maximum, today, locked=False, cutoff=None):
        if not 1 <= minimum <= maximum:
            raise TicketNumberError("Configure a valid positive ticket number range.")
        self.minimum = minimum
        self.maximum = maximum
        self.today = today
        self.locked = locked
        self.cutoff = cutoff
        self.records = tuple(sorted(records, key=lambda record: record[0]))
        self.numbers = tuple(number for number, _ in self.records)
        if any(
            not minimum <= number <= maximum
            or type(day) is not date
            or day > today
            or (cutoff is not None and day < cutoff)
            for number, day in self.records
        ):
            raise TicketNumberError(
                "Reconcile existing ticket numbers and issue dates first."
            )
        for (lower_number, lower_day), (higher_number, higher_day) in pairwise(
            self.records
        ):
            if lower_number == higher_number:
                raise TicketNumberError(
                    f"Reconcile duplicate ticket number {higher_number}."
                )
            if lower_day > higher_day:
                raise TicketNumberError(
                    f"Reconcile tickets {lower_number} and {higher_number}. "
                    "The higher ticket cannot have an earlier issue date."
                )

    @property
    def issuance_scheduled(self):
        return self.cutoff is not None and self.today < self.cutoff

    def _require_issue_window(self):
        if self.issuance_scheduled:
            raise TicketNumberError(
                f"New issue in this register starts on {self.cutoff:%d/%m/%Y}."
            )

    def next_number(self):
        if self.locked:
            raise TicketNumberError("This register is locked for new loans.")
        self._require_issue_window()
        candidate = self.numbers[-1] + 1 if self.numbers else self.minimum
        if candidate > self.maximum:
            raise TicketNumberError("There are no remaining sequential ticket numbers.")
        return candidate

    def date_bounds(self, number):
        self._require_issue_window()
        if type(number) is not int or not self.minimum <= number <= self.maximum:
            raise TicketNumberError(
                f"Choose a ticket number from {self.minimum} through {self.maximum}."
            )
        index = bisect_left(self.numbers, number)
        if index < len(self.records) and self.numbers[index] == number:
            raise TicketNumberError("This ticket number is already in use.")
        return IssueDateBounds(
            earliest=self.records[index - 1][1] if index else self.cutoff,
            latest=self.records[index][1] if index < len(self.records) else self.today,
        )

    def validate(self, number, issue_date):
        if type(issue_date) is not date or issue_date > self.today:
            raise TicketNumberError("Enter an issue date on or before today.")
        bounds = self.date_bounds(number)
        if bounds.earliest is not None and issue_date < bounds.earliest:
            raise TicketNumberError(
                f"Issue date cannot precede {bounds.earliest:%d/%m/%Y} for this ticket number."
            )
        if issue_date > bounds.latest:
            raise TicketNumberError(
                f"Issue date cannot follow {bounds.latest:%d/%m/%Y} for this ticket number."
            )
        return bounds

    def first_number_for_date(self, issue_date):
        if self.locked:
            raise TicketNumberError("This register is locked for new loans.")
        if type(issue_date) is not date or issue_date > self.today:
            raise TicketNumberError("Enter an issue date on or before today.")
        if self.cutoff is not None:
            number = self.next_number()
            self.validate(number, issue_date)
            return number
        candidate = self.minimum
        # Skip occupied runs, never iterate through the potentially huge unused range.
        for number, saved_day in self.records:
            if saved_day < issue_date:
                candidate = number + 1
            elif number > candidate:
                return candidate
            elif saved_day > issue_date:
                break
            else:
                candidate = number + 1
        else:
            if candidate <= self.maximum:
                return candidate
        raise TicketNumberError("No unused ticket number fits this issue date.")

    def availability(self):
        capacity = self.maximum - self.minimum + 1
        last_number, last_date = self.records[-1] if self.records else (None, None)
        sequential = self.maximum - last_number if last_number is not None else capacity
        unused = sequential if self.cutoff is not None else capacity - len(self.records)
        if self.locked:
            status = "locked"
        elif self.issuance_scheduled:
            status = "scheduled"
        elif not unused:
            status = "fully_exhausted"
        elif not sequential:
            status = "sequentially_exhausted"
        else:
            status = "open"
        return dict(
            status=status,
            cutoff=self.cutoff,
            capacity=capacity,
            used=len(self.records),
            unused=unused,
            earlier_gaps=unused - sequential,
            last_number=last_number,
            last_issue_date=last_date,
            sequential_remaining=sequential,
            next_number=self.next_number() if status == "open" else None,
        )
