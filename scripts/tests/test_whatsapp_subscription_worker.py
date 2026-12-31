"""Fictional release bindings with mocked Docker and provider calls."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import run_whatsapp_subscription_worker as worker
from scripts import whatsapp_sender as sender
from scripts.tests.whatsapp_sender_checks import SenderChecks, live

ROOT = Path(__file__).resolve().parents[2]
DRAFTS = ROOT / "deploy/whatsapp/subscription-templates.json"


class SubscriptionWrapperTests(SenderChecks, unittest.TestCase):
    worker = worker
    name = "subscription"
    drafts = DRAFTS
    purposes = ("trial", "paid", "ending")
    foreign_report = {"status": "done", "first_attempt_only": True}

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
            good = self.binding()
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

    def test_closed_window_exits_before_docker_or_credential_access(self):
        with (
            patch.dict("sys.modules", {"fcntl": SimpleNamespace()}),
            patch("sys.argv", ["worker", "--binding", "fictional-binding"]),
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

    def test_normal_mode_invokes_only_exact_reviewed_workspace(self):
        commands, _ = self.run_child(check=False)
        commands.assert_called_once_with(
            "process_subscription_whatsapp", workspace_id=901, limit=10
        )

    def test_shared_setup_policy_keeps_exact_budget_and_subscription_only_command(self):
        value = self.binding()
        value["policy"]["purposes"].insert(0, "setup")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            path.write_text(json.dumps(value))
            self.assertEqual(worker.read_binding(path), value)
        env = sender.runtime_environment(value, live(value))
        self.assertEqual(json.loads(env["PLATFORM_WHATSAPP_PILOT"]), value["policy"])
        commands, session = self.run_child(check=False, value=value)
        commands.assert_called_once_with(
            "process_subscription_whatsapp", workspace_id=901, limit=10
        )
        self.assertEqual(session.get.call_count, 4)
        subscription_only = self.binding()
        with self.assertRaises(ValueError):
            sender.runtime_environment(subscription_only, live(value))

    def test_shared_service_policy_does_not_dispatch_announcements(self):
        value = self.binding()
        value["policy"]["purposes"].extend(["setup", "service"])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "binding.json"
            path.write_text(json.dumps(value))
            self.assertEqual(worker.read_binding(path), value)
        self.assertEqual(
            json.loads(
                sender.runtime_environment(value, live(value))[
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
