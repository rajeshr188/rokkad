"""Read-only preflight for the existing production host; never deploys/migrates."""

import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path("/home/rokkad/deploy/cutover-20260924")
READERS = tuple(
    "rokkad-production-" + name + "-1" for name in ("web", "monitoring", "reports")
)
STATIC = "/var/www/rokkad/static"
GIB = 1024**3
ROLE_QUERY = r"""
import json,os,psycopg2
c=psycopg2.connect(dbname=os.environ['DB_NAME'],user=os.environ.get('DB_RUNTIME_USER') or os.environ['DB_USER'],password=os.environ.get('DB_RUNTIME_PASSWORD') or os.environ['DB_PASSWORD'],host=os.environ['DB_HOST'],port=os.environ.get('DB_PORT','5432'),connect_timeout=5,options='-c default_transaction_read_only=on -c statement_timeout=5000 -c lock_timeout=1000')
with c.cursor() as q:
 q.execute("SELECT r.rolsuper,r.rolbypassrls,current_setting('transaction_read_only') FROM pg_roles r WHERE rolname=current_user")
 superuser,bypass,readonly=q.fetchone()
 q.execute("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relrowsecurity AND c.relforcerowsecurity")
 forced=q.fetchone()[0]
c.rollback();c.close()
print(json.dumps({'superuser':superuser,'bypassrls':bypass,'transaction_read_only':readonly,'forced_rls_tables':forced}))
"""


def evaluate(
    containers, expected_image, health, free_bytes, role, tls_http, candidate=None
):
    errors = []
    static = []
    readers = []
    for name in READERS:
        row = containers.get(name)
        if row is None or not row["State"]["Running"]:
            errors.append(name + ":not_running")
            continue
        if row["Image"] != expected_image:
            errors.append(name + ":image_drift")
        mounts = [
            mount["Source"] for mount in row["Mounts"] if mount["Destination"] == STATIC
        ]
        if len(mounts) != 1:
            errors.append(name + ":static_binding_missing")
        else:
            static.append(mounts[0])
        readers.append(
            {
                "name": name,
                "image": row["Image"],
                "started_at": row["State"]["StartedAt"],
            }
        )
    if static and len(set(static)) != 1:
        errors.append("reader_static_drift")
    if health.get("status") != "OK":
        errors.append("backup_health_not_ok")
    if (
        role.get("superuser") is not False
        or role.get("bypassrls") is not False
        or role.get("transaction_read_only") != "on"
        or role.get("forced_rls_tables", 0) <= 0
    ):
        errors.append("restricted_database_role_not_verified")
    if tls_http != "200":
        errors.append("local_verified_tls_not_healthy")
    reserve = 8 * GIB
    if candidate is not None:
        if (
            candidate.get("profile")
            not in {"rokkad-release-artifact/1", "rokkad-release-artifact/2"}
            or not re.fullmatch(r"[0-9a-f]{40}", candidate.get("source_commit", ""))
            or not re.fullmatch(
                r"sha256:[0-9a-f]{64}", candidate.get("image_config_digest", "")
            )
            or candidate.get("platform") != "linux/amd64"
        ):
            errors.append("invalid_candidate_manifest")
        sizes = [candidate.get(key) for key in ("archive_bytes", "image_virtual_bytes")]
        if any(type(size) is not int or not 0 < size <= 16 * GIB for size in sizes):
            errors.append("invalid_candidate_size")
        else:
            reserve = max(reserve, 5 * GIB + sum(sizes) + 128 * 1024**2)
    if free_bytes < reserve:
        errors.append("insufficient_staging_reserve")
    return {
        "profile": "rokkad-release-host-preflight/1",
        "read_only": True,
        "checks_passed": not errors,
        "errors": errors,
        "readers": readers,
        "free_bytes": free_bytes,
        "required_free_bytes": reserve,
        "backup_health": health.get("status"),
        "role": role,
        "local_verified_tls_http": tls_http,
        "candidate_source": candidate.get("source_commit") if candidate else None,
        "candidate_artifact_verified_by_this_check": False,
        "ci_acceptance_asserted": False,
        "deployed": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current-image", required=True)
    parser.add_argument("--candidate-manifest", type=Path)
    options = parser.parse_args()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", options.current_image):
        parser.error("Use the exact expected current image config digest")
    candidate = None
    if options.candidate_manifest:
        if (
            options.candidate_manifest.is_symlink()
            or options.candidate_manifest.stat().st_size > 256 * 1024
        ):
            raise ValueError("Expected bounded regular candidate metadata")
        candidate = json.loads(options.candidate_manifest.read_text())
    raw = subprocess.check_output(
        ["docker", "inspect", *READERS], text=True, timeout=15
    )
    rows = {row["Name"].lstrip("/"): row for row in json.loads(raw)}
    backup = subprocess.run(
        [sys.executable, str(ROOT / "scripts/check_backup_health.py")],
        capture_output=True,
        text=True,
        timeout=25,
    )
    health = json.loads(backup.stdout)
    probe = subprocess.run(
        ["docker", "exec", "-i", READERS[0], "python", "-"],
        input=ROLE_QUERY,
        capture_output=True,
        text=True,
        timeout=15,
    )
    role = json.loads(probe.stdout) if probe.returncode == 0 else {}
    tls = subprocess.run(
        [
            "curl",
            "--silent",
            "--show-error",
            "--max-time",
            "15",
            "--resolve",
            "rokkad.com:443:127.0.0.1",
            "--output",
            "/dev/null",
            "--write-out",
            "%{http_code}",
            "https://rokkad.com",
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    report = evaluate(
        rows,
        options.current_image,
        health,
        shutil.disk_usage(ROOT).free,
        role,
        tls.stdout.strip() if tls.returncode == 0 else "unavailable",
        candidate,
    )
    print(json.dumps(report, indent=2))
    return int(not report["checks_passed"])


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(
            json.dumps(
                {
                    "checks_passed": False,
                    "error_type": type(error).__name__,
                    "read_only": True,
                }
            )
        )
        raise SystemExit(1) from None
