"""Fictional release bindings with mocked Docker and provider calls."""

from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
from types import ModuleType, SimpleNamespace
from tempfile import TemporaryDirectory
import subprocess
import sys
from unittest.mock import MagicMock, patch

from scripts import whatsapp_sender as sender


def live(value):
    return {
        "State": {"Running": True},
        "Image": value["image"],
        "Config": {
            "Env": [
                "PLATFORM_WHATSAPP_DISPATCH_ENABLED=false",
                "PLATFORM_WHATSAPP_PILOT=" + json.dumps(value["policy"]),
                "DB_USER=fictional_restricted",
                "DB_PASSWORD=fictional-db-only",
            ]
        },
    }


class SenderChecks:
    """Run the same host and provider safeguards against each real entry point."""

    source = None

    def binding(self):
        drafts = json.loads(self.drafts.read_text(encoding="utf-8"))
        return {
            "image": "sha256:" + "a" * 64,
            "web_container": "fictional-web",
            "network": "fictional-network",
            "sender_fingerprint": "b" * 64,
            "policy": {
                "starts_at": "2026-10-27T09:00:00+05:30",
                "ends_at": "2026-10-29T18:00:00+05:30",
                "purposes": list(self.purposes),
                "cohort": [{"workspace_id": 901, "owner_id": 902}],
            },
            "templates": {
                row["purpose"]: {
                    "id": str(100 + i),
                    "name": row["submission"]["name"],
                    "language": "en",
                    "revision": drafts["revision"],
                    "approved": True,
                    "body": row["submission"]["components"][0]["text"],
                }
                for i, row in enumerate(drafts["templates"])
            },
        }

    def test_exact_ist_window_has_no_catch_up(self):
        policy = self.binding()["policy"]
        for instant, expected in (
            ("2026-10-26T10:00:00+05:30", False),
            ("2026-10-27T08:59:59+05:30", False),
            ("2026-10-27T09:00:00+05:30", True),
            ("2026-10-28T18:00:00+05:30", False),
            ("2026-10-29T17:59:59+05:30", True),
            ("2026-10-29T18:00:00+05:30", False),
            ("2026-10-30T10:00:00+05:30", False),
        ):
            with self.subTest(instant=instant):
                self.assertEqual(
                    sender.window_open(policy, datetime.fromisoformat(instant)),
                    expected,
                )

    def test_changed_runtime_policy_or_token_in_web_is_rejected(self):
        value = self.binding()
        self.assertEqual(
            sender.runtime_environment(value, live(value))["DB_USER"],
            "fictional_restricted",
        )
        for change in ("image", "running", "token", "dispatch", "policy", "newline"):
            state = live(value)
            env = state["Config"]["Env"]
            if change == "image":
                state["Image"] = "sha256:" + "c" * 64
            elif change == "running":
                state["State"]["Running"] = False
            elif change == "token":
                env.append("PLATFORM_WHATSAPP_ACCESS_TOKEN=fictional-token")
            elif change == "dispatch":
                env[0] = "PLATFORM_WHATSAPP_DISPATCH_ENABLED=true"
            elif change == "policy":
                env[1] = "PLATFORM_WHATSAPP_PILOT={}"
            else:
                env.append("UNSAFE=one\ntwo")
            with self.subTest(change=change), self.assertRaises(ValueError):
                sender.runtime_environment(value, state)

    def test_host_passes_token_only_on_stdin_and_removes_private_envfile(self):
        self.run_host(check=True)

    def test_failed_dispatch_cleans_up_without_retry_or_private_output(self):
        self.run_host(check=False, fail=True)

    def run_host(self, *, check, fail=False):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            value = self.binding()
            binding_path = folder / "binding.json"
            binding_path.write_text(json.dumps(value))
            (folder / "sender-token").write_text("fictional-private-sender-token")
            original_open = Path.open
            observed = {}

            def open_path(path, *args, **kwargs):
                if path == Path(f"/run/lock/rokkad-whatsapp-{self.name}.lock"):
                    path = folder / "sender.lock"
                return original_open(path, *args, **kwargs)

            def run(command, **kwargs):
                self.assertNotIn("fictional-private-sender-token", " ".join(command))
                envfile = Path(command[command.index("--env-file") + 1])
                observed["envfile"] = envfile
                self.assertNotIn("fictional-private-sender-token", envfile.read_text())
                self.assertNotIn("PLATFORM_WHATSAPP_ACCESS_TOKEN", envfile.read_text())
                packet = json.loads(kwargs["input"])
                self.assertEqual(packet["token"], "fictional-private-sender-token")
                self.assertIs(packet["check"], check)
                if self.source is None:
                    self.assertNotIn("source", packet)
                elif not check:
                    self.assertEqual(packet["source"], self.source)
                self.assertEqual(command[-1], self.worker.CHILD)
                self.assertEqual(
                    command[command.index("--name") + 1],
                    f"rokkad-whatsapp-{self.name}-worker",
                )
                self.assertEqual(kwargs["timeout"], 240)
                self.assertTrue(kwargs["capture_output"])
                self.assertIn("--pull=never", command)
                self.assertIn("--read-only", command)
                self.assertEqual(
                    command[command.index("--entrypoint") + 2], value["image"]
                )
                return SimpleNamespace(
                    returncode=int(fail),
                    stdout="private child detail\n"
                    + json.dumps(self.foreign_report)
                    + '\n{"readiness_passed": true, "check_only": true}\n',
                )

            fcntl = SimpleNamespace(flock=MagicMock(), LOCK_EX=1, LOCK_NB=2)
            output = StringIO()
            argv = ["worker", "--binding", str(binding_path)]
            if check:
                argv.append("--check")
            elif self.source:
                for key, item in self.source.items():
                    argv.extend(["--" + key.replace("_", "-"), str(item)])
            with (
                patch.dict("sys.modules", {"fcntl": fcntl}),
                patch("sys.argv", argv),
                patch.object(sender, "window_open", return_value=True) as window,
                patch.dict("os.environ", {"CREDENTIALS_DIRECTORY": directory}),
                patch.object(Path, "open", open_path),
                patch.object(
                    sender.subprocess,
                    "check_output",
                    return_value=json.dumps([live(value)]),
                ),
                patch.object(sender.subprocess, "run", side_effect=run) as docker_run,
                redirect_stdout(output),
            ):
                if fail:
                    with self.assertRaises(RuntimeError):
                        self.worker.main()
                else:
                    self.worker.main()
            docker_run.assert_called_once()
            fcntl.flock.assert_called_once()
            self.assertFalse(observed["envfile"].exists())
            if fail:
                window.assert_called_once()
                self.assertEqual(output.getvalue(), "")
                return
            window.assert_not_called()
            self.assertEqual(
                json.loads(output.getvalue()),
                {"readiness_passed": True, "check_only": True},
            )

    def run_child(self, *, check=True, mutate=None, value=None):
        value = value if value is not None else self.binding()
        settings = SimpleNamespace(
            PLATFORM_WHATSAPP_INTENTS_ENABLED=True,
            PLATFORM_WHATSAPP_ACCESS_TOKEN="fictional-token",
            PLATFORM_WHATSAPP_API_VERSION="v99.0",
            PLATFORM_WHATSAPP_PHONE_ID="1",
            PLATFORM_WHATSAPP_WABA_ID="2",
        )
        commands = MagicMock()
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value.fetchone.return_value = (
            False,
            False,
        )
        company = MagicMock()
        company.all_objects.get.return_value.owner_id = 902
        session = MagicMock()
        templates = list(value["templates"].values())
        data = [
            {"health_status": {"can_send_message": "AVAILABLE", "entities": []}}
        ] + [
            {
                "data": [
                    {
                        "id": row["id"],
                        "name": row["name"],
                        "language": "en",
                        "status": "APPROVED",
                        "category": "UTILITY",
                        "components": [{"type": "BODY", "text": row["body"]}],
                    }
                ]
            }
            for row in templates
        ]
        if mutate:
            mutate(data, connection, company)
        responses = []
        for row in data:
            response = MagicMock(status_code=200)
            response.json.return_value = row
            responses.append(response)
        session.get.side_effect = responses

        def module(name, **attributes):
            result = ModuleType(name)
            result.__dict__.update(attributes)
            return result

        modules = {
            "django": module("django", setup=MagicMock()),
            "django.conf": module("django.conf", settings=settings),
            "django.core.management": module(
                "django.core.management", call_command=commands
            ),
            "django.db": module("django.db", connection=connection),
            "apps.orgs.models": module("apps.orgs.models", Company=company),
            "apps.platform_whatsapp.configuration": module(
                "apps.platform_whatsapp.configuration",
                configuration_fingerprint=lambda: value["sender_fingerprint"],
                transport_blockers=lambda: [],
                template_mapping=lambda purpose, revision: {
                    key: value["templates"][purpose][key]
                    for key in ("name", "language", "revision", "approved")
                },
            ),
            "apps.platform_whatsapp.controls": module(
                "apps.platform_whatsapp.controls", pilot=lambda **kw: value["policy"]
            ),
            "apps.platform_whatsapp.intents": module(
                "apps.platform_whatsapp.intents",
                TEMPLATE_REVISION="rokkad-owner-source-preview-1",
            ),
            "requests": module("requests", Session=MagicMock()),
        }
        modules["requests"].Session.return_value.__enter__.return_value = session
        packet = {"binding": value, "check": check, "token": "fictional-token"}
        if self.source is not None:
            packet["source"] = self.source
        with (
            patch.dict("sys.modules", modules),
            patch("sys.stdin", StringIO(json.dumps(packet))),
            patch.dict("os.environ", {}, clear=False),
            redirect_stdout(StringIO()),
        ):
            try:
                exec(self.worker.CHILD, {})
            except RuntimeError:
                commands.assert_not_called()
                raise
        session.post.assert_not_called()
        return commands, session

    def test_check_mode_only_reads_provider_and_never_invokes_worker(self):
        commands, session = self.run_child()
        commands.assert_not_called()
        self.assertEqual(session.get.call_count, 1 + len(self.purposes))
        for call in session.get.call_args_list:
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertEqual(call.kwargs["timeout"], (5, 20))

    def test_changed_provider_template_or_owner_stops_before_worker(self):
        for key, changed in (
            ("category", "MARKETING"),
            ("status", "PENDING"),
            ("id", "999"),
            ("language", "ta"),
        ):

            def mutate(data, connection, company):
                data[1]["data"][0][key] = changed

            with self.subTest(key=key), self.assertRaises(RuntimeError):
                self.run_child(check=False, mutate=mutate)

        def changed_body(data, connection, company):
            data[1]["data"][0]["components"][0]["text"] = "Changed"

        with self.assertRaises(RuntimeError):
            self.run_child(check=False, mutate=changed_body)

        def owner(data, connection, company):
            company.all_objects.get.return_value.owner_id = 999

        with self.assertRaises(RuntimeError):
            self.run_child(check=False, mutate=owner)

        def role(data, connection, company):
            connection.cursor.return_value.__enter__.return_value.fetchone.return_value = (
                False,
                True,
            )

        with self.assertRaises(RuntimeError):
            self.run_child(check=False, mutate=role)

    def test_direct_script_accepts_help_outside_repository(self):
        with TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, self.worker.__file__, "--help"],
                cwd=directory,
                capture_output=True,
                text=True,
                check=True,
                timeout=15,
            )
        self.assertIn("--binding", result.stdout)
        self.assertIn("--check", result.stdout)
        self.assertEqual("--delivery-id" in result.stdout, self.source is not None)

    def test_cli_withholds_private_errors_and_never_retries(self):
        failure = MagicMock(side_effect=RuntimeError("fictional-private-detail"))
        with (
            redirect_stdout(StringIO()) as output,
            self.assertRaises(SystemExit) as stopped,
        ):
            sender.run_cli(failure)
        failure.assert_called_once_with()
        self.assertEqual(stopped.exception.code, 1)
        self.assertEqual(
            json.loads(output.getvalue()),
            {
                "sender_completed": False,
                "automatic_attempt_retry": False,
                "diagnostics_withheld": True,
            },
        )
