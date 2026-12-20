"""Issue a current-state ticket from the reconciled register, without a counter."""

from collections import defaultdict
from datetime import date
from hashlib import sha256
import json

from django.db import OperationalError, connection, transaction
from django.utils import timezone

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.domain.series_numbering import (
    TicketNumberError,
    TicketRegister,
    format_ticket_reference,
    number_from_current_format,
)
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanNumberSequence,
    LoanSeries,
    PawnLoan,
)
from apps.tenant_apps.loans.selectors.series_chronology import (
    duplicate_licence_tickets,
    read_ticket_register,
)
from apps.tenant_apps.loans.services.action_access import require_setup_administration
from apps.tenant_apps.loans.services.license_series import assert_series_can_issue
from apps.tenant_apps.loans.services.recorded_numbers import (
    identity,
    retained_ticket_references,
    ticket_reference_index,
)


def _locked_sequence(series):
    LoanSeries.objects.select_for_update().get(
        pk=series.pk, workspace_id=series.workspace_id
    )
    return (
        LoanNumberSequence.objects.select_for_update(of=("self",))
        .select_related("series")
        .filter(
            workspace_id=series.workspace_id,
            series_id=series.pk,
            document_kind="PAWN_LOAN",
        )
        .first()
    )


def review_chronological_backfill(series, *, minimum, sequence=None, lock=False):
    """Produce a stable review of one register without updating historical facts."""
    if current_workspace_id() != series.workspace_id:
        raise TicketNumberError("Review requires the selected Workspace context.")
    if sequence is None:
        sequence = LoanNumberSequence.objects.filter(
            workspace_id=series.workspace_id,
            series_id=series.pk,
            document_kind="PAWN_LOAN",
        ).first()
    if sequence is None or not sequence.is_active:
        raise TicketNumberError("Configure an active pawn ticket sequence first.")
    if sequence.chronological_cutoff is not None:
        raise TicketNumberError("This register already has a forward-only cutoff.")
    if type(minimum) is not int or not 1 <= minimum <= sequence.maximum_number:
        raise TicketNumberError("Choose a minimum within the configured ticket range.")
    issued = PawnLoan.objects.filter(
        workspace_id=series.workspace_id, series_id=series.pk, loan_number__isnull=False
    ).order_by("pk")
    if lock:
        # A correction can already hold a loan lock and be waiting for its series.
        # Refuse a busy register rather than wait while holding that series lock.
        issued = issued.select_for_update(nowait=True)
    matches = []
    records = []
    for loan_id, reference, day, assigned in issued.values_list(
        "pk", "loan_number", "loan_date", "sequence_number"
    ):
        number = number_from_current_format(reference, sequence.prefix, sequence.width)
        if number is None or (assigned is not None and assigned != number):
            raise TicketNumberError(
                f"Loan {loan_id}: reconcile its printed and numeric ticket identity."
            )
        if day is None:
            raise TicketNumberError(
                f"Loan {loan_id}: the original issue date is missing."
            )
        records.append((number, day))
        matches.append(
            {
                "loan_id": loan_id,
                "reference": reference,
                "issue_date": day.isoformat(),
                "number": number,
                "assigned": assigned,
            }
        )
    register = TicketRegister(
        records,
        minimum=minimum,
        maximum=sequence.maximum_number,
        today=timezone.localdate(),
        locked=not series.is_active,
    )
    review = {
        "workspace_id": series.workspace_id,
        "series_id": series.pk,
        "sequence_id": sequence.pk,
        "prefix": sequence.prefix,
        "width": sequence.width,
        "minimum": minimum,
        "maximum": sequence.maximum_number,
        "locked": not series.is_active,
        "legacy_next_number": sequence.next_number,
        "legacy_starting_number": sequence.starting_number,
        "legacy_start_date": (
            sequence.live_start_date.isoformat() if sequence.live_start_date else None
        ),
        "legacy_skipped_numbers": sequence.skipped_earlier_numbers,
        "next_suggestion": register.availability()["next_number"],
        "chronological": sequence.chronological,
        "tickets": matches,
    }
    review["digest"] = sha256(
        json.dumps(review, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return review


def review_forward_ticket_cutoff(
    series, *, minimum, cutoff, retained_numbers=None, sequence=None, lock=False
):
    """Review an append-only boundary without assigning historical identities."""
    if current_workspace_id() != series.workspace_id:
        raise TicketNumberError("Review requires the selected Workspace context.")
    if sequence is None:
        sequence = LoanNumberSequence.objects.filter(
            workspace_id=series.workspace_id,
            series_id=series.pk,
            document_kind="PAWN_LOAN",
            is_active=True,
        ).first()
    if (
        not series.is_active
        or sequence is None
        or not sequence.is_active
        or sequence.chronological
    ):
        raise TicketNumberError(
            "Choose an active register that still uses its counter."
        )
    if type(minimum) is not int or not 1 <= minimum <= sequence.maximum_number:
        raise TicketNumberError("Choose a first number within the configured range.")
    if type(cutoff) is not date or cutoff < timezone.localdate():
        raise TicketNumberError("Choose today or a future date for the cutoff.")

    issued = PawnLoan.objects.filter(
        workspace_id=series.workspace_id,
        series_id=series.pk,
        loan_number__isnull=False,
    ).order_by("pk")
    if lock:
        issued = issued.select_for_update(nowait=True)
    historical = list(
        issued.values_list("pk", "loan_number", "loan_date", "sequence_number")
    )
    retained = sorted(ticket_reference_index(series.workspace_id, series.pk))
    prefix = identity(sequence.prefix + "0").removesuffix("0")
    skipped = sequence.skipped_earlier_numbers
    if not isinstance(skipped, list) or any(
        type(number) is not int or number <= 0 for number in skipped
    ):
        raise TicketNumberError("Reconcile the register's skipped paper numbers.")
    reserved = {
        number
        for ref in retained
        if (number := number_from_current_format(ref, prefix, sequence.width))
        is not None
    }
    reserved.update(skipped)
    unresolved = []
    retained_numbers = retained_numbers or {}
    reviewed_references = set()
    occupied_slots = defaultdict(list)
    for loan_id, reference, _issue_date, assigned in historical:
        printed = number_from_current_format(reference, sequence.prefix, sequence.width)
        occupied = printed
        if printed is None or (assigned is not None and assigned != printed):
            if reference not in retained_numbers:
                unresolved.append(loan_id)
                occupied = None
            else:
                reviewed = retained_numbers[reference]
                if reviewed is not None and (
                    type(reviewed) is not int or reviewed <= 0
                ):
                    raise TicketNumberError(
                        "Choose a positive retained number or mark the reference outside this series."
                    )
                if assigned is not None and reviewed != assigned:
                    raise TicketNumberError(
                        "A reviewed reference cannot change its assigned numeric identity."
                    )
                if reviewed is not None:
                    reserved.add(reviewed)
                occupied = reviewed
                reviewed_references.add(reference)
        if occupied is not None:
            occupied_slots[occupied].append(loan_id)
        if printed is not None:
            reserved.add(printed)
        if assigned is not None:
            reserved.add(assigned)
    if reviewed_references != retained_numbers.keys():
        raise TicketNumberError(
            "A retained reference did not match an unresolved issued ticket in this register."
        )
    highest_reserved = max(reserved, default=0)
    latest_issued = max((day for _, _, day, _ in historical if day), default=None)
    conflicting_slots = {
        str(number): loan_ids
        for number, loan_ids in sorted(occupied_slots.items())
        if len(loan_ids) > 1
    }
    review = {
        "workspace_id": series.workspace_id,
        "series_id": series.pk,
        "sequence_id": sequence.pk,
        "cutoff": cutoff.isoformat(),
        "minimum": minimum,
        "maximum": sequence.maximum_number,
        "prefix": sequence.prefix,
        "width": sequence.width,
        "saved_next_number": sequence.next_number,
        "legacy_starting_number": sequence.starting_number,
        "legacy_start_date": (
            sequence.live_start_date.isoformat() if sequence.live_start_date else None
        ),
        "legacy_skipped_numbers": sorted(set(skipped)),
        "highest_reserved": highest_reserved,
        "latest_issue_date": latest_issued.isoformat() if latest_issued else None,
        "issued_tickets": len(historical),
        "unresolved_loan_ids": unresolved,
        "conflicting_slots": conflicting_slots,
        "reviewed_retained_numbers": dict(sorted(retained_numbers.items())),
        "ready": not unresolved
        and not conflicting_slots
        and minimum > highest_reserved
        and minimum >= sequence.next_number
        and (latest_issued is None or cutoff >= latest_issued),
    }
    review["digest"] = sha256(
        json.dumps(
            [review, historical, retained], default=str, separators=(",", ":")
        ).encode()
    ).hexdigest()
    return review


def _require_reconciled_licence(series):
    LoanLicense.objects.select_for_update(no_key=True).get(
        workspace_id=series.workspace_id, pk=series.license_id
    )
    if duplicate_licence_tickets(series.workspace_id, license_id=series.license_id):
        raise TicketNumberError(
            "Reconcile duplicate printed tickets under this licence before conversion."
        )


def _prepare_register_conversion(series, actor):
    require_setup_administration(series.workspace_id, actor)
    Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)
    if not current_state_lending_enabled(series.license.workspace):
        raise TicketNumberError(
            "Enable current-state lending before switching this register."
        )
    sequence = _locked_sequence(series)
    _require_reconciled_licence(series)
    if sequence is None:
        raise TicketNumberError("Configure an active pawn ticket sequence first.")
    series.refresh_from_db(fields=("is_active",))
    return sequence


@transaction.atomic
def apply_forward_ticket_cutoff(
    series, *, minimum, cutoff, expected_digest, actor, retained_numbers=None
):
    sequence = _prepare_register_conversion(series, actor)
    try:
        review = review_forward_ticket_cutoff(
            series,
            minimum=minimum,
            cutoff=cutoff,
            retained_numbers=retained_numbers,
            sequence=sequence,
            lock=True,
        )
    except OperationalError as exc:
        driver_error = exc.__cause__
        if (
            getattr(driver_error, "sqlstate", None)
            or getattr(driver_error, "pgcode", None)
        ) == "55P03":
            raise TicketNumberError(
                "The register is busy. Run a fresh review and try again."
            ) from exc
        raise
    if review["digest"] != expected_digest:
        raise TicketNumberError(
            "The register changed or the review does not match. Preview it again."
        )
    if not review["ready"]:
        raise TicketNumberError(
            "Resolve the blocked cutoff review before switching this register."
        )
    sequence.chronological = True
    sequence.chronological_cutoff = cutoff
    sequence.minimum_number = minimum
    sequence.updated_by = actor
    sequence.save(
        update_fields=(
            "chronological",
            "chronological_cutoff",
            "minimum_number",
            "updated_by",
            "updated_at",
        )
    )
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=series.license.workspace,
        description=f"Enabled forward-only pawn tickets for series {series.code}.",
        data={
            "entity": "chronological_ticket_register",
            "series_id": series.pk,
            "minimum": minimum,
            "cutoff": cutoff.isoformat(),
            "review_digest": expected_digest,
            "preserved_tickets": review["issued_tickets"],
            "reviewed_retained_numbers": review["reviewed_retained_numbers"],
        },
        success=True,
    )
    return review


