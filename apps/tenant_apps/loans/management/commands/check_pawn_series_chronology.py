"""Find existing loan-number and date conflicts without modifying source records."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.selectors.series_chronology import (
    inventory_series_chronology,
)


class Command(BaseCommand):
    help = "Read-only pawn numbering preflight for one Workspace."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", required=True, type=int)
        parser.add_argument("--summary-only", action="store_true")

    def handle(self, *args, **options):
        if connection.vendor != "postgresql" or connection.in_atomic_block:
            raise CommandError("Run on PostgreSQL outside an existing transaction.")
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            with command_workspace(
                options["workspace_id"], read_only=True
            ) as workspace:
                report = inventory_series_chronology(
                    workspace.pk, summary_only=options["summary_only"]
                )
        self.stdout.write(json.dumps(report, sort_keys=True))
