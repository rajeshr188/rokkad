"""Read-only PawnLoan reporting and export HTTP endpoints."""

from calendar import monthrange
from uuid import uuid4
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.http import content_disposition_header, urlencode
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from apps.orgs.access import WORKSPACE_FINANCIAL_TOTALS
from apps.tenant_apps.loans.selectors.reports import get_pawn_report_page
from apps.tenant_apps.loans.selectors.portfolio_analysis import (
    ANALYSIS_SECTIONS,
    get_portfolio_analysis,
)
from apps.tenant_apps.loans.services.report_exports import PawnLoanReportDataset

from apps.tenant_apps.loans.access import (
    LOANS_ADMIN_ACTION,
    loans_workspace_required,
    loans_action_required,
)
from apps.tenant_apps.loans.services import (
    PawnLoanReportExportError,
    build_party_statement_dataset,
    build_pawn_loan_report_dataset,
    render_report_dataset,
)
from apps.tenant_apps.loans.selectors import (
    get_pawn_loan_reports,
    get_pawn_party_statement,
)
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.selectors.owner_reports import (
    OWNER_REPORT_SECTIONS,
    get_owner_report,
)
from .owner_report_forms import OwnerReportForm
from apps.tenant_apps.loans.services.loan_report_jobs import needs_preparation

REPORT_EXPORT_SECTIONS = (
    ("active", "Active loans"),
    ("daily", "Daily disbursals / repayments"),
    ("interest_due", "Interest due"),
    ("overdue", "Overdue loans"),
    ("releases_renewals", "Releases / renewals"),
    ("storage", "Storage inventory"),
    ("license_expiry", "License expiry"),
    *ANALYSIS_SECTIONS,
    *OWNER_REPORT_SECTIONS,
)
REPORT_EXPORT_FORMATS = (("csv", "CSV"), ("xlsx", "XLSX"), ("pdf", "PDF"))


REPORT_SECTIONS = (
    ("portfolio", "Loan balances"),
    ("summary", "Portfolio summary"),
    ("rankings", "Borrower and loan rankings"),
    ("daily", "Daily activity"),
    ("issues", "Integrity findings"),
    ("license_expiry", "License expiry"),
    ("accruals", "Finalized accruals"),
    ("repayments", "Repayments"),
    ("releases", "Releases"),
    ("renewals", "Release and renew"),
    ("custody", "Collateral custody"),
    ("statements", "Borrower statements"),
    *ANALYSIS_SECTIONS,
    *OWNER_REPORT_SECTIONS,
)
OPERATIONAL_REPORTS = {
    "portfolio", "daily", "issues", "license_expiry", "accruals", "repayments",
    "releases", "renewals", "custody", "statements",
}


