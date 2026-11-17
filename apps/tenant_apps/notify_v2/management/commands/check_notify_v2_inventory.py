"""Emit a consistent, privacy-bounded, read-only Notify v2 inventory."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.notify_v2.inventory import notify_v2_inventory


class Command(BaseCommand):
    help = "Aggregate-only Notify v2 inventory; no recipient, content, payload or provider identity."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", required=True, type=int)

    def handle(self, *args, **options):
        workspace_id = options["workspace_id"]
        if (
            not isinstance(workspace_id, int)
            or isinstance(workspace_id, bool)
            or workspace_id <= 0
        ):
            raise CommandError("--workspace-id must be a positive integer.")
        if connection.vendor != "postgresql" or connection.in_atomic_block:
            raise CommandError(
                "Run this operator command on PostgreSQL outside an existing transaction."
            )
        if current_workspace_id() not in (None, workspace_id):
            raise CommandError("The requested Workspace conflicts with the active context.")

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            try:
                workspace = Company.all_objects.exclude(schema_name="public").get(
                    pk=workspace_id
                )
            except Company.DoesNotExist as exc:
                raise CommandError("Workspace not found.") from exc
            with workspace_context(workspace.pk):
                report = notify_v2_inventory()

        self.stdout.write(
            json.dumps(report, cls=DjangoJSONEncoder, sort_keys=True)
        )
