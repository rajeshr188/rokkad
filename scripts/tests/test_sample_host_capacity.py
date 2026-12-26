from collections import Counter
import json
from unittest import TestCase
from unittest.mock import patch

from scripts import sample_host_capacity as capacity


class CapacitySamplingTests(TestCase):
    def test_report_contains_only_known_codes_and_counts(self):
        rows = {
            "backup": ["timeout"],
            "monitor": ["pass", 1, 0, 0],
            "exports": ["queue", 2, 0, 1, 0],
            "reports": ["queue", 2, 0, "private", 0],
            "unrelated": ["private"],
        }
        self.assertEqual(
            capacity.health(rows),
            {key: rows[key] for key in ("backup", "monitor", "exports")},
        )
        self.assertEqual(capacity.health({"backup": ["private"]}), {})
        self.assertEqual(capacity.health({"backup": ["ok", True]}), {})

    def test_counter_filter_retains_units_and_omits_unknowns(self):
        with patch.object(
            capacity.Path,
            "read_text",
            return_value="Cached: 20 kB\nPss: 7 kB\nprivate: label",
        ):
            self.assertEqual(
                capacity.counters("/proc/meminfo", {"Pss", "Cached"}),
                {"Pss": 7, "Cached": 20},
            )

    def test_no_raw_ssh_error_and_no_unbounded_retry(self):
        with (
            patch.object(
                capacity.subprocess, "check_output", side_effect=OSError("private")
            ),
            patch("builtins.print") as printed,
        ):
            capacity.observe("example", False)
        printed.assert_called_once()
        row = json.loads(printed.call_args.args[0])
        self.assertEqual(set(row), {"at", "unavailable"})

    def test_summary_does_not_count_prior_ooms_or_bridge_resets(self):
        row = dict(
            at=10,
            btime=1,
            oom_kill=3,
            pswpin=100,
            pswpout=90,
            memory_kib={"MemTotal": 100, "MemAvailable": 35},
            disk_free=200,
            disk_total=500,
            postgres={"wal_reset": 5, "wal_bytes": 100},
            health={"backup": ["timeout"]},
        )
        self.assertIsNone(capacity.summarize([row])["oom_kill"]["increase"])
        result = capacity.summarize(
            [
                row,
                {"unavailable": True},
                dict(
                    row, at=610, pswpin=102, postgres={"wal_reset": 5, "wal_bytes": 115}
                ),
                dict(
                    row,
                    at=910,
                    btime=2,
                    oom_kill=5,
                    postgres={"wal_reset": 8, "wal_bytes": 500},
                ),
            ]
        )
        self.assertEqual(result["oom_kill"], {"increase": 0, "intervals": 1})
        self.assertEqual(result["wal_bytes"], {"increase": 15, "intervals": 1})
        self.assertEqual(result["pswpin"]["increase"], 2)
        self.assertEqual(result["min_available_percent"], 35)
        self.assertEqual(result["min_disk_free_percent"], 40)
        self.assertEqual(result["longest_gap_seconds"], 600)
        self.assertEqual(result["unavailable"], 1)
        self.assertEqual(result["backup_states"], {"timeout": 3})

    def test_seven_days_without_catch_up_bursts(self):
        for pause in (0, 900):
            now = 0
            counts = Counter()

            def collect(args, **kwargs):
                nonlocal now
                self.assertIn("StrictHostKeyChecking=yes", args)
                self.assertIn("BatchMode=yes", args)
                self.assertEqual(kwargs["timeout"], 45)
                counts["detail"] += int("--detailed" in args)
                counts["calls"] += 1
                if counts["calls"] == 1:
                    now += pause
                return b'{"at": 1}'

            def advance(seconds):
                nonlocal now
                self.assertEqual(seconds, 300)
                now += seconds

            with (
                patch.object(capacity.subprocess, "check_output", collect),
                patch.object(capacity.time, "time", lambda: now),
                patch.object(capacity.time, "sleep", advance),
                patch("builtins.print", lambda *args, **kwargs: None),
            ):
                capacity.observe("example", True)
            self.assertEqual(counts, {"detail": 168, "calls": 2016 - pause // 300})
