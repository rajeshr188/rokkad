"""Bounded configuration-only impact preview; activation rechecks all series."""

from django.db.models import Q

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PrintProfileValidator,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutAssignment,
    LoanDocumentPrintProfileAssignment,
    LoanSeries,
)


def ticket_scope_review(*, workspace, revision, profile, series=None):
    candidates = (
        LoanSeries.objects.filter(workspace=workspace)
        .select_related("license")
        .order_by("license__license_number", "code")
    )
    if series is not None:
        candidates = candidates.filter(pk=series.pk)
    total = candidates.count()
    selected = list(candidates[:100])
    series_ids = [obj.pk for obj in selected]
    license_ids = {obj.license_id for obj in selected}
    layouts = list(
        LoanDocumentLayoutAssignment.objects.filter(
            Q(series_id__in=series_ids)
            | Q(series__isnull=True, license_id__in=license_ids),
            workspace=workspace,
            document_type="loan_ticket",
            is_active=True,
            revision__state="PUBLISHED",
        )
        .select_related("revision__layout")
        .order_by("pk")
    )
    papers = {
        obj.series_id: obj.revision
        for obj in LoanDocumentPrintProfileAssignment.objects.filter(
            workspace=workspace,
            document_type="loan_ticket",
            is_active=True,
            revision__state="PUBLISHED",
            series_id__in=series_ids,
        ).select_related("revision__profile")
    }
    proposed_layout = DocumentLayoutValidator.load(revision.definition)
    rows = []
    for candidate in selected:
        override = next(
            (obj for obj in layouts if obj.series_id == candidate.pk), None
        ) or next(
            (
                obj
                for obj in layouts
                if obj.series_id is None and obj.license_id == candidate.license_id
            ),
            None,
        )
        paper = papers.get(candidate.pk)
        keep_layout, keep_paper = (
            series is None and override is not None,
            series is None and paper is not None,
        )
        error = ""
        try:
            ConfigurableDocumentRenderer.assert_print_profile_compatible(
                (
                    DocumentLayoutValidator.load(override.revision.definition)
                    if keep_layout
                    else proposed_layout
                ),
                PrintProfileValidator.load(paper.definition) if keep_paper else profile,
            )
        except ValueError as exc:
            error = str(exc)
        rows.append(
            {
                "series": candidate,
                "keep_layout": keep_layout,
                "keep_paper": keep_paper,
                "layout_name": (
                    override.revision.layout.name
                    if keep_layout
                    else revision.layout.name
                ),
                "paper_name": paper.profile.name if keep_paper else profile.name,
                "error": error,
            }
        )
    return {"rows": rows, "total": total, "truncated": total > len(rows)}
