"""Run simple business workbooks through the existing restricted report worker."""

from dataclasses import asdict
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.subscriptions import entitlements
from apps.orgs.models import Company
from apps.tenancy.context import workspace_context
from apps.tenant_apps.loans.current_state_rollout import workspace_uses_current_lending

from .access import require_access
from .copy_file import CopyError, copy_path, prepare
from .models import SimpleBusinessWorkbookJob
from .owner_copy import run_copy
from .simple_business_data import SimpleBusinessExportError, export_simple_business_data
from .simple_business_import import (
    MAX_FILE_BYTES,
    SimpleBusinessImportConfig,
    SimpleBusinessImportError,
    apply_simple_business_data,
    preview_business_import,
)

Op = SimpleBusinessWorkbookJob.Operation
COPY_OPERATIONS = {Op.COPY, Op.CHECK, Op.RESTORE}
JOB_LIFETIME = timedelta(hours=24)


def require_workbook_access(
    workspace_id,
    actor,
    operation,
    *,
    auction_evidence=False,
    form_e_review=False,
    jewellery_report=None,
):
    if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED or not actor.is_active:
        raise PermissionDenied("Workbook exchange is unavailable.")
    exporting = operation in (Op.EXPORT, Op.COPY)
    workspace = require_access(workspace_id, actor, "export" if exporting else "commit")
    if operation in COPY_OPERATIONS:
        access = resolve_workspace_access(actor=actor, workspace=workspace)
        if workspace.owner_id != actor.pk or not access.membership:
            raise PermissionDenied("A complete copy requires the workspace owner.")
        for code in (
            "data.view",
            "data.export" if exporting else "data.import",
            "workspace.settings.manage",
        ):
            access.require(code)
    if jewellery_report is not None:
        from apps.tenant_apps.jewellery.reports import REPORTS

        if (
            operation != Op.EXPORT
            or not isinstance(jewellery_report, str)
            or jewellery_report not in REPORTS
            or form_e_review
        ):
            raise PermissionDenied("Choose one Jewellery report.")
        entitlements.require(workspace, "jewellery.core")
        access = resolve_workspace_access(actor=actor, workspace=workspace)
        access.require("data.view")
        access.require("data.export")
    if auction_evidence:
        resolve_workspace_access(actor=actor, workspace=workspace).require(
            "workspace.settings.manage"
        )
    if form_e_review:
        access = resolve_workspace_access(actor=actor, workspace=workspace)
        access.require("data.view")
        access.require("data.export")
    if (
        not exporting
        and not workspace_uses_current_lending(workspace)
        and not (
            operation in COPY_OPERATIONS
            and entitlements.enabled(workspace, "jewellery.core")
        )
    ):
        raise PermissionDenied(
            "Current-state lending is unavailable for this Workspace."
        )
    return workspace


def queue_workbook(
    *,
    workspace_id,
    actor,
    operation,
    config=None,
    content=b"",
    form_e_review=False,
    jewellery_report=None,
    filters=None,
):
    workspace = require_workbook_access(
        workspace_id,
        actor,
        operation,
        form_e_review=form_e_review,
        jewellery_report=jewellery_report,
    )
    if operation not in (Op.EXPORT, Op.PREVIEW):
        raise ValueError("Select a supported workbook operation.")
    if operation != SimpleBusinessWorkbookJob.Operation.EXPORT:
        if config is None or config.workspace_id != workspace_id:
            raise ValueError("Select the destination Workspace.")
        if not content or len(content) > MAX_FILE_BYTES:
            raise ValueError("Choose a workbook within the upload size limit.")
        parameters = asdict(config)
    elif jewellery_report is not None:
        parameters = {
            "jewellery_report": jewellery_report,
            "filters": {
                k: str(v)
                for k, v in (filters or {}).items()
                if k
                in (
                    "start",
                    "day",
                    "party",
                    "unit",
                    "metal",
                    "owner",
                    "group",
                    "place",
                    "tracking",
                    "here",
                    "source",
                    "queue",
                    "side",
                    "q",
                )
            },
        }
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


@transaction.atomic
def confirm_preview(workspace_id, actor, job_id, operation):
    if operation not in (Op.IMPORT, Op.RESTORE):
        raise CopyError("Choose a reviewed import.")
    require_workbook_access(workspace_id, actor, operation)
    previous = Op.CHECK if operation == Op.RESTORE else Op.PREVIEW
    job = (
        SimpleBusinessWorkbookJob.objects.select_for_update()
        .defer("workbook")
        .filter(
            workspace_id=workspace_id,
            requested_by=actor,
            public_id=job_id,
            operation=previous,
            status="READY",
            expires_at__gt=timezone.now(),
        )
        .first()
    )
    if not job:
        raise CopyError("Preview these records again before applying.")
    job.operation = operation
    job.status = job.Status.QUEUED
    job.expires_at = timezone.now() + JOB_LIFETIME
    job.save(update_fields=("operation", "status", "expires_at"))
    return job


