"""Choose a register first; its saved intent selects the existing recording command."""

from django import forms
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.cache import never_cache

from apps.orgs.models import Company
from apps.tenant_apps.loans.access import loans_action_required
from apps.tenant_apps.loans.forms import LoanSeriesChoiceField
from apps.tenant_apps.loans.models import LoanSeries
from apps.tenant_apps.loans.services.draft_submissions import saved_draft_submission
from apps.tenant_apps.loans.services.license_series import series_entry_intent
from apps.tenant_apps.loans.selectors.series import series_new_loan_status
from .counter_navigation import counter_return, with_counter_return


class SeriesEntryForm(forms.Form):
    series = LoanSeriesChoiceField(
        queryset=LoanSeries.objects.none(),
        label="Series",
        empty_label="Choose a series",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["series"].queryset = (
            LoanSeries.objects.filter(
                workspace=workspace,
            )
            .select_related("license")
            .prefetch_related("number_sequences")
            .order_by("license__license_number", "code")
        )


@loans_action_required("data.create")
@never_cache
@transaction.atomic
def series_loan_entry(request):
    from .pawn_draft_actions import pawn_loan_create

    # Explicit old source/archive links retain their existing admission contract.
    if request.method == "GET" and (
        request.GET.get("entry") or request.GET.get("archive")
    ):
        return pawn_loan_create(request)
    if request.method == "POST":
        Company.objects.select_for_update().get(pk=request.loans_workspace.pk)
        token = request.POST.get("submission_token")
        if token and request.POST.get("action") not in (
            "entry_change",
            "terms",
            "layout_change",
        ):
            try:
                saved = saved_draft_submission(
                    workspace=request.loans_workspace, actor=request.user, token=token
                )
            except ValueError:
                saved = None
            if saved is not None:
                return pawn_loan_create(request)
    if request.method == "GET" and not request.GET.get("series"):
        only = list(
            LoanSeries.objects.filter(workspace=request.loans_workspace).values_list(
                "pk", flat=True
            )[:2]
        )
        if len(only) == 1:
            query = request.GET.copy()
            query["series"] = str(only[0])
            request.GET = query
    selector = SeriesEntryForm(
        request.GET if request.GET.get("series") else None,
        workspace=request.loans_workspace,
    )
    series = (
        selector.cleaned_data["series"]
        if selector.is_bound and selector.is_valid()
        else None
    )
    purpose = series_entry_intent(series) if series else None
    if (
        series is not None
        and purpose == "DIRECT"
        and not series_new_loan_status(series)["running"]
    ):
        return render(
            request,
            "loans/pawn/series_entry.html",
            {
                "form": selector,
                "selection_notice": "This series is unavailable for new advances. Choose another running series or review its setup.",
                "return_to": counter_return(request),
            },
            status=409 if request.method == "POST" else 200,
        )
    if series is None or purpose is None:
        return render(
            request,
            "loans/pawn/series_entry.html",
            {
                "form": selector,
                "selected_series": series,
                "return_to": counter_return(request),
                "can_configure": request.loans_workspace_access.can(
                    "workspace.settings.manage"
                ),
            },
            status=409 if request.method == "POST" else 200,
        )
    if request.method == "POST":
        incoming_series = request.POST.get("series_id") or request.POST.get("series")
        incoming_paper = bool(request.POST.get("routine_entry"))
        if str(series.pk) != str(incoming_series) or incoming_paper != (
            purpose == "PAPER"
        ):
            return HttpResponse(
                "This series or its entry intent changed. Reopen New loan and review the selected series before recording.",
                status=409,
                content_type="text/plain",
            )
    request.loan_series_entry = {
        "series_entry": True,
        "series_entry_series": series,
        "series_entry_purpose": purpose,
        "series_entry_action": with_counter_return(
            reverse("workspace_slug_loan_create", args=[request.workspace.slug])
            + f"?series={series.pk}",
            request,
        ),
    }
    if purpose == "PAPER":
        query = request.GET.copy()
        query["include_old_series"] = "on"
        request.GET = query
    return pawn_loan_create(request)