@loans_workspace_required
@never_cache
@require_GET
def pawn_loan_reports(request):
    as_of_date = _report_as_of_date(request)
    section = request.GET.get("section", "portfolio")
    if section not in dict(REPORT_SECTIONS):
        raise Http404("Unknown report section.")
    access = request.loans_workspace_access
    if section not in OPERATIONAL_REPORTS:
        access.require(WORKSPACE_FINANCIAL_TOTALS)
    can_view_totals = access.can(WORKSPACE_FINANCIAL_TOTALS)
    query = (
        (request.GET.get("q") or "").strip()[:200] if section == "statements" else ""
    )
    status = 200
    if section in dict(OWNER_REPORT_SECTIONS):
        form = OwnerReportForm(request.GET, workspace=request.loans_workspace)
        context = {"owner_form": form, "as_of_date": as_of_date}
        if form.is_valid():
            try:
                if section == "monthly_business" and needs_preparation(
                    section=section, **form.report_arguments()
                ):
                    context.update(prepare_report=True, report_request_key=uuid4())
                else:
                    report = get_owner_report(
                        section=section,
                        page=request.GET.get("page"),
                        **form.report_arguments(),
                    )
                    _owner_scope(request, form, report)
                    _owner_row_links(request, report, as_of_date)
                    context.update(owner_report=report, page_obj=report["page_obj"])
            except ValueError as exc:
                form.add_error(None, str(exc))
                status = 400
        else:
            status = 400
    elif section == "rankings":
        from apps.tenant_apps.loans.selectors.owner_rankings import get_owner_rankings

        context = {
            "rankings": get_owner_rankings(
                workspace=request.loans_workspace, as_of_date=as_of_date
            ),
            "as_of_date": as_of_date,
        }
    elif section in dict(ANALYSIS_SECTIONS):
        analysis = get_portfolio_analysis(section=section, as_of_date=as_of_date)
        for row in analysis["rows"]:
            if row["filters"]:
                row["url"] = (
                    reverse(
                        "workspace_loans:pawn_loan_list",
                        args=[request.loans_workspace.slug],
                    )
                    + "?"
                    + urlencode(row["filters"])
                )
        analysis["columns"] = tuple(
            column.replace("INR", "\u20b9") for column in analysis["columns"]
        )
        context = {"analysis": analysis, "as_of_date": as_of_date}
    elif section == "summary" and needs_preparation(section=section):
        context = dict(
            as_of_date=as_of_date, prepare_report=True, report_request_key=uuid4()
        )
    else:
        context = get_pawn_report_page(
            section=section,
            as_of_date=as_of_date,
            page=request.GET.get("page"),
            query=query,
        )
    context.update(
        {
            "section": section,
            "section_title": dict(REPORT_SECTIONS)[section],
            "report_sections": tuple(
                (key, title) for key, title in REPORT_SECTIONS
                if can_view_totals or key in OPERATIONAL_REPORTS
            ),
            "query": query,
            "pagination_query": (
                _owner_query(request, as_of_date)
                if section in dict(OWNER_REPORT_SECTIONS)
                else urlencode(
                    {"section": section, "as_of": as_of_date.isoformat(), "q": query}
                )
            ),
            "can_export": can_view_totals and access.can("report.export"),
            "can_send_notice": request.loans_workspace_access.can("data.edit"),
            "report_is_current": as_of_date == timezone.localdate(),
            "report_export_sections": REPORT_EXPORT_SECTIONS,
            "report_export_formats": REPORT_EXPORT_FORMATS,
        }
    )
    if section in dict(OWNER_REPORT_SECTIONS):
        context["owner_downloads"] = [
            (
                label,
                reverse(
                    "workspace_loans:pawn_loan_report_export",
                    args=[request.workspace.slug, section, extension],
                )
                + "?"
                + _owner_query(request, as_of_date),
            )
            for extension, label in REPORT_EXPORT_FORMATS
        ]
        if section == "monthly_business":
            source_filters = request.GET.copy()
            source_filters["section"] = "cash_daybook"
            source_filters["as_of"] = min(
                as_of_date.replace(
                    day=monthrange(as_of_date.year, as_of_date.month)[1]
                ),
                timezone.localdate(),
            ).isoformat()
            source_filters["from_date"] = as_of_date.replace(day=1).isoformat()
            source_filters.pop("page", None)
            context["owner_source_cash_url"] = "?" + source_filters.urlencode()
    return render(request, "loans/pawn/reports.html", context, status=status)


@loans_action_required(WORKSPACE_FINANCIAL_TOTALS, "report.export")
@never_cache
@require_GET
def pawn_loan_report_export(request, section, export_format):
    as_of_date = _report_as_of_date(request)
    try:
        if section in dict(OWNER_REPORT_SECTIONS):
            form = OwnerReportForm(request.GET, workspace=request.loans_workspace)
            if not form.is_valid():
                return HttpResponse(
                    "Invalid report filters. Review them on the Reports screen.",
                    status=400,
                )
            try:
                if section == "monthly_business" and needs_preparation(
                    section=section, **form.report_arguments()
                ):
                    from django.shortcuts import redirect

                    return redirect(
                        reverse(
                            "workspace_loans:pawn_loan_reports",
                            args=[request.workspace.slug],
                        )
                        + "?section=monthly_business&"
                        + _owner_query(request, as_of_date)
                    )
                report = get_owner_report(
                    section=section, export=True, **form.report_arguments()
                )
                _owner_scope(request, form, report)
            except ValueError as exc:
                return HttpResponse(str(exc), status=400)
            dataset = _owner_dataset(
                section, report, as_of_date, for_pdf=export_format == "pdf"
            )
        elif section in dict(ANALYSIS_SECTIONS):
            analysis = get_portfolio_analysis(section=section, as_of_date=as_of_date)
            dataset = PawnLoanReportDataset(
                section,
                f"{analysis['title']} - {as_of_date}",
                analysis["columns"],
                tuple(tuple(row["cells"]) for row in analysis["rows"])
                + (tuple(analysis["totals"]),),
                notes=analysis["scope"],
            )
        else:
            dataset = build_pawn_loan_report_dataset(
                get_pawn_loan_reports(as_of_date=as_of_date), section
            )
        content, content_type = render_report_dataset(dataset, export_format)
    except PawnLoanReportExportError as exc:
        return HttpResponse(str(exc), status=400)
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = content_disposition_header(
        True, f"pawn-loans-{section}-{as_of_date}.{export_format}"
    )
    return response


