"""Read-only diagnostics in explicitly selected restricted Workspace contexts."""

import json
from collections import Counter
from dataclasses import asdict
from itertools import batched
from time import perf_counter

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.checks import check_restricted_runtime_role
from apps.tenancy.context import workspace_context, current_workspace_id
from apps.tenant_apps.loans.models import PawnLoan
from apps.tenant_apps.loans.selectors.monitoring_comparison import (
    compare_batch,
    open_alert_profile,
)
from apps.tenant_apps.loans.selectors.monitoring_readiness import (
    get_monitoring_readiness,
)


def compare_live(workspace_id, *, alerts=False):
    """Read a coherent database snapshot and emit only aggregate parity counts."""
    if connection.in_atomic_block or check_restricted_runtime_role(
        None, databases=["default"]
    ):
        raise CommandError("Use a separate restricted runtime connection.")
    counts = Counter(
        active=0,
        matched=0,
        different=0,
        coverage_matched=0,
        coverage_different=0,
        no_current_snapshot=0,
        quiet_at_midnight=0,
        quiet_loan_nights=0,
    )
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        with workspace_context(workspace_id):
            if not Company.objects.filter(pk=workspace_id).exists():
                raise CommandError("Workspace not found.")
            day = timezone.localdate()
            if alerts:
                profile = open_alert_profile(workspace_id, day)
                if timezone.localdate() != day:
                    raise CommandError("The review crossed midnight. Retry.")
                return profile
            ids = (
                PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE")
                .order_by("pk")
                .values_list("pk", flat=True)
            )
            for batch in batched(ids.iterator(chunk_size=1000), 1000):
                measured, quiet = compare_batch(workspace_id, batch, day)
                counts.update(measured)
                counts["quiet_at_midnight"] += len(quiet)
                counts["quiet_loan_nights"] += sum(quiet.values())
            if timezone.localdate() != day:
                raise CommandError("The comparison crossed midnight. Retry.")
    return dict(counts)


class Command(BaseCommand):
    help = "Report monitoring coverage, pending work and configured assignment; never refresh or post."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, action="append", required=True)

        review = parser.add_mutually_exclusive_group()
        review.add_argument(
            "--alert-profile",
            action="store_true",
            help="Group open alerts by saved support, age and next check.",
        )
        review.add_argument(
            "--compare-live",
            action="store_true",
            help="Compare current calculated-metal reads to V14 in a read-only transaction.",
        )

    def handle(self, *args, **options):
        if current_workspace_id() is not None or any(
            pk < 1 for pk in options["workspace_id"]
        ):
            raise CommandError(
                "Use explicit positive Workspace IDs outside an existing Workspace context."
            )
        for workspace_id in dict.fromkeys(options["workspace_id"]):
            started = perf_counter()
            if options["compare_live"] or options["alert_profile"]:
                self.stdout.write(
                    json.dumps(
                        dict(
                            workspace=workspace_id,
                            comparison=compare_live(
                                workspace_id, alerts=options["alert_profile"]
                            ),
                            elapsed_seconds=round(perf_counter() - started, 4),
                        ),
                        sort_keys=True,
                    )
                )
                continue
            with workspace_context(workspace_id):
                try:
                    workspace = Company.objects.get(pk=workspace_id)
                except Company.DoesNotExist as exc:
                    raise CommandError("Workspace not found.") from exc
                result = get_monitoring_readiness(
                    workspace=workspace, include_scopes=False
                )
                self.stdout.write(
                    json.dumps(
                        dict(
                            workspace=workspace_id,
                            lifecycle=workspace.lifecycle_state,
                            assignment=result["assignment"],
                            summary=asdict(result["summary"]),
                            pending=result["pending_count"],
                            last_attempt=result["last_attempt"],
                            eligible_now=result["eligible_now"],
                            deferred_material=result["deferred_material"],
                            oldest_due_at=result["oldest_due_at"],
                            deferred_quiet=result["deferred_quiet"],
                            deferred_errors=result["deferred_errors"],
                            next_retry_at=result["next_retry_at"],
                            last_success=result["last_success"],
                            oldest_pending_assessment=result[
                                "oldest_pending_assessment"
                            ],
                            oldest_unassessed_loan=result["oldest_unassessed_loan"],
                            elapsed_seconds=round(perf_counter() - started, 4),
                        ),
                        default=str,
                        sort_keys=True,
                    )
                )
