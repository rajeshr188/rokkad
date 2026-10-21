"""Versioned, neutral examples of the supported form-printing workflows.

These recipes contain no Workspace/customer exports or stationery declarations.
Their artwork is generated from generic labels, not retained client forms.
"""

import io
from dataclasses import dataclass

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from .assets import DocumentAssetValidator
from .layouts import DocumentLayoutValidator
from .ticket_setup import custom_ticket_layout, ticket_paper_preset


@dataclass(frozen=True)
class TicketStarter:
    key: str
    name: str
    workflow: str
    preset: str
    description: str
    paper: str
    version: int = 1


TICKET_STARTERS = (
    TicketStarter(
        "plain_form_v1",
        "Blank-paper form - JCL-style",
        "own_form",
        "EXACT_A4_SIDE_BY_SIDE",
        "A complete neutral form with positioned values, photos, loan-number QR and two signing spaces. Form artwork and values print together.",
        "One A4 landscape sheet, Original left and Duplicate right; one-sided at 100%.",
    ),
    TicketStarter(
        "stationery_v1",
        "Preprinted stationery - JSK-style",
        "preprinted",
        "PREPRINTED_A5_BOTH_SIMPLEX",
        "A neutral stationery guide with positioned values and a Duplicate loan summary. Guides appear in Design preview; Print preview contains values and editable signing spaces.",
        "Two A5 portrait sheets, Original then Duplicate; one-sided at 100%.",
    ),
)


def ticket_starter(key):
    for starter in TICKET_STARTERS:
        if starter.key == key:
            return starter
    raise ValueError("Choose an available ticket example.")


def starter_artwork(starter, copy):
    """One A5 front per asset; no embedded financial values or business branding."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=(148 * mm, 210 * mm), invariant=1)
    pdf.setTitle(f"Neutral ticket form v{starter.version} - {copy}")
    pdf.setAuthor("Rokkad")
    pdf.setStrokeColorRGB(0.65, 0.69, 0.73)
    pdf.setLineWidth(0.4)
    pdf.roundRect(6 * mm, 6 * mm, 136 * mm, 198 * mm, 2 * mm)

    def label(text, x, y):
        pdf.setFillColorRGB(0.28, 0.32, 0.36)
        pdf.setFont("Helvetica", 7)
        pdf.drawString(x * mm, (210 - y) * mm, text)

    for text, x, y in (
        ("Ticket number", 8, 40),
        ("Agreement date", 76, 40),
        ("Customer / relationship / address / contact", 8, 55),
        ("Principal", 8, 86),
        ("Tenure", 76, 86),
        (
            (
                "Loan summary"
                if starter.workflow == "preprinted" and copy == "DUPLICATE"
                else "Amount in words"
            ),
            8,
            101,
        ),
        ("Pledged items", 8, 122),
        ("Loan-number QR", 8, 194),
    ):
        label(text, x, y)
    pdf.line(8 * mm, (210 - 118) * mm, 140 * mm, (210 - 118) * mm)
    pdf.save()
    return buffer.getvalue()


def ticket_starter_definition(key):
    starter = ticket_starter(key)
    definition = custom_ticket_layout().canonical_dict()
    definition.update(name=starter.name, require_interest_rate=False)
    positions = {
        "workspace.name": (8, 20, 132, 8),
        "license.display": (8, 29, 132, 8),
        "loan.number": (8, 43, 64, 9),
        "loan.date": (76, 43, 64, 9),
        "borrower.display": (8, 58, 98, 24),
        "loan.principal": (8, 89, 64, 9),
        "loan.tenure": (76, 89, 64, 9),
        "loan.principal_words": (8, 104, 132, 13),
        "collateral.items": (8, 126, 132, 37),
        "borrower.photo": (114, 57, 24, 24),
        "collateral.first_approved_photo": (114, 168, 24, 24),
        "document.generated_at": (8, 198, 132, 5),
    }
    definition["blocks"] = [
        block
        for block in definition["blocks"]
        if block.get("binding") != "loan.monthly_interest_rate"
    ]
    for block in definition["blocks"]:
        binding = block.get("binding")
        if binding in positions:
            x, y, width, height = positions[binding]
            block.update(x_mm=x, y_mm=y, width_mm=width, height_mm=height)
        if block["type"] == "field":
            block.update(show_label=False, font_size_pt=9)
        if binding == "borrower.display":
            block["binding"] = "borrower.contact_block"
        if block["type"] == "table":
            block["font_size_pt"] = 7
        elif block["type"] == "signature":
            block.update(
                x_mm=34 if block["text"] == "Borrower / customer" else 74,
                y_mm=174,
                width_mm=36,
                height_mm=18,
                font_size_pt=7,
            )
        elif block["type"] == "qr":
            block.update(x_mm=8, y_mm=168, width_mm=20, height_mm=20)
        elif block["type"] == "title":
            is_copy = block.get("copy_scope") in {"ORIGINAL", "DUPLICATE"}
            block.update(y_mm=3 if is_copy else 10, height_mm=6)
            if not is_copy:
                block.update(text="LOAN TICKET", font_size_pt=12)
    if starter.workflow == "preprinted":
        words = next(
            block
            for block in definition["blocks"]
            if block.get("binding") == "loan.principal_words"
        )
        words["copy_scope"] = "ORIGINAL"
        definition["blocks"].append(
            {**words, "binding": "loan.summary_label", "copy_scope": "DUPLICATE"}
        )
    definition["surfaces"] = {
        "backgrounds": {
            "original_front": "starter.original",
            "duplicate_front": "starter.duplicate",
        }
    }
    return DocumentLayoutValidator.load(definition)


def ticket_starter_components(key, *, workspace_id):
    """Bind neutral binaries to the destination boundary without reading its rows."""
    starter = ticket_starter(key)
    assets = tuple(
        DocumentAssetValidator.validate(
            key=f"starter.{copy.lower()}",
            kind="BACKGROUND",
            content=starter_artwork(starter, copy),
            workspace_id=workspace_id,
        )
        for copy in ("ORIGINAL", "DUPLICATE")
    )
    return ticket_starter_definition(key), ticket_paper_preset(starter.preset), assets
