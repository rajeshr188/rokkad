from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction

from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.models import LoanNumberSequence, LoanSeries, PawnLoan
from apps.tenant_apps.loans.services.license_series import (
    assert_series_can_issue,
)


class NumberAllocationError(ValueError):
    """Raised when an official document number cannot be allocated."""


class SequenceExhaustedError(NumberAllocationError):
    """Raised when a bounded series has no remaining numbers."""


class EarlierTicketGapsOnlyError(SequenceExhaustedError):
    """Sequential issue is exhausted, but earlier ticket numbers remain."""


@dataclass(frozen=True)
class NumberAllocation:
    value: str
    counter: int
    sequence_id: int


def preview_number(
    *,
    series: LoanSeries,
    document_kind: LoanDocumentKind | str,
    skip_occupied_pawn_numbers=False,
) -> NumberAllocation:
    assert_series_can_issue(series, document_kind=LoanDocumentKind(document_kind))
    sequence = _get_ready_sequence(series=series, document_kind=document_kind)
    if sequence.chronological:
        from apps.tenant_apps.loans.selectors.series_chronology import (
            read_ticket_register,
        )

        register = read_ticket_register(
            workspace_id=series.workspace_id, series_id=series.pk
        )
        if register.availability()["status"] == "sequentially_exhausted":
            raise EarlierTicketGapsOnlyError(
                "No next sequential ticket. Enter an unused number and its issue date."
            )
        number = register.next_number()
        return NumberAllocation(
            f"{sequence.prefix}{number:0{sequence.width}d}", number, sequence.pk
        )
    return _build_allocation(
        sequence, skip_occupied_pawn_numbers=skip_occupied_pawn_numbers
    )


def allocate_number(
    *,
    series: LoanSeries,
    document_kind: LoanDocumentKind | str,
    actor=None,
    skip_occupied_pawn_numbers=False,
) -> NumberAllocation:
    """Allocate once under a row lock; committed numbers are never reclaimed."""
    kind = LoanDocumentKind(document_kind).value
    with transaction.atomic():
        assert_series_can_issue(
            series, document_kind=LoanDocumentKind(document_kind), for_update=True
        )
        try:
            sequence = (
                LoanNumberSequence.objects.select_for_update()
                .select_related("series__license")
                .get(series=series, document_kind=kind)
            )
        except LoanNumberSequence.DoesNotExist as exc:
            raise NumberAllocationError(
                "No number sequence is configured for this document kind."
            ) from exc
        if sequence.chronological:
            raise NumberAllocationError("Use chronological New Loan for this register.")
        allocation = _build_allocation(
            sequence, skip_occupied_pawn_numbers=skip_occupied_pawn_numbers
        )
        LoanNumberSequence.objects.filter(pk=sequence.pk).update(
            next_number=allocation.counter + 1,
            updated_by=actor,
        )
    return allocation


def allocate_pawn_loan_number(*, series: LoanSeries, actor=None) -> NumberAllocation:
    """Assign an official identity at approval; retain the existing locked allocator."""
    return allocate_number(
        series=series,
        document_kind=LoanDocumentKind.PAWN_LOAN,
        actor=actor,
    )


def preview_earlier_number(series):
    sequence = _get_ready_sequence(
        series=series, document_kind=LoanDocumentKind.PAWN_LOAN
    )
    if not sequence.starting_number or sequence.starting_number == 1:
        return {}
    first = f"{sequence.prefix}{1:0{sequence.width}d}"
    boundary = f"{sequence.prefix}{sequence.starting_number:0{sequence.width}d}"
    occupied = PawnLoan.objects.filter(
        workspace_id=series.workspace_id,
        loan_number__gte=first,
        loan_number__lt=boundary,
        loan_number__startswith=sequence.prefix,
    )
    skipped = set(sequence.skipped_earlier_numbers)
    expected = 1
    for value in occupied.order_by("loan_number").values_list("loan_number", flat=True):
        while expected in skipped:
            expected += 1
        suffix = value.removeprefix(sequence.prefix)
        if (
            len(suffix) != sequence.width
            or not suffix.isascii()
            or not suffix.isdecimal()
        ):
            continue
        number = int(suffix)
        if number > expected:
            break
        if number == expected:
            expected += 1
    while expected in skipped:
        expected += 1
    if expected >= sequence.starting_number:
        return {}
    last_date = (
        occupied.filter(series=series, loan_date__lte=sequence.live_start_date)
        .order_by("-pk")
        .values_list("loan_date", flat=True)
        .first()
    )
    return {
        "earlier_number": f"{sequence.prefix}{expected:0{sequence.width}d}",
        "earlier_date": (last_date or sequence.live_start_date).isoformat(),
    }


