from unittest.mock import patch
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from django.test import SimpleTestCase
from scripts import collect_system_health as collector
from apps.orgs.services.system_health import describe, system_health
from types import SimpleNamespace


class HealthTests(SimpleTestCase):
    def test_watchdog_and_remote_receipt(self):
        stamp = "2026-12-24T16:00:00+00:00"
        with TemporaryDirectory() as folder:
            path = Path(folder) / "health.json"
            path.write_text(
                json.dumps(
                    dict(
                        checked_at=stamp,
                        flags=["recent_bounced"],
                        queue={"sending_enabled": True, "private": "never display"},
                    )
                )
            )
            code, at = collector.mail(path)
            self.assertEqual(code, "bounce")
        run = SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                dict(
                    status="OK",
                    applied_remote_point=dict(
                        generated_at=stamp, over_four_hours=False
                    ),
                )
            ),
        )
        with (
            patch.object(collector, "unit", return_value=["ok", at]),
            patch.object(collector, "run", return_value=run),
        ):
            self.assertEqual(collector.backup(Path(".")), ["ok", at])
            run.stdout = json.dumps(dict(status="OK", latest_remote_evidence_at=stamp))
            self.assertEqual(collector.backup(Path(".")), ["backup_check"])
            run.stdout = json.dumps(
                dict(
                    status="OK",
                    applied_remote_point=dict(generated_at=stamp, over_four_hours=True),
                )
            )
            self.assertEqual(collector.backup(Path(".")), ["backup_check"])
            run.returncode = 2
            self.assertEqual(collector.backup(Path(".")), ["backup_check"])

    def test_collector_contract(self):
        now = int(time.time())
        ready = dict(pending=0, late=0, failed=0)
        samples = {
            "monitoring": dict(at=now, scopes=[1], errors=0),
            "reports": dict(
                at=now,
                active=[1, 2],
                reports=ready,
                exports=dict(pending=3, late=1, failed=0),
            ),
        }
        with (
            patch.object(collector, "receipt", side_effect=samples.get),
            patch.object(collector, "mail", return_value=["bounce", now]),
            patch.object(collector, "unit", return_value=["ok", now]),
            patch.object(collector, "backup", return_value=["timeout"]),
            patch.object(collector, "disk", return_value=["capacity", now, 50, 12000]),
        ):
            data = collector.collect(None, None)
            samples["monitoring"]["review_started"] = now - 901
            late = collector.collect(None, None)["rows"]["monitor"]
            self.assertEqual(describe("monitor", late, now)[0], "Stale")
        self.assertNotIn("scopes", json.dumps(data))
        self.assertNotIn("active", json.dumps(data))
        rows = data["rows"]
        self.assertEqual(
            [describe(k, v, now)[0] for k, v in rows.items()],
            [
                "Attention",
                "Healthy",
                "Attention",
                "Attention",
                "Healthy",
                "Failed",
                "Healthy",
                "Healthy",
            ],
        )
        self.assertEqual(describe("monitor", ["pass", now, 0, 0], now)[0], "Healthy")
        self.assertEqual(
            describe("exports", ["queue", now - 300, 0, 0, 0], now)[0], "Stale"
        )
        self.assertEqual(
            describe("disk", ["capacity", now, 80, 15000], now)[0], "Attention"
        )
        self.assertEqual(describe("backup", ["ok", now - 14400], now)[0], "Healthy")
        self.assertEqual(describe("backup", ["ok", now - 14401], now)[0], "Stale")

    def test_no_raw_input_and_no_false_green(self):
        admin = SimpleNamespace(
            is_authenticated=True, is_active=True, is_superuser=True
        )
        now = int(time.time())
        with (
            TemporaryDirectory() as d,
            self.settings(SYSTEM_HEALTH_FILE=Path(d) / "health"),
        ):
            path = Path(d) / "health"
            self.assertIsNone(system_health(actor=admin)["sampled"])
            for raw in (
                "{",
                " " * 9000,
                json.dumps(dict(at=now + 30, rows={})),
                json.dumps(dict(at=now - 500, rows={"mail": ["ok", now]})),
                json.dumps(
                    dict(
                        at=now, rows={"mail": ["private"], "backup": ["ok", "private"]}
                    )
                ),
            ):
                path.write_text(raw)
                result = system_health(actor=admin)
                self.assertEqual(result["issues"], 8)
                self.assertNotIn("private", str(result))

    def test_timer_and_backup_failures(self):
        ok = SimpleNamespace(returncode=0, stdout="")
        failed = SimpleNamespace(
            returncode=0, stdout="Result=timeout\nActiveState=failed"
        )
        with patch.object(collector, "run", side_effect=[ok, failed]):
            self.assertEqual(collector.backup(Path(".")), ["timeout"])
        done = SimpleNamespace(
            returncode=0, stdout="Result=success\nActiveState=inactive"
        )
        journal = SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                dict(
                    MESSAGE="Finished rokkad-storage-inventory.service.",
                    __REALTIME_TIMESTAMP="123000000",
                )
            ),
        )
        with patch.object(collector, "run", side_effect=[ok, done, journal]):
            self.assertEqual(collector.unit("storage-inventory"), ["ok", 123])

    def test_failed_probe_is_isolated(self):
        with (
            patch.object(collector, "receipt", side_effect=OSError),
            patch.object(collector, "unit", side_effect=OSError),
            patch.object(collector, "mail", side_effect=ValueError),
        ):
            rows = collector.collect(None, None)["rows"]
        self.assertEqual(rows["reports"], ["unavailable"])
        self.assertEqual(rows["mail"], ["unknown"])
        self.assertEqual(rows["disk"][0], "capacity")
