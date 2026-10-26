"""Explicit-Workspace subscription source/first-attempt worker."""

import json

from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.orgs.models import Company
from apps.platform_whatsapp.models import Delivery
from apps.platform_whatsapp.subscription_queue import process_subscription_queue


class Command(BaseCommand):
    help = (
        "Queue at most one current trial reminder and process bounded subscription "
        "first attempts for one named Workspace. No historical backfill or retries."
    )

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--limit", type=int, default=10)

    def handle(self, *args, **options):
        try:
            report = process_subscription_queue(
                workspace_id=options["workspace_id"], limit=options["limit"]
            )
        except (
            PermissionDenied,
            ValidationError,
            Company.DoesNotExist,
            Delivery.DoesNotExist,
        ):
            raise CommandError(
                "Subscription queue unavailable; review runtime, consent, source, "
                "templates and dated rollout controls."
            ) from None
        self.stdout.write(json.dumps(report))
