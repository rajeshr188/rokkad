"""Global, read-only platform console. No host commands or tenant queries."""

import json
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from apps.orgs.services.platform_console import require_console_access

CHECKS = {
    "monitor": ("Loan monitoring", 720, "pass"),
    "reports": ("Report preparation", 240, "queue"),
    "exports": ("Business exports", 240, "queue"),
    "mail": ("Email delivery", 900, "ok"),
    "whatsapp": ("WhatsApp receipts", 300, "ok"),
    "backup": ("Production backup", 4 * 3600, "ok"),
    "inventory": ("Storage inventory", 27 * 3600, "ok"),
    "disk": ("Disk capacity", 240, "capacity"),
}
STYLE = {
    "Healthy": "success",
    "Attention": "warning",
    "Failed": "danger",
    "Unknown": "secondary",
    "Stale": "warning",
    "Running": "info",
}
ALERTS = {
    "timer_off": ("Failed", "Schedule inactive"),
    "timeout": ("Failed", "Timeout"),
    "failed": ("Failed", "Last run failed"),
    "review_late": (
        "Failed",
        "Portfolio review overdue. Check the schedule and retry.",
    ),
    "backup_check": ("Attention", "Backup verification needs review"),
    "running": ("Running", "Check again after completion"),
    "disabled": ("Attention", "Sending disabled"),
    "bounce": ("Attention", "Unreviewed bounce"),
    "mail_alert": ("Attention", "Mail check flagged an issue"),
    "coverage": ("Unknown", "Coverage unavailable"),
    "unavailable": ("Unknown", "Worker receipt unavailable"),
}
UNKNOWN = ("Unknown", "No valid reading")


def describe(key, sample, now):
    if not isinstance(sample, list) or not sample or not isinstance(sample[0], str):
        return UNKNOWN
    code, *values = sample
    if any(type(v) is not int or not 0 <= v < 10**11 for v in values):
        return UNKNOWN
    if code in ALERTS:
        if code in ("disabled", "bounce", "mail_alert", "coverage"):
            if len(values) != 1 or not 0 <= now - values[0] <= CHECKS[key][1]:
                return "Stale", "Last check is out of date"
        return ALERTS[code]
    _, limit, expected = CHECKS[key]
    if (
        code != expected
        or len(values) != {"pass": 3, "queue": 4, "capacity": 3, "ok": 1}[code]
    ):
        return UNKNOWN
    age = now - values[0]
    if age < 0:
        return UNKNOWN
    if age > limit:
        return "Stale", "Last observation is overdue"
    if code == "queue":
        _, pending, late, failed = values
        details = [f"{pending} pending"]
        if late:
            details.append(f"{late} over 10 min")
        if failed:
            details.append(f"{failed} failed")
        return ("Attention" if late or failed else "Healthy"), " / ".join(details)
    if code == "pass":
        _, missing, errors = values
        if missing or errors:
            details = []
            if missing:
                details.append(
                    f"{missing} unmonitored workspace" + ("s" if missing != 1 else "")
                )
            if errors:
                details.append(f"{errors} assessment errors")
            return "Attention", " / ".join(details)
    if code == "capacity":
        _, used, free = values
        if used > 100:
            return UNKNOWN
        return (
            "Attention" if used >= 80 or free < 8192 else "Healthy"
        ), f"{used}% used / {free / 1024:.1f} GiB free"
    return "Healthy", (
        "Verified backup point within four hours"
        if key == "backup"
        else "Last check passed"
    )


def system_health(*, actor):
    require_console_access(actor)
    now = int(timezone.now().timestamp())
    path = Path(
        getattr(settings, "SYSTEM_HEALTH_FILE", "/run/rokkad-health/status.json")
    )
    try:
        with path.open("rb") as stream:
            raw = stream.read(8193)
        data = json.loads(raw) if len(raw) <= 8192 else {}
        stamp = data["at"]
        rows = data["rows"]
        if type(stamp) is not int or not 0 < stamp <= now or not isinstance(rows, dict):
            raise ValueError
    except OSError, ValueError, TypeError, KeyError, RecursionError:
        stamp, rows = None, {}
    stale = bool(stamp and now - stamp > 240)
    checks = []
    for key, (label, _, _) in CHECKS.items():
        sample = rows.get(key)
        status, detail = describe(key, sample, now)
        observed = None
        if status != "Unknown" and len(sample) > 1 and 0 < sample[1] <= now:
            observed = timezone.datetime.fromtimestamp(
                sample[1], tz=timezone.get_current_timezone()
            )
        if stale:
            status, detail = "Stale", "Collector update overdue"
        recent = None
        if observed and now - sample[1] < 60:
            recent = f"{now - sample[1]}s ago" if sample[1] < now else "Just now"
        checks.append(
            dict(
                label=label,
                status=status,
                style=STYLE[status],
                detail=detail,
                observed=observed,
                recent=recent,
            )
        )
    return dict(
        checks=checks,
        stale=stale,
        sampled=(
            timezone.datetime.fromtimestamp(stamp, tz=timezone.get_current_timezone())
            if stamp
            else None
        ),
        issues=sum(c["status"] not in ("Healthy", "Running") for c in checks),
    )
