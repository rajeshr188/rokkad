from __future__ import annotations

from dataclasses import dataclass

from django.db import transaction

from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.domain.series_numbering import format_ticket_reference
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
            workspace_id=series.workspace_id, series_id=series.pk, sequence=sequence
        )
        if register.availability()["status"] == "sequentially_exhausted":
            raise EarlierTicketGapsOnlyError(
                "No next sequential ticket. Enter an unused number and its issue date."
            )
        number = register.next_number()
        return NumberAllocation(
            format_ticket_reference(number, sequence.prefix, sequence.width),
            number,
            sequence.pk,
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
        return LoanNumberSequence.objects.select_related("series").get(
            series=series, document_kind=kind
        )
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
        value = format_ticket_reference(counter, sequence.prefix, sequence.width)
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
