"""Fictional host metadata only; no database, credentials, network or expiry."""

from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_backup_health as health


class BackupHealthTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.folder = self.root / "backups/operational"
        self.remote_folder = self.root / "backups/off-server"
        self.folder.mkdir(parents=True)
        self.remote_folder.mkdir()
        self.acceptance = self.root / "acceptance.json"
        self.now = datetime(2026, 10, 21, 14, tzinfo=timezone.utc)
        self.image = "sha256:" + "a" * 64
        self.started = (self.now - timedelta(days=1)).isoformat()
        self.service = dict(
            LoadState="loaded", ActiveState="inactive", Result="success"
        )
        self.write_fixture()

    def write_fixture(self, *, age=timedelta(minutes=5)):
        stamp = (self.now - age).strftime("%Y%m%dT%H%M%SZ")
        self.dump = self.folder / ("production-" + stamp + ".dump")
        self.dump.write_bytes(b"PGDMP fictional snapshot")
        self.dump.with_suffix(".dump.sha256").write_text("b" * 64)
        self.local = dict(
            created_utc=stamp,
            file=str(self.dump),
            sha256="b" * 64,
            size_bytes=self.dump.stat().st_size,
            archive_catalog_checked=True,
        )
        self.remote = dict(
            checked_at=(self.now - age + timedelta(minutes=1)).isoformat(),
            latest=self.dump.name,
            policy=health.POLICY,
            apply=True,
            actual_recovery_accepted=True,
            latest_remote_download_verified=True,
            local_expiry_remote_bytes_verified=True,
        )
        self.accepted = dict(
            policy=health.POLICY,
            runtime_image=self.image,
            actual_database_restore=True,
            exact_runtime_image_recovery=True,
            owner_password_manager_copy=True,
            owner_offline_copy=True,
            retention_selected=True,
        )
        self.save()

    def save(self):
        for path, data in (
            (self.folder / "latest.json", self.local),
            (self.remote_folder / "retention-last.json", self.remote),
            (self.acceptance, self.accepted),
        ):
            path.write_text(json.dumps(data))

    def check(self, *, free=10 * health.GIB, now=None, service=None):
        return health.check_health(
            self.root,
            acceptance=self.acceptance,
            runtime_image=self.image,
            runtime_started_at=self.started,
            service=self.service if service is None else service,
            now=now or self.now,
            free_bytes=free,
        )

    def assert_issue(self, report, code, severity="CRITICAL"):
        self.assertIn(dict(code=code, severity=severity), report["issues"])

    def test_healthy_is_read_only_and_never_reads_dump_contents_or_credentials(self):
        files = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        original = Path.open

        def metadata_only(path, *args, **kwargs):
            self.assertNotEqual(path.suffix, ".dump")
            self.assertNotIn("backup-r2.json", path.name)
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", metadata_only):
            report = self.check()
        self.assertEqual(report["status"], "OK")
        self.assertEqual(report["exit_code"], 0)
        self.assertFalse(report["dump_bytes_rehashed"])
        self.assertFalse(report["remote_bytes_rechecked"])
        self.assertEqual(
            files, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        )

    def test_space_warning_and_hard_stop_match_existing_policy(self):
        self.assertEqual(self.check(free=8 * health.GIB)["exit_code"], 0)
        warning = self.check(free=8 * health.GIB - 1)
        self.assertEqual(warning["exit_code"], 1)
        self.assert_issue(warning, "disk_below_warning_threshold", "WARNING")
        critical = self.check(free=5 * health.GIB)
        self.assertEqual(critical["exit_code"], 2)
        self.assert_issue(critical, "disk_at_backup_stop_threshold")

    def test_publisher_staging_reserve_is_checked_above_the_dump_cutoff(self):
        required = 5 * health.GIB + 2 * self.dump.stat().st_size + 128 * 1024**2
        self.assertEqual(self.check(free=required)["exit_code"], 1)
        report = self.check(free=required - 1)
        self.assertEqual(report["exit_code"], 2)
        self.assert_issue(report, "insufficient_publication_staging_space")

    def test_four_hour_boundary_warns_before_service_staleness(self):
        self.write_fixture(age=timedelta(hours=4))
        report = self.check()
        self.assertEqual(report["status"], "OK")
        self.assertEqual(
            report["applied_remote_point"],
            dict(
                generated_at="2026-10-21T10:00:00+00:00",
                age_seconds=14400,
                over_four_hours=False,
            ),
        )
        later = self.check(now=self.now + timedelta(seconds=1))
        self.assertEqual(later["status"], "WARNING")
        self.assertTrue(later["applied_remote_point"]["over_four_hours"])

    def test_recent_receipt_or_new_local_file_cannot_reset_remote_data_age(self):
        self.remote["latest"] = "production-20261021T090000Z.dump"
        self.save()
        for state in ("activating", "failed"):
            with self.subTest(state=state):
                report = self.check(service={**self.service, "ActiveState": state})
                self.assertNotEqual(report["status"], "OK")
                self.assertEqual(report["applied_remote_point"]["age_seconds"], 18000)
                self.assertTrue(report["applied_remote_point"]["over_four_hours"])
        report = self.check(now=self.now + timedelta(hours=1))
        self.assertEqual(report["status"], "CRITICAL")
        self.assertEqual(report["applied_remote_point"]["age_seconds"], 21600)

    def test_out_of_order_or_future_receipt_has_no_usable_generation_age(self):
        for offset in (-6, 1):
            with self.subTest(offset=offset):
                self.remote["checked_at"] = (
                    self.now + timedelta(minutes=offset)
                ).isoformat()
                self.save()
                self.assertNotIn("applied_remote_point", self.check())
                self.assert_issue(self.check(), "invalid_remote_verification_order")

    def test_stale_and_future_local_or_remote_evidence_is_not_healthy(self):
        for age in (timedelta(minutes=301), timedelta(minutes=-6)):
            with self.subTest(age=age):
                self.write_fixture(age=age)
                self.assert_issue(self.check(), "local_backup_stale_or_future")
        self.write_fixture(age=timedelta(minutes=300))
        self.assertEqual(self.check()["exit_code"], 1)

    def test_bad_local_metadata_and_missing_dump_fail_closed(self):
        for key, value in (
            ("file", str(self.root / self.dump.name)),
            ("sha256", "invalid"),
            ("size_bytes", True),
            ("archive_catalog_checked", "true"),
            ("created_utc", "20200101T000000Z"),
        ):
            with self.subTest(key=key):
                self.write_fixture()
                self.local[key] = value
                self.save()
                self.assert_issue(self.check(), "local_completion_invalid_or_missing")
        self.write_fixture()
        self.dump.unlink()
        self.assert_issue(self.check(), "local_completion_invalid_or_missing")

    def test_named_sidecar_must_identify_only_the_completed_dump(self):
        sidecar = self.dump.with_suffix(".dump.sha256")
        digest = self.local["sha256"]
        sidecar.write_text(f"{digest}  {self.dump.name}\n")
        self.assertEqual(self.check()["status"], "OK")
        for suffix in ("another.dump", f"{self.dump.name}\n{digest}"):
            sidecar.write_text(f"{digest}  {suffix}\n")
            self.assert_issue(self.check(), "local_completion_invalid_or_missing")

    def test_sidecar_mismatch_and_empty_file_fail_closed(self):
        self.dump.with_suffix(".dump.sha256").write_text("c" * 64)
        self.assert_issue(self.check(), "local_completion_invalid_or_missing")
        self.write_fixture()
        self.dump.write_bytes(b"")
        self.local["size_bytes"] = 0
        self.save()
        self.assert_issue(self.check(), "local_completion_invalid_or_missing")

    def test_remote_download_recovery_and_applied_completion_are_required(self):
        for key in (
            "apply",
            "actual_recovery_accepted",
            "latest_remote_download_verified",
            "local_expiry_remote_bytes_verified",
        ):
            with self.subTest(key=key):
                self.write_fixture()
                self.remote[key] = False
                self.save()
                report = self.check()
                self.assert_issue(report, "remote_completion_invalid_or_missing")
                self.assertNotIn("applied_remote_point", report)

    def test_stale_or_naive_remote_check_fails_without_expensive_remote_access(self):
        self.remote["checked_at"] = (self.now - timedelta(hours=6)).isoformat()
        self.save()
        self.assert_issue(self.check(), "remote_completion_stale_or_future")
        self.remote["checked_at"] = self.now.replace(tzinfo=None).isoformat()
        self.save()
        self.assert_issue(self.check(), "remote_completion_stale_or_future")

    def test_publication_in_progress_is_warning_only_with_fresh_older_coverage(self):
        self.remote["latest"] = "production-20261021T130000Z.dump"
        self.remote["checked_at"] = "2026-10-21T13:03:00+00:00"
        self.save()
        running = {**self.service, "ActiveState": "activating"}
        report = self.check(service=running)
        self.assertEqual(report["exit_code"], 1)
        self.assert_issue(report, "latest_publication_in_progress", "WARNING")
        self.assert_issue(self.check(), "latest_backup_not_remotely_completed")
        self.assert_issue(
            self.check(now=self.now + timedelta(minutes=11), service=running),
            "latest_backup_not_remotely_completed",
        )

    def test_recovery_acceptance_must_match_current_runtime_and_all_custody_gates(self):
        for key, value in (
            ("runtime_image", "sha256:" + "c" * 64),
            ("actual_database_restore", False),
            ("exact_runtime_image_recovery", False),
            ("owner_password_manager_copy", False),
            ("owner_offline_copy", False),
            ("retention_selected", False),
            ("policy", "other"),
        ):
            with self.subTest(key=key):
                self.write_fixture()
                self.accepted[key] = value
                self.save()
                self.assert_issue(self.check(), "current_runtime_recovery_not_accepted")

    def test_service_failure_is_visible_even_with_a_fresh_previous_snapshot(self):
        for field, value in (
            ("Result", "exit-code"),
            ("ActiveState", "failed"),
            ("LoadState", "not-found"),
        ):
            report = self.check(service={**self.service, field: value})
            self.assert_issue(report, "backup_service_failed_or_unavailable")
            self.assertEqual(report["exit_code"], 2)

    def test_backup_must_follow_current_runtime_start_even_with_matching_acceptance(
        self,
    ):
        stamp = datetime.strptime(self.local["created_utc"], "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc
        )
        self.started = stamp.isoformat()
        self.assertEqual(self.check()["exit_code"], 0)
        self.started = (stamp + timedelta(microseconds=1)).isoformat()
        self.assert_issue(self.check(), "backup_predates_current_runtime")

    def test_missing_naive_or_future_runtime_start_cannot_be_healthy(self):
        for value in (
            None,
            "invalid",
            self.now.replace(tzinfo=None).isoformat(),
            (self.now + timedelta(minutes=6)).isoformat(),
        ):
            with self.subTest(started=value):
                self.started = value
                self.assert_issue(self.check(), "runtime_start_unavailable_or_invalid")

    def test_malformed_oversized_or_non_object_metadata_fails_safely(self):
        path = self.folder / "latest.json"
        for payload in (b"invalid json", b"[]", b"x" * (64 * 1024 + 1)):
            with self.subTest(size=len(payload)):
                path.write_bytes(payload)
                self.assert_issue(self.check(), "local_completion_invalid_or_missing")

    def test_symlink_cannot_substitute_another_completion_file(self):
        path = self.folder / "latest.json"
        original = self.root / "other.json"
        path.rename(original)
        try:
            path.symlink_to(original)
        except OSError:
            self.skipTest("Host does not permit symlink creation")
        self.assert_issue(self.check(), "local_completion_invalid_or_missing")

    def test_concurrent_metadata_or_dump_changes_never_report_ok(self):
        original = health._small_bytes
        for change_dump in (False, True):
            self.write_fixture()

            def changing(path):
                result = original(path)
                if path == self.acceptance:
                    if change_dump:
                        self.dump.write_bytes(b"different snapshot")
                    else:
                        self.local["sha256"] = "d" * 64
                        (self.folder / "latest.json").write_text(json.dumps(self.local))
                return result

            with patch.object(health, "_small_bytes", side_effect=changing):
                report = self.check()
            self.assertNotEqual(report["exit_code"], 0)
            self.assertNotIn("applied_remote_point", report)
            self.assert_issue(report, "evidence_changed_during_check", "WARNING")

    def test_cli_exit_status_and_errors_do_not_echo_private_diagnostics(self):
        output = StringIO()
        with (
            patch.object(sys, "argv", ["check_backup_health.py"]),
            patch.object(
                health,
                "host_state",
                side_effect=subprocess.CalledProcessError(
                    1, ["docker"], output="private sentinel"
                ),
            ),
            redirect_stdout(output),
        ):
            self.assertEqual(health.main(), 2)
        self.assertEqual(json.loads(output.getvalue())["status"], "CRITICAL")
        self.assertNotIn("private sentinel", output.getvalue())


if __name__ == "__main__":
    unittest.main()
