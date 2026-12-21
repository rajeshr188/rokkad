"""Read-only inventory of existing tickets before introducing numeric identities."""

from collections import defaultdict
from itertools import pairwise

from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.domain.series_numbering import (
    TicketNumberError,
    TicketRegister,
    number_from_current_format,
)
from apps.tenant_apps.loans.models import LoanNumberSequence, LoanSeries, PawnLoan


def reviewed_retained_ticket_numbers(sequence):
    """Read the reserved slots established by this register's cutoff review."""
    if current_workspace_id() != sequence.workspace_id:
        raise ValueError("Ticket numbering requires the selected Workspace context.")
    if sequence.chronological_cutoff is None:
        return set()
    mappings = AuditLog.objects.filter(
        company_id=sequence.workspace_id,
        action="SETTINGS_UPDATE",
        success=True,
        data__entity="chronological_ticket_register",
        data__series_id=sequence.series_id,
        data__cutoff=sequence.chronological_cutoff.isoformat(),
        data__reviewed_retained_numbers__isnull=False,
    ).values_list("data__reviewed_retained_numbers", flat=True)
    return {
        number
        for mapping in mappings
        if isinstance(mapping, dict)
        for number in mapping.values()
        if type(number) is int and number > 0
    }


def read_ticket_register(
    *, workspace_id, series_id, exclude_loan_id=None, sequence=None
):
    """Read confirmed numeric identities; never infer them from ticket strings."""
    if workspace_id is None or current_workspace_id() != workspace_id:
        raise ValueError("Ticket numbering requires the selected Workspace context.")
    if sequence is None:
        sequence = (
            LoanNumberSequence.objects.select_related("series")
            .filter(
                workspace_id=workspace_id,
                series_id=series_id,
                series__workspace_id=workspace_id,
                document_kind=LoanDocumentKind.PAWN_LOAN.value,
            )
            .first()
        )
    if sequence is None:
        if not LoanSeries.objects.filter(
            workspace_id=workspace_id, pk=series_id
        ).exists():
            raise TicketNumberError("Choose a register in this Workspace.")
        raise TicketNumberError("Configure the register's ticket range first.")
    if (
        sequence.workspace_id != workspace_id
        or sequence.series_id != series_id
        or sequence.series.workspace_id != workspace_id
        or sequence.document_kind != LoanDocumentKind.PAWN_LOAN.value
    ):
        raise TicketNumberError("Choose the pawn ticket sequence for this register.")
    issued = PawnLoan.objects.filter(
        workspace_id=workspace_id, series_id=series_id, loan_number__isnull=False
    )
    if sequence.chronological_cutoff is not None:
        issued = issued.filter(sequence_number__gte=sequence.minimum_number)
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
        locked=not (sequence.series.is_active and sequence.is_active),
        cutoff=sequence.chronological_cutoff,
    )


def duplicate_licence_tickets(workspace_id, *, license_id=None):
    """Map each conflicting issued loan to a peer, without changing evidence."""
    from apps.tenant_apps.loans.services.recorded_numbers import identity

    if workspace_id is None or current_workspace_id() != workspace_id:
        raise ValueError("Ticket review requires the selected Workspace context.")
    loans = PawnLoan.objects.filter(
        workspace_id=workspace_id, loan_number__isnull=False
    ).exclude(loan_number="")
    if license_id is not None:
        loans = loans.filter(license_id=license_id)
    seen, conflicts = {}, {}
    for pk, licence, reference in (
        loans.order_by("pk")
        .values_list("pk", "license_id", "loan_number")
        .iterator(chunk_size=2000)
    ):
        first = seen.setdefault((licence, identity(reference)), pk)
        if first != pk:
            conflicts[pk] = first
            conflicts.setdefault(first, pk)
    return conflicts


def inventory_series_chronology(
    workspace_id,
    *,
    summary_only=False,
    series_id=None,
    issue_limit=None,
    by_series=False,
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
        row["series_id"]: row
        for row in scoped_sequences.values(
            "series_id",
            "prefix",
            "width",
            "maximum_number",
            "is_active",
            "chronological",
        )
    }
    rows = scoped_loans.order_by("series_id", "pk").values_list(
        "series_id", "pk", "loan_number", "loan_date", "sequence_number"
    )
    conflicts = duplicate_licence_tickets(workspace_id)
    dates_by_series = defaultdict(list)
    counts = dict(
        numbered_loans=0,
        duplicate_licence_ticket=0,
        parsed_numbers=0,
        missing_sequence=0,
        unparseable_number=0,
        mismatched_numeric_identity=0,
        above_configured_range=0,
        missing_issue_date=0,
        future_issue_date=0,
        reversed_date_boundaries=0,
    )
    issues = []
    series_counts = defaultdict(lambda: dict.fromkeys(counts, 0))
    today = timezone.localdate()

    def count(kind, series):
        counts[kind] += 1
        if by_series:
            series_counts[series][kind] += 1

    def flag(kind, series, loan, **extra):
        count(kind, series)
        if not (summary_only or by_series) and (
            issue_limit is None or len(issues) < issue_limit
        ):
            issues.append(dict(kind=kind, series_id=series, loan_id=loan, **extra))

    for series, loan, reference, day, assigned in rows.iterator(chunk_size=2000):
        count("numbered_loans", series)
        if loan in conflicts:
            flag(
                "duplicate_licence_ticket",
                series,
                loan,
                conflicting_loan_id=conflicts[loan],
            )
        if day is None:
            flag("missing_issue_date", series, loan)
        elif day > today:
            flag("future_issue_date", series, loan)
        if series not in sequences:
            flag("missing_sequence", series, loan)
            continue
        sequence = sequences[series]
        number = number_from_current_format(
            reference, sequence["prefix"], sequence["width"]
        )
        if number is None:
            flag("unparseable_number", series, loan)
            continue
        count("parsed_numbers", series)
        if assigned is not None and assigned != number:
            flag("mismatched_numeric_identity", series, loan)
        if number > sequence["maximum_number"]:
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

    if by_series:
        from apps.tenant_apps.loans.services.recorded_numbers import (
            identity,
            ticket_reference_index,
        )

        # Count distinct held identities, never allocate numbers from a census.
        # Unassigned archive evidence may reserve a reference across registers.
        statuses = {}
        for sequence in scoped_sequences.select_related("series"):
            series = sequence.series_id
            series_counts[series]
            issued = {
                identity(number)
                for number in scoped_loans.filter(series_id=series)
                .order_by()
                .values_list("loan_number", flat=True)
                .iterator()
            }
            retained = ticket_reference_index(workspace_id, series) - issued - {""}
            statuses[series] = {
                "licence_id": sequence.series.license_id,
                "active": sequence.is_active,
                "chronological": sequence.chronological,
                "cutoff": sequence.chronological_cutoff,
                "minimum": sequence.minimum_number,
                "maximum": sequence.maximum_number,
                "counter": sequence.next_number,
                "skipped_count": len(sequence.skipped_earlier_numbers),
                "reviewed_reserved_count": len(
                    reviewed_retained_ticket_numbers(sequence)
                ),
                "additional_historical_claims": len(retained),
            }
        return {
            "counts": counts,
            "series_counts": dict(series_counts),
            "sequence_status": statuses,
        }
    return counts if summary_only else {"counts": counts, "issues": issues}
