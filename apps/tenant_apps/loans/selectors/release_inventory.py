"""Dated release evidence. Reads never approve actions or change source history."""

from collections import Counter
from datetime import date
from itertools import batched

from django.db.models import Count, Q
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    FundingLoan,
    HistoricalLoanEvidence,
    KhataAccount,
    PaperBacklogCheckpoint,
    PawnLoan,
    current_tenant_workspace_id,
)
from .continuation import resolve_loan_continuation
from .directory import unadmitted_historical_records
from .evidence_quality import loan_evidence_quality
from apps.tenant_apps.loans.services.servicing_eligibility import servicing_eligibility


def loan_cohort_inventory():
    """Current migration census. Dimensions overlap and contain no borrower details."""
    from apps.tenant_apps.loans.services.closed_principal_corrections import corrections
    from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Release inventory requires an active Workspace context.")
    loans = PawnLoan.objects.filter(workspace_id=workspace_id)
    current = Q(current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE)
    audit = corrections().filter(workspace_id=workspace_id)

    def state_counts(model):
        return dict(
            model.objects.filter(workspace_id=workspace_id)
            .values("state")
            .annotate(count=Count("pk"))
            .order_by("state")
            .values_list("state", "count")
        )

    return dict(
        workspace_id=workspace_id,
        generated_at=timezone.now(),
        khata_accounts=state_counts(KhataAccount),
        funding_loans=state_counts(FundingLoan),
        paper_checkpoints=state_counts(PaperBacklogCheckpoint),
        # One row per observed combination. NULL means no balance row, never zero due.
        balance_cohorts=list(
            loans.values("state", "current_balance__source")
            .annotate(count=Count("pk"))
            .order_by("state", "current_balance__source")
        ),
        loans=loans.aggregate(
            total=Count("pk"),
            current_versioned=Count(
                "pk", filter=current & Q(product_version__isnull=False)
            ),
            current_without_version=Count(
                "pk", filter=current & Q(product_version__isnull=True)
            ),
            product_backed=Count("pk", filter=Q(product_version__isnull=False)),
            closed_position=Count("pk", filter=Q(is_imported_closed_position=True)),
            historical_import=Count("pk", filter=Q(historical_import__isnull=False)),
            paper=Count("pk", filter=Q(policy_snapshot__basis="RECORDED_CONTRACT")),
            numeric=Count("pk", filter=Q(sequence_number__isnull=False)),
            other_printed=Count(
                "pk", filter=Q(sequence_number__isnull=True, loan_number__isnull=False)
            ),
        ),
        closed_principal_audit=audit.aggregate(
            entries=Count("pk"),
            affected_loans=Count("loan_id", distinct=True),
            workbook_digests=Count("metadata__workbook_sha256", distinct=True),
            outside_closed_unknown=Count(
                "pk",
                filter=~Q(
                    loan__state="CLOSED",
                    loan__is_imported_closed_position=True,
                    loan__principal_amount__isnull=True,
                ),
            ),
        ),
        scope=(
            "Overlapping current counts only. Paper checkpoints are historical entries, "
            "not unique books. Counts do not establish settlement, custody return "
            "or workbook completeness."
        ),
    )


