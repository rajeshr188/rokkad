from django.core.management.base import BaseCommand

from helpers.phone_sms_worker import run_phone_sms


class Command(BaseCommand):
    help = "Process requested phone-confirmation SMS once in one explicit scope."

    def add_arguments(self, parser):
        parser.add_argument("--operator-id", type=int, required=True)
        scope = parser.add_mutually_exclusive_group(required=True)
        scope.add_argument("--account-id", type=int)
        scope.add_argument("--workspace-id", type=int)
        parser.add_argument("--limit", type=int, default=1)

    def handle(self, *args, **options):
        summary = run_phone_sms(
            operator_id=options["operator_id"],
            account_id=options["account_id"],
            workspace_id=options["workspace_id"],
            limit=options["limit"],
        )
        self.stdout.write(str(summary))
