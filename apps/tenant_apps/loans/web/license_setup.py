"""License evidence and series setup views; lifecycle rules remain in services."""

import uuid

from apps.onboarding.navigation import setup_saved_redirect

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.utils import timezone
from django.utils.http import content_disposition_header
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.web.license_forms import (
    LoanLicenseForm,
    LoanLicenseRenewalForm,
    LoanSeriesSetupForm,
    ChronologicalLoanSeriesSetupForm,
)
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanLicenseRevision,
    LoanSeries,
)
from apps.tenant_apps.loans.selectors import get_loan_license_register
from apps.tenant_apps.loans.services import (
    LicenseSeriesError,
    LoanOperationalNoticeError,
    NumberAllocationError,
    activate_license,
    create_configured_series,
    create_license,
    create_license_expiry_notice,
    expire_license,
    preview_number,
    render_loan_license_register_pdf,
    renew_license,
    update_configured_series,
    update_license,
)


@loans_setup_required
@never_cache
def license_list(request):
    from apps.tenant_apps.loans.selectors.setup import get_pawn_setup_checklist

    current_setup = current_state_lending_enabled(request.loans_workspace)
    register_rows = get_loan_license_register(request.loans_workspace.pk)
    checklist = get_pawn_setup_checklist(request.loans_workspace)
    return render(
        request,
        "loans/setup/license_list.html",
        {
            "register_rows": register_rows,
            "current_setup": current_setup,
            "loan_setup": checklist,
            "next_setup_step": next(
                (step for step in checklist["steps"] if not step["complete"]), None
            ),
            "can_create_loans": request.loans_workspace_access.can("data.create"),
            "as_of_date": timezone.localdate(),
        },
    )


@loans_setup_required
def license_register_pdf(request):
    as_of_date = timezone.localdate()
    rows = get_loan_license_register(
        request.loans_workspace.pk,
        as_of_date=as_of_date,
    )
    content = render_loan_license_register_pdf(
        workspace=request.loans_workspace,
        rows=rows,
        as_of_date=as_of_date,
    )
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = content_disposition_header(
        True,
        f"loan-license-register-{as_of_date.isoformat()}.pdf",
    )
    return response


@loans_setup_required
@never_cache
def license_detail(request, pk):
    from apps.tenant_apps.loans.selectors.series import series_new_loan_status

    license = _license_for_workspace(request, pk)
    revisions = license.revisions.select_related("created_by").order_by(
        "-revision_number"
    )
    series_rows = []
    for series in license.series.prefetch_related("number_sequences").all():
        chronological = any(
            sequence.chronological for sequence in series.number_sequences.all()
        )
        series_rows.append(
            {
                "series": series,
                "chronological": chronological,
                "new_loan_status": series_new_loan_status(series),
                "loan_preview": _safe_preview(series, LoanDocumentKind.PAWN_LOAN),
                "release_preview": _safe_preview(
                    series, LoanDocumentKind.PAWN_LOAN_RELEASE
                ),
            }
        )
    return render(
        request,
        "loans/setup/license_detail.html",
        {
            "license": license,
            "series_rows": series_rows,
            "revisions": revisions,
            "expiry_notices": license.operational_notices.order_by("-created_at"),
        },
    )


@loans_setup_required
@require_POST
def license_expiry_notice_create(request, pk):
    license = _license_for_workspace(request, pk)
    try:
        create_license_expiry_notice(
            license.pk, request_key=uuid.uuid4().hex, actor=request.user
        )
    except (LoanOperationalNoticeError, ValidationError, ValueError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request, "License expiry alert queued for the workspace Owner."
        )
    return redirect(
        "workspace_loans:license_detail",
        workspace_slug=request.loans_workspace.slug,
        pk=license.pk,
    )


@loans_setup_required
@never_cache
def license_create(request):
    form = LoanLicenseForm(
        request.POST if request.method == "POST" else None, request.FILES or None
    )
    form.instance.workspace = request.loans_workspace
    if request.method == "POST" and form.is_valid():
        try:
            license = create_license(
                workspace=request.loans_workspace,
                actor=request.user,
                request=request,
                **form.cleaned_data,
            )
        except LicenseSeriesError as exc:
            form.add_error("supporting_document", str(exc))
        else:
            messages.success(request, "Loan license and initial evidence created.")
            return setup_saved_redirect(request, step="license") or redirect(
                "workspace_loans:license_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=license.pk,
            )
    return render(request, "loans/setup/license_form.html", {"form": form})


