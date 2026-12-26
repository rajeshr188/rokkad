"""One ordinary restricted worker for temporary Form E reports."""

import signal
import threading
import time

from apps.orgs.services.worker_health import record_pass
from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections
from apps.orgs.models import Company
from apps.tenant_apps.data_portability.simple_business_jobs import process_workbook_pass
from apps.tenant_apps.loans.services.pledge_book_reports import process_report_pass
from apps.tenant_apps.loans.services.loan_report_jobs import (
    process_report_pass as process_summary_pass,
)


class Command(BaseCommand):
    help = "Prepare Form E PDFs, Excel workbooks and portfolio summaries per explicitly selected Workspace; optionally repeat."

    def add_arguments(self, parser):
        scope = parser.add_mutually_exclusive_group(required=True)
        scope.add_argument("--workspace-id", type=int, nargs="+")
        scope.add_argument(
            "--all-workspaces",
            action="store_true",
            help="Explicitly admit authorized report requests from all Workspaces, including new ones.",
        )
        parser.add_argument("--repeat-seconds", type=int, default=0)

    def handle(self, *args, **options):
        ids = tuple(dict.fromkeys(options["workspace_id"] or ()))
        interval = options["repeat_seconds"]
        if (
            (not ids and not options["all_workspaces"])
            or any(pk < 1 for pk in ids)
            or (interval and not 5 <= interval <= 300)
        ):
            raise CommandError(
                "Use explicit positive Workspace IDs and a repeat interval of 5–300 seconds."
            )
        stopping = sleeping = False

        def request_stop(signum, frame):
            nonlocal stopping
            stopping = True
            # Interrupt only the idle sleep. Let a claimed job finish normally.
            if sleeping:
                raise KeyboardInterrupt

        handles_term = (
            interval and threading.current_thread() is threading.main_thread()
        )
        delay = interval
        next_sample = 0
        if handles_term:
            previous_handler = signal.signal(signal.SIGTERM, request_stop)
        try:
            while not stopping:
                busy = False
                scopes = (
                    tuple(
                        Company.all_objects.order_by("pk").values_list("pk", flat=True)
                    )
                    if options["all_workspaces"]
                    else ids
                )
                for workspace_id in scopes:
                    if stopping:
                        return
                    close_old_connections()
                    try:
                        completed = process_report_pass(workspace_id=workspace_id)
                        if completed:
                            busy = True
                            self.stdout.write(
                                f"workspace={workspace_id} report_processed=1"
                            )
                        if stopping:
                            return
                        if process_summary_pass(workspace_id=workspace_id):
                            busy = True
                            self.stdout.write(
                                f"workspace={workspace_id} summary_processed=1"
                            )
                        if stopping:
                            return
                        if process_workbook_pass(workspace_id=workspace_id):
                            busy = True
                            self.stdout.write(
                                f"workspace={workspace_id} workbook_processed=1"
                            )
                    finally:
                        close_old_connections()
                if not interval or stopping:
                    return
                if options["all_workspaces"] and time.monotonic() >= next_sample:
                    record_pass("reports", scopes=scopes)
                    next_sample = time.monotonic() + 60
                if busy:
                    delay = interval
                sleeping = True
                if not stopping:
                    time.sleep(delay)
                sleeping = False
                if not busy:
                    delay = min(delay * 2, max(interval, 30))
        except KeyboardInterrupt:
            self.stdout.write("Report worker stopped.")
        finally:
            if handles_term:
                signal.signal(signal.SIGTERM, previous_handler)
