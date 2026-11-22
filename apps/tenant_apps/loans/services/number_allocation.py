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


@transaction.atomic
def preserve_paper_loan_number(*, series, reference):
    kind = LoanDocumentKind.PAWN_LOAN
    assert_series_can_issue(series, document_kind=kind, for_update=True)
    sequence = (
        LoanNumberSequence.objects.select_for_update()
        .filter(series=series, document_kind=kind.value, is_active=True)
        .first()
    )
    if sequence is None:
        raise NumberAllocationError("An active loan number sequence is required.")
    suffix = reference.removeprefix(sequence.prefix)
    if (
        not reference.startswith(sequence.prefix)
        or len(suffix) != sequence.width
        or not suffix.isascii()
        or not suffix.isdecimal()
        or not 1 <= int(suffix) <= sequence.maximum_number
    ):
        raise NumberAllocationError(
            "The paper loan number must match the selected series."
        )
    if PawnLoan.objects.filter(
        workspace_id=series.workspace_id, loan_number=reference
    ).exists():
        raise NumberAllocationError("This loan number is already in use.")
    return reference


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
