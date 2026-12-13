"""Capture comparable current lending terms before and after scope conversion."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from apps.tenant_apps.loans.management.workspace import command_workspace
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnLendingSettings,
    PawnLoanEconomicPolicy,
    PawnMetalInterestRatePolicy,
)
from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
)


def lending_defaults_inventory(workspace_id):
    licenses = LoanLicense.objects.filter(workspace_id=workspace_id, is_active=True)
    series = LoanSeries.objects.filter(
        workspace_id=workspace_id, is_active=True, license__in=licenses
    )
    scopes = [(None, None)]
    licence_expiries = dict(licenses.order_by("pk").values_list("pk", "expires_on"))
    scopes.extend((pk, None) for pk in licence_expiries)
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
        source_scopes = {"Workspace": (None, None)}
        if license_id is not None:
            source_scopes["Licence"] = (license_id, None)
        if series_id is not None:
            source_scopes["Register"] = (license_id, series_id)
        rows.append(
            {
                "license_id": license_id,
                "series_id": series_id,
                "licence_expires_on": licence_expiries.get(license_id),
                "has_current_record": (license_id, series_id) in current_scopes,
                "local_values": defaults.local_values,
                "effective_values": defaults.values,
                "sources": defaults.sources,
                "dated_lookup_scopes": [
                    source
                    for source, scope in source_scopes.items()
                    if scope not in current_scopes
                ],
                "dated_fallback_fields": sorted(
                    field
                    for field, source in defaults.sources.items()
                    if source_scopes[source] not in current_scopes
                ),
            }
        )
    return rows


def scheduled_dated_changes(workspace_id, day, scopes):
    active_scopes = {
        (row["license_id"], row["series_id"]): row["has_current_record"]
        for row in scopes
    }
    changes = []
    for kind, model in (
        ("calculation_policy", PawnLoanEconomicPolicy),
        ("metal_rate", PawnMetalInterestRatePolicy),
    ):
        rows = (
            model.objects.filter(workspace_id=workspace_id, is_active=True)
            .filter(Q(effective_from__gt=day) | Q(effective_until__gte=day))
            .order_by("effective_from", "pk")
            .values(
                "id", "license_id", "series_id", "effective_from", "effective_until"
            )
        )
        changes.extend(
            {
                "kind": kind,
                **row,
                "masked_by_current_settings": active_scopes[
                    row["license_id"], row["series_id"]
                ],
            }
            for row in rows
            if (row["license_id"], row["series_id"]) in active_scopes
        )
    return changes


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
                scopes = lending_defaults_inventory(workspace.pk)
                report = {
                    "workspace_id": workspace.pk,
                    "as_of": day,
                    "scopes": scopes,
                    "scheduled_dated_changes": scheduled_dated_changes(
                        workspace.pk, day, scopes
                    ),
                }
                if timezone.localdate() != day:
                    raise CommandError("The local date changed. Run the check again.")
        self.stdout.write(json.dumps(report, cls=DjangoJSONEncoder, sort_keys=True))
