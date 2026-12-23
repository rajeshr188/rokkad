"""Owner review list. Each actual settlement has its own request and transaction."""

import re
from datetime import date
from urllib.parse import urlencode

from django import forms
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models.functions import Upper
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from ..access import loans_owner_required
from ..models import LoanSeries, PawnLoan, PawnLoanRelease
from ..services.independent_settlements import (
    MAX_SELECTION,
    PAGE_SIZE,
    review,
    settle,
    settle_group,
)
from ..services.release_batches import MAX_BATCH_LOANS


class SettlementForm(forms.Form):
    loan_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    day = forms.DateField()
    token = forms.CharField(max_length=8192)
    actual = forms.DecimalField(min_value=0, decimal_places=2, max_digits=18)
    difference = forms.ChoiceField(
        required=False,
        choices=[("concession", "Concession"), ("correction", "Historical correction")],
    )
    returned = forms.BooleanField(required=False)
    confirmed = forms.BooleanField()


class GroupPaymentForm(forms.Form):
    request_key = forms.UUIDField()
    paid_by = forms.CharField(max_length=255, required=False)
    payment_reference = forms.CharField(max_length=100, required=False)
    total = forms.DecimalField(min_value=0, decimal_places=2, max_digits=16)
    count = forms.IntegerField(min_value=2, max_value=MAX_BATCH_LOANS)


def _group_payment(request):
    header = GroupPaymentForm(request.POST)
    if not header.is_valid():
        return JsonResponse(
            {"error": "Check the single payment details and ticket count."}, status=400
        )
    fields = header.cleaned_data
    rows = [
        SettlementForm(request.POST, prefix=str(i)) for i in range(fields.pop("count"))
    ]
    if not all(row.is_valid() for row in rows):
        return JsonResponse(
            {"error": "Check the selected tickets and confirm the payment."}, status=400
        )
    try:
        batch = settle_group(
            workspace=request.loans_workspace,
            actor=request.user,
            rows=[row.cleaned_data for row in rows],
            **fields,
        )
    except PawnLoan.DoesNotExist as exc:
        raise Http404 from exc
    except (ValidationError, ValueError) as exc:
        message = (
            " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
        )
        return JsonResponse({"error": message}, status=409)
    return JsonResponse(
        {
            "batch": reverse(
                "workspace_loans:release_batch_detail",
                args=[request.workspace.slug, batch.pk],
            )
        }
    )


def excel_entries(text):
    """Ticket, optional actual interest, optional date. Never paste custody decisions."""
    amount = SettlementForm.base_fields["actual"]
    day = forms.DateField(input_formats=["%Y-%m-%d", "%d/%m/%Y"])
    entries = {}
    for index, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        fields = [cell.strip() for cell in line.split("\t")]
        ticket = fields[0].upper()
        if (
            len(fields) > 3
            or not ticket
            or ticket in entries
            or len(entries) >= MAX_SELECTION
        ):
            raise ValueError(
                f"Check Excel row {index} for missing or repeated tickets, extra columns or too many rows."
            )
        try:
            actual = amount.clean(fields[1]) if len(fields) > 1 and fields[1] else None
            date_value = day.clean(fields[2]) if len(fields) > 2 and fields[2] else None
        except ValidationError as exc:
            raise ValueError(f"Check interest and date on Excel row {index}.") from exc
        entries[ticket] = (actual, date_value)
    if not entries:
        raise ValueError("Paste at least one ticket.")
    return entries


def selection_url(workspace, ids, day):
    url = reverse("workspace_loans:settlements", args=[workspace.slug])
    return url + "?" + urlencode(dict(ids=",".join(map(str, ids)), day=day))


def parse_selection(values):
    ids = [int(value) for value in values]
    if (
        len(ids) > MAX_SELECTION
        or len(ids) != len(set(ids))
        or any(not 0 < pk < 2**63 for pk in ids)
    ):
        raise ValueError
    return ids


