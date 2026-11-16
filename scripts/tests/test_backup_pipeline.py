"""Actual POSIX descriptor inheritance; no Docker, database or network calls."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backup_lock import LOCK_FD_ENV, backup_lock, child_lock_options
from run_operational_backup import run_pipeline


@unittest.skipUnless(os.name == "posix", "POSIX lock semantics are exercised on Linux")
class BackupPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.lock = self.root / "backups/operational/.backup.lock"
        self.lock.parent.mkdir(parents=True)
        self.lock.touch(mode=0o600)
        self.modules = str(Path(__file__).resolve().parents[1])

    def child(self, *, shared=None):
        code = (
            "import sys;from pathlib import Path;sys.path.insert(0,"
            + repr(self.modules)
            + ");"
            "from backup_lock import backup_lock\n"
            "try:\n with backup_lock(Path("
            + repr(str(self.lock))
            + ')): print("acquired")\n'
            'except BlockingIOError: print("busy")\n'
        )
        return subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
            **(shared or {}),
        ).stdout.strip()

    def test_inherited_child_keeps_parent_lock_exclusive_across_stages(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(LOCK_FD_ENV, None)
            with backup_lock(self.lock) as lock:
                self.assertEqual(self.child(), "busy")
                self.assertEqual(
                    self.child(shared=child_lock_options(lock)), "acquired"
                )
                # Child closure must not release the parent's file-description lock.
                self.assertEqual(self.child(), "busy")
                self.assertEqual(
                    self.child(shared=child_lock_options(lock)), "acquired"
                )
            self.assertEqual(self.child(), "acquired")

    def test_forged_inherited_descriptor_refuses(self):
        other = self.root / "wrong.lock"
        other.touch(mode=0o600)
        with (
            other.open("a") as wrong,
            patch.dict(os.environ, {LOCK_FD_ENV: str(wrong.fileno())}),
        ):
            with self.assertRaises(ValueError):
                with backup_lock(self.lock):
                    self.fail("A different inode must not satisfy the backup lock")

    def test_blocking_pipeline_admission_waits_for_existing_maintenance(self):
        code = (
            "import sys;from pathlib import Path;sys.path.insert(0,"
            + repr(self.modules)
            + ");"
            "from backup_lock import backup_lock\n"
            "with backup_lock(Path("
            + repr(str(self.lock))
            + '), blocking=True): print("acquired")\n'
        )
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(LOCK_FD_ENV, None)
            with backup_lock(self.lock):
                child = subprocess.Popen(
                    [sys.executable, "-c", code],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                self.assertIsNone(child.poll())
            stdout, stderr = child.communicate(timeout=10)
        self.assertEqual(child.returncode, 0, stderr)
        self.assertEqual(stdout.strip(), "acquired")

    def test_pipeline_forwards_same_descriptor_and_preserves_stage_order(self):
        run = Mock()
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(LOCK_FD_ENV, None)
            run_pipeline(self.root, run=run)
        calls = run.call_args_list
        self.assertEqual(
            Path(calls[0].args[0][1]).name, "production_operational_backup.py"
        )
        self.assertEqual(Path(calls[1].args[0][1]).name, "finish_off_server_backup.py")
        self.assertEqual(calls[1].args[0][-1], "--apply")
        self.assertEqual(calls[0].kwargs["pass_fds"], calls[1].kwargs["pass_fds"])

    def test_snapshot_failure_never_starts_publication_or_expiry(self):
        run = Mock(side_effect=subprocess.CalledProcessError(1, ["fictional"]))
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(LOCK_FD_ENV, None)
            with self.assertRaises(subprocess.CalledProcessError):
                run_pipeline(self.root, run=run)
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
