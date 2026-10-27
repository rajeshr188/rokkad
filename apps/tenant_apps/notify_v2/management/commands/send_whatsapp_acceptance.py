from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.tenant_apps.notify_v2.services.whatsapp_acceptance import send_acceptance


class Command(BaseCommand):
    help = "Make one explicitly activated Workspace WhatsApp connection-test attempt. Never retries."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, required=True)
        parser.add_argument("--run-id", required=True)
        parser.add_argument("--send", action="store_true")

    def handle(self, *args, **options):
        if not options["send"]:
            raise CommandError(
                "No send requested. Review and activate this exact test before using --send."
            )
        try:
            result = send_acceptance(
                workspace_id=options["workspace_id"], run_id=options["run_id"]
            )
        except (ValidationError, PermissionDenied) as exc:
            raise CommandError(
                "; ".join(getattr(exc, "messages", [str(exc)]))
            ) from None
        self.stdout.write(
            f"outcome={result.outcome}; delivery requires an authenticated callback"
        )
