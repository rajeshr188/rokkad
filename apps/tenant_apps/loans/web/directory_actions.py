"""List actions prepare ordinary workflows; selection never releases a loan."""

from urllib.parse import urlencode

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.services.collateral_media import PawnCollateralMediaError
from apps.tenant_apps.loans.services.directory_actions import (
    MAX_SELECTED_LOANS,
    reminder_pages,
    render_selected_labels,
    second_reminder_pages,
    selected_loans,
)
from .counter_navigation import counter_return


@loans_workspace_required
@require_POST
@never_cache
def selected_action(request):
    workspace = request.loans_workspace
    action = request.POST.get("action")
    ids = request.POST.getlist("loans")
    return_to = counter_return(request) or reverse(
        "workspace_loans:pawn_loan_list", args=[workspace.slug]
    )
    try:
        if action == "settle":
            from .settlements import parse_selection, selection_url

            request.loans_workspace_access.require("workspace.transfer")
            request.loans_workspace_access.require("loan.release")
            from ..models import PawnLoan

            try:
                ids = parse_selection(ids)
            except ValueError as exc:
                raise ValueError(
                    "Check the number of selected loans and remove duplicates."
                ) from exc
            if not ids or PawnLoan.objects.filter(
                workspace=workspace, pk__in=ids
            ).count() != len(ids):
                raise ValueError("Choose loans from this workspace.")
            return redirect(selection_url(workspace, ids, timezone.localdate()))
        if action == "labels":

            def target(loan):
                return (
                    request.build_absolute_uri(
                        reverse(
                            "workspace_loans:pawn_loan_detail",
                            args=[workspace.slug, loan.pk],
                        )
                    )
                    + "#collateral-gallery"
                )

            content = render_selected_labels(
                workspace=workspace, actor=request.user, loan_ids=ids, qr_target=target
            )
            response = HttpResponse(content, content_type="application/pdf")
            response["Content-Disposition"] = content_disposition_header(
                False, "selected-loans-collateral-labels.pdf"
            )
            response["X-Content-Type-Options"] = "nosniff"
            return response
        if action == "second_reminder":
            notice_date = timezone.localdate()
            pages = second_reminder_pages(
                workspace=workspace,
                actor=request.user,
                loan_ids=ids,
                as_of_date=notice_date,
            )
            return render(
                request,
                "loans/pawn/second_reminder_print.html",
                {
                    "pages": pages,
                    "notice_date": notice_date,
                    "return_to": return_to,
                    "allow_preprinted": workspace.slug == "jcl",
                },
            )
        loans = selected_loans(
            workspace=workspace, actor=request.user, loan_ids=ids, action=action
        )
    except (ValueError, PawnCollateralMediaError) as exc:
        return render(
            request,
            "loans/pawn/selection_error.html",
            {
                "selection_error": str(exc),
                "return_to": return_to,
                "max_selected_loans": MAX_SELECTED_LOANS,
            },
            status=400,
        )
    if action == "reminders":
        return render(
            request,
            "loans/pawn/reminders_print.html",
            {
                "pages": reminder_pages(loans),
                "notice_date": timezone.localdate(),
                "allow_preprinted": workspace.slug == "jcl",
                "workspace_name": workspace.name,
            },
        )
    query = urlencode(
        [*(("loans", loan.pk) for loan in loans), ("return_to", return_to)]
    )
    return redirect(
        reverse("workspace_loans:loan_closing_create", args=[workspace.slug])
        + "?"
        + query
    )
