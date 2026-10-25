"""Bounded first attempts for explicitly requested owner setup guidance."""

from datetime import datetime

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.orgs.models import Company
from apps.platform_whatsapp.configuration import transport_blockers
from apps.platform_whatsapp.controls import pilot
from apps.platform_whatsapp.dispatch import _standalone, dispatch_one
from apps.platform_whatsapp.models import Delivery
from apps.tenancy.context import workspace_context


class Command(BaseCommand):
    help = (
        "Process only fresh, unattempted setup requests for one named pilot Workspace. "
        "No source creation, captured-history promotion or automatic retry."
    )

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--limit", type=int, default=1)

    def handle(self, *args, **options):
        workspace_id, limit = options["workspace_id"], options["limit"]
        if workspace_id <= 0 or not 1 <= limit <= 100:
            raise CommandError(
                "A positive Workspace ID and limit from 1 to 100 are required."
            )
        try:
            _standalone()
            if transport_blockers():
                raise ValidationError("dispatch_unavailable")
            policy = pilot()
            workspace = Company.all_objects.get(pk=workspace_id)
            if (
                "setup" not in policy["purposes"]
                or {
                    "workspace_id": workspace_id,
                    "owner_id": workspace.owner_id,
                }
                not in policy["cohort"]
            ):
                raise ValidationError("outside_named_pilot")
            with workspace_context(workspace_id):
                ids = list(
                    Delivery.objects.filter(
                        workspace_id=workspace_id,
                        purpose=Delivery.Purpose.SETUP,
                        owner_id=workspace.owner_id,
                        capture_only=False,
                        redacted_at__isnull=True,
                        source_recorded_at__gte=datetime.fromisoformat(
                            policy["starts_at"]
                        ),
                        expires_at__gt=timezone.now(),
                        attempts__isnull=True,
                    )
                    .order_by("created_at", "pk")
                    .values_list("pk", flat=True)[:limit]
                )
            for delivery_id in ids:
                status = dispatch_one(
                    workspace_id=workspace_id,
                    delivery_id=delivery_id,
                    first_attempt_only=True,
                )
                self.stdout.write(f"Setup request {delivery_id}: {status}")
            self.stdout.write(f"Reviewed {len(ids)} setup request(s).")
        except (
            ValidationError,
            PermissionDenied,
            Company.DoesNotExist,
            Delivery.DoesNotExist,
        ):
            raise CommandError(
                "Setup queue unavailable; review current consent, cohort, window and private dispatch controls."
            ) from None