@loans_setup_required
@never_cache
def license_update(request, pk):
    license = _license_for_workspace(request, pk)
    form = LoanLicenseForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=license,
    )
    if request.method == "POST" and form.is_valid():
        try:
            update_license(
                license,
                actor=request.user,
                request=request,
                **form.cleaned_data,
            )
        except LicenseSeriesError as exc:
            form.add_error("supporting_document", str(exc))
        else:
            messages.success(request, "License amendment evidence recorded.")
            return setup_saved_redirect(request, step="license") or redirect(
                "workspace_loans:license_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=license.pk,
            )
    return render(
        request,
        "loans/setup/license_form.html",
        {"form": form, "license": license},
    )


@loans_setup_required
@never_cache
def license_renew(request, pk):
    license = _license_for_workspace(request, pk)
    form = LoanLicenseRenewalForm(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        license=license,
    )
    if request.method == "POST" and form.is_valid():
        try:
            renew_license(
                license,
                actor=request.user,
                request=request,
                **form.cleaned_data,
            )
        except LicenseSeriesError as exc:
            form.add_error("supporting_document", str(exc))
        else:
            messages.success(
                request, "License renewal evidence recorded and activated."
            )
            return setup_saved_redirect(request, step="license") or redirect(
                "workspace_loans:license_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=license.pk,
            )
    return render(
        request,
        "loans/setup/license_renewal_form.html",
        {"form": form, "license": license, "is_renewal": True},
    )


