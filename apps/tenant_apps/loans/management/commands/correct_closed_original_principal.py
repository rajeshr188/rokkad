"""Apply owner-confirmed issue amounts from a legacy workbook extract."""

import csv
import re
import sys

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.models import HistoricalLoanImport, LoanChangeLog
from apps.tenant_apps.loans.services.closed_principal_corrections import (
    KIND,
    PROFILE,
    corrections,
    principal_amount,
)
from apps.tenant_apps.loans.services.history_setup import require_history_setup_access


class Command(BaseCommand):
    help = "Dry-run or apply closed-loan principal corrections from source_id,original_principal CSV on stdin."

    def add_arguments(self, parser):
        parser.add_argument("workspace")
        parser.add_argument("--actor-email", required=True)
        parser.add_argument("--workbook-sha256", required=True)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *, workspace, actor_email, workbook_sha256, apply, **options):
        if not re.fullmatch(r"[a-f0-9]{64}", workbook_sha256):
            raise CommandError("Supply the SHA-256 of the reviewed workbook.")
        reader = csv.DictReader(sys.stdin)
        if reader.fieldnames != ["source_id", "original_principal"]:
            raise CommandError("Expected source_id,original_principal CSV on stdin.")
        amounts = {}
        for row in reader:
            source = row["source_id"]
            if (
                None in row
                or not re.fullmatch(r"girvi_loan:[0-9]+", source or "")
                or source in amounts
            ):
                raise CommandError(
                    f"Invalid or repeated source identity on line {reader.line_num}."
                )
            try:
                amounts[source] = principal_amount(row["original_principal"])
            except ValueError as exc:
                raise CommandError(
                    f"Invalid principal on line {reader.line_num}."
                ) from exc
        if not amounts:
            raise CommandError("No corrections supplied.")
        company = Company.all_objects.get(slug=workspace)
        actor = get_user_model().objects.get(email__iexact=actor_email)
        with workspace_context(company.pk), transaction.atomic():
            require_history_setup_access(company.pk, actor, read_only=not apply)
            origins = (
                HistoricalLoanImport.objects.filter(
                    workspace=company,
                    loan__is_imported_closed_position=True,
                    loan__state="CLOSED",
                    archive_evidence__workspace=company,
                    archive_evidence__source_id__in=amounts,
                )
                .select_related("archive_evidence", "loan")
                .order_by("pk")
            )
            if apply:
                origins = origins.select_for_update(of=("self",))
            origins = list(origins)
            ids = {row.archive_evidence.source_id for row in origins}
            if len(origins) != len(ids) or ids != amounts.keys():
                raise CommandError(
                    "The input does not match distinct accepted closed loans in this Workspace."
                )
            existing = {}
            for log in corrections().filter(
                workspace=company, loan_id__in=[row.loan_id for row in origins]
            ):
                if log.loan_id in existing:
                    raise CommandError(
                        "A closed loan already has conflicting corrections."
                    )
                existing[log.loan_id] = log.metadata
            pending = []
            for origin in origins:
                source = origin.archive_evidence.source_id
                metadata = {
                    "profile": PROFILE,
                    "before": None,
                    "after": str(amounts[source]),
                    "source_id": source,
                    "workbook_sha256": workbook_sha256,
                }
                if origin.loan_id in existing:
                    if existing[origin.loan_id] != metadata:
                        raise CommandError(
                            "A loan already has a different principal correction."
                        )
                    continue
                if origin.loan.principal_amount is not None:
                    raise CommandError(
                        "A matched loan already has original principal at admission."
                    )
                pending.append(
                    LoanChangeLog(
                        workspace=company,
                        loan_id=origin.loan_id,
                        actor=actor,
                        event_kind=KIND,
                        from_state="CLOSED",
                        to_state="CLOSED",
                        reason="Original issue amount confirmed against the legacy workbook.",
                        metadata=metadata,
                    )
                )
            if apply:
                LoanChangeLog.objects.bulk_create(pending, batch_size=1000)
        action = "Applied" if apply else "Ready to apply"
        self.stdout.write(
            f"{action} {len(pending)} corrections. Already present: {len(existing)}."
        )
