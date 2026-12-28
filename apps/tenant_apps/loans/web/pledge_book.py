"""Read-only Form E review with selectable A4 layout, before book allocation."""

from django import forms
import hashlib
from uuid import uuid4
from urllib.parse import urlencode
from django.http import FileResponse, HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.models import (
    LoanLicense,
    PledgeBookEntry,
    LoanSeries,
    PledgeBookReportJob,
)
from apps.tenant_apps.loans.services.pledge_book_snapshot import (
    EXCEL_CONTENT_TYPE,
    snapshot_export,
)
from apps.tenant_apps.loans.services.pledge_book_reports import (
    IMMEDIATE_EXCEL_LIMIT,
    IMMEDIATE_REPORT_LIMIT,
    request_report,
    report_storage_key,
)
from apps.tenant_apps.loans.selectors.pledge_book import (
    MAX_ENTRIES,
    large_form_e_export,
    pledge_book_report,
    check_working_report_unchanged,
)
from apps.tenant_apps.loans.documents.pledge_book import (
    LAYOUT_CHOICES,
    render_pledge_book,
)
from apps.tenant_apps.loans.documents.pledge_book_compact import (
    COMPACT_CHOICES,
    COMPACT_LAYOUTS,
    render_compact_pledge_book,
)
from .statutory_notices import _private


class SeriesChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.license.license_number} / {obj.pawn_display_name}"


class LicenceChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.license_number} · {obj.name}"


class RegisterFilter(forms.Form):
    license = LicenceChoice(queryset=LoanLicense.objects.none(), label="Licence")
    series = SeriesChoice(
        queryset=LoanSeries.objects.none(),
        required=False,
        empty_label="All series for this licence",
    )

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        series = (
            LoanSeries.objects.filter(workspace=workspace)
            .select_related("license")
            .prefetch_related("number_sequences")
        )
        if not self.is_bound:
            licences = list(
                self.fields["license"].queryset.values_list("pk", flat=True)[:2]
            )
            if len(licences) == 1:
                self.initial["license"] = licences[0]
        self.fields["series"].queryset = series
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, (forms.ModelChoiceField, forms.ChoiceField))
                else "form-control"
            )

    def clean(self):
        values = super().clean()
        if (
            values.get("series")
            and values.get("license")
            and values["series"].license_id != values["license"].pk
        ):
            self.add_error("series", "Select a series belonging to this licence.")
        return values


class PledgeBookFilter(RegisterFilter):
    start = forms.DateField(
        label="Loan dates from", widget=forms.DateInput(attrs={"type": "date"})
    )
    end = forms.DateField(
        label="Loan dates to", widget=forms.DateInput(attrs={"type": "date"})
    )
    cutoff = forms.DateField(
        label="Include activity through", widget=forms.DateInput(attrs={"type": "date"})
    )
    layout = forms.ChoiceField(
        label="Print layout",
        choices=COMPACT_CHOICES + LAYOUT_CHOICES,
        required=False,
        initial="compact_a4",
        help_text="Compact layouts use less paper. Original spacious layouts remain available for handwriting.",
    )

    def clean_layout(self):
        # Existing bookmarked queries predate the layout selector.
        return self.cleaned_data["layout"] or "facing_a4"

    def clean(self):
        values = super().clean()
        if (
            all(values.get(k) for k in ("start", "end", "cutoff"))
            and not values["start"]
            <= values["end"]
            <= values["cutoff"]
            <= timezone.localdate()
        ):
            raise forms.ValidationError(
                "Loan dates must end on or before the activity cutoff; future dates are unavailable."
            )
        return values