@loans_owner_required
@never_cache
@require_http_methods(["GET", "POST"])
def settlements(request):
    request.loans_workspace_access.require("loan.release")
    workspace = request.loans_workspace
    today = timezone.localdate()
    loans = PawnLoan.objects.filter(workspace=workspace)
    series = LoanSeries.objects.filter(workspace=workspace).select_related("license")
    if request.method == "POST" and request.POST.get("single_payment"):
        return _group_payment(request)
    if request.method == "POST" and "tickets" not in request.POST:
        form = SettlementForm(request.POST)
        if not form.is_valid():
            return JsonResponse(
                {"error": "Check the amount, date and confirmation."}, status=400
            )
        try:
            result = settle(
                workspace=workspace, actor=request.user, **form.cleaned_data
            )
        except PawnLoan.DoesNotExist as exc:
            raise Http404 from exc
        except (ValidationError, ValueError) as exc:
            message = (
                " ".join(exc.messages) if isinstance(exc, ValidationError) else str(exc)
            )
            return JsonResponse({"error": message}, status=409)
        return JsonResponse({"result": result})
    data = request.POST if request.method == "POST" else request.GET
    try:
        ids = parse_selection(data["ids"].split(",") if data.get("ids") else [])
        day = date.fromisoformat(data.get("day", str(today)))
    except ValueError:
        return HttpResponseBadRequest("Check the date and selected tickets.")
    if loans.filter(pk__in=ids).count() != len(ids):
        raise Http404
    errors = []
    entries = {}
    drafts = {}
    picked = []
    if request.method == "POST":
        if data.getlist("loans"):
            from .release_batches import active_release_loans

            try:
                chosen = parse_selection(data.getlist("loans"))
            except ValueError:
                return HttpResponseBadRequest("Check the selected tickets.")
            available = active_release_loans(workspace).in_bulk(chosen)
            if len(available) != len(chosen):
                raise Http404
            picked = [available[pk] for pk in chosen]
            if set(ids).intersection(chosen):
                errors.append("A ticket is already selected. Remove the duplicate.")
            elif len(ids) + len(chosen) > MAX_SELECTION:
                errors.append(f"Enter up to {MAX_SELECTION} tickets in total.")
            elif not data["tickets"].strip():
                return redirect(selection_url(workspace, ids + chosen, day))

        if "\t" in data["tickets"]:
            try:
                entries = excel_entries(data["tickets"])
            except ValueError as exc:
                errors.append(str(exc))
        numbers = (
            list(entries)
            if entries
            else re.split(r"[\s,;]+", data["tickets"].strip().upper())
        )
        if entries and (ids or picked):
            errors.append("Start a new list to paste an Excel table.")
        if errors:
            numbers = []
        if len(numbers) + len(ids) + len(picked) > MAX_SELECTION or any(
            not n or len(n) > 64 for n in numbers
        ):
            errors.append(f"Enter up to {MAX_SELECTION} tickets in total.")
        elif len(numbers) != len(set(numbers)):
            errors.append("Remove duplicate tickets.")
        else:
            matches = loans.annotate(ticket=Upper("loan_number")).filter(
                ticket__in=numbers
            )
            if data.get("register"):
                matches = matches.filter(
                    series_id__in=[
                        s.pk for s in series if str(s.pk) == data["register"]
                    ]
                )
            found = {}
            for number, pk in matches.values_list("ticket", "pk"):
                found.setdefault(number, []).append(pk)
            added = [loan.pk for loan in picked]
            for number in numbers:
                candidates = found.get(number, [])
                if len(candidates) != 1:
                    errors.append(f"{number} needs an exact ticket and register.")
                elif candidates[0] in ids or candidates[0] in added:
                    errors.append(f"{number} is already selected.")
                else:
                    added.append(candidates[0])
            if not errors:
                if not entries:
                    return redirect(selection_url(workspace, ids + added, day))
                ids = added
                drafts = dict(zip(ids, entries.values(), strict=True))
    page = Paginator(ids, PAGE_SIZE).get_page(data.get("page", 1))
    selected = loans.select_related(
        "series__license", "borrower", "current_balance"
    ).in_bulk(page.object_list)
    # A reopened selection is a status check, never proof of a single payment.
    if (
        request.method == "GET"
        and selected
        and all(loan.state == "CLOSED" for loan in selected.values())
    ):
        releases = list(
            PawnLoanRelease.objects.filter(
                workspace=workspace,
                loan_id__in=selected,
                is_full_release=True,
                reversal__isnull=True,
            ).values_list("loan_id", "settlement_amount")
        )
        if len(releases) == len(selected) and set(dict(releases)) == set(selected):
            return render(
                request,
                "loans/closing/settlements.html",
                dict(
                    closed=selected,
                    collected=sum(amount for _, amount in releases),
                    page=page,
                    ids=",".join(map(str, ids)),
                    day=day,
                ),
            )
    from ..domain import LoanDocumentKind
    from ..services.number_allocation import preview_number

    # Preview once per series on this page. The locked allocator remains
    # authoritative, including when another operator takes the last number.
    numbering = {}
    rows = []
    for pk in page:
        loan = selected[pk]
        row = dict(loan=loan, day=day, items=[])
        try:
            actual, override = drafts.get(pk, (None, None))
            row["day"] = date.fromisoformat(
                data.get(f"d{pk}", str(override or day)) or str(day)
            )
            row.update(review(loan, request.user, row["day"]))
            if actual and not row["balance"].total_due:
                raise ValueError(
                    "Already paid. Check the pasted interest. Reopen for pickup without an amount."
                )
            row["actual"] = actual if actual is not None else row["interest"]
            if loan.series_id not in numbering:
                try:
                    preview_number(
                        series=loan.series,
                        document_kind=LoanDocumentKind.PAWN_LOAN_RELEASE,
                    )
                except (ValueError, ValidationError) as exc:
                    numbering[loan.series_id] = str(exc)
                else:
                    numbering[loan.series_id] = ""
            row["numbering_error"] = numbering[loan.series_id]
            if row["numbering_error"] and not row["balance"].total_due:
                raise ValueError(
                    f"Release numbering required for {loan.series.code}. {row['numbering_error']}"
                )
        except (ValueError, ValidationError) as exc:
            row.pop("token", None)
            row["error"] = str(exc)
        rows.append(row)
    return render(
        request,
        "loans/closing/settlements.html",
        dict(
            rows=rows,
            picked=picked,
            remaining=MAX_SELECTION - len(ids),
            group_limit=MAX_BATCH_LOANS,
            sheet=bool(drafts),
            resume_url=selection_url(workspace, ids, day) + f"&page={page.number}",
            page=page,
            ids=",".join(map(str, ids)),
            day=day,
            today=today,
            errors=errors,
            series=series,
            limit=MAX_SELECTION,
        ),
    )


