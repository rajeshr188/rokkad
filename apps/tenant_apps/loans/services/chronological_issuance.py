"""Issue a current-state ticket from the reconciled register, without a counter."""

from django.db import connection, transaction

from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
from apps.tenant_apps.loans.models import LoanNumberSequence, LoanSeries, PawnLoan
from apps.tenant_apps.loans.selectors.series_chronology import read_ticket_register
from apps.tenant_apps.loans.services.action_access import require_setup_administration
from apps.tenant_apps.loans.services.license_series import assert_series_can_issue
from apps.tenant_apps.loans.services.recorded_numbers import reject_existing_source


def _locked_sequence(series):
    LoanSeries.objects.select_for_update().get(
        pk=series.pk, workspace_id=series.workspace_id
    )
    return (
        LoanNumberSequence.objects.select_for_update()
        .filter(
            workspace_id=series.workspace_id,
            series_id=series.pk,
            document_kind="PAWN_LOAN",
        )
        .first()
    )


@transaction.atomic
def enable_chronological_tickets(series, *, minimum, actor):
    """Switch an empty or already reconciled series after owner review."""
    require_setup_administration(series.workspace_id, actor)
    if not current_state_lending_enabled(series.license.workspace):
        raise TicketNumberError(
            "Enable current-state lending before switching this register."
        )
    Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)
    sequence = _locked_sequence(series)
    if sequence is None or not sequence.is_active:
        raise TicketNumberError("Configure an active pawn ticket sequence first.")
    if type(minimum) is not int or not 1 <= minimum <= sequence.maximum_number:
        raise TicketNumberError("Choose a minimum within the configured ticket range.")
    register = read_ticket_register(
        workspace_id=series.workspace_id, series_id=series.pk
    )
    references = (
        PawnLoan.objects.filter(workspace_id=series.workspace_id, series_id=series.pk)
        .exclude(loan_number__isnull=True)
        .values_list("sequence_number", "loan_number")
    )
    if any(
        number is None or reference != f"{sequence.prefix}{number:0{sequence.width}d}"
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
            },
            success=True,
        )
    return sequence


def chronological_ticket_identity(loan, *, number=None, paper_reference=""):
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
    if paper_reference:
        raise TicketNumberError(
            "Enter the numeric ticket in the chronological register."
        )
    assert_series_can_issue(loan.series, as_of_date=loan.loan_date)
    number, _ = chronological_ticket_proposal(
        loan.series, day=loan.loan_date, number=number
    )
    reference = f"{sequence.prefix}{number:0{sequence.width}d}"
    reject_existing_source(loan.workspace_id, reference, existing_loan_id=loan.pk)
    return number, reference


def chronological_ticket_proposal(series, *, day=None, number=None):
    register = read_ticket_register(
        workspace_id=series.workspace_id, series_id=series.pk
    )
    if register.locked:
        raise TicketNumberError("This register is locked for new loans.")
    if number is None:
        number = (
            register.next_number()
            if day is None or day == register.today
            else register.first_number_for_date(day)
        )
    if day is not None:
        register.validate(number, day)
    return number, register.date_bounds(number)