@transaction.atomic
def apply_chronological_backfill(series, *, minimum, expected_digest, actor):
    """Apply only the exact reviewed register and enable its new writer atomically."""
    sequence = _prepare_register_conversion(series, actor)
    try:
        review = review_chronological_backfill(
            series, minimum=minimum, sequence=sequence, lock=True
        )
    except OperationalError as exc:
        driver_error = exc.__cause__
        if (
            getattr(driver_error, "sqlstate", None)
            or getattr(driver_error, "pgcode", None)
        ) == "55P03":
            raise TicketNumberError(
                "The register is busy. Run a fresh review and try again."
            ) from exc
        raise
    if review["digest"] != expected_digest:
        raise TicketNumberError(
            "The register changed or the review does not match. Preview it again."
        )
    changes = [
        PawnLoan(pk=ticket["loan_id"], sequence_number=ticket["number"])
        for ticket in review["tickets"]
        if ticket["assigned"] is None
    ]
    PawnLoan.objects.filter(
        workspace_id=series.workspace_id, series_id=series.pk
    ).bulk_update(changes, ["sequence_number"], batch_size=200)
    enable_chronological_tickets(
        series,
        minimum=minimum,
        actor=actor,
        review_digest=review["digest"],
        mapped_count=len(changes),
    )
    return {
        "series_id": series.pk,
        "mapped_count": len(changes),
        "digest": review["digest"],
    }


