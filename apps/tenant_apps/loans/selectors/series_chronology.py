"""Read-only inventory of existing tickets before introducing numeric identities."""

from collections import defaultdict
from itertools import pairwise

from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.domain.series_numbering import (
    TicketNumberError,
    TicketRegister,
)
from apps.tenant_apps.loans.models import LoanNumberSequence, LoanSeries, PawnLoan


def read_ticket_register(*, workspace_id, series_id, exclude_loan_id=None):
    """Read confirmed numeric identities; never infer them from ticket strings."""
    if workspace_id is None or current_workspace_id() != workspace_id:
        raise ValueError("Ticket numbering requires the selected Workspace context.")
    series = LoanSeries.objects.filter(workspace_id=workspace_id, pk=series_id).first()
    if series is None:
        raise TicketNumberError("Choose a register in this Workspace.")
    sequence = LoanNumberSequence.objects.filter(
        workspace_id=workspace_id,
        series_id=series_id,
        document_kind=LoanDocumentKind.PAWN_LOAN.value,
    ).first()
    if sequence is None:
        raise TicketNumberError("Configure the register's ticket range first.")
    issued = PawnLoan.objects.filter(
        workspace_id=workspace_id, series_id=series_id, loan_number__isnull=False
    ).exclude(loan_number="")
    if exclude_loan_id is not None:
        issued = issued.exclude(pk=exclude_loan_id)
    records = list(issued.order_by().values_list("sequence_number", "loan_date"))
    if any(number is None for number, _ in records):
        raise TicketNumberError(
            "Reconcile the existing printed tickets in this register first."
        )
    return TicketRegister(
        records,
        minimum=sequence.minimum_number,
        maximum=sequence.maximum_number,
        today=timezone.localdate(),
        locked=not (series.is_active and sequence.is_active),
    )


def number_from_current_format(reference, prefix, width):
    suffix = reference.removeprefix(prefix)
    if (
        not reference.startswith(prefix)
        or not suffix.isascii()
        or not suffix.isdecimal()
    ):
        return None
    number = int(suffix)
    # The current live formatter treats width as minimum padding.
    if number > 0 and reference == f"{prefix}{number:0{width}d}":
        return number
    return None


def inventory_series_chronology(
    workspace_id, *, summary_only=False, series_id=None, issue_limit=None
):
    """Report candidates and exceptions without assigning identities or dates."""
    if workspace_id is None or current_workspace_id() != workspace_id:
        raise ValueError("Numbering inventory requires the selected Workspace context.")
    scoped_sequences = LoanNumberSequence.objects.filter(
        workspace_id=workspace_id, document_kind=LoanDocumentKind.PAWN_LOAN.value
    )
    scoped_loans = PawnLoan.objects.filter(
        workspace_id=workspace_id, loan_number__isnull=False
    ).exclude(loan_number="")
    if series_id is not None:
        scoped_sequences = scoped_sequences.filter(series_id=series_id)
        scoped_loans = scoped_loans.filter(series_id=series_id)
    sequences = {
        series: (prefix, width, maximum)
        for series, prefix, width, maximum in scoped_sequences.values_list(
            "series_id", "prefix", "width", "maximum_number"
        )
    }
    rows = scoped_loans.order_by("series_id", "pk").values_list(
        "series_id", "pk", "loan_number", "loan_date"
    )
    dates_by_series = defaultdict(list)
    counts = dict(
        numbered_loans=0,
        parsed_numbers=0,
        missing_sequence=0,
        unparseable_number=0,
        above_configured_range=0,
        missing_issue_date=0,
        future_issue_date=0,
        reversed_date_boundaries=0,
    )
    issues = []
    today = timezone.localdate()

    def flag(kind, series, loan, **extra):
        counts[kind] += 1
        if not summary_only and (issue_limit is None or len(issues) < issue_limit):
            issues.append(dict(kind=kind, series_id=series, loan_id=loan, **extra))

    for series, loan, reference, day in rows.iterator(chunk_size=2000):
        counts["numbered_loans"] += 1
        if day is None:
            flag("missing_issue_date", series, loan)
        elif day > today:
            flag("future_issue_date", series, loan)
        if series not in sequences:
            flag("missing_sequence", series, loan)
            continue
        prefix, width, maximum = sequences[series]
        number = number_from_current_format(reference, prefix, width)
        if number is None:
            flag("unparseable_number", series, loan)
            continue
        counts["parsed_numbers"] += 1
        if number > maximum:
            flag("above_configured_range", series, loan)
        if day is not None:
            dates_by_series[series].append((number, loan, day))

    for series, records in dates_by_series.items():
        records.sort()
        for (_, lower_loan, lower_date), (_, higher_loan, higher_date) in pairwise(
            records
        ):
            if lower_date > higher_date:
                flag(
                    "reversed_date_boundaries",
                    series,
                    higher_loan,
                    lower_loan_id=lower_loan,
                )

    return counts if summary_only else {"counts": counts, "issues": issues}
