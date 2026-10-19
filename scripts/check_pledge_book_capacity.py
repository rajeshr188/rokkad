"""Explicit, fictional Form E capacity check; not an automatic large-load test.

Run this single method with Django test settings on an isolated test database.
"""

import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import fitz
from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.tenant_apps.loans.documents.pledge_book_compact import (
    render_compact_pledge_book,
)
from apps.tenant_apps.loans.selectors.pledge_book import (
    pledge_book_report,
    check_working_report_unchanged,
)
from apps.tenant_apps.loans.tests import test_pledge_book_compact as fixtures


def peak_rss_mib():
    """Native process high-water mark; includes fixture/test-runner memory."""
    import os

    if os.name != "nt":
        import resource
        import sys

        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(value / (1024**2 if sys.platform == "darwin" else 1024), 1)
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t)
            for name in (
                "peak",
                "working",
                "peak_paged",
                "paged",
                "peak_nonpaged",
                "nonpaged",
                "pagefile",
                "peak_pagefile",
            )
        ]

    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    ctypes.windll.kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    function = ctypes.windll.psapi.GetProcessMemoryInfo
    function.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not function(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb
    ):
        raise ctypes.WinError()
    return round(counters.peak / 1024**2, 1)


class PledgeBookCapacity(fixtures.CompactPledgeBookTests):
    def test_capacity(self):
        self.assertTrue(connection.settings_dict["NAME"].startswith("test_"))
        self.assertIn(connection.settings_dict["HOST"], {"127.0.0.1", "localhost"})
        output = Path("outputs/form-e-compact-20261019")
        output.mkdir(parents=True, exist_ok=True)
        metrics = []
        role = connection.ops.quote_name("pledge_capacity_" + uuid4().hex)
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE ROLE {role} NOLOGIN NOSUPERUSER NOBYPASSRLS")
            cursor.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
            cursor.execute(f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {role}")
        previous = 1
        try:
            for count in (100, 500, 1000, 10000):
                # Fixture insertion is not part of the export measurement.
                # Avoid repeatedly compiling bulk INSERT triggers in this
                # synthetic cohort, then restore the original query setting.
                with connection.cursor() as cursor:
                    cursor.execute("SHOW jit")
                    previous_jit = cursor.fetchone()[0]
                    cursor.execute("SELECT set_config('jit', 'off', true)")
                try:
                    self.add_native_loans(count - previous)
                finally:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            "SELECT set_config('jit', %s, true)", [previous_jit]
                        )
                print("FORM_E_FIXTURE_READY", count, flush=True)
                previous = count
                with connection.cursor() as cursor:
                    cursor.execute(f"SET LOCAL ROLE {role}")
                started = perf_counter()
                try:
                    with CaptureQueriesContext(connection) as queries:
                        report = pledge_book_report(
                            **self.report_options(exporting=True)
                        )
                        read_time = [0.0]
                        original = iter(report.entries)

                        def timed():
                            while True:
                                begin = perf_counter()
                                try:
                                    row = next(original)
                                except StopIteration:
                                    return
                                read_time[0] += perf_counter() - begin
                                yield row

                        report.entries = timed()
                        with render_compact_pledge_book(report) as document:
                            check_working_report_unchanged(
                                report, workspace=self.tenant
                            )
                            generation = perf_counter() - started
                            document.seek(0, 2)
                            size = document.tell()
                            document.seek(0)
                            with fitz.open(
                                stream=document.read(), filetype="pdf"
                            ) as pdf:
                                references = []
                                register_pages = 0
                                for page in pdf:
                                    text = page.get_text()
                                    if "Pledge no." in text:
                                        register_pages += 1
                                        references.extend(
                                            line
                                            for line in text.splitlines()
                                            if line.isdecimal() and len(line) == 5
                                        )
                                self.assertEqual(len(references), count)
                                self.assertEqual(len(set(references)), count)
                                pages = len(pdf)
                    row = dict(
                        loans=count,
                        generation_seconds=round(generation, 3),
                        reader_seconds=round(read_time[0], 3),
                        queries=len(queries),
                        sql_seconds=round(
                            sum(float(query["time"]) for query in queries), 3
                        ),
                        register_pages=register_pages,
                        total_pages=pages,
                        bytes=size,
                        peak_process_rss_mib=peak_rss_mib(),
                        basis="Fictional native loans; restricted SELECT-only role; local machine",
                    )
                    metrics.append(row)
                    (output / "capacity.json").write_text(
                        json.dumps(metrics, indent=2), encoding="utf-8"
                    )
                    print("FORM_E_CAPACITY", json.dumps(row), flush=True)
                finally:
                    with connection.cursor() as cursor:
                        cursor.execute("RESET ROLE")
        finally:
            with connection.cursor() as cursor:
                cursor.execute("RESET ROLE")
                cursor.execute(f"DROP OWNED BY {role}")
                cursor.execute(f"DROP ROLE {role}")
