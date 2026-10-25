"""Developer-only session probe; no customer input, DB writes or verification."""

import getpass
import warnings

from django.core.management.base import BaseCommand, CommandError

from apps.tenant_apps.party.services.surepass_sandbox import (
    SurepassSandboxClient,
    SurepassSandboxError,
)


class Command(BaseCommand):
    help = (
        "Create a no-PII Surepass sandbox session and check status without opening it."
    )
    requires_system_checks = []
    requires_migrations_checks = False

    def handle(self, *args, **options):
        try:
            # No argv/env/file token: keep this attended probe out of shell history
            # and the OneDrive checkout. Refuse terminals that cannot hide input.
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                token = getpass.getpass("Surepass sandbox bearer token (hidden): ")
            client = SurepassSandboxClient(token)
            session = client.initialize()
            self.stdout.write(
                f"Sandbox session initialized; expiry {session.expires_in} seconds."
            )
            status = client.status(session.client_id)
            self.stdout.write(f"Sandbox session status: {status}.")
            self.stdout.write(
                "No identity data retrieved or customer verification saved."
            )
        except getpass.GetPassWarning, EOFError:
            raise CommandError(
                "Run this probe in an attended terminal with hidden input."
            ) from None
        except SurepassSandboxError as exc:
            raise CommandError(str(exc)) from None
