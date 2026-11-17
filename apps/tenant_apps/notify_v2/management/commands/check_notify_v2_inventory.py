"""Emit a consistent, privacy-bounded, read-only Notify v2 inventory."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connection, transaction

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.notify_v2.inventory import (
    merge_notify_v2_inventories,
    notify_v2_inventory,
)


class Command(BaseCommand):
    help = "Aggregate-only Notify v2 inventory; no recipient, content, payload or provider identity."

    def add_arguments(self, parser):
        scope = parser.add_mutually_exclusive_group(required=True)
        scope.add_argument("--workspace-id", type=int)
        scope.add_argument(
            "--all-workspaces",
            action="store_true",
            help="Merge every non-public Workspace into one output; emit no Workspace identity.",
        )

    def handle(self, *args, **options):
        workspace_id = options.get("workspace_id")
        all_workspaces = options.get("all_workspaces", False)
        if workspace_id is not None and (
            not isinstance(workspace_id, int)
            or isinstance(workspace_id, bool)
            or workspace_id <= 0
        ):
            raise CommandError("--workspace-id must be a positive integer.")
        if connection.vendor != "postgresql" or connection.in_atomic_block:
            raise CommandError(
                "Run this operator command on PostgreSQL outside an existing transaction."
            )
        if current_workspace_id() is not None:
            raise CommandError(
                "The requested Workspace conflicts with the active context."
            )

        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            workspaces = Company.all_objects.exclude(schema_name="public")
            if all_workspaces:
                reports = []
                for selected_id in workspaces.order_by("pk").values_list(
                    "pk", flat=True
                ):
                    with workspace_context(selected_id):
                        reports.append(notify_v2_inventory())
                report = merge_notify_v2_inventories(reports)
            else:
                try:
                    selected_id = workspaces.values_list("pk", flat=True).get(
                        pk=workspace_id
                    )
                except Company.DoesNotExist as exc:
                    raise CommandError("Workspace not found.") from exc
                with workspace_context(selected_id):
                    report = notify_v2_inventory()

        self.stdout.write(json.dumps(report, cls=DjangoJSONEncoder, sort_keys=True))
