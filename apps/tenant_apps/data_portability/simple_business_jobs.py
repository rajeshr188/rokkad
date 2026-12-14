"""Run simple business workbooks through the existing restricted report worker."""

from dataclasses import asdict
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.current_state_rollout import workspace_uses_current_lending

from .access import require_access
from .models import SimpleBusinessWorkbookJob
from .simple_business_data import SimpleBusinessExportError, export_simple_business_data
from .simple_business_import import (
    MAX_FILE_BYTES,
    SimpleBusinessImportConfig,
    SimpleBusinessImportError,
    apply_simple_business_data,
    preview_historical_business_data,
)

JOB_LIFETIME = timedelta(hours=24)


def require_workbook_access(
    workspace_id, actor, operation, *, auction_evidence=False, form_e_review=False
):
    if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED or not actor.is_active:
        raise PermissionDenied("Workbook exchange is unavailable.")
    exporting = operation == SimpleBusinessWorkbookJob.Operation.EXPORT
    workspace = require_access(workspace_id, actor, "export" if exporting else "commit")
    if auction_evidence:
        resolve_workspace_access(actor=actor, workspace=workspace).require(
            "workspace.settings.manage"
        )
    if form_e_review:
        access = resolve_workspace_access(actor=actor, workspace=workspace)
        access.require("data.view")
        access.require("data.export")
    if not exporting and not workspace_uses_current_lending(workspace):
        raise PermissionDenied(
            "Current-state lending is unavailable for this Workspace."
        )
    return workspace


def queue_workbook(
    *, workspace_id, actor, operation, config=None, content=b"", form_e_review=False
):
    workspace = require_workbook_access(
        workspace_id, actor, operation, form_e_review=form_e_review
    )
    if operation not in SimpleBusinessWorkbookJob.Operation.values:
        raise ValueError("Select a supported workbook operation.")
    if operation != SimpleBusinessWorkbookJob.Operation.EXPORT:
        if config is None or config.workspace_id != workspace_id:
            raise ValueError("Select the destination Workspace.")
        if not content or len(content) > MAX_FILE_BYTES:
            raise ValueError("Choose a workbook within the upload size limit.")
        parameters = asdict(config)
    else:
        access = resolve_workspace_access(actor=actor, workspace=workspace)
        parameters = {"auction_evidence": access.can("workspace.settings.manage")}
        if form_e_review:
            parameters["form_e_review"] = True
    try:
        with transaction.atomic():
            return SimpleBusinessWorkbookJob.objects.create(
                workspace_id=workspace_id,
                requested_by=actor,
                operation=operation,
                parameters=parameters,
                workbook=content,
                expires_at=timezone.now() + JOB_LIFETIME,
            )
    except IntegrityError:
        if SimpleBusinessWorkbookJob.objects.filter(
            workspace_id=workspace_id, status=SimpleBusinessWorkbookJob.Status.QUEUED
        ).exists():
            raise ValueError(
                "A workbook is already being prepared for this Workspace."
            ) from None
        raise


def _execute(job):
    auction_evidence = job.parameters.get("auction_evidence", False)
    form_e_review = job.parameters.get("form_e_review", False)
    workspace = require_workbook_access(
        job.workspace_id,
        job.requested_by,
        job.operation,
        auction_evidence=auction_evidence,
        form_e_review=form_e_review,
    )
    if job.operation == job.Operation.EXPORT:
        review = (workspace, job.requested_by) if form_e_review else None
        return (
            export_simple_business_data(
                workspace_id=job.workspace_id,
                include_auction_evidence=auction_evidence,
                form_e_review=review,
            ),
            {},
        )
    config = SimpleBusinessImportConfig(**job.parameters)
    if config.workspace_id != job.workspace_id:
        raise PermissionDenied("Workbook destination does not match its Workspace.")
    handler = (
        preview_historical_business_data
        if job.operation == job.Operation.PREVIEW
        else apply_simple_business_data
    )
    return (
        b"",
        handler(bytes(job.workbook), config=config, actor=job.requested_by).counts,
    )


def _require_runtime_role():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname=current_user"
        )
        if cursor.fetchone() != (False, False):
            raise PermissionDenied(
                "Workbook processing requires the restricted runtime role."
            )


def process_workbook_pass(*, workspace_id):
    _require_runtime_role()
    with workspace_context(workspace_id):
        now = timezone.now()
        expired = list(
            SimpleBusinessWorkbookJob.objects.filter(
                workspace_id=workspace_id, expires_at__lte=now
            )
            .select_for_update(skip_locked=True)
            .values_list("pk", flat=True)[:20]
        )
        SimpleBusinessWorkbookJob.objects.filter(pk__in=expired).delete()
        if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED:
            return False
        job = (
            SimpleBusinessWorkbookJob.objects.filter(
                workspace_id=workspace_id,
                status=SimpleBusinessWorkbookJob.Status.QUEUED,
                expires_at__gt=now,
            )
            .select_related("requested_by")
            .select_for_update(of=("self",), skip_locked=True)
            .order_by("pk")
            .first()
        )
        if job is None:
            return False
        try:
            with transaction.atomic():
                workbook, counts = _execute(job)
                connection.check_constraints()
        except (
            PermissionDenied,
            SimpleBusinessImportError,
            SimpleBusinessExportError,
        ) as exc:
            job.status = job.Status.FAILED
            job.message = str(exc)
            job.workbook = b""
        except DatabaseError:
            job.status = job.Status.FAILED
            job.message = "The workbook could not be saved. No changes were applied."
            job.workbook = b""
        else:
            job.status = job.Status.READY
            job.workbook = workbook
            job.counts = counts
        job.expires_at = timezone.now() + JOB_LIFETIME
        job.save(
            update_fields=("status", "workbook", "counts", "message", "expires_at")
        )
        return True
