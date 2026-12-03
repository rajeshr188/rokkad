"""Capture comparable current lending terms before and after scope conversion."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.utils import timezone

from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.models import LoanLicense, LoanSeries, PawnLendingSettings
from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
)


def lending_defaults_inventory(workspace_id):
    licenses = LoanLicense.objects.filter(workspace_id=workspace_id, is_active=True)
    series = LoanSeries.objects.filter(
        workspace_id=workspace_id, is_active=True, license__in=licenses
    )
    scopes = [(None, None)]
    scopes.extend(
        (pk, None) for pk in licenses.order_by("pk").values_list("pk", flat=True)
    )
    scopes.extend(series.order_by("license_id", "pk").values_list("license_id", "pk"))
    current_scopes = set(
        PawnLendingSettings.objects.filter(workspace_id=workspace_id).values_list(
            "license_id", "series_id"
        )
    )
    rows = []
    for license_id, series_id in scopes:
        defaults = resolve_current_lending_defaults(
            workspace_id=workspace_id, license_id=license_id, series_id=series_id
        )
        rows.append(
            {
                "license_id": license_id,
                "series_id": series_id,
                "has_current_record": (license_id, series_id) in current_scopes,
                "local_values": defaults.local_values,
                "effective_values": defaults.values,
                "sources": defaults.sources,
            }
        )
    return rows


class Command(BaseCommand):
    help = "Report local and effective current lending defaults for one Workspace."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", required=True, type=int)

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
                day = timezone.localdate()
                report = {
                    "workspace_id": workspace.pk,
                    "as_of": day,
                    "scopes": lending_defaults_inventory(workspace.pk),
                }
                if timezone.localdate() != day:
                    raise CommandError("The local date changed. Run the check again.")
        self.stdout.write(json.dumps(report, cls=DjangoJSONEncoder, sort_keys=True))
