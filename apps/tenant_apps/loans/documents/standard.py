"""Fixed v1 printing contract over workspace-bound precision ticket evidence."""

from hashlib import sha256
import io

from django.conf import settings
from PIL import Image

from .assets import DocumentAssetError, DocumentAssetValidator
from .display import display_date, display_money
from .layouts import DocumentLayoutValidator
from .standard_faces import HERE, Ticket, front, reverse, stationery

PAPERS = (
    ("EXACT_A4_SIDE_BY_SIDE_DUPLEX", "Blank A4 · both sides"),
    ("EXACT_A4_SIDE_BY_SIDE", "A4 with backs already printed · fronts only"),
    ("EXACT_A5_BOTH_SIMPLEX", "Separate A5 · fronts only"),
    ("EXACT_A5_BOTH_DUPLEX", "Separate blank A5 · both sides"),
)
SURFACES = ("original_front", "duplicate_front", "original_back", "duplicate_back")
# Fixed frames also declare the sources needed by the existing projection service.
FRAMES = {
    "workspace.name": (11, 23, 127, 8),
    "license.number": (97, 16, 40, 5),
    "loan.number": (100, 52, 36, 6),
    "loan.date": (100, 58, 36, 6),
    "borrower.name": (40, 53, 59, 7),
    "borrower.address": (40, 60, 59, 22),
    "collateral.description_lines": (12, 92, 96, 30),
    "collateral.net_weight_by_metal": (26, 131, 67, 6),
    "collateral.approved_appraisal_total": (110, 131, 27, 6),
    "loan.principal": (27, 140, 25, 6),
    "loan.principal_words": (72, 140, 65, 6),
    "loan.tenure": (65, 148, 25, 4),
    "loan.monthly_interest_rate": (92, 148, 45, 4),
    "borrower.photo": (12.1, 53, 25, 25),
    "collateral.first_approved_photo": (110, 104, 20, 20),
}


def practice_enabled():
    return getattr(settings, "STANDARD_TICKET_PRACTICE", False)


def require_practice():
    if not practice_enabled():
        raise ValueError(
            "Standard tickets are sample-only until wording is approved. Keep your current ticket."
        )


def frames():
    for binding, (x, y, w, h) in FRAMES.items():
        photo = binding.endswith("photo")
        yield dict(
            type="image" if photo else "field",
            binding=binding,
            x_mm=x,
            y_mm=y,
            width_mm=w,
            height_mm=h,
            optional_photo=photo,
        )


def generate_faces(workspace_id, shop, metadata):
    assets = []
    backgrounds = {}
    for key in SURFACES:
        duplicate = key.startswith("duplicate")
        data = (
            stationery(shop, duplicate)
            if key.endswith("front")
            else reverse(duplicate, practice=True)
        )
        name = "standard.v1." + key
        assets.append(
            DocumentAssetValidator.validate(
                key=name, kind="BACKGROUND", content=data, workspace_id=workspace_id
            )
        )
        backgrounds[key] = name
    signatures = {
        scope: dict(source="BACKGROUND", asset_key=a.key, sha256=a.sha256)
        for scope, a in zip(("ORIGINAL", "DUPLICATE"), assets)
    }
    layout = DocumentLayoutValidator.load(
        dict(
            schema_version=4,
            document_type="loan_ticket",
            name="Rokkad Standard",
            page_size="A5",
            layout_mode="ABSOLUTE_OVERLAY",
            blocks=list(frames()),
            surfaces={"backgrounds": backgrounds},
            signature_areas=signatures,
            standard={**metadata, "faces": {a.key: a.sha256 for a in assets}},
        )
    )
    return layout, tuple(assets)


