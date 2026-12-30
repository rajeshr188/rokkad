"""Exercise the Windows launcher without starting PostgreSQL or a web server."""

from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import local_lab


class LocalLabTests(TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.lab = self.home / "Rokkad" / "development16"
        self.lab.mkdir(parents=True)
        (self.lab / "pgpass.local").write_text("fixture")
        self.enterContext(chdir(self.home))
        self.enterContext(redirect_stdout(StringIO()))
        self.errors = self.enterContext(redirect_stderr(StringIO()))
        self.connect = self.enterContext(patch.object(local_lab.psycopg2, "connect"))
        self.cursor = (
            self.connect.return_value.cursor.return_value.__enter__.return_value
        )
        self.connect.return_value.server_version = 160001
        self.run = self.enterContext(patch.object(local_lab.subprocess, "run"))

    def launch(self, checkout, action, *, cluster="pg", locked=True, names=()):
        root = self.home / checkout
        root.mkdir(exist_ok=True)
        self.cursor.fetchone.side_effect = [(str(self.lab / cluster),), (locked,)]
        self.cursor.__iter__.return_value = [(name,) for name in names]
        overrides = {
            "LOCALAPPDATA": str(self.home),
            "DB_HOST": "remote.invalid",
            "DB_MIGRATION_NAME": "shared",
            "PGSERVICE": "inherited",
            "DJANGO_SETTINGS_MODULE": "django_project.settings.prod",
            "PLATFORM_EMAIL_ENABLED": "True",
            "PLATFORM_WHATSAPP_DISPATCH_ENABLED": "True",
            "BILLING_PROVIDER_MODE": "live",
        }
        with (
            patch.dict(os.environ, overrides),
            patch.object(local_lab, "ROOT", root),
            patch.object(sys, "argv", ["local_lab.py", action]),
        ):
            self.run.reset_mock()
            local_lab.main()
        return self.run.call_args.kwargs["env"]

    def test_two_checkouts_separate_targets_and_ignore_inherited_settings(self):
        first = self.launch("one", "prepare")
        second = self.launch("two", "prepare")
        for key in ("DB_NAME", "DB_RUNTIME_USER", "TEMP", "SECRET_KEY"):
            self.assertNotEqual(first[key], second[key])
        self.assertEqual(first["DB_USER"], "m0_owner")
        self.assertEqual(first["DB_NAME"], first["DB_MIGRATION_NAME"])
        web = self.launch("one", "serve", names=[first["DB_NAME"]])
        self.assertEqual(web["DB_NAME"], first["DB_NAME"])
        self.assertEqual(web["DB_USER"], first["DB_RUNTIME_USER"])
        self.assertEqual(web["DB_HOST"], "127.0.0.1")
        self.assertEqual(web["DB_PORT"], "56485")
        self.assertEqual(web["DJANGO_SETTINGS_MODULE"], "django_project.settings.base")
        self.assertIn("127.0.0.1:8500", self.run.call_args.args[0])
        for key in (
            "PGSERVICE",
            "PLATFORM_EMAIL_ENABLED",
            "PLATFORM_WHATSAPP_DISPATCH_ENABLED",
            "BILLING_PROVIDER_MODE",
        ):
            self.assertNotIn(key, web)

    def test_existing_test_database_is_preserved(self):
        name = self.launch("one", "prepare")["DB_NAME"]
        with self.assertRaises(SystemExit):
            self.launch("one", "test", names=[name, "test_" + name])
        self.assertIn("Existing test database", self.errors.getvalue())
        self.run.assert_not_called()

    def test_wrong_cluster_or_busy_checkout_stops_before_provisioning(self):
        for options in ({"cluster": "other"}, {"locked": False}):
            with self.subTest(options=options), self.assertRaises(SystemExit):
                self.launch("one", "prepare", **options)
            self.run.assert_not_called()

    def test_local_env_and_redirected_storage_stop_before_connecting(self):
        (self.home / "legacy").mkdir()
        (self.home / "legacy" / ".env").touch()
        with self.assertRaises(SystemExit):
            self.launch("legacy", "prepare")
        for folder in ("media", "staticfiles"):
            with (
                self.subTest(folder=folder),
                patch.object(Path, "is_junction", lambda path: path.name == folder),
                self.assertRaises(SystemExit),
            ):
                self.launch("one", "prepare")
        self.connect.assert_not_called()