@loans_workspace_required
def pawn_party_statement(request, party_pk, export_format=None):
    if export_format:
        request.loans_workspace_access.require("report.export")
    party = get_object_or_404(
        Party.objects.filter(pawn_loans__workspace=request.loans_workspace).distinct(),
        pk=party_pk,
    )
    statement = get_pawn_party_statement(
        party_id=party.pk, as_of_date=_report_as_of_date(request)
    )
    if export_format:
        try:
            content, content_type = render_report_dataset(
                build_party_statement_dataset(statement), export_format
            )
        except PawnLoanReportExportError as exc:
            return HttpResponse(str(exc), status=400)
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = content_disposition_header(
            True,
            f"party-statement-{party.pk}-{statement.as_of_date}.{export_format}",
        )
        return response
    return render(
        request,
        "loans/pawn/party_statement.html",
        {
            "statement": statement,
            "can_export": request.loans_workspace_access.can("report.export"),
        },
    )


def _report_as_of_date(request):
    raw = (request.GET.get("as_of") or "").strip()
    if not raw:
        return timezone.localdate()
    try:
        value = parse_date(raw)
    except ValueError:
        value = None
    if value is None:
        raise Http404("Report date must use YYYY-MM-DD.")
    return value


def _can_administer(request):
    return request.loans_workspace_access.can(LOANS_ADMIN_ACTION)


def _owner_query(request, on):
    values = request.GET.copy()
    values.pop("page", None)
    values["as_of"] = on.isoformat()
    return values.urlencode()


def _owner_scope(request, form, report):
    values = form.cleaned_data
    report["scope"] = (
        f"Workspace: {request.loans_workspace.name}. Licence: {values.get('license') or 'all'}. "
        f"Series: {values.get('series') or 'all'}. Search: {values.get('q') or 'none'}. "
        + report["scope"]
    )


def _owner_row_links(request, report, on):
    for row in report["rows"]:
        if row.get("loan_id"):
            row["url"] = reverse(
                "workspace_loans:pawn_loan_detail",
                args=[request.workspace.slug, row["loan_id"]],
            )
        elif row.get("party_id"):
            row["url"] = (
                reverse(
                    "workspace_loans:pawn_party_statement",
                    args=[request.workspace.slug, row["party_id"]],
                )
                + "?"
                + urlencode({"as_of": on.isoformat()})
            )


def _owner_dataset(section, report, on, *, for_pdf=False):
    from decimal import Decimal
    from apps.tenant_apps.loans.documents.display import display_money

    def literal(value):
        if value is None:
            return "Unavailable"
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        if for_pdf and isinstance(value, Decimal):
            return display_money(value, grouping=True)
        return value

    rows = [tuple(literal(cell) for cell in row["cells"]) for row in report["rows"]]
    if report["totals"]:
        rows.append(tuple(literal(cell) for cell in report["totals"]))
    width = len(report["columns"])
    notes = (report["scope"], *report["warnings"])
    # Context travels with CSV/Excel too; the existing PDF renderer also displays it.
    if not for_pdf:
        for note in notes:
            rows.append(("Report context", note, *([""] * (width - 2))))
        for label, value, missing in report["details"]:
            rows.append(
                (
                    label,
                    value,
                    f"Unavailable source amounts: {missing}",
                    *([""] * (width - 3)),
                )
            )
    else:
        notes += tuple(
            f"{label}: {literal(value)} (unavailable sources: {missing})."
            for label, value, missing in report["details"]
        )
        notes += (
            "PDF amounts are rounded to two decimal places where needed; Excel retains numeric precision.",
        )
    return PawnLoanReportDataset(
        section,
        f"{report['title']} - {on}",
        report["columns"],
        tuple(rows),
        notes=" ".join(notes),
    )


__all__ = ["pawn_loan_report_export", "pawn_loan_reports", "pawn_party_statement"]