@transaction.atomic
def enable_chronological_tickets(
    series, *, minimum, actor, review_digest=None, mapped_count=0
):
    """Switch an empty or already reconciled series after owner review."""
    require_setup_administration(series.workspace_id, actor)
    if not current_state_lending_enabled(series.license.workspace):
        raise TicketNumberError(
            "Enable current-state lending before switching this register."
        )
    Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)
    sequence = _locked_sequence(series)
    _require_reconciled_licence(series)
    if sequence is None or not sequence.is_active:
        raise TicketNumberError("Configure an active pawn ticket sequence first.")
    if type(minimum) is not int or not 1 <= minimum <= sequence.maximum_number:
        raise TicketNumberError("Choose a minimum within the configured ticket range.")
    register = read_ticket_register(
        workspace_id=series.workspace_id, series_id=series.pk, sequence=sequence
    )
    references = (
        PawnLoan.objects.filter(workspace_id=series.workspace_id, series_id=series.pk)
        .exclude(loan_number__isnull=True)
        .values_list("sequence_number", "loan_number")
    )
    if any(
        number is None
        or reference != format_ticket_reference(number, sequence.prefix, sequence.width)
        for number, reference in references.iterator(chunk_size=2000)
    ):
        raise TicketNumberError(
            "Reconcile numeric identities with the existing printed tickets."
        )
    if register.numbers and register.numbers[0] < minimum:
        raise TicketNumberError("The minimum would exclude an issued ticket.")
    if not sequence.chronological or sequence.minimum_number != minimum:
        sequence.chronological = True
        sequence.minimum_number = minimum
        sequence.updated_by = actor
        sequence.save(
            update_fields=(
                "chronological",
                "minimum_number",
                "updated_by",
                "updated_at",
            )
        )
        AuditLog.log(
            "SETTINGS_UPDATE",
            user=actor,
            company=series.license.workspace,
            description=f"Enabled chronological pawn tickets for series {series.code}.",
            data={
                "entity": "chronological_ticket_register",
                "series_id": series.pk,
                "minimum": minimum,
                "review_digest": review_digest,
                "mapped_count": mapped_count,
            },
            success=True,
        )
    return sequence