def _preview(request):
    today = timezone.localdate()
    recent_reports = (
        PledgeBookReportJob.objects.filter(
            workspace=request.loans_workspace,
            requested_by=request.user,
            expires_at__gt=timezone.now(),
        ).order_by("-created_at")[:3]
        if request.loans_workspace_access.can("data.export")
        else ()
    )
    filters = request.POST if request.method == "POST" else request.GET
    form = PledgeBookFilter(
        (None if set(filters) == {"form_e"} else filters) or None,
        workspace=request.loans_workspace,
        initial={
            "start": today.replace(day=1),
            "end": today,
            "cutoff": today,
            "layout": "compact_a4",
        },
    )
    page = 1
    report = None
    if form.is_bound and form.is_valid():
        values = form.cleaned_data
        try:
            data = request.POST if request.method == "POST" else request.GET
            if data.get("format") == "xlsx":
                return _snapshot_response(request, "xlsx", selection=values)
            exporting = data.get("format") == "pdf"
            if request.method == "POST" and not exporting:
                url = reverse(
                    "workspace_loans:pledge_book_preview", args=[request.workspace.slug]
                )
                return redirect(
                    url
                    + "?"
                    + urlencode({name: data.get(name, "") for name in form.fields})
                )
            if not exporting:
                number = data.get("page") or "1"
                if (
                    not number.isascii()
                    or not number.isdigit()
                    or len(number) > 8
                    or int(number) < 1
                ):
                    raise ValueError("Invalid page.")
                page = int(number)
            compact = values["layout"] in COMPACT_LAYOUTS
            options = dict(
                workspace=request.loans_workspace,
                actor=request.user,
                license_id=values["license"].pk,
                series_id=values["series"].pk if values["series"] else None,
                start=values["start"],
                end=values["end"],
                cutoff=values["cutoff"],
                exporting=exporting,
                working=compact or not exporting,
                preview=not exporting,
                page=page,
            )
            if compact and exporting:
                # Count with the bounded screen projection before choosing a
                # synchronous download. GET never creates a background request.
                report = pledge_book_report(**dict(options, preview=True))
                if report.pending_count > IMMEDIATE_REPORT_LIMIT:
                    if request.method == "POST":
                        job = request_report(
                            workspace=request.loans_workspace,
                            actor=request.user,
                            request_key=data.get("request_key", ""),
                            parameters={
                                "license_id": values["license"].pk,
                                "series_id": (
                                    values["series"].pk if values["series"] else None
                                ),
                                "start": values["start"].isoformat(),
                                "end": values["end"].isoformat(),
                                "cutoff": values["cutoff"].isoformat(),
                                "layout": values["layout"],
                            },
                        )
                        return redirect(
                            "workspace_loans:pledge_book_report_status",
                            request.workspace.slug,
                            job.public_id,
                        )
                    form.add_error(
                        None,
                        "Large PDFs are prepared in the background. Select Download PDF to prepare this report.",
                    )
                    return _private(
                        render(
                            request,
                            "loans/statutory/pledge_book.html",
                            {
                                "form": form,
                                "report": report,
                                "request_key": uuid4(),
                                "recent_reports": recent_reports,
                                "can_export": request.loans_workspace_access.can(
                                    "data.export"
                                ),
                            },
                        )
                    )
                report = pledge_book_report(**options)
                document = render_compact_pledge_book(report, values["layout"])
                try:
                    check_working_report_unchanged(
                        report, workspace=request.loans_workspace
                    )
                except BaseException:
                    document.close()
                    raise
                response = FileResponse(
                    document,
                    as_attachment=True,
                    filename=f"form-e-{values['layout']}-{today}.pdf",
                    content_type="application/pdf",
                )
                response["X-Content-Type-Options"] = "nosniff"
                return _private(response)
            report = pledge_book_report(**options)
            if exporting:
                response = HttpResponse(
                    render_pledge_book(report, layout=values["layout"]),
                    content_type="application/pdf",
                )
                response["Content-Disposition"] = (
                    f'inline; filename="form-e-{values["layout"]}-working-preview.pdf"'
                )
                return _private(response)
        except (ValueError, LoanLicense.DoesNotExist, LoanSeries.DoesNotExist) as exc:
            form.add_error(
                None,
                (
                    str(exc)
                    if isinstance(exc, ValueError)
                    else "Selected licence or series is unavailable."
                ),
            )
    if report and not exporting:
        printed = set(
            PledgeBookEntry.objects.filter(
                workspace=request.loans_workspace,
                loan_id__in=[row["loan_id"] for row in report.entries],
            ).values_list("loan_id", flat=True)
        )
        for row in report.entries:
            row["on_paper"] = row["loan_id"] in printed
            row["activity"] = (row["closures"] or row["payments"]).split("\n")[-1]
    return _private(
        render(
            request,
            "loans/statutory/pledge_book.html",
            {
                "form": form,
                "report": report,
                "page": page,
                "has_next": report and report.pending_count > page * MAX_ENTRIES,
                "can_manage": request.loans_workspace_access.can(
                    "workspace.settings.manage"
                ),
                "can_export": request.loans_workspace_access.can("data.export"),
                "request_key": uuid4(),
                "recent_reports": recent_reports,
            },
        )
    )


@loans_workspace_required
@require_GET
def preview(request):
    return _preview(request)


@loans_workspace_required
@require_GET
def snapshot_download(request):
    export_format = request.GET.get("format", "pdf")
    if export_format not in {"pdf", "xlsx"}:
        return _private(HttpResponse("Choose PDF or Excel.", status=400))
    return _snapshot_response(request, export_format)


