"""Exercise both command entry points without restoring any real files."""

import hashlib
import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from apps.orgs.models import Company
from apps.tenant_apps.loans.services import khata_recovery, pawn_recovery


class NativeRecoveryCommandTests(SimpleTestCase):
    commands = (("pawn_recovery", pawn_recovery), ("khata_recovery", khata_recovery))

    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.workspace = Company(slug="example")
        self.actor = get_user_model()(pk=17)
        self.enterContext(
            patch.object(Company.objects, "get", return_value=self.workspace)
        )
        self.enterContext(
            patch.object(get_user_model().objects, "get", return_value=self.actor)
        )

    def invoke(self, name, mode, *flags):
        output = StringIO()
        call_command(
            name,
            mode,
            "--workspace",
            self.workspace.slug,
            "--actor",
            str(self.actor.pk),
            "--file",
            str(self.directory / name),
            *flags,
            stdout=output,
        )
        return json.loads(output.getvalue())

    def test_export_uses_matching_service_and_never_overwrites(self):
        for name, service in self.commands:
            data = name.encode()
            with (
                self.subTest(name=name),
                patch.object(service, "export_archive", return_value=data) as export,
            ):
                with self.assertRaisesRegex(CommandError, "only to restore"):
                    self.invoke(name, "export", "--commit")
                export.assert_not_called()
                result = self.invoke(name, "export")
                export.assert_called_once_with(
                    workspace=self.workspace, actor=self.actor
                )
                self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(result["bytes"], len(data))
                export.return_value = b"replacement"
                with self.assertRaises(CommandError):
                    self.invoke(name, "export")
                self.assertEqual((self.directory / name).read_bytes(), data)

    def test_restore_refuses_runtime_settings(self):
        for name, service in self.commands:
            with (
                self.subTest(name=name),
                patch.object(service, "restore_archive") as restore,
            ):
                with self.assertRaisesRegex(CommandError, "migration"):
                    self.invoke(name, "restore")
                restore.assert_not_called()

    @override_settings(SETTINGS_MODULE="django_project.settings.migration")
    def test_restore_checks_limit_and_confirmation_before_calling_service(self):
        for name, service in self.commands:
            with (
                self.subTest(name=name),
                patch.object(service, "restore_archive") as restore,
            ):
                (self.directory / name).write_bytes(b"fixture")
                for flags in (
                    ("--commit",),
                    ("--commit", "--confirm-workspace", "other"),
                ):
                    with self.assertRaisesRegex(CommandError, "confirm-workspace"):
                        self.invoke(name, "restore", *flags)
                with (
                    patch.object(service, "MAX_BYTES", 6),
                    self.assertRaisesRegex(CommandError, "size"),
                ):
                    self.invoke(name, "restore")
                restore.assert_not_called()

    @override_settings(SETTINGS_MODULE="django_project.settings.migration")
    def test_restore_defaults_to_preview_and_forwards_independent_checksum(self):
        for name, service in self.commands:
            data = name.encode()
            (self.directory / name).write_bytes(data)
            for commit in (False, True):
                flags = (
                    ("--commit", "--confirm-workspace", self.workspace.slug)
                    if commit
                    else ()
                )
                with (
                    self.subTest(name=name, commit=commit),
                    patch.object(
                        service, "restore_archive", return_value={"committed": commit}
                    ) as restore,
                ):
                    result = self.invoke(name, "restore", "--sha256", "a" * 64, *flags)
                    self.assertEqual(result, {"committed": commit})
                    restore.assert_called_once_with(
                        workspace=self.workspace,
                        actor=self.actor,
                        content=data,
                        expected_sha256="a" * 64,
                        commit=commit,
                    )
