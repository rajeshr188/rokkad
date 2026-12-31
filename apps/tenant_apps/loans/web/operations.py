"""Read-only operations, monitoring, and notice-ledger HTTP endpoints."""

from django.core.paginator import Paginator
from django.shortcuts import render

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.filters import (
    PawnLoanNoticeFilter,
)
from apps.tenant_apps.loans.models import (
    PawnLoanNotice,
)
from apps.tenant_apps.loans.selectors import (
    build_pawn_loan_notice_rows,
    get_pawn_loan_operations_snapshot,
)
from apps.tenant_apps.loans.services.pawn_notices import legacy_borrower_notice_retired
from apps.tenant_apps.loans.services.risk_communication_readiness import (
    get_email_provider_readiness,
)


@loans_setup_required
def pawn_operations_console(request):
    return render(
        request,
        "loans/setup/operations_console.html",
        {
            "snapshot": get_pawn_loan_operations_snapshot(),
            "email_provider": get_email_provider_readiness(),
        },
    )


@loans_setup_required
def pawn_loan_notice_list(request):
    notices = (
        PawnLoanNotice.objects.filter(workspace=request.loans_workspace)
        .select_related(
            "loan__borrower", "loan__current_balance", "loan__workspace", "created_by"
        )
        .order_by("-created_at", "-pk")
    )
    notice_filter = PawnLoanNoticeFilter(request.GET, queryset=notices)
    page_obj = Paginator(notice_filter.qs, 50).get_page(request.GET.get("page"))
    notice_rows = build_pawn_loan_notice_rows(page_obj.object_list)
    retryable_notice_ids = {
        row.notice.pk
        for row in notice_rows
        if row.status == "FAILED"
        and not row.notice.source_risk_alert_id
        and not legacy_borrower_notice_retired(row.notice.loan)
    }
    return render(
        request,
        "loans/setup/notices/list.html",
        {
            "notice_filter": notice_filter,
            "notice_rows": notice_rows,
            "retryable_notice_ids": retryable_notice_ids,
            "page_obj": page_obj,
        },
    )


@loans_setup_required
def pawn_operations_runbook(request):
    return render(request, "loans/setup/operations_runbook.html")


__all__ = [
    "pawn_loan_notice_list",
    "pawn_operations_console",
    "pawn_operations_runbook",
]
