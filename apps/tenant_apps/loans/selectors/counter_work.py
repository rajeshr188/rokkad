"""Current counter work from loan states and canonical contractual obligations."""

from django.db.models import Max
from django.utils import timezone

from apps.tenant_apps.loans.models import (
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanNotice,
    PawnLoanPayment,
    current_tenant_workspace_id,
)
from .current_position import get_current_state_position_overrides
from .obligation_state import get_obligation_states_for_loans


def get_workspace_counter_work(*, workspace, as_of_date=None, queryset=None):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Counter work requires the matching Workspace context.")
    today = as_of_date or timezone.localdate()
    queues = {
        key: {"key": key, "title": title, "rows": []}
        for key, title in (
            ("draft", "Drafts to review"),
            ("approved", "Awaiting disbursal"),
            ("due", "Payments due today"),
            ("overdue", "Overdue payments"),
            ("review", "Schedule needs review"),
        )
    }
    source = PawnLoan.objects.all() if queryset is None else queryset
    loans = list(
        source.filter(workspace=workspace, state__in=("DRAFT", "APPROVED", "ACTIVE"))
        .select_related("borrower", "current_balance")
        .order_by("loan_date", "pk")
    )
    active = [loan for loan in loans if loan.state == "ACTIVE"]
    current_ids = {
        loan.pk
        for loan in active
        if PawnLoanCurrentBalance.accepted_for(loan) is not None
    }
    current = (
        get_current_state_position_overrides(current_ids, as_of_date=today)
        if current_ids
        else None
    )
    states = get_obligation_states_for_loans(
        workspace=workspace,
        loan_ids=[loan.pk for loan in active if loan.pk not in current_ids],
        as_of_date=today,
    )
    for loan in loans:
        row = {"loan": loan, "date": loan.loan_date, "amount": None, "note": ""}
        if loan.state in ("DRAFT", "APPROVED"):
            queues[loan.state.lower()]["rows"].append(row)
            continue
        if current is not None and loan.pk in current_ids:
            position = current.positions.get(loan.pk)
            if position is None:
                queues["review"]["rows"].append(
                    {**row, "note": "Recorded balance unavailable for this date."}
                )
            elif position.overdue.total > 0:
                queues["overdue"]["rows"].append(
                    {
                        **row,
                        "date": position.maturity_date,
                        "recorded_principal": position.principal_outstanding,
                        "amount": position.overdue.total,
                        "note": "Recorded balance at maturity",
                    }
                )
            elif position.due_now.total > 0:
                queues["due"]["rows"].append(
                    {
                        **row,
                        "date": today,
                        "amount": position.due_now.total,
                        "note": "Recorded balance at maturity",
                    }
                )
            continue
        state = states[loan.pk]
        if (
            state.schedule_id is None
            or not state.obligations
            or state.integrity_findings
        ):
            row["note"] = (
                "No active repayment schedule or payment rows."
                if state.schedule_id is None or not state.obligations
                else "Repayment schedule has inconsistent allocations."
            )
            queues["review"]["rows"].append(row)
            continue
        today_amount = state.due_now.total - state.overdue.total
        if today_amount > 0:
            queues["due"]["rows"].append({**row, "date": today, "amount": today_amount})
        if state.overdue.total > 0:
            earliest = min(
                item.due_date
                for item in state.obligations
                if item.due_date < today and item.total > 0
            )
            queues["overdue"]["rows"].append(
                {**row, "date": earliest, "amount": state.overdue.total}
            )
    for queue in queues.values():
        queue["rows"].sort(key=lambda row: (row["date"], row["loan"].pk))
        queue["count"] = len(queue["rows"])
    return {"as_of_date": today, "queues": queues}


def add_follow_up_context(rows, *, workspace, today):
    """Enrich only the visible page. A notice request is not proof of delivery."""
    from apps.tenant_apps.loans.services.physical_verification import (
        unresolved_verifications,
    )

    ids = [row["loan"].pk for row in rows]
    receipts = dict(
        PawnLoanPayment.objects.filter(
            workspace=workspace,
            loan_id__in=ids,
            status=PawnLoanPayment.Status.RECORDED,
            payment_date__lte=today,
        )
        .values("loan_id")
        .annotate(last=Max("payment_date"))
        .values_list("loan_id", "last")
    )
    notices = dict(
        PawnLoanNotice.objects.filter(workspace=workspace, loan_id__in=ids)
        .values("loan_id")
        .annotate(last=Max("scheduled_for"))
        .values_list("loan_id", "last")
    )
    disputed = set(
        unresolved_verifications()
        .filter(session__workspace=workspace, collateral_item__loan_id__in=ids)
        .values_list("collateral_item__loan_id", flat=True)
    )
    for row in rows:
        pk = row["loan"].pk
        row.update(
            days_late=(today - row["date"]).days,
            last_receipt=receipts.get(pk),
            notice_date=notices.get(pk),
            custody_review=pk in disputed,
        )
