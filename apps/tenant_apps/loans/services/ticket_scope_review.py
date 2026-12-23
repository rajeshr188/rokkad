"""Bounded configuration-only impact preview; activation rechecks all series."""

from hashlib import sha256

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


def ticket_registers(workspace, registers):
    """List effective assignment sources with two queries, including mixed overrides."""
    active = dict(
        workspace=workspace,
        document_type="loan_ticket",
        is_active=True,
        revision__state="PUBLISHED",
    )
    designs = {
        (a.license_id, a.series_id): a.revision
        for a in LoanDocumentLayoutAssignment.objects.filter(**active).select_related(
            "revision__layout"
        )
    }
    papers = {
        a.series_id: a.revision
        for a in LoanDocumentPrintProfileAssignment.objects.filter(
            **active
        ).select_related("revision__profile")
    }
    for register in registers:
        pk = register.pk if register else None
        choices = [((None, None), "Workspace default")]
        if register:
            choices = [
                ((register.license_id, pk), "Register"),
                ((register.license_id, None), "Licence"),
                *choices,
            ]
        design, source = next(
            ((designs[key], label) for key, label in choices if key in designs),
            (None, "Built-in"),
        )
        paper = papers.get(pk, papers.get(None)) if design else None
        yield {
            "register": register,
            "design": design,
            "design_source": source,
            "paper": paper,
            "paper_source": (
                "Built-in"
                if not paper
                else "Register"
                if pk and pk in papers
                else "Workspace default"
            ),
        }


def assignment_review_key(workspace, series, revision, paper_value):
    """Bind the browser review to the selected scope and its current assignments."""
    active = dict(workspace=workspace, document_type="loan_ticket", is_active=True)
    registers = LoanSeries.objects.filter(workspace=workspace)
    designs = LoanDocumentLayoutAssignment.objects.filter(**active)
    papers = LoanDocumentPrintProfileAssignment.objects.filter(**active)
    if series:
        registers = registers.filter(pk=series.pk)
        designs = designs.filter(
            Q(series=series)
            | Q(series=None, license=series.license)
            | Q(series=None, license=None)
        )
        papers = papers.filter(Q(series=series) | Q(series=None))
    state = (
        workspace.pk,
        revision.pk,
        paper_value,
        series.pk if series else None,
        list(registers.order_by("pk").values_list("pk", "license_id")),
        list(designs.order_by("pk").values_list("pk", "revision_id")),
        list(papers.order_by("pk").values_list("pk", "revision_id")),
    )
    return sha256(repr(state).encode()).hexdigest()
