"""Opt-in branding for precision ticket drafts. Reuse static revision images."""

from copy import deepcopy
from dataclasses import replace

from django.db import transaction

from apps.tenant_apps.loans.documents import (
    DocumentAssetValidator,
    DocumentLayoutValidator,
)
from apps.tenant_apps.loans.documents.layouts import (
    LayoutBlock,
    logo_frame_conflicts,
    is_shop_logo,
)
from apps.tenant_apps.loans.models import LoanDocumentLayoutRevision
from .action_access import require_setup_administration
from .document_layouts import LoanDocumentLayoutService


def shop_logo(layout):
    return next((b for b in layout.blocks if is_shop_logo(b)), None)


def _place_logo(layout, image, scope, width, x, y):
    """Try free frame edges, never move existing content or silently shrink a specified width."""
    page_w, page_h = {"A5": (148, 210), "A4": (210, 297), "LETTER": (215.9, 279.4)}[
        layout.page_size
    ]
    frames = [
        b
        for b in layout.blocks
        if not is_shop_logo(b) and (scope == "BOTH" or b.copy_scope in (scope, "BOTH"))
    ]
    # The unprinted margin and artwork cannot be inferred from PDF frames.
    rows = sorted({5, *(round(b.y_mm + b.height_mm, 1) for b in frames)})
    for size in [float(width)] if width else range(20, 4, -1):
        height = round(size * image.height / image.width, 1)
        if not 1 <= height <= 100:
            continue
        columns = sorted(
            {
                5,
                round(page_w - size - 5, 1),
                *(round(b.x_mm + b.width_mm, 1) for b in frames),
            },
            reverse=True,
        )
        for top in [float(y)] if y is not None else rows:
            if top + height > page_h - (5 if y is None else 0):
                continue
            for left in [float(x)] if x is not None else columns:
                if left < 0 or left + size > page_w - (5 if x is None else 0):
                    continue
                block = LayoutBlock(
                    type="image",
                    asset_key=image.key,
                    copy_scope=scope,
                    x_mm=left,
                    y_mm=top,
                    width_mm=size,
                    height_mm=height,
                )
                if not logo_frame_conflicts(block, frames):
                    return dict(
                        type="image",
                        asset_key=image.key,
                        copy_scope=scope,
                        x_mm=left,
                        y_mm=top,
                        width_mm=size,
                        height_mm=height,
                    )
    raise ValueError(
        "No clear space for that logo. Try a smaller width or move a frame in the editor."
    )


@transaction.atomic
def save_ticket_logo(
    *,
    workspace,
    revision,
    actor,
    expected_hash,
    source,
    scope,
    width=None,
    x=None,
    y=None,
    upload=None,
    confirmed=False,
    request=None,
):
    require_setup_administration(workspace.pk, actor)
    revision = LoanDocumentLayoutRevision.objects.select_for_update().get(
        workspace=workspace, pk=revision.pk, layout__document_type="loan_ticket"
    )
    layout = DocumentLayoutValidator.load(revision.definition)
    if (
        revision.state != "DRAFT"
        or layout.schema_version != 4
        or layout.layout_mode != "ABSOLUTE_OVERLAY"
    ):
        raise ValueError("Edit a copy of an editable precision ticket first.")
    if revision.content_hash != expected_hash:
        raise ValueError(
            "The draft changed. Reload the review before changing the logo."
        )
    current = shop_logo(layout)
    definition = deepcopy(revision.definition)
    definition["blocks"] = [
        b
        for b, parsed in zip(definition["blocks"], layout.blocks, strict=True)
        if not is_shop_logo(parsed)
    ]
    new_image = None
    if upload and source != "upload":
        raise ValueError("Select ticket-only upload to use the selected file.")
    if source != "off":
        if not confirmed:
            raise ValueError(
                "Confirm that the selected copies have space for the logo."
            )
        if (x is None) != (y is None):
            raise ValueError(
                "Enter both coordinates or leave both blank for automatic placement."
            )
        if source == "keep" and current:
            image = revision.assets.get(key=current.asset_key, kind="IMAGE")
        else:
            limit = DocumentAssetValidator.MAX_IMAGE_BYTES
            if source == "profile":
                if not workspace.logo:
                    raise ValueError(
                        "No Business Profile logo is available. Upload a ticket logo instead."
                    )
                with workspace.logo.open("rb") as file:
                    content = file.read(limit + 1)
            elif source == "upload" and upload:
                content = upload.read(limit + 1)
            else:
                raise ValueError("Choose a PNG or JPEG for this ticket.")
            value = DocumentAssetValidator.validate(
                key="shop", kind="IMAGE", content=content, workspace_id=workspace.pk
            )
            key = "rokkad.logo." + value.sha256[:32]
            image = revision.assets.filter(
                key=key, kind="IMAGE", sha256=value.sha256
            ).first()
            if image is None:
                image = new_image = replace(value, key=key)
        definition["blocks"].append(_place_logo(layout, image, scope, width, x, y))
    DocumentLayoutValidator.load(definition)
    if new_image:
        LoanDocumentLayoutService.add_asset(
            revision=revision,
            key=image.key,
            kind="IMAGE",
            content=image.content,
            filename=(
                "ticket-logo.png"
                if image.mime_type == "image/png"
                else "ticket-logo.jpg"
            ),
            actor=actor,
        )
    return LoanDocumentLayoutService.update_draft(
        revision=revision, definition=definition, actor=actor, request=request
    )
