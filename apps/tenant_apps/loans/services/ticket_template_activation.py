"""Publish and assign a ticket layout/profile pair in one transaction."""

from django.db import transaction

from .ticket_compatibility import check_ticket_pairs, lock_ticket_settings
from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PrintProfileValidator,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileAssignment,
    LoanDocumentPrintProfileRevision,
    LoanSeries,
)
from .action_access import require_setup_administration
from .document_layouts import DocumentLayoutServiceError, LoanDocumentLayoutService
from .print_profiles import LoanDocumentPrintProfileService
from .ticket_scope_review import assignment_review_key


@transaction.atomic
def use_ticket_template(
    *,
    workspace,
    revision,
    profile_revision,
    actor,
    layout_hash,
    profile_hash,
    review_key=None,
    series=None,
    request=None,
):
    """Keep existing scope precedence, audit events and immutable publications."""
    require_setup_administration(workspace.pk, actor)
    # Serialize paired activations without blocking audit/configuration FK checks.
    # FOR UPDATE can deadlock with a draft operation already holding its revision.
    lock_ticket_settings(workspace.pk)
    if review_key is not None and review_key != assignment_review_key(
        workspace, series, revision, str(profile_revision.pk)
    ):
        raise DocumentLayoutServiceError(
            "Register settings changed. Review the selection again before activating."
        )
    revision = (
        LoanDocumentLayoutRevision.objects.select_for_update()
        .select_related("layout")
        .get(pk=revision.pk, workspace=workspace)
    )
    profile_revision = (
        LoanDocumentPrintProfileRevision.objects.select_for_update()
        .select_related("profile")
        .get(pk=profile_revision.pk, workspace=workspace)
    )
    if series is not None:
        series = LoanSeries.objects.select_related("license").get(
            pk=series.pk, workspace=workspace
        )
    if (
        revision.layout.document_type != "loan_ticket"
        or profile_revision.profile.document_type != "loan_ticket"
    ):
        raise DocumentLayoutServiceError(
            "Choose a loan-ticket template and print profile."
        )
    if revision.state not in {"DRAFT", "PUBLISHED"} or profile_revision.state not in {
        "DRAFT",
        "PUBLISHED",
    }:
        raise DocumentLayoutServiceError(
            "Retired revisions cannot be used. Choose a current revision."
        )
    layout = DocumentLayoutValidator.load(revision.definition)
    profile = PrintProfileValidator.load(profile_revision.definition)
    if (
        layout_hash != revision.content_hash
        or layout.content_hash != layout_hash
        or profile_hash != profile_revision.content_hash
        or profile.content_hash != profile_hash
    ):
        raise DocumentLayoutServiceError(
            "The template or paper settings changed. Review the selection again."
        )
    if layout.schema_version < 3:
        raise DocumentLayoutServiceError(
            "Use separate assignment controls for legacy layouts."
        )
    ConfigurableDocumentRenderer.assert_print_profile_compatible(layout, profile)
    if revision.state == "DRAFT":
        revision = LoanDocumentLayoutService.publish(
            revision=revision, actor=actor, request=request
        )
    if profile_revision.state == "DRAFT":
        profile_revision = LoanDocumentPrintProfileService.publish(
            revision=profile_revision, actor=actor, request=request
        )

    layout_scope = LoanDocumentLayoutAssignment.objects.filter(
        workspace=workspace,
        document_type="loan_ticket",
        is_active=True,
        series=series,
        license=series.license if series else None,
    )
    profile_scope = LoanDocumentPrintProfileAssignment.objects.filter(
        workspace=workspace, document_type="loan_ticket", is_active=True, series=series
    )
    if not layout_scope.filter(revision=revision).exists():
        LoanDocumentLayoutService._assign_locked(
            revision=revision,
            workspace=workspace,
            series=series,
            actor=actor,
            request=request,
        )
    elif layout.standard:
        # Paper-only confirmation must still match the reviewed business details.
        from .standard_ticket import check_assignment

        check_assignment(revision, series)
    if not profile_scope.filter(revision=profile_revision).exists():
        LoanDocumentPrintProfileService.assign(
            revision=profile_revision,
            workspace=workspace,
            series=series,
            actor=actor,
            request=request,
        )

    else:
        # A paper assignment checks the final state. When it was already
        # selected, check the changed layout and any remaining overrides here.
        check_ticket_pairs(
            workspace.pk,
            DocumentLayoutServiceError,
            papers={series.pk if series else None},
        )
    return revision


@transaction.atomic
def use_ticket_template_preset(
    *,
    workspace,
    revision,
    preset,
    actor,
    layout_hash,
    profile_hash,
    review_key=None,
    series=None,
    request=None,
):
    """Materialize a reviewed preset only on activation; retry reuses its revision."""
    from apps.tenant_apps.loans.documents.ticket_setup import ticket_paper_preset

    require_setup_administration(workspace.pk, actor)
    lock_ticket_settings(workspace.pk)
    if review_key is not None and review_key != assignment_review_key(
        workspace, series, revision, f"preset:{preset}"
    ):
        raise DocumentLayoutServiceError(
            "Register settings changed. Review the selection again before activating."
        )
    profile = ticket_paper_preset(preset)
    if profile_hash != profile.content_hash:
        raise DocumentLayoutServiceError(
            "The paper preset changed. Review the selection again."
        )
    profile_revision = (
        LoanDocumentPrintProfileRevision.objects.filter(
            workspace=workspace,
            profile__document_type="loan_ticket",
            content_hash=profile.content_hash,
            state__in=["DRAFT", "PUBLISHED"],
        )
        .order_by("pk")
        .first()
    )
    if profile_revision is None:
        profile_revision = LoanDocumentPrintProfileService.create_profile(
            workspace=workspace,
            document_type="loan_ticket",
            name=profile.name,
            definition=profile.canonical_dict(),
            actor=actor,
            request=request,
        )
    return use_ticket_template(
        workspace=workspace,
        revision=revision,
        profile_revision=profile_revision,
        actor=actor,
        layout_hash=layout_hash,
        profile_hash=profile_hash,
        series=series,
        request=request,
    )
