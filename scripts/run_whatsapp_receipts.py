"""Host runner proposal: one isolated, sequential receipt cycle; never sends."""

import argparse
import json
import re
import secrets
import signal
import subprocess

WEB = "rokkad-production-web-1"
JOB = "rokkad-whatsapp-receipts-run"
LABEL = "com.rokkad.job"
OWNER = "com.rokkad.invocation"
BOOTSTRAP = r"""
import contextlib, io, json, os, sys, time

def reconcile_scopes(scopes, limit, command, close):
    results = []
    for scope in scopes:
        started = time.monotonic()
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                command("reconcile_platform_whatsapp_receipts", workspace_id=scope,
                        limit=limit, skip_checks=True, stdout=io.StringIO(), stderr=io.StringIO())
        except Exception:
            results.append({"workspace_id": scope, "status": "failed"})
        else:
            results.append({"workspace_id": scope, "status": "complete"})
        finally:
            close()
        results[-1]["seconds"] = round(time.monotonic() - started, 3)
    return results

def main():
    request = json.load(sys.stdin)
    os.environ.update(request["environment"])
    sys.path.insert(0, os.getcwd())
    try:
        from scripts.start_web import check_runtime
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            check_runtime()
        from django.core.management import call_command
        from django.db import connections
        rows = reconcile_scopes(request["workspace_ids"], request["limit"], call_command, connections.close_all)
    except Exception:
        print(json.dumps({"status": "startup_failed"}), flush=True)
        return 1
    print(json.dumps({"scopes": rows}), flush=True)
    return int(any(row["status"] != "complete" for row in rows))

if __name__ == "__main__":
    sys.exit(main())
"""


def inspect(name, *, missing=False):
    result = subprocess.run(
        ["docker", "inspect", name], capture_output=True, text=True, timeout=15
    )
    if result.returncode:
        if missing:
            return None
        raise RuntimeError("Required container inspection failed")
    return json.loads(result.stdout)[0]


def identity(web):
    return web["Id"], web["Image"], web["State"]["StartedAt"]


def specification(web, workspace_ids, limit, invocation):
    if (
        not 1 <= len(workspace_ids) <= 3
        or len(set(workspace_ids)) != len(workspace_ids)
        or any(type(value) is not int or value <= 0 for value in workspace_ids)
        or type(limit) is not int
        or not 1 <= limit <= 100
    ):
        raise RuntimeError(
            "Use one to three explicit distinct Workspaces and limit 1-100"
        )
    if not web["State"]["Running"] or web["HostConfig"].get("Privileged"):
        raise RuntimeError("Expected a running unprivileged production reader")
    image = web["Image"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise RuntimeError("An immutable installed image is required")
    user = web["Config"].get("User", "")
    if not user or user.split(":")[0] in {"0", "root"}:
        raise RuntimeError("The production reader must use a non-root user")
    environment = dict(value.split("=", 1) for value in web["Config"]["Env"])
    if any(
        key.startswith("DB_MIGRATION_") and value for key, value in environment.items()
    ):
        raise RuntimeError("Owner credentials are forbidden")
    if not (environment.get("DB_RUNTIME_USER") or environment.get("DB_USER")):
        raise RuntimeError("A restricted runtime identity is required")
    if environment.get("DJANGO_SETTINGS_MODULE", "").endswith(".migration"):
        raise RuntimeError("Migration settings are forbidden")
    network = web["HostConfig"]["NetworkMode"]
    if not network or network in {"host", "none", "default", "bridge"}:
        raise RuntimeError("Use the existing explicit production network")
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        JOB,
        "--pull=never",
        "--label",
        f"{LABEL}=whatsapp-receipts",
        "--label",
        f"{OWNER}={invocation}",
        "--memory",
        "512m",
        "--memory-swap",
        "512m",
        "--cpus",
        ".5",
        "--pids-limit",
        "128",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,mode=1777,size=64m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--network",
        network,
        "--log-driver",
        "none",
        "--user",
        user,
        "--workdir",
        web["Config"].get("WorkingDir") or "/code",
    ]
    for mount in web["Mounts"]:
        if mount["Type"] not in {"bind", "volume"}:
            raise RuntimeError("Unexpected production mount type")
        source = mount["Name"] if mount["Type"] == "volume" else mount["Source"]
        if (
            "," in source
            or "," in mount["Destination"]
            or source.endswith("docker.sock")
        ):
            raise RuntimeError("Unsafe reader mount")
        args.extend(
            [
                "--mount",
                f"type={mount['Type']},source={source},target={mount['Destination']},readonly",
            ]
        )
    for host in web["HostConfig"].get("ExtraHosts") or []:
        args.extend(["--add-host", host])
    args.extend(["--entrypoint", "python", image, "-c", BOOTSTRAP])
    return args, {
        "environment": environment,
        "workspace_ids": workspace_ids,
        "limit": limit,
    }


