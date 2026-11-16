"""Root-only hourly compressed database copy; publication is a separate step.

Preserves the installed snapshot format and role/database binding. Publish and
retention operators consume completion metadata only after atomic publication.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from backup_lock import backup_lock

ROOT = Path("/home/rokkad/deploy/cutover-20260924")
DB_CONTAINER = (
    "rokkad-rehearsal-db-db-1"  # This is the live database, despite its name.
)
DB_USER = "rokkad_bootstrap"
DB_NAME = "rokkad_production_20260924"
GIB = 1024**3


def atomic_write(path, data):
    partial = path.with_name("." + path.name + ".partial")
    with partial.open("xb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())
    os.replace(partial, path)


def create_backup(folder, *, now=None, run=subprocess.run, free_bytes=None):
    """Caller owns the existing backup lock; failure preserves prior latest.json."""
    if folder.is_symlink() or folder.resolve() != folder or not folder.is_dir():
        raise ValueError("Expected the canonical private backup directory")
    available = shutil.disk_usage(folder).free if free_bytes is None else free_bytes
    if available <= 5 * GIB:
        raise ValueError("Fewer than 5 GiB free; operator action required")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("An aware backup timestamp is required")
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = folder / ("production-" + stamp + ".dump")
    partial = path.with_suffix(".partial")
    checksum = path.with_suffix(".dump.sha256")
    if path.exists() or partial.exists() or checksum.exists():
        raise ValueError("Snapshot identity already exists; inspect before retrying")
    with partial.open("xb") as output:
        run(
            [
                "docker",
                "exec",
                DB_CONTAINER,
                "nice",
                "-n",
                "10",
                "pg_dump",
                "-U",
                DB_USER,
                "-d",
                DB_NAME,
                "-Fc",
                "-Z1",
                "--lock-wait-timeout=30s",
            ],
            stdout=output,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=300,
        )
        output.flush()
        os.fsync(output.fileno())
    if partial.stat().st_size == 0:
        raise ValueError("Empty archive; completion refused")
    with partial.open("rb") as incoming:
        run(
            ["docker", "exec", "-i", DB_CONTAINER, "pg_restore", "--list"],
            stdin=incoming,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=120,
        )
    with partial.open("rb") as incoming:
        sha = hashlib.file_digest(incoming, "sha256").hexdigest()
    # Publish checksum first. A crash can leave an ignored orphan sidecar, but
    # never advertises a completed .dump without its checksum.
    atomic_write(checksum, (sha + "  " + path.name + "\n").encode())
    os.replace(partial, path)
    report = {
        "created_utc": stamp,
        "file": str(path),
        "sha256": sha,
        "size_bytes": path.stat().st_size,
        "archive_catalog_checked": True,
        "scope": "server-only database backup; not off-server disaster recovery",
    }
    atomic_write(folder / "latest.json", (json.dumps(report, indent=2) + "\n").encode())
    return report


def main():
    if os.geteuid() != 0:
        raise ValueError("Run through the root-owned backup service")
    os.umask(0o077)
    folder = ROOT / "backups/operational"
    if any(path.is_symlink() for path in (folder, *folder.parents)):
        raise ValueError("Backup path must not traverse symlinks")
    with backup_lock(folder / ".backup.lock"):
        report = create_backup(folder)
        directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    print(json.dumps(report))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(
            json.dumps({"backup_complete": False, "error_type": type(error).__name__})
        )
        raise SystemExit(1) from None
