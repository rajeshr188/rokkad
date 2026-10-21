"""First-party examples enter through the ordinary workflow-pack importer."""

import io
import json
import zipfile

from apps.tenant_apps.loans.documents.packs import PACK_VERSION
from apps.tenant_apps.loans.documents.ticket_starters import ticket_starter_components
from .action_access import require_setup_administration
from .ticket_workflow_packs import (
    build_ticket_workflow_pack,
    import_ticket_workflow_pack,
)


def ticket_starter_pack(key, *, workspace_id):
    layout, profile, assets = ticket_starter_components(key, workspace_id=workspace_id)
    manifest = {
        "pack_version": PACK_VERSION,
        "document_type": layout.document_type,
        "name": layout.name,
        "definition": layout.canonical_dict(),
        "assets": [],
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for index, asset in enumerate(assets):
            path = f"assets/{index:02d}.pdf"
            archive.writestr(path, asset.content)
            manifest["assets"].append(
                {
                    "key": asset.key,
                    "kind": asset.kind,
                    "path": path,
                    "sha256": asset.sha256,
                }
            )
        archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
    return build_ticket_workflow_pack(
        layout_content=buffer.getvalue(), profile=profile, workspace_id=workspace_id
    )


def create_ticket_from_starter(*, workspace, key, actor, name=None, request=None):
    require_setup_administration(workspace.pk, actor)
    return import_ticket_workflow_pack(
        workspace=workspace,
        content=ticket_starter_pack(key, workspace_id=workspace.pk),
        actor=actor,
        name=name,
        request=request,
    )
