"""Private, expiring summaries and collateral PDFs on the existing report worker."""

from calendar import monthrange
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal
import base64
import hashlib
import json
import logging
from uuid import UUID

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import connection, transaction, IntegrityError
from django.db.models import Q
from django.utils import timezone

from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.subscriptions.access_policy import workspace_activity
from apps.tenancy.context import current_workspace_id, workspace_context
from apps.tenant_apps.loans.models import (
    LoanReportJob,
    LoanLicense,
    LoanSeries,
    PawnLoan,
)
from apps.tenant_apps.loans.selectors.owner_reports import get_owner_report, _loans
from apps.tenant_apps.loans.selectors.portfolio_summary import (
    get_pawn_portfolio_summary,
)
from .action_access import require_workspace_action
from .report_exports import owner_dataset, render_report_dataset

logger = logging.getLogger(__name__)
LOCK_NAMESPACE = 721504020
IMMEDIATE_LOAN_LIMIT = 1000
IMMEDIATE_COVERAGE_PDF_LIMIT = 100
SECTIONS = {
    "collateral_exposure": "Collateral coverage and exposure PDF",
    "monthly_business": "Monthly business statement",
    "summary": "Portfolio summary",
}


def require_report_access(workspace, actor):
    actor = (
        get_user_model()
        .objects.filter(pk=getattr(actor, "pk", None), is_active=True)
        .first()
    )
    workspace = Company.objects.filter(pk=getattr(workspace, "pk", None)).first()
    if workspace is None or actor is None or current_workspace_id() != workspace.pk:
        raise PermissionDenied("Select an active actor and matching Workspace.")
    require_workspace_action(workspace, actor, "data.view")
    if not workspace_activity(workspace).can_read:
        raise PermissionDenied(
            "Workspace reports are unavailable under the current access policy."
        )
    return workspace, actor


def report_parameters(
    *, section, as_of_date, license_id=None, series_id=None, query=""
):
    today = timezone.localdate()
    if (
        section not in SECTIONS
        or type(as_of_date) is not date
        or not 2 <= as_of_date.year
        or as_of_date > today
    ):
        raise ValueError("Choose a supported report and a date through today.")
    if section == "collateral_exposure" and as_of_date != today:
        raise ValueError("Collateral exposure is available only for today.")
    if not isinstance(query, str) or len(query) > 100:
        raise ValueError("Use a search of at most 100 characters.")
    if license_id and not LoanLicense.objects.filter(pk=license_id).exists():
        raise ValueError("Choose a licence in this Workspace.")
    if series_id:
        series = LoanSeries.objects.filter(pk=series_id).first()
        if series is None or (license_id and series.license_id != license_id):
            raise ValueError("Choose a series belonging to the selected licence.")
    if section == "summary" and (license_id or series_id or query):
        raise ValueError("Portfolio summary covers all ordinary loans.")
    cutoff = min(
        as_of_date.replace(day=monthrange(as_of_date.year, as_of_date.month)[1]), today
    )
    return dict(
        as_of=str(as_of_date),
        license_id=license_id,
        series_id=series_id,
        query=query,
        cutoff=str(cutoff),
    )


def needs_preparation(*, section, license_id=None, series_id=None, query="", **ignored):
    if section == "summary":
        loans = PawnLoan.objects.filter(workspace_id=current_workspace_id())
    else:
        loans = _loans(current_workspace_id(), license_id, series_id, query)
    if section == "collateral_exposure":
        return loans.filter(state="ACTIVE")[IMMEDIATE_COVERAGE_PDF_LIMIT:].exists()
    # A bounded existence probe avoids counting/materializing a large portfolio.
    return loans.values("pk")[IMMEDIATE_LOAN_LIMIT : IMMEDIATE_LOAN_LIMIT + 1].exists()


def _preparation_access(workspace, actor, section):
    workspace, actor = require_report_access(workspace, actor)
    if section == "collateral_exposure":
        resolve_workspace_access(workspace=workspace, actor=actor).require(
            "report.export"
        )
    return workspace, actor


def request_report(*, workspace, actor, section, parameters, request_key):
    workspace, actor = _preparation_access(workspace, actor, section)
    try:
        request_key = UUID(str(request_key))
    except TypeError, ValueError, AttributeError:
        raise ValueError("Reload the report page and prepare it again.") from None
    prior = LoanReportJob.objects.filter(
        workspace=workspace, requested_by=actor, request_key=request_key
    ).first()
    if prior:
        if prior.section != section or prior.parameters != parameters:
            raise ValueError(
                "This request belongs to different filters. Reload the report page."
            )
        return prior
    expected = report_parameters(
        section=section,
        as_of_date=date.fromisoformat(parameters["as_of"]),
        license_id=parameters["license_id"],
        series_id=parameters["series_id"],
        query=parameters["query"],
    )
    if parameters != expected:
        raise ValueError("Reload the report page to confirm its dates and scope.")
    try:
        with transaction.atomic():
            return LoanReportJob.objects.create(
                workspace=workspace,
                requested_by=actor,
                section=section,
                parameters=parameters,
                request_key=request_key,
                expires_at=timezone.now() + timedelta(days=1),
            )
    except IntegrityError:
        prior = LoanReportJob.objects.filter(
            workspace=workspace, requested_by=actor, request_key=request_key
        ).first()
        if prior and prior.section == section and prior.parameters == parameters:
            return prior
        raise ValueError(
            "Another summary or PDF is being prepared for this Workspace. Try again when it finishes."
        ) from None


