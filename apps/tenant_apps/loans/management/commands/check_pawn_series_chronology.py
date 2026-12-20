"""Find existing loan-number and date conflicts without modifying source records."""

import json
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction

from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.models import LoanSeries
from apps.tenant_apps.loans.services.chronological_issuance import (
    assert_ticket_reference_available,
)
from apps.tenant_apps.loans.selectors.series_chronology import (
    inventory_series_chronology,
    read_ticket_register,
)


class Command(BaseCommand):
    help = "Read-only pawn numbering preflight for one Workspace."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", required=True, type=int)
        parser.add_argument("--summary-only", action="store_true")
        parser.add_argument(
            "--by-series", action="store_true", help="Summarize counts by register."
        )
        parser.add_argument("--series-id", type=int)
        parser.add_argument("--number", type=int)
        parser.add_argument("--issue-date", type=date.fromisoformat)

    def handle(self, *args, **options):
        if connection.vendor != "postgresql" or connection.in_atomic_block:
            raise CommandError("Run on PostgreSQL outside an existing transaction.")
        series_id = options["series_id"]
        number, day = options["number"], options["issue_date"]
        if (number is not None or day is not None) and series_id is None:
            raise CommandError("Supply --series-id to check a number or date.")
        if options["summary_only"] and series_id is not None:
            raise CommandError("--summary-only cannot be combined with --series-id.")
        if options["by_series"] and series_id is not None:
            raise CommandError("--by-series cannot be combined with --series-id.")
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            with command_workspace(
                options["workspace_id"], read_only=True
            ) as workspace:
                if series_id is None:
                    report = inventory_series_chronology(
                        workspace.pk,
                        summary_only=options["summary_only"] or options["by_series"],
                        by_series=options["by_series"],
                    )
                else:
                    try:
                        register = read_ticket_register(
                            workspace_id=workspace.pk, series_id=series_id
                        )
                        report = register.availability()
                        if number is not None or day is not None:
                            if register.locked:
                                raise TicketNumberError(
                                    "This register is locked for new loans."
                                )
                            if number is None:
                                number = register.first_number_for_date(day)
                            bounds = register.date_bounds(number)
                            if day is not None:
                                register.validate(number, day)
                            series = LoanSeries.objects.get(
                                pk=series_id, workspace_id=workspace.pk
                            )
                            assert_ticket_reference_available(series, number)
                            report.update(
                                number=number,
                                earliest_issue_date=bounds.earliest,
                                latest_issue_date=bounds.latest,
                                suggested_issue_date=day or bounds.latest,
                            )
                    except TicketNumberError as exc:
                        raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(report, cls=DjangoJSONEncoder, sort_keys=True))