class EarlierReturnForm(forms.Form):
    register = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    ticket = forms.CharField(max_length=64)
    customer_code = forms.CharField(max_length=100)
    returned_on = forms.DateField(
        label="Actual closing and return date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    evidence = forms.CharField(label="Book or evidence reference", max_length=1000)
    token = forms.CharField(required=False, widget=forms.HiddenInput)
    confirmed = forms.BooleanField(
        required=False,
        label="I verified full settlement and return to this borrower. Earlier terms and amounts are unavailable.",
    )


@loans_owner_required
@never_cache
@require_http_methods(["GET", "POST"])
def earlier_return(request):
    from ..services.historical_return import historical_return

    request.loans_workspace_access.require("loan.release")
    workspace = request.loans_workspace
    form = EarlierReturnForm(request.POST if request.method == "POST" else None)
    form.fields["register"].queryset = LoanSeries.objects.filter(
        workspace=workspace
    ).select_related("license")
    context = {}
    if form.is_valid():
        try:
            context = historical_return(
                workspace=workspace, actor=request.user, **form.cleaned_data
            )
        except (ValueError, ValidationError) as exc:
            form.add_error(None, str(exc))
        else:
            if "loan" in context:
                return redirect(
                    "workspace_loans:pawn_loan_detail",
                    workspace.slug,
                    context["loan"].pk,
                )
    return render(
        request, "loans/closing/earlier_return.html", {"form": form, **context}
    )
