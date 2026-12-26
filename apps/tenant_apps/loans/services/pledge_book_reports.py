"""Bounded temporary Form E exports; no physical-book allocation or financial writes."""

from datetime import date, timedelta
import hashlib
import logging
from uuid import UUID, uuid4

from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.db import connection, transaction, IntegrityError
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.loans.documents.pledge_book_compact import (
    COMPACT_LAYOUTS,
    render_compact_pledge_book,
)
from apps.tenant_apps.loans.models import PledgeBookReportJob, LoanLicense, LoanSeries
from apps.tenant_apps.loans.selectors.pledge_book import (
    pledge_book_report,
    check_working_report_unchanged,
)
from .action_access import require_workspace_action
from .pledge_book_snapshot import form_e_workbook

logger = logging.getLogger(__name__)
LOCK_NAMESPACE = 721504019
IMMEDIATE_REPORT_LIMIT = 1000
IMMEDIATE_EXCEL_LIMIT = 500


def _require_report_access(workspace, actor):
    actor = (
        get_user_model()
        .objects.filter(pk=getattr(actor, "pk", None), is_active=True)
        .first()
    )
    workspace = Company.objects.filter(pk=getattr(workspace, "pk", None)).first()
    if actor is None or workspace is None:
        raise PermissionDenied(
            "Report preparation requires an active actor and Workspace."
        )
    require_workspace_action(workspace, actor, "data.export")
    return workspace, actor


def report_options(parameters):
    if set(parameters) != {
        "license_id",
        "series_id",
        "start",
        "end",
        "cutoff",
        "layout",
    }:
        raise ValueError("Select a supported report scope.")
    if parameters["layout"] not in COMPACT_LAYOUTS:
        raise ValueError("Choose a compact report layout.")
    return dict(
        license_id=int(parameters["license_id"]),
        series_id=int(parameters["series_id"]) if parameters["series_id"] else None,
        start=date.fromisoformat(parameters["start"]),
        end=date.fromisoformat(parameters["end"]),
        cutoff=date.fromisoformat(parameters["cutoff"]),
        working=True,
        exporting=True,
    )


def _excel_selection(workspace, parameters):
    """Only an explicit all-licences request can omit the register scope."""
    if not isinstance(parameters.get("cutoff"), str):
        raise ValueError("Select a supported Excel cutoff.")
    cutoff = date.fromisoformat(parameters["cutoff"])
    if cutoff > timezone.localdate():
        raise ValueError("Future activity dates are unavailable.")
    if (
        set(parameters) == {"format", "all_licences", "cutoff"}
        and parameters["all_licences"] is True
    ):
        return cutoff, None
    if set(parameters) != {
        "format",
        "license_id",
        "series_id",
        "start",
        "end",
        "cutoff",
    }:
        raise ValueError("Select a supported Excel scope.")
    if not all(isinstance(parameters[key], str) for key in ("start", "end")):
        raise ValueError("Select a supported Excel date range.")
    start = date.fromisoformat(parameters["start"])
    end = date.fromisoformat(parameters["end"])
    if not start <= end <= cutoff:
        raise ValueError("Check the loan dates and activity cutoff.")
    licence = LoanLicense.objects.get(workspace=workspace, pk=parameters["license_id"])
    series = None
    if parameters["series_id"] is not None:
        series = LoanSeries.objects.get(
            workspace=workspace, license=licence, pk=parameters["series_id"]
        )
    return cutoff, dict(
        license=licence, series=series, start=start, end=end, cutoff=cutoff
    )


def _render_report(job, workspace, actor):
    if job.parameters.get("format") == "xlsx":
        cutoff, selection = _excel_selection(workspace, job.parameters)
        started = timezone.localtime()
        reports = []
        document = form_e_workbook(
            workspace,
            actor,
            cutoff,
            f"{workspace.name} | Generated {started:%d %b %Y, %H:%M %Z}",
            selection,
            reports=reports,
        )
        return document, started, reports
    report = pledge_book_report(
        workspace=workspace, actor=actor, **report_options(job.parameters)
    )
    document = render_compact_pledge_book(report, job.parameters["layout"])
    return document, report.generated_at, [report]


def request_report(*, workspace, actor, parameters, request_key):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Select the matching Workspace.")
    workspace, actor = _require_report_access(workspace, actor)
    try:
        request_key = UUID(str(request_key))
    except ValueError:
        raise ValueError("Reload the form and select the export again.") from None
    prior = PledgeBookReportJob.objects.filter(
        workspace=workspace, requested_by=actor, request_key=request_key
    ).first()
    if prior:
        if prior.parameters != parameters:
            raise ValueError(
                "This request already belongs to a different report. Reload the form."
            )
        return prior
    # Re-resolve the scope at preparation. The workbook applies the same
    # per-licence capacity check as a direct download, outside the web worker.
    excel = parameters.get("format") == "xlsx"
    if excel:
        _excel_selection(workspace, parameters)
    else:
        pledge_book_report(
            workspace=workspace, actor=actor, preview=True, **report_options(parameters)
        )
    public_id = uuid4()
    try:
        with transaction.atomic():
            return PledgeBookReportJob.objects.create(
                workspace=workspace,
                requested_by=actor,
                request_key=request_key,
                parameters=parameters,
                public_id=public_id,
                storage_key=_key(workspace.pk, public_id, excel),
                expires_at=timezone.now() + timedelta(days=1),
            )
    except IntegrityError:
        prior = PledgeBookReportJob.objects.filter(
            workspace=workspace, requested_by=actor, request_key=request_key
        ).first()
        if prior and prior.parameters == parameters:
            return prior
        raise ValueError(
            "Another pledge-book report is being prepared for this Workspace. Try again when it finishes."
        ) from None


