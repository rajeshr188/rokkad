"""One exact administrator-reviewed service source; never creates or retries it."""

import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.platform_whatsapp.dispatch import _standalone, dispatch_one
from apps.platform_whatsapp.models import Delivery
from apps.tenancy.context import workspace_context


class Command(BaseCommand):
    help = "Make only the first attempt for one exact scoped, reviewed service notice."

    def add_arguments(self, parser):
        for name in ("workspace", "announcement", "delivery"):
            parser.add_argument("--" + name + "-id", type=int, required=True)

    def handle(self, *args, **options):
        if any(
            options[name + "_id"] <= 0
            for name in ("workspace", "announcement", "delivery")
        ):
            raise CommandError(
                "Positive Workspace, announcement and delivery IDs are required."
            )
        workspace_id, delivery_id = options["workspace_id"], options["delivery_id"]
        try:
            _standalone()
            with workspace_context(workspace_id):
                Delivery.objects.get(
                    pk=delivery_id,
                    workspace_id=workspace_id,
                    purpose=Delivery.Purpose.SERVICE,
                    capture_only=False,
                    announcement_target__announcement_id=options["announcement_id"],
                )
            status = dispatch_one(
                workspace_id=workspace_id,
                delivery_id=delivery_id,
                first_attempt_only=True,
            )
        except ValidationError, PermissionDenied, Delivery.DoesNotExist:
            raise CommandError(
                "Service dispatch unavailable; review the exact source and private readiness."
            ) from None
        self.stdout.write(json.dumps({"status": status, "first_attempt_only": True}))