@transaction.atomic
def queue_copy(*, workspace_id, actor, operation, password, upload=None, job_id=None):
    if operation not in COPY_OPERATIONS:
        raise CopyError("Choose a valid business copy action.")
    workspace = require_workbook_access(workspace_id, actor, operation)
    Company.all_objects.select_for_update().get(pk=workspace_id)
    jobs = SimpleBusinessWorkbookJob.objects.filter(workspace=workspace)
    if jobs.filter(status="QUEUED").exists():
        raise CopyError("Another Business Data request is processing.")
    if operation == Op.RESTORE:
        return confirm_preview(workspace_id, actor, job_id, operation)
    if (
        jobs.filter(
            operation__in=(Op.COPY, Op.CHECK),
            status="READY",
            expires_at__gt=timezone.now(),
        ).count()
        >= 2
    ):
        raise CopyError(
            "Two copies are already available. Wait for them to expire before requesting another."
        )
    job = SimpleBusinessWorkbookJob(
        workspace=workspace, requested_by=actor, operation=operation
    )
    prepare(job, password, upload)
    job.expires_at = timezone.now() + JOB_LIFETIME
    try:
        job.save()
    except Exception:
        if operation == Op.CHECK:
            default_storage.delete(copy_path(job))
        raise
    return job


def _execute(job, saved):
    auction_evidence = job.parameters.get("auction_evidence", False)
    form_e_review = job.parameters.get("form_e_review", False)
    workspace = require_workbook_access(
        job.workspace_id,
        job.requested_by,
        job.operation,
        auction_evidence=auction_evidence,
        form_e_review=form_e_review,
        jewellery_report=job.parameters.get("jewellery_report"),
    )
    if job.operation in COPY_OPERATIONS:
        counts = run_copy(job, workspace, saved)
        return (job.workbook if job.operation == Op.CHECK else b"", counts)
    if job.operation == job.Operation.EXPORT:
        if "jewellery_report" in job.parameters:
            from django.core.exceptions import ValidationError
            from apps.tenant_apps.jewellery import reports

            name = job.parameters["jewellery_report"]
            filters = job.parameters.get("filters")
            if (
                not isinstance(filters, dict)
                or not name
                or not all(isinstance(v, str) for v in filters.values())
            ):
                raise SimpleBusinessExportError("Check the report and its filters.")
            try:
                prepared = reports.prepare(workspace, name, filters)
                return reports.workbook(name, prepared, queued=True).content, {}
            except (ValidationError, ValueError, OverflowError) as exc:
                raise SimpleBusinessExportError(
                    "Check the report filters or narrow the date range to 50,000 rows."
                ) from exc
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
        preview_business_import
        if job.operation == job.Operation.PREVIEW
        else apply_simple_business_data
    )
    return (
        job.workbook if job.operation == Op.PREVIEW else b"",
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
    # An export must see one snapshot. Writers must see fresh committed facts
    # after acquiring register and workspace locks, including concurrent issues.
    with workspace_context(workspace_id):
        candidate = (
            SimpleBusinessWorkbookJob.objects.filter(
                workspace_id=workspace_id,
                status="QUEUED",
                expires_at__gt=timezone.now(),
            )
            .values_list("pk", "operation")
            .first()
        )
    saved = []
    try:
        with transaction.atomic():
            if (
                candidate
                and candidate[1] in (Op.COPY, Op.EXPORT)
                and not connection.savepoint_ids
            ):
                with connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            return _process(workspace_id, saved, candidate)
    except Exception:
        for storage, name in saved:
            storage.delete(name)
        raise


def _process(workspace_id, saved, candidate):
    with workspace_context(workspace_id):
        now = timezone.now()
        expired = list(
            SimpleBusinessWorkbookJob.objects.filter(
                workspace_id=workspace_id, expires_at__lte=now
            )
            .select_for_update(skip_locked=True)
            .only("pk", "operation", "public_id", "workspace_id")[:20]
        )
        for old in expired:
            if old.operation in COPY_OPERATIONS:
                default_storage.delete(copy_path(old))
            old.delete()
        if not settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED or not candidate:
            return False
        job = (
            SimpleBusinessWorkbookJob.objects.filter(
                workspace_id=workspace_id,
                pk=candidate[0],
                operation=candidate[1],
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
                workbook, counts = _execute(job, saved)
                connection.check_constraints()
        except (
            PermissionDenied,
            SimpleBusinessImportError,
            SimpleBusinessExportError,
            CopyError,
        ) as exc:
            job.status = job.Status.FAILED
            job.message = str(exc)
            job.workbook = b""
        except Exception as exc:
            if job.operation not in COPY_OPERATIONS and not isinstance(
                exc, DatabaseError
            ):
                raise
            job.status = job.Status.FAILED
            job.message = (
                "Could not verify the copy. Check your password, files and source version. No changes were applied."
                if job.operation in COPY_OPERATIONS
                else "The workbook could not be saved. No changes were applied."
            )
            job.workbook = b""
        else:
            job.status = job.Status.READY
            job.workbook = workbook
            job.counts = counts
        if job.operation in COPY_OPERATIONS:
            if job.status == job.Status.FAILED or job.operation == Op.CHECK:
                while saved:
                    storage, name = saved.pop()
                    storage.delete(name)
            if job.status == job.Status.FAILED or job.operation == Op.RESTORE:
                transaction.on_commit(
                    lambda: default_storage.delete(copy_path(job)), robust=True
                )
        job.expires_at = timezone.now() + JOB_LIFETIME
        job.save(
            update_fields=(
                "parameters",
                "status",
                "workbook",
                "counts",
                "message",
                "expires_at",
            )
        )
        return True
