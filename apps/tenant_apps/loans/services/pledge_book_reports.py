"""Bounded temporary PDFs; no physical-book allocation or financial writes."""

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
from apps.tenant_apps.loans.models import PledgeBookReportJob
from apps.tenant_apps.loans.selectors.pledge_book import (
    pledge_book_report,
    check_working_report_unchanged,
)
from .action_access import require_workspace_action

logger = logging.getLogger(__name__)
LOCK_NAMESPACE = 721504019
IMMEDIATE_REPORT_LIMIT = 1000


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


def request_report(*, workspace, actor, parameters, request_key):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Select the matching Workspace.")
    workspace, actor = _require_report_access(workspace, actor)
    try:
        request_key = UUID(str(request_key))
    except ValueError:
        raise ValueError("Reload the form and select Download PDF again.") from None
    prior = PledgeBookReportJob.objects.filter(
        workspace=workspace, requested_by=actor, request_key=request_key
    ).first()
    if prior:
        if prior.parameters != parameters:
            raise ValueError(
                "This request already belongs to a different report. Reload the form."
            )
        return prior
    # Validate licence, series, dates, permission and capacity before queueing.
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
                storage_key=f"loans/reports/workspace-{workspace.pk}/form-e-{public_id}.pdf",
                expires_at=timezone.now() + timedelta(days=1),
            )
    except IntegrityError:
        prior = PledgeBookReportJob.objects.filter(
            workspace=workspace, requested_by=actor, request_key=request_key
        ).first()
        if prior and prior.parameters == parameters:
            return prior
        raise ValueError(
            "Another pledge-book PDF is being prepared for this Workspace. Try again when it finishes."
        ) from None


def report_storage_key(job):
    expected = f"loans/reports/workspace-{job.workspace_id}/form-e-{job.public_id}.pdf"
    if job.storage_key != expected:
        raise ValueError("Temporary report storage scope needs review.")
    return expected


def _clean(job):
    try:
        expected = report_storage_key(job)
    except ValueError:
        # Never delete a corrupted pointer into other application media.
        logger.error("Refused unscoped temporary report cleanup; job=%s", job.pk)
        job.message = "Report storage scope needs review. Request a new PDF."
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
                    job.message = "Preparation was interrupted. Request a new PDF."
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
                    report = pledge_book_report(
                        workspace=workspace,
                        actor=actor,
                        **report_options(job.parameters),
                    )
                    with render_compact_pledge_book(
                        report, job.parameters["layout"]
                    ) as document:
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
                        check_working_report_unchanged(report, workspace=workspace)
                        _require_report_access(workspace, actor)
                        job.artifact = stored
                        job.generated_at = report.generated_at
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
                    "Pledge-book PDF preparation failed; workspace=%s job=%s",
                    workspace_id,
                    pk,
                )
                with workspace_context(workspace_id):
                    job = PledgeBookReportJob.objects.select_for_update().get(pk=pk)
                    job.status = "FAILED"
                    job.message = "The PDF could not be prepared. Check the selected scope and request a new PDF."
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
