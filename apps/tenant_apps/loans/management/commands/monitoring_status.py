"""Read-only diagnostics in explicitly selected restricted Workspace contexts."""

import json
from collections import Counter
from dataclasses import asdict
from decimal import Decimal, ROUND_HALF_UP
from itertools import batched
from time import perf_counter

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.checks import check_restricted_runtime_role
from apps.tenancy.context import workspace_context, current_workspace_id
from apps.tenant_apps.loans.models import LoanRiskSnapshot, PawnLoan
from apps.tenant_apps.loans.selectors.live_risk import live_risk, quiet_midnights
from apps.tenant_apps.loans.selectors.rate_impact import (
    get_loan_coverage,
    projected_positions,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import current_snapshot_filter
from apps.tenant_apps.loans.selectors.monitoring_readiness import (
    get_monitoring_readiness,
)


def _coverage_matches(reading, directory, result):
    if (
        reading is None
        or directory is None
        or reading.saved_at is not None
        or directory.saved_at is not None
        or directory.ltv != reading.ltv
        or directory.exposure != reading.exposure
        or directory.collateral != reading.collateral
        or directory.ltv_flag != reading.ltv_flag
    ):
        return False
    ratio = result.collateral.ltv.ltv_ratio
    return (
        reading.recorded_due == result.exposure
        and reading.flags == result.assessment.flags
        and reading.reference_ltv == result.collateral.ltv.allowed_ltv_ratio
        and reading.days_past_due == result.days_past_due
        and reading.performance_class == result.assessment.performance_class
        and reading.ltv == ratio
        and reading.exposure == (result.exposure if ratio is not None else None)
        and reading.collateral
        == (result.collateral.eligible_collateral_value if ratio is not None else None)
    )


def compare_live(workspace_id):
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
            ids = (
                PawnLoan.objects.filter(workspace_id=workspace_id, state="ACTIVE")
                .order_by("pk")
                .values_list("pk", flat=True)
            )
            for batch in batched(ids.iterator(chunk_size=1000), 1000):
                rows, errors = live_risk(batch)
                counts["active"] += len(batch)
                counts["excluded"] += len(errors)
                counts["historical"] += len(batch) - len(rows) - len(errors)
                if not rows:
                    continue
                loans = PawnLoan.objects.filter(workspace_id=workspace_id, pk__in=rows)
                readings, _ = projected_positions(loans, today=day)
                directory = get_loan_coverage(
                    loans, workspace_id=workspace_id, today=day
                )
                aligned = set()
                for pk, result in rows.items():
                    same = _coverage_matches(
                        readings.get(pk), directory.get(pk), result
                    )
                    counts["coverage_matched" if same else "coverage_different"] += 1
                    if same:
                        aligned.add(pk)
                saved = LoanRiskSnapshot.objects.filter(
                    current_snapshot_filter(day),
                    workspace_id=workspace_id,
                    loan_id__in=rows,
                ).defer("source_provenance", "error_message", "explanations")
                counts["no_current_snapshot"] += len(rows) - len(saved)
                matched = {}
                for snapshot in saved:
                    result = rows[snapshot.loan_id]
                    ratio = result.collateral.ltv.ltv_ratio
                    if ratio is not None:
                        ratio = ratio.quantize(
                            Decimal("0.00000001"), rounding=ROUND_HALF_UP
                        )
                    assessment = result.assessment
                    same = (
                        snapshot.exposure == result.exposure
                        and snapshot.days_past_due == result.days_past_due
                        and snapshot.days_to_maturity == assessment.days_to_maturity
                        and snapshot.collateral_value
                        == result.collateral.eligible_collateral_value
                        and snapshot.ltv_ratio == ratio
                        and snapshot.assessment_fingerprint == assessment.fingerprint
                        and snapshot.performance_class == assessment.performance_class
                        and snapshot.flags == list(assessment.flags)
                        and snapshot.action_hint == assessment.action_hint
                        and snapshot.severity == assessment.severity
                    )
                    counts["matched" if same else "different"] += 1
                    if same and snapshot.loan_id in aligned:
                        matched[snapshot.loan_id] = result
                quiet = quiet_midnights(matched, day=day)
                counts["quiet_at_midnight"] += len(quiet)
                counts["quiet_loan_nights"] += sum(quiet.values())
            if timezone.localdate() != day:
                raise CommandError("The comparison crossed midnight. Retry.")
    return dict(counts)


class Command(BaseCommand):
    help = "Report monitoring coverage, pending work and configured assignment; never refresh or post."

    def add_arguments(self, parser):
        parser.add_argument("--workspace-id", type=int, action="append", required=True)

        parser.add_argument(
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
            if options["compare_live"]:
                self.stdout.write(
                    json.dumps(
                        dict(
                            workspace=workspace_id,
                            comparison=compare_live(workspace_id),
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
