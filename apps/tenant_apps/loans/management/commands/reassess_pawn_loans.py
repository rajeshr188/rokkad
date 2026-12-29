from datetime import date
import signal
import threading
import time

from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import PermissionDenied
from django.db import close_old_connections, DatabaseError
from django.utils import timezone

from apps.orgs.services.monitoring_scope import eligible_workspace_ids
from apps.orgs.services.worker_health import record_pass
from apps.tenant_apps.loans.services.risk_snapshots import (
    RiskSnapshotRefreshError,
    require_current_assessment_date,
)
from apps.tenant_apps.loans.services.risk_jobs import reassess_pawn_loans_pass
from apps.tenant_apps.loans.services.risk_scheduling import RECONCILE_SECONDS


class Command(BaseCommand):
    help = "Refresh a bounded batch of active loans per eligible or explicitly selected Workspace."

    def add_arguments(self, parser):
        parser.add_argument(
            "--eligible-workspaces",
            action="store_true",
            help="Discover writable customer Workspaces at the start of each round.",
        )
        parser.add_argument(
            "--workspace-id",
            type=int,
            action="append",
            nargs="+",
            help="Explicit Workspace ID; repeat this option to process a bounded turn for each.",
        )
        parser.add_argument(
            "--as-of",
            type=date.fromisoformat,
            help="Live refresh date; only today's local date is accepted.",
        )
        parser.add_argument("--batch-size", type=int, default=100)
        parser.add_argument(
            "--review-portfolio",
            action="store_true",
            help="Pilot only on explicit Workspaces. Review the active book once in bounded pages.",
        )
        parser.add_argument(
            "--repeat-seconds",
            type=int,
            default=0,
            help="Idle/error retry interval, 60-86400 seconds. Zero runs one pass per Workspace.",
        )
        parser.add_argument(
            "--busy-seconds",
            type=int,
            default=1,
            help="Pause between rounds while assessments succeed (1-60 seconds).",
        )

    def handle(self, *args, **options):
        interval = options["repeat_seconds"]
        if interval and (
            interval < 60 or interval > 86400 or options["as_of"] is not None
        ):
            raise CommandError(
                "Repeat interval must be 60–86400 seconds and cannot use --as-of."
            )
        automatic = options["eligible_workspaces"]
        if options["review_portfolio"] and (automatic or interval):
            raise CommandError("Portfolio review requires an explicit one-shot scope.")
        supplied_ids = options["workspace_id"]
        if automatic == (supplied_ids is not None):
            raise CommandError("Choose either --eligible-workspaces or --workspace-id.")
        groups = (
            (supplied_ids,) if isinstance(supplied_ids, int) else (supplied_ids or ())
        )
        workspace_ids = tuple(
            dict.fromkeys(
                value
                for group in groups
                for value in (group if isinstance(group, (list, tuple)) else (group,))
            )
        )
        busy = options["busy_seconds"]
        if (
            any(value < 1 for value in workspace_ids)
            or not 1 <= options["batch_size"] <= 1000
        ):
            raise CommandError(
                "Use positive Workspace IDs and a batch size from 1 to 1000."
            )
        if (not automatic and not workspace_ids) or not 1 <= busy <= 60:
            raise CommandError(
                "Specify a Workspace and a busy interval from 1 to 60 seconds."
            )
        if options["as_of"] is not None:
            try:
                require_current_assessment_date(options["as_of"])
            except RiskSnapshotRefreshError as exc:
                raise CommandError(str(exc)) from exc
        previous_handler = None
        self._last_reconcile = {}
        handles_termination = threading.current_thread() is threading.main_thread()
        if handles_termination:
            previous_handler = signal.signal(signal.SIGTERM, self._stop)
        started = int(time.time())
        review_clock = time.monotonic()
        try:
            while True:
                if automatic:
                    close_old_connections()
                    try:
                        workspace_ids = eligible_workspace_ids()
                    finally:
                        close_old_connections()
                    # Recheck missed invalidations immediately on reactivation.
                    for pk in self._last_reconcile.keys() - set(workspace_ids):
                        del self._last_reconcile[pk]
                progress, failures = False, 0
                for workspace_id in workspace_ids:
                    close_old_connections()
                    try:
                        result = self._run_batch(
                            {**options, "workspace_id": workspace_id}
                        )
                        progress = progress or result["current"] > 0
                        failures += result.get(
                            "error_count", len(result["errors"])
                        ) + result.get("skipped", 0)
                    except CommandError as exc:
                        failures += 1
                        self.stderr.write(f"workspace={workspace_id} {exc}")
                    finally:
                        close_old_connections()
                if options["review_portfolio"]:
                    # Finish the book even after a deadline miss. A slow catch-up
                    # must not hide the delay or discard committed observations.
                    late = time.monotonic() - review_clock > 15 * 60
                    record_pass(
                        "monitoring",
                        scopes=list(workspace_ids),
                        errors=failures + int(late),
                        review_started=started,
                    )
                    if late:
                        raise CommandError(
                            "Portfolio review exceeded 15 minutes. Check missed "
                            f"observations and repeat the scan. Failed or skipped: {failures}."
                        )
                if not interval:
                    if failures:
                        raise CommandError(
                            f"{failures} PawnLoan assessments or Workspace passes failed."
                        )
                    return
                record_pass("monitoring", scopes=list(workspace_ids), errors=failures)
                time.sleep(busy if progress else interval)
        except KeyboardInterrupt:
            if options["review_portfolio"]:
                raise CommandError("Portfolio review interrupted. Repeat the scan.")
            self.stdout.write("Monitoring stopped.")
        finally:
            if handles_termination:
                signal.signal(signal.SIGTERM, previous_handler)

    @staticmethod
    def _stop(signum, frame):
        raise KeyboardInterrupt

    def _run_batch(self, options):
        started = time.monotonic()
        assessment_date = options["as_of"] or timezone.localdate()
        last = getattr(self, "_last_reconcile", {}).get(options["workspace_id"])
        reconcile = not options.get("review_portfolio") and (
            last is None or started - last >= RECONCILE_SECONDS
        )
        try:
            result = reassess_pawn_loans_pass(
                workspace_id=options["workspace_id"],
                as_of_date=assessment_date,
                batch_size=options["batch_size"],
                reconcile=reconcile,
                review_portfolio=options.get("review_portfolio", False),
            )
        except (RiskSnapshotRefreshError, DatabaseError, PermissionDenied) as exc:
            raise CommandError(str(exc)) from exc
        if reconcile:
            if not hasattr(self, "_last_reconcile"):
                self._last_reconcile = {}
            self._last_reconcile[options["workspace_id"]] = started
        self.stdout.write(
            self.style.SUCCESS(
                f"workspace={options['workspace_id']} selected={result['selected']} current={result['current']} errors={result.get('error_count',len(result['errors']))} as_of={assessment_date} elapsed_seconds={time.monotonic() - started:.3f}"
            )
        )
        if "reviewed" in result:
            self.stdout.write(
                f"reviewed={result['reviewed']} skipped={result['skipped']}"
            )
        for row in result["errors"]:
            self.stderr.write(
                f"workspace={options['workspace_id']} loan={row['loan_id']} error={row['error']}"
            )
        return result
