"""Portable ticket design and paper definitions; import never activates them."""

import hashlib
import io
import json
import zipfile
from types import SimpleNamespace

from django.db import transaction
from apps.orgs.models import Company

from apps.tenant_apps.loans.documents import (
    ConfigurableDocumentRenderer,
    DocumentLayoutValidator,
    PrintProfileValidator,
)
from apps.tenant_apps.loans.documents.packs import (
    LayoutPackError,
    MAX_PACK_BYTES,
    export_layout_pack,
    import_layout_pack,
    read_layout_pack,
)
from apps.tenant_apps.loans.models import (
    LoanDocumentLayoutRevision,
    LoanDocumentLayout,
    LoanDocumentPrintProfile,
)
from .action_access import require_setup_administration
from .print_profiles import LoanDocumentPrintProfileService


def read_ticket_workflow_pack(content, *, workspace_id):
    if not isinstance(content, bytes) or not content or len(content) > MAX_PACK_BYTES:
        raise LayoutPackError("Workflow pack is empty or exceeds 20 MB.")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if sorted(archive.namelist()) != ["layout.zip", "manifest.json"]:
                raise LayoutPackError(
                    "Workflow pack must contain only manifest.json and layout.zip."
                )
            if sum(item.file_size for item in archive.infolist()) > MAX_PACK_BYTES:
                raise LayoutPackError("Workflow pack expands beyond 20 MB.")
            manifest = json.loads(archive.read("manifest.json"))
            layout_content = archive.read("layout.zip")
    except (
        zipfile.BadZipFile,
        RuntimeError,
        OSError,
        ValueError,
        KeyError,
        NotImplementedError,
    ) as exc:
        raise LayoutPackError("Workflow pack ZIP or manifest is invalid.") from exc
    if (
        not isinstance(manifest, dict)
        or set(manifest)
        != {"workflow_pack_version", "layout_sha256", "profile", "profile_sha256"}
        or type(manifest["workflow_pack_version"]) is not int
        or manifest["workflow_pack_version"] != 1
    ):
        raise LayoutPackError("Unsupported workflow pack version or properties.")
    if hashlib.sha256(layout_content).hexdigest() != manifest["layout_sha256"]:
        raise LayoutPackError("Workflow layout hash mismatch.")
    try:
        _metadata, layout, _assets = read_layout_pack(
            layout_content, workspace_id=workspace_id
        )
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise LayoutPackError(
            "Workflow layout archive is invalid or unsupported."
        ) from exc
    profile = PrintProfileValidator.load(manifest["profile"])
    if profile.content_hash != manifest["profile_sha256"]:
        raise LayoutPackError("Workflow paper-settings hash mismatch.")
    if (
        layout.document_type != "loan_ticket"
        or layout.schema_version < 3
        or profile.document_type != "loan_ticket"
    ):
        raise LayoutPackError(
            "Workflow packs require a schema-3+ ticket and ticket paper settings."
        )
    if not {"ORIGINAL_FRONT", "DUPLICATE_FRONT"}.issubset(profile.included_surfaces):
        raise LayoutPackError(
            "Choose paper settings with both Original and Duplicate fronts."
        )
    assets = {
        item["key"]: SimpleNamespace(kind=item["kind"], sha256=item["sha256"])
        for item, _content in _assets
    }
    required = set(layout.background_asset_keys()) | {
        block.asset_key for block in layout.all_blocks() if block.asset_key
    }
    if required - set(assets):
        raise LayoutPackError("Workflow pack is missing a referenced design asset.")
    layout.validate_signature_backgrounds(assets)
    ConfigurableDocumentRenderer.assert_print_profile_compatible(layout, profile)
    return layout_content, profile, _metadata["name"]


def _available_name(model, workspace, name):
    base = str(name).strip()[:100]
    existing = set(
        model.objects.filter(
            workspace=workspace, document_type="loan_ticket"
        ).values_list("name", flat=True)
    )
    candidate, index = base, 2
    while candidate in existing:
        suffix = f" ({index})"
        candidate = base[: 100 - len(suffix)] + suffix
        index += 1
    return candidate


@transaction.atomic
def export_ticket_workflow_pack(*, revision, profile, actor):
    require_setup_administration(revision.workspace_id, actor)
    revision = (
        LoanDocumentLayoutRevision.objects.select_for_update()
        .select_related("layout")
        .get(
            pk=revision.pk,
            workspace_id=revision.workspace_id,
            state__in=["DRAFT", "PUBLISHED"],
        )
    )
    layout = DocumentLayoutValidator.load(revision.definition)
    if layout.content_hash != revision.content_hash:
        raise LayoutPackError("Template hash changed; review the revision again.")
    profile = PrintProfileValidator.load(profile.canonical_dict())
    if layout.document_type != "loan_ticket" or layout.schema_version < 3:
        raise LayoutPackError("Choose a current ticket layout for workflow export.")
    ConfigurableDocumentRenderer.assert_print_profile_compatible(layout, profile)
    layout_content = export_layout_pack(revision)
    return build_ticket_workflow_pack(
        layout_content=layout_content,
        profile=profile,
        workspace_id=revision.workspace_id,
    )


def build_ticket_workflow_pack(*, layout_content, profile, workspace_id):
    """Use the same bounded envelope for exports and first-party examples."""
    manifest = {
        "workflow_pack_version": 1,
        "layout_sha256": hashlib.sha256(layout_content).hexdigest(),
        "profile": profile.canonical_dict(),
        "profile_sha256": profile.content_hash,
    }
    buffer = io.BytesIO()
    # Keep the established v1 layout pack intact inside a strictly bounded envelope.
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("layout.zip", layout_content)
        archive.writestr(
            "manifest.json", json.dumps(manifest, sort_keys=True, separators=(",", ":"))
        )
    content = buffer.getvalue()
    read_ticket_workflow_pack(content, workspace_id=workspace_id)
    return content


@transaction.atomic
def import_ticket_workflow_pack(*, workspace, content, actor, name=None, request=None):
    require_setup_administration(workspace.pk, actor)
    layout_content, profile, layout_name = read_ticket_workflow_pack(
        content, workspace_id=workspace.pk
    )
    # Keep name allocation serialized while allowing concurrent audit FK checks.
    Company.objects.select_for_update(no_key=True).get(pk=workspace.pk)
    local_profile = profile.canonical_dict()
    local_profile["name"] = _available_name(
        LoanDocumentPrintProfile, workspace, profile.name
    )
    local_name = _available_name(
        LoanDocumentLayout, workspace, name or f"{layout_name} (Imported)"
    )
    paper = LoanDocumentPrintProfileService.create_profile(
        workspace=workspace,
        document_type="loan_ticket",
        name=local_profile["name"],
        definition=local_profile,
        actor=actor,
        request=request,
    )
    revision = import_layout_pack(
        workspace=workspace,
        content=layout_content,
        actor=actor,
        name=local_name,
        request=request,
    )
    return revision, paper
