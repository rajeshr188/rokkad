"""Read-only host backup health. Exit 0 OK, 1 WARNING, 2 CRITICAL.

Uses existing local completion/acceptance evidence, not fresh remote retrieval or
restore. No credentials, dump contents, uploads, expiry, or service changes.
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess

ROOT = Path("/home/rokkad/deploy/cutover-20260924")
ACCEPTANCE = Path("/etc/rokkad/backup-acceptance.json")
POLICY = "remote-latest-3-7-UTC-daily-local-2-plus-uncovered/5"
GIB = 1024**3
NAME = re.compile(r"production-(\d{8}T\d{6}Z)\.dump\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
RECOVERY_TARGET = timedelta(hours=4)
MAX_AGE = timedelta(hours=5)
SKEW = timedelta(minutes=5)
PUBLICATION_WAIT = timedelta(minutes=15)
# Host operators also run on the server's system Python, independently of Django.
EVIDENCE_ERRORS = (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError)
HOST_ERRORS = (OSError, ValueError, subprocess.SubprocessError)


def _regular(path):
    if path.resolve() != path or not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Expected a regular file without symlink traversal")
    return path.stat()


def _small_bytes(path):
    if _regular(path).st_size > 64 * 1024:
        raise ValueError("Unexpected metadata size")
    with path.open("rb") as incoming:
        value = incoming.read(64 * 1024 + 1)
    if len(value) > 64 * 1024:
        raise ValueError("Metadata changed size")
    return value


def check_health(
    root,
    *,
    acceptance,
    runtime_image,
    runtime_started_at,
    service,
    now=None,
    free_bytes=None,
):
    """Inspect bounded metadata/stat evidence; safe to exercise with fictional files."""
    now = now or datetime.now(timezone.utc)
    issues = []
    evidence = []
    dump_identity = None
    applied_generation = None
    report = dict(
        profile="rokkad-backup-health/1",
        checked_at=now.isoformat(),
        dump_bytes_rehashed=False,
        remote_bytes_rechecked=False,
        issues=issues,
    )

    def issue(code, severity="CRITICAL"):
        issues.append(dict(code=code, severity=severity))

    def read(path):
        value = _small_bytes(path)
        evidence.append((path, value))
        result = json.loads(value)
        if not isinstance(result, dict):
            raise ValueError("Expected object metadata")
        return result

    def fresh(stamp):
        return stamp.tzinfo is not None and -SKEW <= now - stamp <= MAX_AGE

    if not re.fullmatch(r"sha256:[0-9a-f]{64}", runtime_image or ""):
        issue("runtime_unavailable")
    started = None
    try:
        started = datetime.fromisoformat(runtime_started_at)
        if started.tzinfo is None or started > now + SKEW:
            raise ValueError("Invalid runtime start")
    except EVIDENCE_ERRORS:
        issue("runtime_start_unavailable_or_invalid")
        started = None
    if (
        service.get("LoadState") != "loaded"
        or service.get("ActiveState") not in {"inactive", "active", "activating"}
        or service.get("Result") != "success"
    ):
        issue("backup_service_failed_or_unavailable")
    try:
        if root.resolve() != root:
            raise ValueError("Expected canonical backup root")
        free = shutil.disk_usage(root).free if free_bytes is None else free_bytes
        report["free_bytes"] = free
        if free <= 5 * GIB:
            issue("disk_at_backup_stop_threshold")
        elif free < 8 * GIB:
            issue("disk_below_warning_threshold", "WARNING")
    except EVIDENCE_ERRORS:
        issue("filesystem_unavailable")
        free = None

    local = local_stamp = dump = None
    folder = root / "backups/operational"
    try:
        local = read(folder / "latest.json")
        dump = Path(local["file"])
        match = NAME.fullmatch(dump.name)
        if not match or dump.parent != folder:
            raise ValueError("Invalid completed dump identity")
        info = _regular(dump)
        dump_identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
        sidecar = dump.with_suffix(".dump.sha256")
        checksum = _small_bytes(sidecar)
        evidence.append((sidecar, checksum))
        if (
            local.get("created_utc") != match[1]
            or not isinstance(local.get("sha256"), str)
            or not SHA.fullmatch(local["sha256"])
            or checksum.decode().split()
            not in ([local["sha256"]], [local["sha256"], dump.name])
            or type(local.get("size_bytes")) is not int
            or local["size_bytes"] != info.st_size
            or info.st_size <= 0
            or local.get("archive_catalog_checked") is not True
        ):
            raise ValueError("Inconsistent local completion evidence")
        local_stamp = datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc
        )
        report["latest_local_at"] = local_stamp.isoformat()
        if not fresh(local_stamp):
            issue("local_backup_stale_or_future")
        if started is not None and started > local_stamp:
            issue("backup_predates_current_runtime")
        # Same staging reserve as the existing publisher, without staging bytes.
        if free is not None and free - 2 * info.st_size - 128 * 1024**2 < 5 * GIB:
            issue("insufficient_publication_staging_space")
    except EVIDENCE_ERRORS:
        issue("local_completion_invalid_or_missing")

    try:
        remote = read(root / "backups/off-server/retention-last.json")
        match = NAME.fullmatch(remote["latest"])
        checked = datetime.fromisoformat(remote["checked_at"])
        if (
            not match
            or remote.get("policy") != POLICY
            or remote.get("apply") is not True
            or any(
                remote.get(key) is not True
                for key in (
                    "actual_recovery_accepted",
                    "latest_remote_download_verified",
                    "local_expiry_remote_bytes_verified",
                )
            )
        ):
            raise ValueError("Incomplete applied publication evidence")
        remote_stamp = datetime.strptime(match[1], "%Y%m%dT%H%M%SZ").replace(
            tzinfo=timezone.utc
        )
        report["latest_remote_evidence_at"] = checked.isoformat()
        # The retention receipt's check time can be much later than the dump.
        # The operator needs the age of the data, including during publication.
        if checked.tzinfo is not None and remote_stamp <= checked <= now:
            applied_generation = remote_stamp
        else:
            issue("invalid_remote_verification_order")
        if (
            not fresh(checked)
            or not fresh(remote_stamp)
            or checked < remote_stamp - SKEW
        ):
            issue("remote_completion_stale_or_future")
        if (
            dump is not None
            and local_stamp is not None
            and remote["latest"] != dump.name
        ):
            if (
                remote_stamp < local_stamp
                and -SKEW <= now - local_stamp <= PUBLICATION_WAIT
                and service.get("ActiveState") == "activating"
            ):
                issue("latest_publication_in_progress", "WARNING")
            else:
                issue("latest_backup_not_remotely_completed")
    except EVIDENCE_ERRORS:
        issue("remote_completion_invalid_or_missing")

    try:
        accepted = read(acceptance)
        if (
            accepted.get("policy") != POLICY
            or accepted.get("runtime_image") != runtime_image
            or any(
                accepted.get(key) is not True
                for key in (
                    "actual_database_restore",
                    "exact_runtime_image_recovery",
                    "owner_password_manager_copy",
                    "owner_offline_copy",
                    "retention_selected",
                )
            )
        ):
            issue("current_runtime_recovery_not_accepted")
    except EVIDENCE_ERRORS:
        issue("recovery_acceptance_invalid_or_missing")

    try:
        if any(_small_bytes(path) != value for path, value in evidence):
            issue("evidence_changed_during_check", "WARNING")
        if dump_identity is not None:
            info = _regular(dump)
            if dump_identity != (
                info.st_dev,
                info.st_ino,
                info.st_size,
                info.st_mtime_ns,
            ):
                issue("evidence_changed_during_check", "WARNING")
    except EVIDENCE_ERRORS:
        issue("evidence_changed_during_check", "WARNING")
    if applied_generation is not None and not any(
        item["code"] == "evidence_changed_during_check" for item in issues
    ):
        age = now - applied_generation
        if age > RECOVERY_TARGET:
            issue("verified_recovery_point_over_four_hours", "WARNING")
        report["applied_remote_point"] = {
            "generated_at": applied_generation.isoformat(),
            "age_seconds": age.total_seconds(),
            "over_four_hours": age > RECOVERY_TARGET,
        }
    severity = {"OK": 0, "WARNING": 1, "CRITICAL": 2}
    code = max((severity[item["severity"]] for item in issues), default=0)
    return dict(report, status=("OK", "WARNING", "CRITICAL")[code], exit_code=code)


def host_state():
    image, running, started = subprocess.check_output(
        [
            "docker",
            "inspect",
            "--format",
            "{{.Image}} {{.State.Running}} {{.State.StartedAt}}",
            "rokkad-production-web-1",
        ],
        text=True,
        stderr=subprocess.DEVNULL,
        timeout=10,
    ).split()
    status = subprocess.check_output(
        [
            "systemctl",
            "show",
            "rokkad-production-backup.service",
            "-p",
            "LoadState",
            "-p",
            "ActiveState",
            "-p",
            "Result",
        ],
        text=True,
        stderr=subprocess.DEVNULL,
        timeout=10,
    )
    return (
        image if running == "true" else "",
        started,
        dict(line.split("=", 1) for line in status.splitlines() if "=" in line),
    )


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        image, started, service = host_state()
        report = check_health(
            ROOT,
            acceptance=ACCEPTANCE,
            runtime_image=image,
            runtime_started_at=started,
            service=service,
        )
    except HOST_ERRORS:
        report = dict(
            status="CRITICAL",
            exit_code=2,
            issues=[dict(code="host_check_unavailable", severity="CRITICAL")],
        )
    print(json.dumps(report))
    return report["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