def chronological_ticket_identity(loan, *, number=None):
    """Return the validated identity while the caller's write holds the locks."""
    if not connection.in_atomic_block:
        raise ValueError("Ticket assignment requires an atomic loan write.")
    sequence = _locked_sequence(loan.series)
    if sequence is None or not sequence.chronological:
        if number is not None:
            raise TicketNumberError(
                "Enter a ticket number only for a chronological register."
            )
        return None
    # Serialize sibling registers before reading any claims. NO KEY permits
    # concurrent FK checks on loans already prepared in this transaction.
    LoanLicense.objects.select_for_update(no_key=True).get(
        workspace_id=loan.workspace_id, pk=loan.series.license_id
    )
    assert_series_can_issue(loan.series, as_of_date=loan.loan_date)
    number, _ = chronological_ticket_proposal(
        loan.series, day=loan.loan_date, number=number, sequence=sequence
    )
    return number, format_ticket_reference(number, sequence.prefix, sequence.width)


def chronological_ticket_proposal(series, *, day=None, number=None, sequence=None):
    register = read_ticket_register(
        workspace_id=series.workspace_id, series_id=series.pk, sequence=sequence
    )
    if register.locked:
        raise TicketNumberError("This register is locked for new loans.")
    if number is None:
        number = (
            register.next_number()
            if day is None or day == register.today
            else register.first_number_for_date(day)
        )
    if register.cutoff is not None:
        if number != register.next_number():
            raise TicketNumberError("Use the next sequential ticket number.")
        day = day or register.today
    bounds = (
        register.date_bounds(number) if day is None else register.validate(number, day)
    )
    assert_ticket_reference_available(series, number, sequence=sequence)
    return number, bounds


def assert_ticket_reference_available(series, number, *, sequence=None):
    if sequence is None:
        sequence = LoanNumberSequence.objects.get(
            workspace_id=series.workspace_id, series=series, document_kind="PAWN_LOAN"
        )
    reference = format_ticket_reference(number, sequence.prefix, sequence.width)
    registers = LoanSeries.objects.filter(
        workspace_id=series.workspace_id, license_id=series.license_id
    ).values_list("pk", flat=True)
    if identity(reference) in retained_ticket_references(
        series.workspace_id, registers
    ):
        raise TicketNumberError(
            "This ticket is already recorded under this licence or retained in historical evidence."
        )
