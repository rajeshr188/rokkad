"""Collect aggregate Linode counters via pinned SSH. No host installation or writes."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import time

SERVICES = {
    "web": "rokkad-production-web-1",
    "monitoring": "rokkad-production-monitoring-1",
    "reports": "rokkad-production-reports-1",
    "db": "rokkad-nanode-production-db",
    "proxy": "rokkad-nanode-production-proxy",
}
READ_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    IndexError,
    subprocess.SubprocessError,
)


def counters(path, keys):
    result = {}
    for line in Path(path).read_text().splitlines():
        key, *rest = line.split()
        key = key.rstrip(":")
        if key in keys:
            result[key] = int(rest[0])
    return result


def container(pid, detailed):
    if pid <= 0:
        return None
    path = Path(f"/proc/{pid}/cgroup").read_text().strip()
    if not path.startswith("0::/") or path == "0::/":
        return None
    relative = path.removeprefix("0::/")
    group = Path("/sys/fs/cgroup") / relative
    result = {
        "pid": pid,
        "bytes": int((group / "memory.current").read_text()),
        "swap": int((group / "memory.swap.current").read_text()),
        **counters(group / "memory.stat", {"inactive_file", "anon"}),
        **counters(group / "memory.events", {"oom_kill", "max"}),
        **counters(group / "cpu.stat", {"usage_usec", "throttled_usec"}),
    }
    if detailed:
        totals = {"Pss": 0, "Rss": 0, "SwapPss": 0}
        for process in (group / "cgroup.procs").read_text().split():
            try:
                row = counters(f"/proc/{int(process)}/smaps_rollup", totals)
            except ProcessLookupError:
                continue
            except FileNotFoundError:
                continue
            for name, value in row.items():
                totals[name] += value
        result["process_kib"] = totals
    return result


def health(rows):
    # No scope identifiers, raw diagnostic strings, paths or customer records.
    result = {}
    for key, code, size in (
        ("monitor", "pass", 4),
        ("reports", "queue", 5),
        ("exports", "queue", 5),
        ("backup", "ok", 2),
    ):
        values = rows.get(key)
        if not isinstance(values, list) or not values:
            continue
        if key == "backup" and values[0] in (
            "timeout",
            "failed",
            "running",
            "backup_check",
        ):
            result[key] = [values[0]]
        elif (
            len(values) == size
            and values[0] == code
            and all(type(n) is int and n >= 0 for n in values[1:])
        ):
            result[key] = values
    return result


def output(*args):
    return subprocess.check_output(
        args, text=True, timeout=8, stderr=subprocess.DEVNULL
    )


def sample(detailed):
    total, used, free = shutil.disk_usage("/")
    result = {
        "at": int(time.time()),
        "disk_free": free,
        "disk_total": total,
        "disk_used": used,
        "memory_kib": counters(
            "/proc/meminfo",
            {"MemTotal", "MemAvailable", "Cached", "SReclaimable", "SwapFree"},
        ),
        **counters("/proc/vmstat", {"pswpin", "pswpout", "oom_kill"}),
        **counters("/proc/stat", {"btime"}),
    }
    try:
        receipt = json.loads(Path("/run/rokkad-health/status.json").read_text())
        result["health"] = health(receipt["rows"])
        result["health_at"] = int(receipt["at"])
    except READ_ERRORS:
        result["health"] = None
    try:
        pids = output(
            "docker", "inspect", "-f", "{{.State.Pid}}", *SERVICES.values()
        ).split()
        for name, pid in zip(SERVICES, pids, strict=True):
            try:
                result[name] = container(int(pid), detailed)
            except READ_ERRORS:
                result[name] = None
    except READ_ERRORS:
        result["containers_unavailable"] = True
    try:
        sql = "SELECT wal_bytes,numbackends,temp_bytes,extract(epoch from pg_stat_wal.stats_reset)::bigint FROM pg_stat_wal, pg_stat_database d WHERE d.datname=current_database()"
        data = output(
            "docker",
            "exec",
            "-e",
            "PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=2000",
            SERVICES["db"],
            "sh",
            "-c",
            'exec psql -XwqAt -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"',
            "stats",
            sql,
        )
        result["postgres"] = dict(
            zip(
                ("wal_bytes", "connections", "temp_bytes", "wal_reset"),
                map(int, data.strip().split("|")),
                strict=True,
            )
        )
    except READ_ERRORS:
        result["postgres"] = None
    return result


def observe(host, week):
    # Read the reviewed program once. Never re-read changing files between calls.
    source = Path(__file__).read_bytes()
    start = time.time()
    last_hour = None
    for _ in range(7 * 24 * 12):
        now = time.time()
        hour = int(now // 3600)
        command = [
            "ssh",
            "-T",
            "-o",
            "BatchMode=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UpdateHostKeys=no",
            "-o",
            "ConnectTimeout=8",
            "--",
            host,
            "python3 -IB - --local",
        ]
        if hour != last_hour:
            command.append("--detailed")
        try:
            result = json.loads(
                subprocess.check_output(
                    command, input=source, timeout=45, stderr=subprocess.DEVNULL
                )
            )
            if not isinstance(result, dict) or type(result.get("at")) is not int:
                raise ValueError
            last_hour = hour
        except READ_ERRORS:
            result = {"at": int(now), "unavailable": True}
        print(json.dumps(result, separators=(",", ":")), flush=True)
        if not week:
            return
        following = start + (int((time.time() - start) // 300) + 1) * 300
        if following >= start + 7 * 86400:
            return
        time.sleep(max(0, following - time.time()))
        if time.time() >= start + 7 * 86400:
            return


def summarize(rows):
    """Use observed intervals only. Never bridge reboots or counter resets."""
    samples = [row for row in rows if not row.get("unavailable")]
    result = {"observations": len(samples), "unavailable": len(rows) - len(samples)}
    if not samples:
        return result

    def delta(series, identity, name):
        differences = [
            current[name] - prior[name]
            for prior, current in zip(series, series[1:])
            if prior
            and current
            and prior[identity] == current[identity]
            and current[name] >= prior[name]
        ]
        return {
            "intervals": len(differences),
            "increase": sum(differences) if differences else None,
        }

    gaps = [b["at"] - a["at"] for a, b in zip(samples, samples[1:])]
    postgres = [s.get("postgres") for s in samples]
    result.update(
        first=samples[0]["at"],
        last=samples[-1]["at"],
        longest_gap_seconds=max(gaps, default=None),
        gaps_over_ten_minutes=sum(seconds > 600 for seconds in gaps),
        postgres_observations=sum(bool(row) for row in postgres),
        peak_connections=max(
            (row["connections"] for row in postgres if row and "connections" in row),
            default=None,
        ),
        min_available_percent=round(
            min(
                100 * row["memory_kib"]["MemAvailable"] / row["memory_kib"]["MemTotal"]
                for row in samples
            ),
            2,
        ),
        min_disk_free_percent=round(
            min(100 * row["disk_free"] / row["disk_total"] for row in samples), 2
        ),
        wal_bytes=delta(postgres, "wal_reset", "wal_bytes"),
        backup_states={},
    )
    for key in ("oom_kill", "pswpin", "pswpout"):
        result[key] = delta(samples, "btime", key)
    receipts = [(row["at"], health(row.get("health") or {})) for row in samples]
    for _, rows_at_time in receipts:
        state = rows_at_time.get("backup", ["unknown"])[0]
        result["backup_states"][state] = result["backup_states"].get(state, 0) + 1

    # These are sampled gauges. Never sum repeated receipts as separate jobs.
    result["receipts"] = {}
    for key, fields in (
        ("monitor", ("missing", "errors")),
        ("reports", ("pending", "late", "failed")),
        ("exports", ("pending", "late", "failed")),
        ("backup", ()),
    ):
        readings = [
            (at - row[1], row[2:])
            for at, snapshot in receipts
            if (row := snapshot.get(key)) and len(row) > 1 and 0 < row[1] <= at
        ]
        result["receipts"][key] = {
            "observations": len(readings),
            "max_age_seconds": max((age for age, _ in readings), default=None),
            **{
                f"peak_{field}": max((v[i] for _, v in readings), default=None)
                for i, field in enumerate(fields)
            },
        }
    for name in SERVICES:
        available = [row[name] for row in samples if row.get(name)]
        result[name] = {
            "observations": len(available),
            "peak_bytes": max((row["bytes"] for row in available), default=None),
            "peak_swap": max((row["swap"] for row in available), default=None),
            "peak_working_set_bytes": max(
                (
                    max(0, row["bytes"] - row["inactive_file"])
                    for row in available
                    if "inactive_file" in row
                ),
                default=None,
            ),
            "peak_pss_kib": max(
                (
                    row["process_kib"]["Pss"]
                    for row in available
                    if "process_kib" in row
                ),
                default=None,
            ),
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--local", action="store_true", help="Sample this Linux host once"
    )
    mode.add_argument("--summary", type=Path, help="Summarize a local JSONL capture")
    mode.add_argument("--ssh", help="Existing pinned operator SSH destination")
    parser.add_argument(
        "--detailed", action="store_true", help="Include process PSS in local sample"
    )
    parser.add_argument(
        "--week",
        action="store_true",
        help="Observe over SSH every five minutes for seven days",
    )
    args = parser.parse_args()
    if args.summary:
        with args.summary.open(encoding="utf-8-sig") as capture:
            print(
                json.dumps(
                    summarize([json.loads(line) for line in capture if line.strip()]),
                    indent=2,
                )
            )
    elif args.local:
        print(json.dumps(sample(args.detailed)))
    else:
        observe(args.ssh, args.week)