def _prepare_excel(request, selection, cutoff):
    if request.method == "POST":
        parameters = {"format": "xlsx", "cutoff": cutoff.isoformat()}
        if selection is None:
            parameters["all_licences"] = True
        else:
            parameters.update(
                license_id=selection["license"].pk,
                series_id=selection["series"].pk if selection["series"] else None,
                start=selection["start"].isoformat(),
                end=selection["end"].isoformat(),
            )
        job = request_report(
            workspace=request.loans_workspace,
            actor=request.user,
            request_key=request.POST.get("request_key", ""),
            parameters=parameters,
        )
        return redirect(
            "workspace_loans:pledge_book_report_status",
            request.workspace.slug,
            job.public_id,
        )
    return _private(
        render(
            request,
            "loans/statutory/pledge_book_excel.html",
            {"selection": selection, "cutoff": cutoff, "request_key": uuid4()},
        )
    )


def _snapshot_response(request, export_format, *, selection=None):
    request.loans_workspace_access.require("data.export")
    generated_at = timezone.localtime()
    if export_format == "xlsx":
        cutoff = selection["cutoff"] if selection else generated_at.date()
        if large_form_e_export(
            workspace=request.loans_workspace,
            actor=request.user,
            selection=selection,
            cutoff=cutoff,
            limit=IMMEDIATE_EXCEL_LIMIT,
        ):
            return _prepare_excel(request, selection, cutoff)
    try:
        content, content_type = snapshot_export(
            request.loans_workspace,
            generated_at,
            export_format,
            actor=request.user,
            selection=selection,
        )
    except ValueError:
        return _private(
            HttpResponse(
                "The export could not be completed. Retry, or use the Form E preview for a smaller register or date range.",
                status=409,
            )
        )
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = (
        f'attachment; filename="pledge-book-{generated_at.date()}.{export_format}"'
    )
    return _private(response)


@loans_workspace_required
@require_POST
def prepare(request):
    if request.POST.get("format") == "xlsx_all":
        request.loans_workspace_access.require("data.export")
        today = timezone.localdate()
        allowed = {"format", "request_key", "csrfmiddlewaretoken", "cutoff"}
        if (
            set(request.POST) - allowed
            or request.POST.get("cutoff") != today.isoformat()
        ):
            return _private(
                HttpResponse(
                    "Reload the all-licences export and try again.", status=400
                )
            )
        try:
            return _prepare_excel(request, None, today)
        except ValueError as exc:
            return _private(
                HttpResponse(str(exc), status=409, content_type="text/plain")
            )
    return _preview(request)


def _report_job(request, public_id):
    request.loans_workspace_access.require("data.export")
    return get_object_or_404(
        PledgeBookReportJob,
        workspace=request.loans_workspace,
        requested_by=request.user,
        public_id=public_id,
    )


@loans_workspace_required
@require_GET
def report_status(request, public_id):
    job = _report_job(request, public_id)
    expired = job.expires_at <= timezone.now()
    response = render(
        request,
        "loans/statutory/pledge_book_report.html",
        {
            "job": job,
            "expired": expired,
            "pending": not expired and job.status in {"QUEUED", "RUNNING"},
        },
    )
    return _private(response)


@loans_workspace_required
@require_GET
def report_download(request, public_id):
    job = _report_job(request, public_id)
    if job.status != "READY" or job.expires_at <= timezone.now():
        return _private(
            HttpResponse(
                "This report is unavailable. Request a new report.", status=409
            )
        )
    try:
        if job.artifact.name != report_storage_key(job):
            raise ValueError("Report storage scope needs review.")
        document = job.artifact.open("rb")
    except Exception:
        return _private(
            HttpResponse(
                "This report is unavailable. Request a new report.", status=409
            )
        )
    try:
        digest = hashlib.sha256()
        for chunk in document.chunks():
            digest.update(chunk)
        if digest.hexdigest() != job.artifact_sha256:
            document.close()
            return _private(
                HttpResponse(
                    "This report could not be verified. Request a new report.",
                    status=409,
                )
            )
        document.seek(0)
        excel = job.parameters.get("format") == "xlsx"
        filename = (
            f"form-e-{job.generated_at.date()}.xlsx"
            if excel
            else f"form-e-{job.parameters['layout']}-{job.generated_at.date()}.pdf"
        )
        response = FileResponse(
            document,
            as_attachment=True,
            filename=filename,
            content_type=EXCEL_CONTENT_TYPE if excel else "application/pdf",
        )
        response["X-Content-Type-Options"] = "nosniff"
        return _private(response)
    except BaseException:
        document.close()
        raise
