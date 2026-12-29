"""Host timer. Publish only short codes, counts and timestamps to the web container."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

READ_ERRORS = (OSError, ValueError, subprocess.TimeoutExpired, RecursionError)


def run(*args):
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        timeout=10,
        env={**os.environ, "LC_ALL": "C", "TZ": "UTC"},
    )


def unit(name):
    if run("systemctl", "is-active", "--quiet", "rokkad-" + name + ".timer").returncode:
        return ["timer_off"]
    result = run(
        "systemctl",
        "show",
        "rokkad-" + name + ".service",
        "-p",
        "Result,ActiveState,ExecMainExitTimestamp",
    )
    if result.returncode:
        raise ValueError
    fields = dict(line.split("=", 1) for line in result.stdout.splitlines())
    if fields["ActiveState"] in ("activating", "active"):
        return ["running"]
    if fields["Result"] != "success":
        return ["timeout" if fields["Result"] == "timeout" else "failed"]
    if not fields.get("ExecMainExitTimestamp"):
        # systemd can unload a successful oneshot. Only accept a recorded finish.
        history = run(
            "journalctl",
            "-u",
            "rokkad-" + name + ".service",
            "-t",
            "systemd",
            "-o",
            "json",
            "-n",
            "8",
            "--no-pager",
        )
        if history.returncode:
            raise ValueError
        for line in reversed(history.stdout.splitlines()):
            event = json.loads(line)
            message = event.get("MESSAGE", "")
            if message.startswith("Finished rokkad-" + name + ".service"):
                return ["ok", int(event["__REALTIME_TIMESTAMP"]) // 1000000]
            if "Failed" in message or "Starting" in message or "timed out" in message:
                break
        raise ValueError
    return [
        "ok",
        int(
            datetime.strptime(
                fields["ExecMainExitTimestamp"], "%a %Y-%m-%d %H:%M:%S %Z"
            )
            .replace(tzinfo=timezone.utc)
            .timestamp()
        ),
    ]


def receipt(name):
    result = run(
        "docker",
        "exec",
        f"rokkad-production-{name}-1",
        "cat",
        f"/tmp/rokkad-{name}.json",
    )
    if result.returncode:
        return {}
    return json.loads(result.stdout)


def count(value):
    if type(value) is not int or not 0 <= value < 10**11:
        raise ValueError
    return value


def backup(root):
    state = unit("production-backup")
    if state[0] != "ok":
        return state
    result = run(
        str(root / "run-backup-ipv4"), str(root / "scripts/check_backup_health.py")
    )
    report = json.loads(result.stdout)
    if result.returncode or report["status"] != "OK":
        return ["backup_check"]
    # An upload/retention retry can freshly verify an old generation.
    point = report.get("applied_remote_point")
    if not isinstance(point, dict) or point.get("over_four_hours") is not False:
        return ["backup_check"]
    generated = datetime.fromisoformat(point["generated_at"])
    if generated.tzinfo is None:
        return ["backup_check"]
    return ["ok", int(generated.timestamp())]


def mail(path):
    report = json.loads(path.read_text())
    flags = report["flags"]
    if (
        not isinstance(flags, list)
        or type(report["queue"]["sending_enabled"]) is not bool
    ):
        raise ValueError
    code = "ok"
    if not report["queue"]["sending_enabled"]:
        code = "disabled"
    elif flags:
        code = "bounce" if flags == ["recent_bounced"] else "mail_alert"
    return [code, int(datetime.fromisoformat(report["checked_at"]).timestamp())]


def disk():
    total, used, free = shutil.disk_usage("/")
    percent = (100 * used + used + free - 1) // (used + free)
    return ["capacity", int(time.time()), percent, free // (1024**2)]


def collect(root, mail_path):
    rows = {}

    def read(key, fn):
        try:
            rows[key] = fn()
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            AttributeError,
            RecursionError,
            ZeroDivisionError,
            subprocess.TimeoutExpired,
        ):
            rows[key] = ["unknown"]

    def worker(name):
        try:
            data = receipt(name)
            if isinstance(data, dict):
                return data
        except READ_ERRORS:
            pass
        return {}

    reports = worker("reports")
    monitor = worker("monitoring")

    def coverage():
        if not monitor:
            return ["unavailable"]
        observed = count(monitor.get("review_started", monitor["at"]))
        if observed > count(monitor["at"]):
            return ["unavailable"]
        if not reports or not 0 <= time.time() - count(reports["at"]) <= 240:
            return ["coverage", observed]
        missing = set(map(count, reports["active"])) - set(
            map(count, monitor["scopes"])
        )
        return ["pass", observed, len(missing), count(monitor["errors"])]

    def queue(name):
        if not reports:
            return ["unavailable"]
        return [
            "queue",
            count(reports["at"]),
            *(count(reports[name][k]) for k in ("pending", "late", "failed")),
        ]

    read("monitor", coverage)
    read("reports", lambda: queue("reports"))
    read("exports", lambda: queue("exports"))
    read("mail", lambda: mail(mail_path))
    read("whatsapp", lambda: unit("whatsapp-receipts"))
    read("backup", lambda: backup(root))
    read("inventory", lambda: unit("storage-inventory"))
    read("disk", disk)
    return dict(at=int(time.time()), rows=rows)


if __name__ == "__main__":
    root = Path(os.environ["ROKKAD_OPERATOR_ROOT"])
    data = collect(root, Path(os.environ["ROKKAD_MAIL_HEALTH"]))
    target = Path("/run/rokkad-health/status.json")
    partial = target.with_suffix(".tmp")
    partial.write_text(json.dumps(data))
    partial.chmod(0o644)
    partial.replace(target)
