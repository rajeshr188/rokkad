"""Fictional release bindings with mocked Docker and provider calls."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import run_whatsapp_service_sender as worker
from scripts import whatsapp_sender as sender
from scripts.tests.whatsapp_sender_checks import SenderChecks, live

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "deploy/whatsapp/service-template.json"


class ServiceSenderTests(SenderChecks, unittest.TestCase):
    worker = worker
    name = "service"
    drafts = DRAFTS
    purposes = ("service",)
    source = {"workspace_id": 901, "announcement_id": 903, "delivery_id": 904}
    foreign_report = {"window_open": True, "reminder_delivery_id": 42, "results": []}

    def test_binding_requires_image_digest_service_scope_and_real_approval(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            good = self.binding()
            path.write_text(json.dumps(good))
            self.assertEqual(worker.read_binding(path), good)
            for changed in (
                {"image": "rokkad:latest"},
                {"policy": {**good["policy"], "purposes": ["setup"]}},
                {"policy": {**good["policy"], "purposes": ["service", "customer"]}},
                {"network": "../network"},
            ):
                path.write_text(json.dumps({**good, **changed}))
                with self.assertRaises(ValueError):
                    worker.read_binding(path)
            good["templates"]["service"]["approved"] = False
            path.write_text(json.dumps(good))
            with self.assertRaises(ValueError):
                worker.read_binding(path)

    def test_closed_window_exits_before_docker_or_credential_access(self):
        with (
            patch.dict("sys.modules", {"fcntl": SimpleNamespace()}),
            patch(
                "sys.argv",
                [
                    "worker",
                    "--binding",
                    "fictional-binding",
                    "--workspace-id",
                    "901",
                    "--announcement-id",
                    "903",
                    "--delivery-id",
                    "904",
                ],
            ),
            patch.object(worker, "read_binding", return_value=self.binding()),
            patch.object(sender, "window_open", return_value=False),
            patch.object(sender.subprocess, "check_output") as docker,
            redirect_stdout(StringIO()) as output,
        ):
            worker.main()
        docker.assert_not_called()
        self.assertEqual(
            json.loads(output.getvalue()),
            {"window_open": False, "provider_requests": 0, "dispatches": 0},
        )

    def test_source_ids_are_required_before_runtime_or_credentials(self):
        cases = [
            [],
            ["--workspace-id", "901"],
            ["--workspace-id", "0", "--announcement-id", "903", "--delivery-id", "904"],
            ["--check", "--delivery-id", "904"],
        ]
        for arguments in cases:
            with (
                self.subTest(arguments=arguments),
                patch.dict("sys.modules", {"fcntl": SimpleNamespace()}),
                patch(
                    "sys.argv", ["worker", "--binding", "fictional-binding", *arguments]
                ),
                patch.object(worker, "read_binding") as read,
                redirect_stderr(StringIO()),
                self.assertRaises(SystemExit),
            ):
                worker.main()
            read.assert_not_called()

    def test_foreign_source_rejected_before_docker_or_credential_read(self):
        with (
            patch.dict("sys.modules", {"fcntl": SimpleNamespace()}),
            patch(
                "sys.argv",
                [
                    "worker",
                    "--binding",
                    "fictional-binding",
                    "--workspace-id",
                    "999",
                    "--announcement-id",
                    "903",
                    "--delivery-id",
                    "904",
                ],
            ),
            patch.object(worker, "read_binding", return_value=self.binding()),
            patch.object(sender.subprocess, "check_output") as docker,
            self.assertRaisesRegex(ValueError, "source_outside_cohort"),
        ):
            worker.main()
        docker.assert_not_called()

    def test_normal_mode_invokes_only_exact_reviewed_workspace(self):
        commands, _ = self.run_child(check=False)
        commands.assert_called_once_with(
            "dispatch_reviewed_whatsapp_service",
            workspace_id=901,
            announcement_id=903,
            delivery_id=904,
        )

    def test_shared_owner_policy_keeps_exact_budget_and_service_only_command(self):
        value = self.binding()
        value["policy"]["purposes"] = ["setup", "trial", "paid", "ending", "service"]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            path.write_text(json.dumps(value))
            self.assertEqual(worker.read_binding(path), value)
        env = sender.runtime_environment(value, live(value))
        self.assertEqual(json.loads(env["PLATFORM_WHATSAPP_PILOT"]), value["policy"])
        commands, session = self.run_child(check=False, value=value)
        commands.assert_called_once_with(
            "dispatch_reviewed_whatsapp_service",
            workspace_id=901,
            announcement_id=903,
            delivery_id=904,
        )
        self.assertEqual(session.get.call_count, 2)
        service_only = self.binding()
        with self.assertRaises(ValueError):
            sender.runtime_environment(service_only, live(value))


if __name__ == "__main__":
    unittest.main()