def _key(workspace_id, public_id, excel):
    extension = "xlsx" if excel else "pdf"
    return f"loans/reports/workspace-{workspace_id}/form-e-{public_id}.{extension}"


def report_storage_key(job):
    if not isinstance(job.parameters, dict):
        raise ValueError("Temporary report storage scope needs review.")
    expected = _key(
        job.workspace_id, job.public_id, job.parameters.get("format") == "xlsx"
    )
    if job.storage_key != expected:
        raise ValueError("Temporary report storage scope needs review.")
    return expected


def _clean(job):
    try:
        expected = report_storage_key(job)
    except ValueError:
        # Never delete a corrupted pointer into other application media.
        logger.error("Refused unscoped temporary report cleanup; job=%s", job.pk)
        job.message = "Report storage scope needs review. Request a new report."
    else:
        job.artifact.storage.delete(expected)
    job.artifact = ""
    job.cleaned_at = timezone.now()
    job.save(update_fields=("artifact", "cleaned_at", "message"))


def process_report_pass(*, workspace_id):
    """One job, explicit restricted scope and a crash-released PostgreSQL claim.

    Session advisory ownership spans the short claim/finalization transactions.
    This worker uses the project's direct PostgreSQL connection, never a
    transaction-pooling proxy. A second worker skips a live claim. An interrupted
    RUNNING job is failed and cleaned, rather than silently retried indefinitely.
    """
    if connection.in_atomic_block or current_workspace_id() is not None:
        raise ValueError(
            "Report worker requires no surrounding transaction or Workspace context."
        )
    with workspace_context(workspace_id):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )
            if cursor.fetchone() != (False, False):
                raise PermissionDenied(
                    "Report worker requires the restricted runtime role."
                )
        ids = list(
            PledgeBookReportJob.objects.filter(
                workspace_id=workspace_id,
            )
            .exclude(status="EXPIRED", cleaned_at__isnull=False)
            .filter(models_due())
            .order_by("created_at", "pk")
            .values_list("pk", flat=True)[:10]
        )
    for pk in ids:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s,%s)", [LOCK_NAMESPACE, pk])
            claimed = cursor.fetchone()[0]
        if not claimed:
            continue
        try:
            with workspace_context(workspace_id):
                job = PledgeBookReportJob.objects.select_for_update().get(pk=pk)
                if job.expires_at <= timezone.now():
                    job.status = "EXPIRED"
                    job.save(update_fields=("status",))
                    _clean(job)
                    return True
                if job.status in {"RUNNING", "FAILED"}:
                    job.status = "FAILED"
                    job.message = "Preparation was interrupted. Request a new report."
                    job.save(update_fields=("status", "message"))
                    _clean(job)
                    return True
                if job.status != "QUEUED":
                    continue
                job.status = "RUNNING"
                job.save(update_fields=("status",))
            try:
                with workspace_context(workspace_id):
                    job = PledgeBookReportJob.objects.select_related(
                        "requested_by"
                    ).get(pk=pk)
                    report_storage_key(job)
                    workspace, actor = _require_report_access(
                        job.workspace, job.requested_by
                    )
                    document, generated_at, reports = _render_report(
                        job, workspace, actor
                    )
                    with document:
                        for report in reports:
                            check_working_report_unchanged(report, workspace=workspace)
                        _require_report_access(workspace, actor)
                        # Lock through storage/finalization so a recovery pass cannot
                        # clean an artifact while this worker publishes it.
                        job = PledgeBookReportJob.objects.select_for_update().get(pk=pk)
                        if job.status != "RUNNING" or job.expires_at <= timezone.now():
                            raise ValueError("Report preparation expired.")
                        job.artifact_sha256 = hashlib.file_digest(
                            document, "sha256"
                        ).hexdigest()
                        document.seek(0)
                        stored = job.artifact.storage.save(job.storage_key, document)
                        if stored != job.storage_key:
                            job.artifact.storage.delete(stored)
                            raise ValueError(
                                "Temporary report storage key was changed."
                            )
                        for report in reports:
                            check_working_report_unchanged(report, workspace=workspace)
                        _require_report_access(workspace, actor)
                        job.artifact = stored
                        job.generated_at = generated_at
                        job.status = "READY"
                        job.save(
                            update_fields=(
                                "artifact",
                                "artifact_sha256",
                                "generated_at",
                                "status",
                            )
                        )
                return True
            except Exception:
                logger.exception(
                    "Pledge-book report preparation failed; workspace=%s job=%s",
                    workspace_id,
                    pk,
                )
                with workspace_context(workspace_id):
                    job = PledgeBookReportJob.objects.select_for_update().get(pk=pk)
                    job.status = "FAILED"
                    job.message = "The report could not be prepared. Check the selected scope and request a new report."
                    job.save(update_fields=("status", "message"))
                    _clean(job)
                return True
        finally:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s,%s)", [LOCK_NAMESPACE, pk])
    return False


def models_due():
    from django.db.models import Q

    return (
        Q(status__in=("QUEUED", "RUNNING"))
        | Q(status="FAILED", cleaned_at__isnull=True)
        | Q(
            expires_at__lte=timezone.now() - timedelta(hours=1), cleaned_at__isnull=True
        )
    )
