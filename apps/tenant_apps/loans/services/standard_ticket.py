"""Prepare Standard artwork without changing any active ticket assignment."""

from hashlib import sha256
import json
from functools import lru_cache

from django.db import transaction
from apps.orgs.models import Company
from ..documents import DocumentAssetValidator, DocumentLayoutValidator
from ..documents.standard import generate_faces, require_practice
from ..documents.standard_faces import FONTS, HERE, Shop
from ..models import LoanDocumentLayoutRevision, LoanSeries
from .action_access import require_setup_administration
from .document_layouts import LoanDocumentLayoutService, _require_workspace
from .ticket_compatibility import lock_ticket_settings


def digest(*values):
    return sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


@lru_cache(maxsize=1)
def edition():
    # Release inputs are immutable for the life of the worker.
    return digest(
        1,
        *(
            sha256(p.read_bytes()).hexdigest()
            for p in (
                HERE / "standard_faces.py",
                HERE / "conditions.txt",
                HERE / "d3.txt",
                FONTS / "NotoSansTamil-Regular.ttf",
                FONTS / "NotoSansTamil-Bold.ttf",
            )
        ),
    )


def source(workspace, licence, regional, branding, logo=None):
    if licence.workspace_id != workspace.pk:
        raise ValueError("Choose a register from this business.")
    name = licence.business_name.strip() or workspace.name.strip()
    address = " ".join(licence.business_address.split())
    if not name or not address or not licence.license_number.strip():
        raise ValueError(
            "Complete the business name, address and licence number in Licenses & numbering, then return to printing."
        )
    if branding == "business":
        if not workspace.logo:
            raise ValueError("Add a Business Profile logo or choose no logo.")
        try:
            with workspace.logo.open("rb") as f:
                logo = f.read(DocumentAssetValidator.MAX_IMAGE_BYTES + 1)
        except OSError as exc:
            raise ValueError(
                "The business logo cannot be read. Check the file or choose no logo."
            ) from exc
    elif branding == "none":
        logo = None
    elif branding != "ticket" or not logo:
        raise ValueError("Choose a ticket logo in PNG or JPEG format.")
    if logo:
        DocumentAssetValidator.validate(
            workspace_id=workspace.pk, key="standard.logo", kind="IMAGE", content=logo
        )
    shop = Shop(
        name,
        regional.strip(),
        address,
        "",
        licence.proprietor_name.strip(),
        licence.license_number.strip(),
        logo,
        workspace.business_phone.strip(),
    )
    identity = digest(
        edition(),
        shop.name,
        shop.tamil,
        shop.address,
        shop.proprietor,
        shop.licence,
        shop.phone,
        branding,
        sha256(logo or b"").hexdigest(),
    )
    return shop, dict(
        version=1,
        licence=digest(shop.licence),
        identity=identity,
        branding=branding,
        regional=shop.tamil,
    )


def saved_logo(revision):
    asset = revision.assets.filter(
        key="standard.logo", workspace_id=revision.workspace_id
    ).first()
    if asset:
        with asset.file.open("rb") as f:
            data = f.read(DocumentAssetValidator.MAX_IMAGE_BYTES + 1)
        if sha256(data).hexdigest() == asset.sha256:
            return data
    raise ValueError("The ticket logo is unavailable. Upload it again.")


def check_assignment(revision, series):
    spec = revision.definition.get("standard")
    if not spec:
        return
    require_practice()
    if (
        not series
        or series.workspace_id != revision.workspace_id
        or digest(series.license.license_number.strip()) != spec["licence"]
    ):
        raise ValueError(
            "Choose a register with the licence printed on this Standard ticket."
        )
    # A draft made before an identity change must never be silently activated.
    workspace = Company.objects.get(pk=revision.workspace_id)
    _, facts = source(
        workspace,
        series.license,
        spec["regional"],
        spec["branding"],
        saved_logo(revision) if spec["branding"] == "ticket" else None,
    )
    if facts["identity"] != spec["identity"]:
        raise ValueError(
            "Business, licence, wording or logo changed. Preview Rokkad Standard again."
        )
    check_assignment_assets(revision)


def check_assignment_assets(revision):
    from .document_assets import revision_assets
    from ..documents.standard import verify_faces

    verify_faces(
        DocumentLayoutValidator.load(revision.definition),
        {a.key: a for a in revision_assets(revision)},
    )


def matching_revision(workspace, metadata):
    return (
        LoanDocumentLayoutRevision.objects.filter(
            workspace=workspace,
            layout__document_type="loan_ticket",
            layout__is_retired=False,
            state__in=["DRAFT", "PUBLISHED"],
            definition__standard__identity=metadata["identity"],
        )
        .select_related("layout")
        .order_by("-state", "pk")
        .first()
    )


@transaction.atomic
def prepare_standard(
    *, workspace, series, actor, regional="", branding="none", logo=None, request=None
):
    _require_workspace(workspace.pk)
    require_setup_administration(workspace.pk, actor)
    lock_ticket_settings(workspace.pk)
    workspace = Company.objects.get(pk=workspace.pk)
    series = (
        LoanSeries.objects.select_for_update()
        .select_related("license")
        .get(workspace=workspace, pk=series.pk, is_active=True, license__is_active=True)
    )
    shop, metadata = source(workspace, series.license, regional, branding, logo)
    revision = matching_revision(workspace, metadata)
    if revision:
        check_assignment_assets(revision)
        return revision
    layout, assets = generate_faces(workspace.pk, shop, metadata)
    from .ticket_workflow_packs import _available_name
    from ..models import LoanDocumentLayout

    name = _available_name(LoanDocumentLayout, workspace, "Rokkad Standard")
    revision = LoanDocumentLayoutService.create_layout(
        workspace=workspace,
        document_type="loan_ticket",
        name=name,
        definition=layout.canonical_dict(),
        actor=actor,
        request=request,
    )
    if branding == "ticket":
        assets += (
            DocumentAssetValidator.validate(
                key="standard.logo",
                kind="IMAGE",
                content=logo,
                workspace_id=workspace.pk,
            ),
        )
    for asset in assets:
        ext = {"image/jpeg": "jpg", "image/png": "png", "application/pdf": "pdf"}[
            asset.mime_type
        ]
        LoanDocumentLayoutService.add_asset(
            revision=revision,
            key=asset.key,
            kind=asset.kind,
            filename=asset.key + "." + ext,
            content=asset.content,
            actor=actor,
        )
    return revision
