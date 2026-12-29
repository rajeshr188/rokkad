from datetime import date
import signal
import threading
import time

from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import PermissionDenied
from django.db import close_old_connections, connection, DatabaseError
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
            "--max-batches",
            type=int,
            default=1,
            help="Bound material one-shot work per Workspace (1-100). Stop early on idle or failure.",
        )
        parser.add_argument(
            "--material-changes",
            action="store_true",
            help="Use verified risk deadlines on explicitly selected Workspaces.",
        )
        parser.add_argument(
            "--defer-quiet",
            action="store_true",
            help="Pilot only on explicit Workspaces. Schedule matched quiet positions at the next known change.",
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
        limit = options["max_batches"]
        if not 1 <= limit <= 100 or (
            limit != 1 and (interval or not options["material_changes"])
        ):
            raise CommandError(
                "Use 1-100 batches. Multiple batches require a material one-shot run."
            )
        automatic = options["eligible_workspaces"]
        if options["material_changes"] and (automatic or options["defer_quiet"]):
            raise CommandError(
                "Material scheduling requires explicit Workspace IDs and no quiet pilot."
            )
        if options["defer_quiet"] and automatic:
            raise CommandError("Quiet scheduling requires explicit Workspace IDs.")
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
                        turn = {**options, "workspace_id": workspace_id}
                        result = (
                            self._material_turn(turn)
                            if options["material_changes"]
                            else self._run_batch(turn)
                        )
                        if result is None:
                            # A competing turn has its own receipt. Do not
                            # report this invocation as a successful refresh.
                            failures += 1
                            continue
                        progress = (
                            progress
                            or result["current"] > 0
                            or result.get("screened", 0) > 0
                        )
                        failures += len(result["errors"])
                    except CommandError as exc:
                        failures += 1
                        self.stderr.write(f"workspace={workspace_id} {exc}")
                    finally:
                        close_old_connections()
                if not interval:
                    if failures:
                        raise CommandError(
                            f"{failures} PawnLoan assessments or Workspace passes failed."
                        )
                    return
                record_pass("monitoring", scopes=list(workspace_ids), errors=failures)
                time.sleep(busy if progress else interval)
        except KeyboardInterrupt:
            if not interval and options["material_changes"]:
                raise CommandError(
                    "Material turn interrupted. Check outstanding work and retry."
                ) from None
            self.stdout.write("Monitoring stopped.")
        finally:
            if handles_termination:
                signal.signal(signal.SIGTERM, previous_handler)

    @staticmethod
    def _stop(signum, frame):
        raise KeyboardInterrupt

    def _material_turn(self, options):
        # Session lock spans independent per-loan commits. Process loss
        # releases it. Never hold a transaction across a worker turn.
        workspace = options["workspace_id"]
        key = [f"rokkad:material-monitoring:{workspace}"]
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(hashtextextended(%s, 0))", key)
            if not cursor.fetchone()[0]:
                self.stdout.write(f"workspace={workspace} skipped=overlap")
                return None
        try:
            for number in range(1, options["max_batches"] + 1):
                result = self._run_batch(options)
                if result["errors"]:
                    reason = "failure"
                    break
                if not result["selected"]:
                    reason = "idle"
                    break
            else:
                reason = "limit"
            if options["max_batches"] > 1:
                self.stdout.write(
                    f"workspace={workspace} batches={number} stopped={reason}"
                )
            return result
        finally:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_advisory_unlock(hashtextextended(%s, 0))", key
                )

    def _run_batch(self, options):
        started = time.monotonic()
        assessment_date = options["as_of"] or timezone.localdate()
        last = getattr(self, "_last_reconcile", {}).get(options["workspace_id"])
        reconcile = last is None or started - last >= RECONCILE_SECONDS
        try:
            result = reassess_pawn_loans_pass(
                workspace_id=options["workspace_id"],
                as_of_date=assessment_date,
                batch_size=options["batch_size"],
                reconcile=reconcile,
                defer_quiet=options.get("defer_quiet", False),
                material=options.get("material_changes", False),
            )
        except (RiskSnapshotRefreshError, DatabaseError, PermissionDenied) as exc:
            raise CommandError(str(exc)) from exc
        if reconcile:
            if not hasattr(self, "_last_reconcile"):
                self._last_reconcile = {}
            self._last_reconcile[options["workspace_id"]] = started
        self.stdout.write(
            self.style.SUCCESS(
                f"workspace={options['workspace_id']} selected={result['selected']} current={result['current']} errors={len(result['errors'])} as_of={assessment_date} elapsed_seconds={time.monotonic() - started:.3f}"
                + (f" screened={result['screened']}" if result.get("screened") else "")
            )
        )
        for row in result["errors"]:
            self.stderr.write(
                f"workspace={options['workspace_id']} loan={row['loan_id']} error={row['error']}"
            )
        return result
