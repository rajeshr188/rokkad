"""Fictional Docker metadata and commands only; no production, DB or provider IO."""

import copy
from contextlib import redirect_stdout
from io import StringIO
import json
import subprocess
import unittest
from unittest.mock import Mock, patch

from scripts import run_whatsapp_receipts as runner


def web():
    return {
        "Id": "fictional-web",
        "Image": "sha256:" + "a" * 64,
        "State": {"Running": True, "StartedAt": "fictional-start"},
        "HostConfig": {
            "Privileged": False,
            "NetworkMode": "fictional-network",
            "ExtraHosts": [],
        },
        "Config": {
            "User": "10001",
            "WorkingDir": "/code",
            "Env": [
                "DB_RUNTIME_USER=fictional_runtime",
                "DB_PASSWORD=fictional-private-password",
                "DJANGO_SETTINGS_MODULE=django_project.settings.prod",
            ],
        },
        "Mounts": [
            {"Type": "volume", "Name": "fictional-static", "Destination": "/static"}
        ],
    }


class ReceiptRunnerTests(unittest.TestCase):
    def test_bounded_image_network_mounts_and_secret_transport(self):
        args, request = runner.specification(web(), [11, 22, 33], 100, "fixture")
        self.assertNotIn("fictional-private-password", " ".join(args))
        self.assertEqual(
            request["environment"]["DB_PASSWORD"], "fictional-private-password"
        )
        self.assertEqual(request["workspace_ids"], [11, 22, 33])
        for option, value in (
            ("--memory", "512m"),
            ("--memory-swap", "512m"),
            ("--cpus", ".5"),
            ("--network", "fictional-network"),
            ("--pull", "unused"),
        ):
            if option == "--pull":
                self.assertIn("--pull=never", args)
            else:
                self.assertEqual(args[args.index(option) + 1], value)
        self.assertIn("--read-only", args)
        self.assertIn(
            "type=volume,source=fictional-static,target=/static,readonly", args
        )
        self.assertEqual(args[-3:], ["sha256:" + "a" * 64, "-c", runner.BOOTSTRAP])

    def test_invalid_scopes_and_limits_refuse(self):
        for scopes, limit in (
            ([], 100),
            ([1, 1], 100),
            ([0], 100),
            ([True], 100),
            ([1, 2, 3, 4], 100),
            ([1], 0),
            ([1], 101),
        ):
            with (
                self.subTest(scopes=scopes, limit=limit),
                self.assertRaises(RuntimeError),
            ):
                runner.specification(web(), scopes, limit, "fixture")

    def test_unsafe_readers_refuse(self):
        variants = []
        for path, value in (
            (("State", "Running"), False),
            (("HostConfig", "Privileged"), True),
            (("HostConfig", "NetworkMode"), "host"),
            (("Config", "User"), "root"),
            (("Image",), "mutable:latest"),
        ):
            fixture = web()
            target = fixture
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            variants.append(fixture)
        for extra in (
            "DB_MIGRATION_PASSWORD=owner-secret",
            "DJANGO_SETTINGS_MODULE=x.migration",
        ):
            fixture = web()
            fixture["Config"]["Env"].append(extra)
            variants.append(fixture)
        fixture = web()
        fixture["Mounts"] = [
            {"Type": "bind", "Source": "/var/run/docker.sock", "Destination": "/sock"}
        ]
        variants.append(fixture)
        for fixture in variants:
            with self.subTest(fixture=fixture), self.assertRaises(RuntimeError):
                runner.specification(fixture, [11], 100, "fixture")

    def test_check_never_launches_a_job_or_prints_environment(self):
        output = StringIO()
        with (
            patch.object(runner, "inspect", return_value=web()) as inspect,
            patch.object(runner.subprocess, "run") as run,
            redirect_stdout(output),
        ):
            self.assertEqual(runner.main(["--workspace-id", "11", "22", "--check"]), 0)
        inspect.assert_called_once_with(runner.WEB)
        run.assert_not_called()
        self.assertNotIn("fictional-private-password", output.getvalue())
        self.assertFalse(json.loads(output.getvalue())["runtime_guard_executed"])

    def test_existing_cycle_refuses_without_stopping_it(self):
        with (
            patch.object(runner, "inspect", side_effect=[web(), {"Id": "existing"}]),
            patch.object(runner, "cleanup") as cleanup,
            self.assertRaises(RuntimeError),
        ):
            runner.main(["--workspace-id", "11"])
        cleanup.assert_not_called()

    def test_reader_drift_refuses_before_launch(self):
        changed = copy.deepcopy(web())
        changed["Image"] = "sha256:" + "b" * 64
        with (
            patch.object(runner, "inspect", side_effect=[web(), None, changed]),
            patch.object(runner.subprocess, "run") as run,
            self.assertRaises(RuntimeError),
        ):
            runner.main(["--workspace-id", "11"])
        run.assert_not_called()

    def test_timeout_and_cancellation_cleanup_owned_cycle(self):
        for failure in (
            subprocess.TimeoutExpired("fictional", 75),
            KeyboardInterrupt(),
        ):
            with (
                self.subTest(failure=type(failure).__name__),
                patch.object(runner, "inspect", side_effect=[web(), None, web()]),
                patch.object(runner.subprocess, "run", side_effect=failure),
                patch.object(runner, "cleanup") as cleanup,
                redirect_stdout(StringIO()),
            ):
                self.assertEqual(runner.main(["--workspace-id", "11"]), 1)
            cleanup.assert_called_once()

    def test_cleanup_never_stops_another_invocations_container(self):
        pending = {
            "Id": "foreign",
            "Config": {
                "Labels": {
                    runner.LABEL: "whatsapp-receipts",
                    runner.OWNER: "other",
                }
            },
        }
        with (
            patch.object(runner, "inspect", return_value=pending),
            patch.object(runner.subprocess, "run") as run,
        ):
            runner.cleanup("mine")
        run.assert_not_called()

    def test_cleanup_stops_only_exact_owned_container_id(self):
        pending = {
            "Id": "owned-id",
            "Config": {
                "Labels": {
                    runner.LABEL: "whatsapp-receipts",
                    runner.OWNER: "mine",
                }
            },
        }
        with (
            patch.object(runner, "inspect", return_value=pending),
            patch.object(runner.subprocess, "run") as run,
        ):
            runner.cleanup("mine")
        self.assertEqual(
            run.call_args.args[0], ["docker", "stop", "--time", "10", "owned-id"]
        )

    def test_sequential_commands_continue_after_one_scope_failure(self):
        namespace = {"__name__": "fictional_bootstrap"}
        exec(runner.BOOTSTRAP, namespace)
        command = Mock(side_effect=[ValueError("private details"), None, None])
        close = Mock()
        results = namespace["reconcile_scopes"]([11, 22, 33], 100, command, close)
        self.assertEqual([r["workspace_id"] for r in results], [11, 22, 33])
        self.assertEqual(
            [r["status"] for r in results], ["failed", "complete", "complete"]
        )
        self.assertEqual(close.call_count, 3)
        self.assertEqual(
            [c.kwargs["workspace_id"] for c in command.call_args_list], [11, 22, 33]
        )
        self.assertTrue(
            all(
                c.args == ("reconcile_platform_whatsapp_receipts",)
                for c in command.call_args_list
            )
        )
        self.assertNotIn("private details", json.dumps(results))

    def test_cycle_output_rejects_unstructured_private_details(self):
        result = subprocess.CompletedProcess(
            [], 1, stdout="private details", stderr="private error"
        )
        output = StringIO()
        with (
            patch.object(runner, "inspect", side_effect=[web(), None, web()]),
            patch.object(runner.subprocess, "run", return_value=result),
            patch.object(runner, "cleanup"),
            redirect_stdout(output),
        ):
            self.assertEqual(runner.main(["--workspace-id", "11"]), 1)
        self.assertEqual(
            json.loads(output.getvalue()), {"status": "receipt_cycle_failed"}
        )

    def test_cycle_report_keeps_scope_progress_and_excludes_extra_fields(self):
        for statuses, expected in (
            (["complete", "complete"], 0),
            (["failed", "complete"], 1),
        ):
            output = StringIO()
            rows = [
                {"workspace_id": scope, "status": status, "private": "do-not-print"}
                for scope, status in zip((11, 22), statuses)
            ]
            result = subprocess.CompletedProcess(
                [], 0, stdout=json.dumps({"scopes": rows})
            )
            with (
                self.subTest(statuses=statuses),
                patch.object(runner, "inspect", side_effect=[web(), None, web()]),
                patch.object(runner.subprocess, "run", return_value=result),
                patch.object(runner, "cleanup"),
                redirect_stdout(output),
            ):
                self.assertEqual(runner.main(["--workspace-id", "11", "22"]), expected)
            self.assertEqual(
                [r["status"] for r in json.loads(output.getvalue())["scopes"]], statuses
            )
            self.assertNotIn("do-not-print", output.getvalue())

    def test_startup_guard_failure_prevents_receipt_execution(self):
        import sys
        from types import SimpleNamespace

        namespace = {"__name__": "fictional_bootstrap"}
        exec(runner.BOOTSTRAP, namespace)
        guard = Mock(side_effect=RuntimeError("do-not-print"))
        output = StringIO()
        with (
            patch.dict(
                sys.modules, {"scripts.start_web": SimpleNamespace(check_runtime=guard)}
            ),
            patch.object(sys, "stdin", StringIO(json.dumps({"environment": {}}))),
            patch.object(sys, "path", list(sys.path)),
            redirect_stdout(output),
        ):
            self.assertEqual(namespace["main"](), 1)
        guard.assert_called_once()
        self.assertEqual(json.loads(output.getvalue()), {"status": "startup_failed"})


if __name__ == "__main__":
    unittest.main()
