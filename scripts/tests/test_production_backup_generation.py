from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import production_operational_backup as backup


class BackupGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name).resolve()
        self.now = datetime(2026, 11, 15, 15, tzinfo=timezone.utc)
        (self.folder / "latest.json").write_text('{"previous":true}')

    def run_fixture(self, args, **kwargs):
        if "pg_dump" in args:
            kwargs["stdout"].write(b"PGDMP fictional compressed archive")
        return subprocess.CompletedProcess(args, 0)

    def test_success_preserves_protocol_and_publishes_checked_checksum(self):
        result = backup.create_backup(
            self.folder, now=self.now, run=self.run_fixture, free_bytes=9 * backup.GIB
        )
        path = Path(result["file"])
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(), result["sha256"]
        )
        self.assertEqual(json.loads((self.folder / "latest.json").read_text()), result)
        self.assertTrue(result["archive_catalog_checked"])
        self.assertEqual(
            path.with_suffix(".dump.sha256").read_text().split()[0], result["sha256"]
        )

    def test_dump_failure_does_not_advertise_a_new_snapshot(self):
        def failed(args, **kwargs):
            kwargs["stdout"].write(b"partial dump")
            raise subprocess.CalledProcessError(1, args)

        with self.assertRaises(subprocess.CalledProcessError):
            backup.create_backup(
                self.folder, now=self.now, run=failed, free_bytes=9 * backup.GIB
            )
        self.assertEqual(
            json.loads((self.folder / "latest.json").read_text()), {"previous": True}
        )
        self.assertFalse(list(self.folder.glob("*.dump")))

    def test_catalogue_failure_preserves_previous_completion(self):
        def failed(args, **kwargs):
            if "pg_dump" in args:
                return self.run_fixture(args, **kwargs)
            raise subprocess.CalledProcessError(1, args)

        with self.assertRaises(subprocess.CalledProcessError):
            backup.create_backup(
                self.folder, now=self.now, run=failed, free_bytes=9 * backup.GIB
            )
        self.assertFalse(list(self.folder.glob("*.dump")))
        self.assertEqual(
            json.loads((self.folder / "latest.json").read_text()), {"previous": True}
        )

    def test_low_space_and_duplicate_identity_refuse(self):
        with self.assertRaises(ValueError):
            backup.create_backup(
                self.folder,
                now=self.now,
                run=self.run_fixture,
                free_bytes=5 * backup.GIB,
            )
        backup.create_backup(
            self.folder, now=self.now, run=self.run_fixture, free_bytes=9 * backup.GIB
        )
        with self.assertRaises(ValueError):
            backup.create_backup(
                self.folder,
                now=self.now,
                run=self.run_fixture,
                free_bytes=9 * backup.GIB,
            )


if __name__ == "__main__":
    unittest.main()
