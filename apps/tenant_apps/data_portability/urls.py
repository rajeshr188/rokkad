from functools import wraps

from django.conf import settings
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect
from django.urls import path

from apps.orgs.route_adapters import workspace_view
from apps.tenant_apps.loans.current_state_rollout import workspace_uses_current_lending
from . import (
    views,
    loan_setup,
    loan_history_views,
    legacy_opening_views,
    loan_archive_views,
    guided_opening_views,
    loan_restore_views,
    simple_business_views,
)


def legacy_import_view(view, *, entry=False):
    @wraps(view)
    def dispatch(request, *args, **kwargs):
        if (
            settings.SIMPLE_BUSINESS_EXCHANGE_ENABLED
            and workspace_uses_current_lending(request.workspace)
        ):
            if request.method != "GET":
                return HttpResponseNotAllowed(["GET"])
            if entry:
                return redirect(
                    "workspace_portability:simple_business_exchange",
                    workspace_slug=request.workspace.slug,
                )
            request.legacy_import_read_only = True
        return view(request, *args, **kwargs)

    return workspace_view(dispatch)


app_name = "workspace_portability"
urlpatterns = [
    path(
        "business-data/restore/",
        workspace_view(simple_business_views.business_copy),
        {"restoring": True},
        name="restore_copy",
    ),
    path(
        "business-data/copy/",
        workspace_view(simple_business_views.business_copy),
        name="business_copy",
    ),
    path(
        "business-data/jobs/<uuid:job_id>/download.rokkad",
        workspace_view(simple_business_views.download_copy),
        name="download_copy",
    ),
    path(
        "business-data/",
        workspace_view(simple_business_views.exchange),
        name="simple_business_exchange",
    ),
    path(
        "business-data/export.xlsx",
        workspace_view(simple_business_views.export),
        name="simple_business_export",
    ),
    path(
        "business-data/jobs/<uuid:job_id>/",
        workspace_view(simple_business_views.status),
        name="simple_business_status",
    ),
    path(
        "business-data/jobs/<uuid:job_id>/download.xlsx",
        workspace_view(simple_business_views.download),
        name="simple_business_download",
    ),
    path(
        "existing-loans/",
        legacy_import_view(guided_opening_views.upload, entry=True),
        name="guided_upload",
    ),
    path(
        "existing-loans/template.xlsx",
        workspace_view(guided_opening_views.template),
        name="guided_template",
    ),
    path(
        "existing-loans/guide/",
        workspace_view(guided_opening_views.guide),
        name="guided_guide",
    ),
    path(
        "existing-loans/<uuid:batch_id>/",
        legacy_import_view(guided_opening_views.review),
        name="guided_batch",
    ),
    path(
        "history-archive/",
        legacy_import_view(loan_archive_views.listing),
        name="archive_list",
    ),
    path(
        "history-archive/upload/",
        legacy_import_view(loan_archive_views.upload, entry=True),
        name="archive_upload",
    ),
    path(
        "history-archive/schema/",
        workspace_view(loan_archive_views.schema),
        name="archive_schema",
    ),
    path(
        "history-archive/staged/<uuid:batch_id>/",
        legacy_import_view(loan_archive_views.review),
        name="archive_batch",
    ),
    path(
        "history-archive/<uuid:evidence_id>/",
        workspace_view(loan_archive_views.detail),
        name="archive_detail",
    ),
    path(
        "history-archive/<uuid:evidence_id>/media/<int:attachment_id>/",
        workspace_view(loan_archive_views.attachment),
        name="archive_attachment",
    ),
    path(
        "history-archive/<uuid:evidence_id>/export/",
        workspace_view(loan_archive_views.export),
        name="archive_export",
    ),
    path(
        "openings/", workspace_view(legacy_opening_views.listing), name="opening_list"
    ),
    path(
        "openings/<uuid:batch_id>/",
        legacy_import_view(legacy_opening_views.review),
        name="opening_batch",
    ),
    path(
        "loans/",
        legacy_import_view(loan_history_views.upload, entry=True),
        name="loan_upload",
    ),
    path(
        "loans/restore/customers/",
        legacy_import_view(loan_restore_views.borrowers, entry=True),
        name="restore_borrowers",
    ),
    path(
        "loans/restore/<uuid:batch_id>/",
        legacy_import_view(loan_restore_views.review),
        name="restore_batch",
    ),
    path(
        "loans/schema/", workspace_view(loan_history_views.schema), name="loan_schema"
    ),
    path(
        "loans/<uuid:batch_id>/",
        legacy_import_view(loan_history_views.review),
        name="loan_batch",
    ),
    path(
        "export/loans/<int:loan_id>/",
        workspace_view(loan_history_views.export),
        name="loan_export",
    ),
    path(
        "loans/prepare/",
        legacy_import_view(loan_setup.prepare, entry=True),
        name="loan_setup",
    ),
    path(
        "party/bundles/<uuid:bundle_id>/",
        legacy_import_view(views.bundle_review),
        name="bundle_history",
    ),
    path("party/bundle/", legacy_import_view(views.bundle_review), name="bundle"),
    path("party/", legacy_import_view(views.upload, entry=True), name="upload"),
    path(
        "party/<uuid:batch_id>/", legacy_import_view(views.batch_detail), name="batch"
    ),
    path("export/party-master/", workspace_view(views.export), name="export"),
]