def loan_release_inventory(*, as_of_date, summary_only=False):
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Release inventory requires an active Workspace context.")
    if type(as_of_date) is not date or as_of_date > timezone.localdate():
        raise ValueError(
            "Release inventory requires a reporting date no later than today."
        )
    loans = PawnLoan.objects.filter(workspace_id=workspace_id)
    archives = HistoricalLoanEvidence.objects.filter(workspace_id=workspace_id)
    census = dict(
        ordinary_states={
            r["state"]: r["count"]
            for r in loans.values("state").annotate(count=Count("pk"))
        },
        archive_snapshots=archives.count(),
        unadmitted_archive_identities=unadmitted_historical_records(
            workspace_id
        ).count(),
    )
    counts, rows = Counter(), []
    selected = (
        loans.filter(state__in=("ACTIVE", "CLOSED"))
        .select_related("policy_snapshot", "disbursal_snapshot", "risk_snapshot")
        .prefetch_related("loan_events", "collateral_items", "transaction_reviews")
        .order_by("pk")
    )
    for loan in selected.iterator(chunk_size=100):
        row = dict(loan_id=loan.pk, number=loan.loan_number, state=loan.state)
        try:
            continuation = resolve_loan_continuation(loan, as_of_date=as_of_date)
        except ValueError as exc:
            row.update(calculation="UNAVAILABLE", blocker=str(exc))
            quality = loan_evidence_quality(
                loan,
                as_of_date=as_of_date,
                calculation_status="UNAVAILABLE",
                calculation_message=str(exc),
            )
        else:
            contract = continuation.contract
            row.update(
                calculation="SUPPORTED",
                contract_profile=contract.profile,
                origin_kind=contract.origin_kind,
                financial_history_from=contract.financial_history_from,
                recorded_due=continuation.recorded_balance.total_due,
                collection_due=continuation.collection_balance.total_due,
                eligible_unposted_interest=(
                    continuation.recognition.additional_interest
                    if continuation.recognition.collection_eligible
                    else None
                ),
                recognition_adapter=continuation.recognition.adapter,
                earlier_financial_history_available=contract.origin_kind
                != "MIGRATION_OPENING",
            )
            quality = loan_evidence_quality(
                loan,
                as_of_date=as_of_date,
                calculation_status="SUPPORTED",
                financial_history_from=contract.financial_history_from,
                principal_history_basis=(
                    "VERIFIED_TERMINAL_POSITION"
                    if contract.profile
                    in {"loan-terminal-position/1", "loan-closed-position/1"}
                    else (
                        "OPENING_CHECKPOINT"
                        if contract.origin_kind == "MIGRATION_OPENING"
                        else "ORIGINAL_PAYOUT"
                    )
                ),
            )
        # Calculation, books and valuation are independent. No stored risk refresh.
        row["transactions"] = quality["transactions"]
        row["assessment"] = quality["assessment"]["status"]
        row["valuation"] = quality["valuation"]["status"]
        row["servicing_prerequisites"] = {}
        if loan.state == "ACTIVE" and row["calculation"] == "SUPPORTED":
            for operation in ("REPAYMENT", "FULL_RELEASE", "RENEWAL", "AUCTION"):
                result = servicing_eligibility(
                    loan,
                    operation=operation,
                    purpose="CURRENT",
                    effective_date=as_of_date,
                )
                row["servicing_prerequisites"][operation] = dict(
                    clear=result.ready, blockers=[b.code for b in result.blockers]
                )
        counts["calculation:" + row["calculation"]] += 1
        counts["contract:" + row.get("contract_profile", "UNAVAILABLE")] += 1
        counts["transactions:" + row["transactions"]["status"]] += 1
        counts["assessment:" + row["assessment"]] += 1
        counts["valuation:" + row["valuation"]] += 1
        if not summary_only:
            rows.append(row)
    return dict(
        format="loan-release-inventory/1",
        workspace_id=workspace_id,
        as_of_date=as_of_date,
        generated_at=timezone.now(),
        census=census,
        cohorts=dict(sorted(counts.items())),
        loans=rows,
        automatic_conversion=False,
        action_authorization=False,
        staff_acceptance=False,
        scope="Ordinary active/closed loan calculation and factual prerequisites; draft/approval states and retained archive identities are counted separately. Commands retain authorization, chronology, allocation, valuation, custody and legal checks.",
    )


def loan_identity_inventory():
    """Aggregate exact source keys and verified positions without promoting claims."""
    from .archive import closed_position_summaries, historical_loan_summary

    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Loan inventory requires an active Workspace.")
    loans = PawnLoan.objects.filter(workspace_id=workspace_id)
    sources = HistoricalLoanEvidence.objects.filter(workspace_id=workspace_id)
    keys = sources.order_by().values("source_namespace", "source_system", "source_id")
    groups = keys.annotate(versions=Count("pk"))
    pending = unadmitted_historical_records(workspace_id)
    identities = groups.count()
    unresolved = pending.count()
    conflicts = sum(
        historical_loan_summary(document)["date_conflict"]
        for document in pending.values_list("document", flat=True).iterator(
            chunk_size=100
        )
    )
    positions = loans.filter(is_imported_closed_position=True).order_by("pk")
    unknown = missing = invalid = 0

    for batch in batched(positions.iterator(chunk_size=100), 100):
        for row in closed_position_summaries(list(batch)).values():
            if row["review_source"]:
                invalid += 1
                continue
            unknown += row["principal_at_entry"] is None
            missing += not row["pledged_articles"]
    repeated_numbers = (
        loans.exclude(loan_number__isnull=True)
        .exclude(loan_number="")
        .order_by()
        .values("series_id", "loan_number")
        .annotate(matches=Count("pk"))
        .filter(matches__gt=1)
    )
    return dict(
        workspace_id=workspace_id,
        repeated_numbers_in_series=repeated_numbers.count(),
        ordinary_loans=loans.count(),
        closed_positions=positions.count(),
        invalid_positions=invalid,
        unknown_entry_principal=unknown,
        positions_without_pledge_summary=missing,
        snapshots=sources.count(),
        source_identities=identities,
        identities_with_multiple_snapshots=groups.filter(versions__gt=1).count(),
        identities_matching_origins=identities - unresolved,
        unadmitted_identities=unresolved,
        unadmitted_date_conflicts=conflicts,
        scope="Exact source keys only. Multiple versions do not establish duplicate loans. Unadmitted claims require independent admission checks.",
    )