@loans_setup_required
@never_cache
def license_revision_document(request, pk, revision_pk):
    license = _license_for_workspace(request, pk)
    revision = get_object_or_404(
        LoanLicenseRevision,
        pk=revision_pk,
        license=license,
    )
    if not revision.has_document:
        raise Http404("This license revision has no supporting document.")
    revision.supporting_document.open("rb")
    content = revision.supporting_document.read()
    revision.supporting_document.close()
    response = HttpResponse(content, content_type=revision.mime_type)
    response["Content-Disposition"] = content_disposition_header(
        True,
        revision.original_filename,
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


@loans_setup_required
@require_POST
def license_expire(request, pk):
    license = _license_for_workspace(request, pk)
    expire_license(license, actor=request.user)
    messages.success(request, "Loan license deactivated; existing loans remain linked.")
    return redirect(
        "workspace_loans:license_detail",
        workspace_slug=request.loans_workspace.slug,
        pk=license.pk,
    )


@loans_setup_required
@require_POST
def license_activate(request, pk):
    license = _license_for_workspace(request, pk)
    try:
        activate_license(license, actor=request.user)
        messages.success(request, "Loan license activated.")
    except LicenseSeriesError as exc:
        messages.error(request, str(exc))
    return redirect(
        "workspace_loans:license_detail",
        workspace_slug=request.loans_workspace.slug,
        pk=license.pk,
    )


@loans_setup_required
@never_cache
def series_create(request, license_pk):
    license = _license_for_workspace(request, license_pk)

    form_class = (
        ChronologicalLoanSeriesSetupForm
        if current_state_lending_enabled(request.loans_workspace)
        else LoanSeriesSetupForm
    )
    form = form_class(request.POST if request.method == "POST" else None)
    form.instance.license = license
    if request.method == "POST" and form.is_valid():
        try:
            create_configured_series(
                license=license,
                actor=request.user,
                request=request,
                **form.cleaned_data,
            )
        except (LicenseSeriesError, ValidationError, ValueError) as exc:
            form.add_error(
                None, exc.messages if isinstance(exc, ValidationError) else str(exc)
            )
        else:
            messages.success(request, "Loan series and numbering sequences created.")
            return setup_saved_redirect(request, step="lending") or redirect(
                "workspace_loans:license_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=license.pk,
            )
    return render(
        request,
        "loans/setup/series_form.html",
        {"form": form, "license": license},
    )


@loans_setup_required
@never_cache
def series_update(request, pk):
    series = _series_for_workspace(request, pk)
    initial = _series_initial(series)
    chronological = initial.pop("chronological")
    form_class = (
        ChronologicalLoanSeriesSetupForm if chronological else LoanSeriesSetupForm
    )
    context = {}
    if chronological:
        from apps.tenant_apps.loans.selectors.series_chronology import (
            read_ticket_register,
        )

        context["issued"] = series.pawn_loans.filter(loan_number__isnull=False).exists()
        try:
            availability = read_ticket_register(
                workspace_id=series.workspace_id, series_id=series.pk
            ).availability()
        except ValueError as exc:
            availability = {"error": str(exc)}
    else:
        availability = None
    ticket_review_url = None
    ticket_review = None
    if not chronological and current_state_lending_enabled(request.loans_workspace):
        ticket_review_url = (
            reverse(
                "workspace_loans:series_update", args=(request.loans_workspace.slug, pk)
            )
            + "?check_tickets=1#ticket-review"
        )
        if request.method == "GET" and request.GET.get("check_tickets") == "1":
            ticket_review = _series_ticket_review(
                series, initial["minimum_number"], request.GET.get("ticket_issue_page")
            )
    form = form_class(
        request.POST if request.method == "POST" else None,
        instance=series,
        initial=initial,
        **context,
    )
    if request.method == "POST" and form.is_valid():
        try:
            update_configured_series(
                series, actor=request.user, request=request, **form.cleaned_data
            )
        except (LicenseSeriesError, ValidationError, ValueError) as exc:
            form.add_error(
                None, exc.messages if isinstance(exc, ValidationError) else str(exc)
            )
        else:
            messages.success(request, "Loan series setup updated.")
            return setup_saved_redirect(request, step="lending") or redirect(
                "workspace_loans:license_detail",
                workspace_slug=request.loans_workspace.slug,
                pk=series.license_id,
            )
    return render(
        request,
        "loans/setup/series_form.html",
        {
            "form": form,
            "license": series.license,
            "series": series,
            "availability": availability,
            "ticket_review_url": ticket_review_url,
            "ticket_review": ticket_review,
        },
    )


def _series_ticket_review(series, minimum, page_number):
    from apps.tenant_apps.loans.selectors.series_chronology import (
        inventory_series_chronology,
    )
    from apps.tenant_apps.loans.services.chronological_issuance import (
        review_chronological_backfill,
    )

    inventory = inventory_series_chronology(series.workspace_id, series_id=series.pk)
    result = {
        "numbered_loans": inventory["counts"]["numbered_loans"],
    }
    if inventory["issues"]:
        page = Paginator(inventory["issues"], 40).get_page(page_number)
        loan_ids = {
            issue[key]
            for issue in page
            for key in ("loan_id", "lower_loan_id")
            if key in issue
        }
        loans = {
            row["id"]: row
            for row in series.pawn_loans.filter(pk__in=loan_ids).values(
                "id", "loan_number", "loan_date"
            )
        }
        page.object_list = [
            {
                "kind": issue["kind"],
                "loan": loans.get(issue["loan_id"]),
                "previous": loans.get(issue.get("lower_loan_id")),
            }
            for issue in page
        ]
        result["issue_page"] = page
    else:
        try:
            review = review_chronological_backfill(series, minimum=minimum)
        except ValueError as exc:
            result["error"] = str(exc)
        else:
            result["next_suggestion"] = review["next_suggestion"]
    return result


def _license_for_workspace(request, pk):
    return get_object_or_404(LoanLicense, pk=pk, workspace=request.loans_workspace)


def _series_for_workspace(request, pk):
    return get_object_or_404(
        LoanSeries.objects.select_related("license"),
        pk=pk,
        license__workspace=request.loans_workspace,
    )


def _safe_preview(series, kind):
    try:
        return {"value": preview_number(series=series, document_kind=kind).value}
    except NumberAllocationError as exc:
        return {"error": str(exc)}
    except ValueError as exc:
        return {"error": str(exc)}


def _series_initial(series):
    sequences = {item.document_kind: item for item in series.number_sequences.all()}
    loan = sequences.get(LoanDocumentKind.PAWN_LOAN.value)
    release = sequences.get(LoanDocumentKind.PAWN_LOAN_RELEASE.value)
    baseline = loan or release
    return {
        "pawn_loan_prefix": loan.prefix if loan else "PL-",
        "release_prefix": release.prefix if release else "RL-",
        "number_width": baseline.width if baseline else 5,
        "maximum_number": baseline.maximum_number if baseline else 10000,
        "chronological": bool(loan and loan.chronological),
        "minimum_number": loan.minimum_number if loan else 1,
        "release_number_width": release.width if release else 5,
        "release_maximum_number": release.maximum_number if release else 10000,
    }
