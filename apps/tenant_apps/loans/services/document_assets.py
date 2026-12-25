"""Read stored layout evidence once through the same boundary for issue and preview."""

from hashlib import sha256
from ..documents import DocumentAsset
from ..documents.assets import DocumentAssetError


def revision_assets(revision):
    values = []
    for asset in revision.assets.all():
        try:
            with asset.file.open("rb") as stream:
                content = stream.read()
        except OSError as exc:
            raise DocumentAssetError(
                "Ticket artwork unavailable. Restore the saved file and retry."
            ) from exc
        if (
            asset.workspace_id != revision.workspace_id
            or sha256(content).hexdigest() != asset.sha256
        ):
            raise DocumentAssetError(
                "Ticket artwork failed verification. Check the saved design."
            )
        values.append(
            DocumentAsset(
                asset.key,
                asset.kind,
                asset.mime_type,
                content,
                asset.workspace_id,
                asset.sha256,
                asset.width,
                asset.height,
                asset.page_count,
            )
        )
    return tuple(values)
