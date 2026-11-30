"""Destructive retention boundaries, using fictional temporary backups only."""

from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest

spec = importlib.util.spec_from_file_location(
    "retention", Path(__file__).resolve().parents[1] / "retain_operational_backups.py"
)
retention = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retention)


class RetentionTests(unittest.TestCase):
    def test_retired_local_only_cli_cannot_delete_backups(self):
        result = subprocess.run(
            [sys.executable, retention.__file__, "--apply"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Use run_operational_backup.py", result.stderr)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.now = datetime(2026, 10, 8, 12, tzinfo=timezone.utc)

    def copy(self, stamp):
        path = self.folder / (
            "production-" + stamp.strftime("%Y%m%dT%H%M%SZ") + ".dump"
        )
        path.write_bytes(b"PGDMP fictional " + path.name.encode())
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        path.with_suffix(".dump.sha256").write_text(digest + "  " + path.name + "\n")
        (self.folder / "latest.json").write_text(
            json.dumps(
                dict(
                    file=str(path),
                    sha256=digest,
                    size_bytes=path.stat().st_size,
                    archive_catalog_checked=True,
                )
            )
        )
        return path

    def inspect(self):
        return retention.inspect_completed_backups(self.folder, self.now)

    def history(self):
        for hours in (35 * 24, 24, 12, 8, 4, 0):
            self.copy(self.now - timedelta(hours=hours))

    def test_inventory_has_no_local_only_expiry_plan(self):
        self.history()
        inventory = self.inspect()
        self.assertEqual(len(inventory["copies"]), 6)
        self.assertEqual(inventory["copies"][-1], inventory["latest"])
        self.assertNotIn("removed", inventory)

    def test_inventory_protects_checkpoints_partial_and_latest(self):
        self.history()
        protected = [
            self.folder / name
            for name in ("release.dump", "production-20261008T115500Z.partial")
        ]
        for p in protected:
            p.write_bytes(b"protected")
        latest = (self.folder / "latest.json").read_bytes()
        inventory = self.inspect()
        self.assertFalse(set(protected) & set(inventory["copies"]))
        self.assertTrue(all(p.read_bytes() == b"protected" for p in protected))
        self.assertEqual((self.folder / "latest.json").read_bytes(), latest)

    def test_checksum_failure_preserves_all_copies(self):
        self.history()
        paths = sorted(self.folder.glob("*.dump"))
        paths[-2].write_bytes(b"damaged")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.inspect()
        self.assertTrue(all(p.exists() for p in paths))

    def test_missing_coverage_preserves_all_copies(self):
        self.history()
        plan = self.inspect()
        before = set(self.folder.iterdir())
        with self.assertRaisesRegex(ValueError, "requires retained remote coverage"):
            retention.apply_plan(self.folder, {**plan, "removed": plan["copies"][:1]})
        self.assertEqual(set(self.folder.iterdir()), before)

    def test_changed_file_refuses_deletion_before_first_unlink(self):
        self.history()
        plan = self.inspect()
        changed = plan["copies"][0]
        changed.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            retention.apply_plan(
                self.folder, {**plan, "removed": [changed], "coverage": {changed: {}}}
            )
        self.assertTrue(all(p.exists() for p in plan["copies"]))

    def test_missing_sidecar_refuses_expiry(self):
        self.copy(self.now)
        next(self.folder.glob("*.sha256")).unlink()
        with self.assertRaises(FileNotFoundError):
            self.inspect()

    def test_stale_latest_refuses_expiry(self):
        path = self.copy(self.now - timedelta(hours=6))
        with self.assertRaisesRegex(ValueError, "Fresh"):
            self.inspect()
        self.assertTrue(path.exists())

    def test_latest_metadata_mismatch_refuses_expiry(self):
        self.copy(self.now)
        metadata = self.folder / "latest.json"
        data = json.loads(metadata.read_text())
        data["sha256"] = "0" * 64
        metadata.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "metadata"):
            self.inspect()

    def test_symlink_cannot_target_an_outside_backup(self):
        external = tempfile.TemporaryDirectory()
        self.addCleanup(external.cleanup)
        outside = Path(external.name) / "protected-real-copy"
        outside.write_bytes(b"do not delete")
        link = self.folder / "production-20261008T120000Z.dump"
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest("Windows symlink privilege unavailable; also run on Linux")
        with self.assertRaisesRegex(ValueError, "path"):
            self.inspect()
        self.assertEqual(outside.read_bytes(), b"do not delete")


if __name__ == "__main__":
    unittest.main()
