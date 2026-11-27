"""Read-only inventory of existing tickets before introducing numeric identities."""

from collections import defaultdict
from itertools import pairwise

from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.models import LoanNumberSequence, PawnLoan


def _number_from_current_format(reference, prefix, width):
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


def inventory_series_chronology(workspace_id, *, summary_only=False):
    """Report candidates and exceptions without assigning identities or dates."""
    if workspace_id is None or current_workspace_id() != workspace_id:
        raise ValueError("Numbering inventory requires the selected Workspace context.")
    sequences = {
        series: (prefix, width, maximum)
        for series, prefix, width, maximum in LoanNumberSequence.objects.filter(
            workspace_id=workspace_id, document_kind=LoanDocumentKind.PAWN_LOAN.value
        ).values_list("series_id", "prefix", "width", "maximum_number")
    }
    rows = (
        PawnLoan.objects.filter(workspace_id=workspace_id, loan_number__isnull=False)
        .exclude(loan_number="")
        .order_by("series_id", "pk")
        .values_list("series_id", "pk", "loan_number", "loan_date")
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
        if not summary_only:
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
        number = _number_from_current_format(reference, prefix, width)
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