@transaction.atomic
def preserve_paper_loan_number(*, series, reference, loan_date):
    kind = LoanDocumentKind.PAWN_LOAN
    assert_series_can_issue(
        series, as_of_date=loan_date, document_kind=kind, for_update=True
    )
    sequence = (
        LoanNumberSequence.objects.select_for_update()
        .filter(series=series, document_kind=kind.value, is_active=True)
        .first()
    )
    if sequence is None:
        raise NumberAllocationError("An active loan number sequence is required.")
    if sequence.chronological:
        raise NumberAllocationError("Use chronological New Loan for this register.")
    if sequence.starting_number is None or sequence.live_start_date is None:
        raise NumberAllocationError(
            "Earlier entry requires a verified live starting boundary."
        )
    if loan_date > sequence.live_start_date:
        raise NumberAllocationError(
            "An earlier loan must be dated on or before the live start date."
        )
    suffix = reference.removeprefix(sequence.prefix)
    if (
        not reference.startswith(sequence.prefix)
        or len(suffix) != sequence.width
        or not suffix.isascii()
        or not suffix.isdecimal()
        or not 1 <= int(suffix) < sequence.starting_number
    ):
        raise NumberAllocationError(
            "The earlier loan number must match the series and be below its live starting number."
        )
    if PawnLoan.objects.filter(
        workspace_id=series.workspace_id, loan_number=reference
    ).exists():
        raise NumberAllocationError("This loan number is already in use.")
    if int(suffix) in sequence.skipped_earlier_numbers:
        raise NumberAllocationError("This earlier loan number was marked as skipped.")
    return reference


@transaction.atomic
def skip_earlier_number(*, series, reference, actor):
    from apps.tenant_apps.loans.services.action_access import (
        require_setup_administration,
    )

    require_setup_administration(series.workspace_id, actor)
    sequence = _get_ready_sequence(
        series=series, document_kind=LoanDocumentKind.PAWN_LOAN
    )
    if sequence.live_start_date is None:
        raise NumberAllocationError(
            "Earlier entry requires a verified live starting boundary."
        )
    preserve_paper_loan_number(
        series=series, reference=reference, loan_date=sequence.live_start_date
    )
    sequence.refresh_from_db()
    number = int(reference.removeprefix(sequence.prefix))
    sequence.skipped_earlier_numbers = sorted(
        [*sequence.skipped_earlier_numbers, number]
    )
    sequence.updated_by = actor
    sequence.save(update_fields=("skipped_earlier_numbers", "updated_by", "updated_at"))


def allocate_release_number(*, series: LoanSeries, actor=None) -> NumberAllocation:
    return allocate_number(
        series=series,
        document_kind=LoanDocumentKind.PAWN_LOAN_RELEASE,
        actor=actor,
    )


def _get_ready_sequence(
    *, series: LoanSeries, document_kind: LoanDocumentKind | str
) -> LoanNumberSequence:
    kind = LoanDocumentKind(document_kind).value
    try:
        return LoanNumberSequence.objects.get(series=series, document_kind=kind)
    except LoanNumberSequence.DoesNotExist as exc:
        raise NumberAllocationError(
            "No number sequence is configured for this document kind."
        ) from exc


def _build_allocation(
    sequence: LoanNumberSequence, *, skip_occupied_pawn_numbers=False
) -> NumberAllocation:
    if not sequence.is_active:
        raise NumberAllocationError("The number sequence is inactive.")
    counter = sequence.next_number
    while counter <= sequence.maximum_number:
        value = f"{sequence.prefix}{counter:0{sequence.width}d}"
        if (
            not skip_occupied_pawn_numbers
            or not PawnLoan.objects.filter(
                workspace_id=sequence.workspace_id, loan_number=value
            ).exists()
        ):
            return NumberAllocation(
                value=value, counter=counter, sequence_id=sequence.pk
            )
        counter += 1
    raise SequenceExhaustedError(
        "The number sequence is exhausted; select or create a new series."
    )
