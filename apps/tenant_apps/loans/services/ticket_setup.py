"""Draft-only conveniences around the existing document configuration services."""

from copy import deepcopy
from uuid import uuid4

from django.db import transaction

from apps.tenant_apps.loans.documents import (
    DocumentAssetValidator,
    DocumentLayoutValidator,
)
from apps.tenant_apps.loans.models import LoanDocumentLayoutRevision
from .action_access import require_setup_administration
from .document_layouts import DocumentLayoutServiceError, LoanDocumentLayoutService


@transaction.atomic
def attach_ticket_background(*, workspace, revision, copy, content, filename, actor):
    """Upload and select a front/guide without requiring a manual asset key."""
    require_setup_administration(workspace.pk, actor)
    if copy not in {"ORIGINAL", "DUPLICATE", "BOTH"}:
        raise DocumentLayoutServiceError("Choose Original, Duplicate or both copies.")
    revision = (
        LoanDocumentLayoutRevision.objects.select_for_update()
        .select_related("layout")
        .get(
            pk=revision.pk,
            workspace=workspace,
            layout__document_type="loan_ticket",
        )
    )
    if revision.state != "DRAFT":
        raise DocumentLayoutServiceError(
            "Clone the published layout before changing artwork."
        )
    parsed = DocumentLayoutValidator.load(revision.definition)
    if parsed.schema_version != 4 or parsed.layout_mode != "ABSOLUTE_OVERLAY":
        raise DocumentLayoutServiceError(
            "Guided artwork needs a precision ticket layout."
        )
    key = f"setup.{copy.lower()}.{uuid4().hex[:12]}"
    DocumentAssetValidator.validate(
        key=key, kind="BACKGROUND", content=content, workspace_id=workspace.pk
    )
    definition = deepcopy(revision.definition)
    surfaces = definition.get("surfaces") or {"backgrounds": {}}
    definition["surfaces"] = surfaces
    backgrounds = surfaces.setdefault("backgrounds", {})
    for target in ("ORIGINAL", "DUPLICATE") if copy == "BOTH" else (copy,):
        backgrounds[f"{target.lower()}_front"] = key
    DocumentLayoutValidator.load(definition)
    asset = LoanDocumentLayoutService.add_asset(
        revision=revision,
        key=key,
        kind="BACKGROUND",
        content=content,
        filename=filename,
        actor=actor,
    )
    LoanDocumentLayoutService.update_draft(
        revision=revision, definition=definition, actor=actor
    )
    return asset