def validate_standard(layout):
    spec = layout.standard
    if (
        not isinstance(spec, dict)
        or set(spec)
        != {"version", "identity", "licence", "regional", "branding", "faces"}
        or spec["version"] != 1
    ):
        raise ValueError("Unsupported Standard ticket. Prepare a fresh preview.")
    if (
        spec["branding"] not in ("none", "business", "ticket")
        or not isinstance(spec["regional"], str)
        or len(spec["regional"]) > 255
    ):
        raise ValueError("Invalid Standard branding.")
    keys = {"standard.v1." + k for k in SURFACES}
    if (
        not isinstance(spec["faces"], dict)
        or set(spec["faces"]) != keys
        or not all(
            isinstance(v, str)
            and len(v) == 64
            and all(c in "0123456789abcdef" for c in v)
            for v in (spec["identity"], spec["licence"], *spec["faces"].values())
        )
    ):
        raise ValueError("Incomplete Standard ticket evidence.")
    if (
        layout.page_size != "A5"
        or not layout.surfaces
        or dict(layout.surfaces.backgrounds)
        != {k: "standard.v1." + k for k in SURFACES}
        or len(layout.signature_areas) != 2
        or layout.back_blocks
        or layout.background_asset_key
        or not layout.require_interest_rate
        or layout.business_name_preprinted
        or layout.blocks
        != DocumentLayoutValidator._blocks(
            list(frames()), "loan_ticket", 4, layout_mode="ABSOLUTE_OVERLAY"
        )
    ):
        raise ValueError(
            "Standard placement is fixed. Use custom artwork for editable positions."
        )


def photo(payload, assets, binding, side, preview):
    media = next((m for m in payload.media if m.binding == binding), None)
    if media is None:
        raise DocumentAssetError("Missing ticket photo evidence.")
    if preview and media.status == "SAMPLE":
        return (
            HERE / ("customer.jpg" if binding == "borrower.photo" else "bangles.jpg")
        ).read_bytes()
    if media.status == "ABSENT" or (preview and media.status.startswith("SAMPLE")):
        return b""
    asset = assets.get(media.asset_key)
    if (
        media.status != "AVAILABLE"
        or not asset
        or asset.kind != "IMAGE"
        or sha256(asset.content).hexdigest() != asset.sha256
    ):
        raise DocumentAssetError(
            "Photo unavailable. Check the saved photograph and retry printing."
        )
    with Image.open(io.BytesIO(asset.content)) as image:
        image.thumbnail((side, side), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.convert("RGB").save(out, "PNG", compress_level=1)
        return out.getvalue()


def verify_faces(layout, assets):
    for key, digest in layout.standard["faces"].items():
        asset = assets.get(key)
        if (
            not asset
            or asset.kind != "BACKGROUND"
            or asset.sha256 != digest
            or sha256(asset.content).hexdigest() != digest
        ):
            raise DocumentAssetError(
                "The stored Standard stationery has changed. Review printing before retrying."
            )


def render_faces(payload, layout, fields, assets, profile, preview):
    if not preview:
        require_practice()
    verify_faces(layout, assets)

    def value(key):
        return str(fields[key].value or "").strip()

    def money(key):
        v = value(key)
        return (
            v
            if v == "Unknown"
            else "₹ "
            + display_money(v.removeprefix("INR ").replace(",", ""), grouping=True)
        )

    sample = value("loan.source_id") == "PawnLoan:0"
    if not preview and sample:
        raise ValueError("Sample data cannot be issued.")
    contact = "\n".join(
        filter(
            None,
            (
                value("borrower.relationship"),
                value("borrower.address"),
                value("borrower.phone"),
            ),
        )
    )
    if sample:
        contact = value("borrower.address")
    ticket = Ticket(
        number=value("loan.number"),
        date=display_date(value("loan.date")),
        customer=value("borrower.name"),
        contact=contact,
        items=value("collateral.description_lines"),
        weight=value("collateral.net_weight_by_metal"),
        appraisal=money("collateral.approved_appraisal_total"),
        amount=money("loan.principal"),
        words=value("loan.principal_words"),
        months=value("loan.tenure").removesuffix(" (sample only)"),
        rate=value("loan.monthly_interest_rate").removesuffix(" (sample only)")
        + " per month",
        portrait=photo(payload, assets, "borrower.photo", 443, preview),
        collateral=photo(
            payload, assets, "collateral.first_approved_photo", 355, preview
        ),
        notice=("PREVIEW" if preview else "PRACTICE")
        + "   /   NOT FOR ISSUE   /   "
        + value("loan.number"),
    )
    result = {}
    for surface in profile.included_surfaces:
        art = assets[layout.surface_background(surface)].content
        result[surface] = front(art, ticket) if surface.endswith("FRONT") else art
    return result
