"""Routine reconciliation of authenticated receipts; no sending credentials needed."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.orgs.models import Company
from apps.platform_whatsapp.dispatch import reconcile_pending_receipts


class Command(BaseCommand):
    help = "Reconcile pending receipts for up to 100 deliveries in one explicit Workspace; never sends."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        try:
            rows = reconcile_pending_receipts(
                workspace_id=options["workspace_id"], limit=options["limit"]
            )
        except PermissionDenied, ValidationError, Company.DoesNotExist:
            raise CommandError(
                "Receipt reconciliation requires a restricted role, an existing Workspace and a limit from 1 to 100."
            ) from None
        for row in rows:
            suffix = "; provider conflict needs review" if row["conflict"] else ""
            self.stdout.write(f"Delivery {row['delivery_id']}: {row['status']}{suffix}")
        self.stdout.write(f"Reconciled {len(rows)} delivery(s).")
