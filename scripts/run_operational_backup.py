"""Run one complete scheduled backup under one shared lock and service budget."""

import json
import os
from pathlib import Path
import subprocess
import sys

from backup_lock import backup_lock, child_lock_options

ROOT = Path("/home/rokkad/deploy/cutover-20260924")


def run_pipeline(root=ROOT, run=subprocess.run):
    with backup_lock(root / "backups/operational/.backup.lock", blocking=True) as lock:
        options = child_lock_options(lock)
        run(
            [sys.executable, str(root / "scripts/production_operational_backup.py")],
            check=True,
            **options,
        )
        run(
            [
                sys.executable,
                str(root / "scripts/finish_off_server_backup.py"),
                "--apply",
            ],
            check=True,
            **options,
        )


if __name__ == "__main__":
    try:
        if os.geteuid() != 0:
            raise ValueError("Use the root-owned backup service")
        os.umask(0o077)
        run_pipeline()
        print(json.dumps({"backup_pipeline_complete": True}))
    except Exception as error:
        print(
            json.dumps(
                {"backup_pipeline_complete": False, "error_type": type(error).__name__}
            )
        )
        raise SystemExit(1) from None
