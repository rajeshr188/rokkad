"""CSRF-protected admission and private prepared-report reads."""

from datetime import date

from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import content_disposition_header, urlencode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from apps.tenant_apps.loans.access import (
    loans_workspace_required,
    loans_action_required,
)
from apps.tenant_apps.loans.models import LoanReportJob
from apps.tenant_apps.loans.services.loan_report_jobs import (
    SECTIONS,
    report_parameters,
    request_report,
    read_result,
    require_report_access,
)
from apps.tenant_apps.loans.services.report_exports import (
    render_report_dataset,
    PawnLoanReportExportError,
)
from .owner_report_forms import OwnerReportForm
from .reports import _owner_dataset


@loans_workspace_required
@never_cache
@require_POST
def prepare(request):
    section = request.POST.get("section")
    if section not in SECTIONS:
        raise Http404("Unknown prepared report.")
    form = OwnerReportForm(request.POST, workspace=request.loans_workspace)
    if not form.is_valid():
        return HttpResponse(
            "Invalid report filters. Review them on the Reports screen.", status=400
        )
    arguments = form.report_arguments()
    try:
        parameters = report_parameters(
            section=section,
            as_of_date=arguments["as_of_date"],
            license_id=arguments["license_id"],
            series_id=arguments["series_id"],
            query=arguments["query"],
        )
        job = request_report(
            workspace=request.loans_workspace,
            actor=request.user,
            section=section,
            parameters=parameters,
            request_key=request.POST.get("request_key"),
        )
    except ValueError as exc:
        return HttpResponse(str(exc), status=400)
    return redirect(
        reverse(
            "workspace_loans:loan_report_status",
            args=[request.workspace.slug, job.public_id],
        )
    )


def _job(request, public_id):
    require_report_access(request.loans_workspace, request.user)
    job = get_object_or_404(
        LoanReportJob,
        workspace=request.loans_workspace,
        requested_by=request.user,
        public_id=public_id,
    )
    if job.section == "collateral_exposure":
        request.loans_workspace_access.require("report.export")
    return job


@loans_workspace_required
@never_cache
@require_GET
def status(request, public_id):
    job = _job(request, public_id)
    p = job.parameters
    on = date.fromisoformat(p["as_of"])
    query = urlencode(
        dict(
            section=job.section,
            as_of=p["as_of"],
            license=p["license_id"] or "",
            series=p["series_id"] or "",
            q=p["query"],
        )
    )
    context = dict(
        job=job,
        section=job.section,
        section_title=SECTIONS[job.section],
        as_of_date=on,
        expired=job.expires_at <= timezone.now(),
        can_export=request.loans_workspace_access.can("report.export"),
        report_url=reverse(
            "workspace_loans:pawn_loan_reports", args=[request.workspace.slug]
        )
        + "?"
        + query,
    )
    context["pending"] = not context["expired"] and job.status in {"QUEUED", "RUNNING"}
    if job.status == "READY" and not context["expired"]:
        try:
            result = read_result(job)
        except ValueError:
            context["result_error"] = (
                "This prepared report could not be verified. Prepare a new report."
            )
        else:
            if job.section == "collateral_exposure":
                context["prepared_pdf_url"] = reverse(
                    "workspace_loans:loan_report_download",
                    args=[request.workspace.slug, job.public_id, "pdf"],
                )
            elif job.section == "summary":
                context.update(
                    report_summary=result,
                    balance_error_count=result["balance_error_count"],
                )
            else:
                context["owner_report"] = result
                cash_query = urlencode(
                    dict(
                        section="cash_daybook",
                        as_of=p["cutoff"],
                        from_date=str(on.replace(day=1)),
                        license=p["license_id"] or "",
                        series=p["series_id"] or "",
                        q=p["query"],
                    )
                )
                context["owner_source_cash_url"] = (
                    reverse(
                        "workspace_loans:pawn_loan_reports",
                        args=[request.workspace.slug],
                    )
                    + "?"
                    + cash_query
                )
                context["owner_downloads"] = [
                    (
                        fmt.upper(),
                        reverse(
                            "workspace_loans:loan_report_download",
                            args=[request.workspace.slug, job.public_id, fmt],
                        ),
                    )
                    for fmt in ("csv", "xlsx", "pdf")
                ]
    return render(request, "loans/pawn/prepared_report.html", context)


@loans_action_required("report.export")
@never_cache
@require_GET
def download(request, public_id, export_format):
    job = _job(request, public_id)
    if not (
        (job.section == "monthly_business" and export_format in {"csv", "xlsx", "pdf"})
        or (job.section == "collateral_exposure" and export_format == "pdf")
    ):
        raise Http404("Unknown prepared report download.")
    try:
        report = read_result(job)
        on = date.fromisoformat(job.parameters["as_of"])
        if job.section == "collateral_exposure":
            content, content_type = report, "application/pdf"
        else:
            dataset = _owner_dataset(
                job.section, report, on, for_pdf=export_format == "pdf"
            )
            content, content_type = render_report_dataset(dataset, export_format)
    except (ValueError, PawnLoanReportExportError) as exc:
        return HttpResponse(str(exc), status=409)
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = content_disposition_header(
        True, f"pawn-loans-{job.section}-{on}.{export_format}"
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response
