"""Fictional release bindings and provider readiness; never starts Docker or IO."""

from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
from types import ModuleType, SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from scripts import run_whatsapp_subscription_worker as worker

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "deploy/whatsapp/subscription-templates.json"


def binding():
    drafts = json.loads(DRAFTS.read_text(encoding="utf-8"))
    return {
        "image": "sha256:" + "a" * 64,
        "web_container": "fictional-web",
        "network": "fictional-network",
        "sender_fingerprint": "b" * 64,
        "policy": {
            "starts_at": "2026-10-27T09:00:00+05:30",
            "ends_at": "2026-10-29T18:00:00+05:30",
            "purposes": ["trial", "paid", "ending"],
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


class SubscriptionWrapperTests(unittest.TestCase):
    def test_provider_review_file_matches_native_parameter_order(self):
        drafts = json.loads(DRAFTS.read_text(encoding="utf-8"))
        all_approved = all(row["approved"] for row in drafts["templates"])
        self.assertEqual(
            drafts["status"],
            (
                "provider-approved-not-activated"
                if all_approved
                else "provider-review-pending"
            ),
        )
        self.assertEqual(
            {row["purpose"] for row in drafts["templates"]}, {"trial", "paid", "ending"}
        )
        for row in drafts["templates"]:
            self.assertIn(row["provider_status"], {"APPROVED", "PENDING"})
            self.assertEqual(row["approved"], row["provider_status"] == "APPROVED")
            self.assertTrue(row["provider_id"].isdigit())
            body = row["submission"]["components"][0]
            self.assertEqual(row["submission"]["category"], "UTILITY")
            self.assertEqual(len(body["example"]["body_text"][0]), 3)
            self.assertTrue(
                all(body["text"].count("{{" + str(i) + "}}") == 1 for i in (1, 2, 3))
            )
            self.assertIn("Reply STOP", body["text"])

    def test_binding_requires_image_digest_subscription_scope_and_real_approval(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            good = binding()
            path.write_text(json.dumps(good))
            self.assertEqual(worker.read_binding(path), good)
            for changed in (
                {"image": "rokkad:latest"},
                {"policy": {**good["policy"], "purposes": ["setup"]}},
                {"policy": {**good["policy"], "purposes": ["trial", "service"]}},
                {"network": "../network"},
            ):
                path.write_text(json.dumps({**good, **changed}))
                with self.assertRaises(ValueError):
                    worker.read_binding(path)
            good["templates"]["trial"]["approved"] = False
            path.write_text(json.dumps(good))
            with self.assertRaises(ValueError):
                worker.read_binding(path)

    def test_exact_ist_window_has_no_catch_up(self):
        policy = binding()["policy"]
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
                    worker.window_open(policy, datetime.fromisoformat(instant)),
                    expected,
                )

    def test_changed_runtime_policy_or_token_in_web_is_rejected(self):
        value = binding()
        self.assertEqual(
            worker.runtime_environment(value, live(value))["DB_USER"],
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
                worker.runtime_environment(value, state)

    def test_host_passes_token_only_on_stdin_and_removes_private_envfile(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            value = binding()
            binding_path = folder / "binding.json"
            binding_path.write_text(json.dumps(value))
            (folder / "sender-token").write_text("fictional-private-sender-token")
            original_open = Path.open
            observed = {}

            def open_path(path, *args, **kwargs):
                if path == Path("/run/lock/rokkad-whatsapp-subscription.lock"):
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
                self.assertTrue(packet["check"])
                self.assertIn("--pull=never", command)
                self.assertIn("--read-only", command)
                self.assertEqual(
                    command[command.index("--entrypoint") + 2], value["image"]
                )
                return SimpleNamespace(
                    returncode=0,
                    stdout='private child detail\n{"readiness_passed": true, "check_only": true}\n',
                )

            fcntl = SimpleNamespace(flock=MagicMock(), LOCK_EX=1, LOCK_NB=2)
            output = StringIO()
            with (
                patch.dict("sys.modules", {"fcntl": fcntl}),
                patch(
                    "sys.argv", ["worker", "--binding", str(binding_path), "--check"]
                ),
                patch.dict("os.environ", {"CREDENTIALS_DIRECTORY": directory}),
                patch.object(Path, "open", open_path),
                patch.object(
                    worker.subprocess,
                    "check_output",
                    return_value=json.dumps([live(value)]),
                ),
                patch.object(worker.subprocess, "run", side_effect=run),
                redirect_stdout(output),
            ):
                worker.main()
            self.assertFalse(observed["envfile"].exists())
            self.assertEqual(
                json.loads(output.getvalue()),
                {"readiness_passed": True, "check_only": True},
            )

    def test_closed_window_exits_before_docker_or_credential_access(self):
        with (
            patch.dict("sys.modules", {"fcntl": SimpleNamespace()}),
            patch("sys.argv", ["worker", "--binding", "fictional-binding"]),
            patch.object(worker, "read_binding", return_value=binding()),
            patch.object(worker, "window_open", return_value=False),
            patch.object(worker.subprocess, "check_output") as docker,
            redirect_stdout(StringIO()) as output,
        ):
            worker.main()
        docker.assert_not_called()
        self.assertEqual(
            json.loads(output.getvalue()),
            {"window_open": False, "provider_requests": 0, "dispatches": 0},
        )

    def run_child(self, *, check=True, mutate=None, value=None):
        value = value if value is not None else binding()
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
        with (
            patch.dict("sys.modules", modules),
            patch("sys.stdin", StringIO(json.dumps(packet))),
            patch.dict("os.environ", {}, clear=False),
            redirect_stdout(StringIO()),
        ):
            exec(worker.CHILD, {})
        session.post.assert_not_called()
        return commands, session

    def test_check_mode_only_reads_provider_and_never_invokes_worker(self):
        commands, session = self.run_child()
        commands.assert_not_called()
        self.assertEqual(session.get.call_count, 4)
        for call in session.get.call_args_list:
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertEqual(call.kwargs["timeout"], (5, 20))

    def test_normal_mode_invokes_only_exact_reviewed_workspace(self):
        commands, _ = self.run_child(check=False)
        commands.assert_called_once_with(
            "process_subscription_whatsapp", workspace_id=901, limit=10
        )

    def test_shared_setup_policy_keeps_exact_budget_and_subscription_only_command(self):
        value = binding()
        value["policy"]["purposes"].insert(0, "setup")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            path.write_text(json.dumps(value))
            self.assertEqual(worker.read_binding(path), value)
        env = worker.runtime_environment(value, live(value))
        self.assertEqual(json.loads(env["PLATFORM_WHATSAPP_PILOT"]), value["policy"])
        commands, session = self.run_child(check=False, value=value)
        commands.assert_called_once_with(
            "process_subscription_whatsapp", workspace_id=901, limit=10
        )
        self.assertEqual(session.get.call_count, 4)
        subscription_only = binding()
        with self.assertRaises(ValueError):
            worker.runtime_environment(subscription_only, live(value))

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

    def test_shared_service_policy_does_not_dispatch_announcements(self):
        value = binding()
        value["policy"]["purposes"].extend(["setup", "service"])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            path.write_text(json.dumps(value))
            self.assertEqual(worker.read_binding(path), value)
        self.assertEqual(
            json.loads(
                worker.runtime_environment(value, live(value))[
                    "PLATFORM_WHATSAPP_PILOT"
                ]
            ),
            value["policy"],
        )
        commands, _ = self.run_child(check=False, value=value)
        commands.assert_called_once_with(
            "process_subscription_whatsapp", workspace_id=901, limit=10
        )


if __name__ == "__main__":
    unittest.main()