def _encode(value):
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("A report amount is not finite.")
        return {"decimal": str(value)}
    if type(value) is date:
        return {"date": value.isoformat()}
    raise TypeError("Unsupported prepared report value.")


def _decode(value):
    if set(value) == {"decimal"}:
        amount = Decimal(value["decimal"])
        if not amount.is_finite():
            raise ValueError("A report amount is not finite.")
        return amount
    if set(value) == {"date"}:
        return date.fromisoformat(value["date"])
    return value


def read_result(job):
    if (
        job.status != "READY"
        or job.expires_at <= timezone.now()
        or not job.result
        or hashlib.sha256(job.result.encode()).hexdigest() != job.result_sha256
    ):
        raise ValueError("This prepared report is unavailable. Prepare a new report.")
    if job.section == "collateral_exposure":
        return base64.b64decode(job.result, validate=True)
    return json.loads(job.result, object_hook=_decode)


def _generate(job, workspace):
    p = job.parameters
    on = date.fromisoformat(p["as_of"])
    if job.section == "summary":
        return asdict(get_pawn_portfolio_summary(as_of_date=on))
    report = get_owner_report(
        section=job.section,
        as_of_date=on,
        monthly_cutoff=date.fromisoformat(p["cutoff"]),
        export=job.section == "collateral_exposure",
        license_id=p["license_id"],
        series_id=p["series_id"],
        query=p["query"],
    )
    licence = LoanLicense.objects.get(pk=p["license_id"]) if p["license_id"] else "all"
    series = LoanSeries.objects.get(pk=p["series_id"]) if p["series_id"] else "all"
    report["scope"] = (
        f"Workspace: {workspace.name}. Licence: {licence}. Series: {series}. Search: {p['query'] or 'none'}. "
        + report["scope"]
    )
    if job.section == "collateral_exposure":
        return owner_dataset(job.section, report, on, for_pdf=True)
    return report


@contextmanager
def claim_report(workspace_id, jobs, namespace):
    """Hold one session lock across the separate claim and publish transactions."""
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
            jobs.filter(workspace_id=workspace_id)
            .order_by("created_at", "pk")
            .values_list("pk", flat=True)[:10]
        )
    for pk in ids:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s,%s)", [namespace, pk])
            claimed = cursor.fetchone()[0]
        if claimed:
            try:
                yield pk
            finally:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_unlock(%s,%s)", [namespace, pk])
            return
    yield None


def process_report_pass(*, workspace_id):
    """One bounded request; session claim is released automatically on process death."""
    jobs = LoanReportJob.objects.filter(
        Q(status__in=("QUEUED", "RUNNING"))
        | Q(expires_at__lte=timezone.now(), cleaned_at__isnull=True)
    )
    with claim_report(workspace_id, jobs, LOCK_NAMESPACE) as pk:
        if pk is None:
            return False
        with workspace_context(workspace_id):
            # Expiry clears the payload without reading a potentially large PDF.
            job = LoanReportJob.objects.defer("result").select_for_update().get(pk=pk)
            if job.expires_at <= timezone.now() or job.status == "RUNNING":
                job.status = "EXPIRED" if job.expires_at <= timezone.now() else "FAILED"
                job.message = (
                    "Preparation expired or was interrupted. Prepare a new report."
                )
                job.result = job.result_sha256 = ""
                job.cleaned_at = timezone.now()
                job.save()
                return True
            if job.status != "QUEUED":
                return False
            job.status = "RUNNING"
            job.save(update_fields=("status",))
        try:
            # One consistent source snapshot; this transaction cannot write loans.
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
                    )
                with workspace_context(workspace_id):
                    job = LoanReportJob.objects.select_related(
                        "requested_by", "workspace"
                    ).get(pk=pk)
                    workspace, actor = _preparation_access(
                        job.workspace, job.requested_by, job.section
                    )
                    generated_at = timezone.now()
                    data = _generate(job, workspace)
            # Release the read snapshot before laying out thousands of PDF cells.
            if job.section == "collateral_exposure":
                content, _ = render_report_dataset(data, "pdf")
                result = base64.b64encode(content).decode("ascii")
            else:
                result = json.dumps(
                    data, default=_encode, ensure_ascii=False, allow_nan=False
                )
            # Recheck current authority after the long-running snapshot has ended.
            with workspace_context(workspace_id):
                job = LoanReportJob.objects.select_for_update().get(pk=pk)
                _preparation_access(job.workspace, job.requested_by, job.section)
                if job.status != "RUNNING" or job.expires_at <= timezone.now():
                    raise ValueError("Report preparation expired.")
                job.result = result
                job.result_sha256 = hashlib.sha256(result.encode()).hexdigest()
                job.generated_at = generated_at
                job.status = "READY"
                job.save(
                    update_fields=(
                        "result",
                        "result_sha256",
                        "generated_at",
                        "status",
                    )
                )
            return True
        except Exception:
            logger.exception(
                "Report preparation failed; workspace=%s job=%s", workspace_id, pk
            )
            with workspace_context(workspace_id):
                job = LoanReportJob.objects.select_for_update().get(pk=pk)
                job.status = "FAILED"
                job.message = "The report could not be prepared. Check the selected scope and prepare a new report."
                job.result = job.result_sha256 = ""
                job.cleaned_at = timezone.now()
                job.save()
            return True