def cleanup(invocation):
    pending = inspect(JOB, missing=True)
    if pending is None:
        return
    labels = pending["Config"].get("Labels") or {}
    if labels.get(LABEL) != "whatsapp-receipts" or labels.get(OWNER) != invocation:
        # Another concurrent invocation owns it. Never stop that process.
        return
    subprocess.run(
        ["docker", "stop", "--time", "10", pending["Id"]],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=20,
        check=True,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", type=int, nargs="+", required=True)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument(
        "--check", action="store_true", help="Inspect metadata only; do not run a job"
    )
    options = parser.parse_args(argv)
    invocation = secrets.token_hex(16)
    web = inspect(WEB)
    args, request = specification(web, options.workspace_id, options.limit, invocation)
    if options.check:
        print(
            json.dumps(
                {
                    "check_only": True,
                    "image": web["Image"],
                    "workspace_ids": options.workspace_id,
                    "limit": options.limit,
                    "memory_bytes": 512 * 1024**2,
                    "extra_swap": False,
                    "cpus": 0.5,
                    "sequential": True,
                    "same_runtime_environment": True,
                    "same_runtime_network": True,
                    "readonly_mount_count": len(web["Mounts"]),
                    "credentials_in_arguments": False,
                    "runtime_guard_executed": False,
                }
            )
        )
        return 0
    if inspect(JOB, missing=True) is not None:
        raise RuntimeError("A receipt cycle already exists; inspect it before retrying")
    if identity(inspect(WEB)) != identity(web):
        raise RuntimeError("Production reader changed during preflight")

    def terminate(*unused):
        raise KeyboardInterrupt

    previous = signal.signal(signal.SIGTERM, terminate)
    try:
        # Credentials travel only in stdin. Never print Docker stderr or the request.
        result = subprocess.run(
            args, input=json.dumps(request), text=True, capture_output=True, timeout=75
        )
        try:
            report = json.loads(result.stdout)
            rows = report["scopes"]
            if [row["workspace_id"] for row in rows] != options.workspace_id:
                raise ValueError("Unexpected scope report")
            safe = [
                {"workspace_id": row["workspace_id"], "status": row["status"]}
                for row in rows
                if row["status"] in {"complete", "failed"}
            ]
            if len(safe) != len(rows):
                raise ValueError("Unexpected cycle result")
            print(json.dumps({"scopes": safe}))
        except ValueError, KeyError, TypeError:
            print(json.dumps({"status": "receipt_cycle_failed"}))
            return 1
        return int(
            result.returncode != 0 or any(row["status"] != "complete" for row in safe)
        )
    except KeyboardInterrupt, subprocess.TimeoutExpired:
        print(json.dumps({"status": "receipt_cycle_interrupted"}))
        return 1
    finally:
        signal.signal(signal.SIGTERM, previous)
        cleanup(invocation)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError, subprocess.SubprocessError, ValueError, KeyError:
        raise SystemExit(
            "Receipt runner failed; private configuration was not printed"
        ) from None
