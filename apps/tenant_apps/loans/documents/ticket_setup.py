"""Small print-setup presets and fictional data; never read business records."""

from dataclasses import replace

from .layouts import DocumentLayoutValidator, starter_layout
from .payloads import (
    DocumentField,
    DocumentMedia,
    DocumentPayload,
    DocumentSection,
    PawnLoanDocumentProjectionBuilder,
    TICKET_FIELD_KEYS,
    TICKET_MEDIA_KEYS,
)
from .print_profiles import PrintProfileValidator, built_in_print_profile

TICKET_WORKFLOWS = (
    ("ready_made", "Use Rokkad's ready-made ticket"),
    ("own_form", "Print my own form on blank paper — like JCL"),
    ("preprinted", "Fill my preprinted stationery — like JSK"),
)

TICKET_READY_MADE_DESIGNS = (
    ("compact_a5", "Compact A5 — editable ticket"),
    ("classic_a4", "Classic A4 — original built-in ticket"),
)

TICKET_SAMPLE_CASES = (
    ("standard", "Standard fictional ticket"),
    ("long", "Long name and three collateral items"),
    ("address", "Long customer address and contact block"),
    ("amount", "Large amount and amount in words"),
    ("tamil", "Tamil customer and collateral text"),
    ("missing_photo", "Absent-photo example (preview placeholder)"),
    ("dense", "Five collateral items (may reveal overflow)"),
)

TICKET_PAPER_PRESETS = (
    ("A4_SIDE_BY_SIDE", "A4 landscape — Original + Duplicate on one sheet"),
    ("A5_BOTH_SIMPLEX", "A5 portrait — Original + Duplicate on two sheets"),
)
TICKET_PREPRINTED_PRESETS = (
    ("PREPRINTED_A5_BOTH_SIMPLEX", "Preprinted A5 — Original then Duplicate"),
    ("PREPRINTED_A4_SIDE_BY_SIDE", "Preprinted A4 landscape — Original + Duplicate"),
)
TICKET_EXACT_PRESETS = (
    ("EXACT_A4_SIDE_BY_SIDE", "Plain A4 landscape — actual size, Original + Duplicate"),
    ("EXACT_A5_BOTH_SIMPLEX", "Plain A5 — actual size, Original then Duplicate"),
)


def ticket_paper_preset(key):
    from .standard import PAPERS

    if key in dict(TICKET_EXACT_PRESETS + PAPERS):
        definition = built_in_print_profile(key.removeprefix("EXACT_")).canonical_dict()
        definition.update(
            name=dict(PAPERS + TICKET_EXACT_PRESETS)[key], scaling_policy="ACTUAL_SIZE"
        )
        return PrintProfileValidator.load(definition)
    if key in dict(TICKET_PREPRINTED_PRESETS):
        definition = built_in_print_profile(
            key.removeprefix("PREPRINTED_")
        ).canonical_dict()
        definition.update(
            schema_version=2,
            name=dict(TICKET_PREPRINTED_PRESETS)[key],
            stock_mode="PREPRINTED",
            scaling_policy="ACTUAL_SIZE",
        )
        return PrintProfileValidator.load(definition)
    if key not in dict(TICKET_PAPER_PRESETS):
        raise ValueError("Choose an available paper preset.")
    return built_in_print_profile(key)


def setup_ticket_layout():
    """Reuse the customer-facing v4 contract, including internal issue evidence."""
    definition = starter_layout(
        "loan_ticket", schema_version=4, layout_mode="ABSOLUTE_OVERLAY"
    ).canonical_dict()
    definition.update(name="Ready-made loan ticket", page_size="A5")
    geometry = {
        "title": (8, 10, 132, 12, 14),
        "workspace.name": (8, 25, 132, 10, 11),
        "license.display": (8, 37, 132, 9, 8),
        "loan.number": (8, 49, 64, 11, 10),
        "loan.date": (76, 49, 64, 11, 10),
        "borrower.display": (8, 63, 132, 12, 10),
        "loan.principal": (8, 78, 64, 12, 10),
        "loan.monthly_interest_rate": (76, 78, 64, 12, 9),
        "loan.tenure": (8, 93, 132, 10, 9),
        "collateral.items": (8, 108, 132, 47, 8),
        "signature": (8, 163, 132, 22, 9),
        "document.generated_at": (8, 191, 132, 9, 8),
    }
    for block in definition["blocks"]:
        x, y, width, height, font = geometry[block.get("binding") or block["type"]]
        block.update(
            x_mm=x, y_mm=y, width_mm=width, height_mm=height, font_size_pt=font
        )
    for copy in ("ORIGINAL", "DUPLICATE"):
        definition["blocks"].append(
            {
                "type": "title",
                "text": copy,
                "copy_scope": copy,
                "x_mm": 8,
                "y_mm": 2,
                "width_mm": 132,
                "height_mm": 6,
                "font_size_pt": 9,
                "overflow_policy": "SHRINK",
            }
        )
    signature = next(
        block for block in definition["blocks"] if block["type"] == "signature"
    )
    signature.update(text="Borrower / customer", width_mm=62)
    definition["blocks"].append(
        {**signature, "x_mm": 78, "text": "Authorized pawnbroker"}
    )
    return DocumentLayoutValidator.load(definition)


def custom_ticket_layout():
    """Neutral starting positions for a client's artwork, never another client's form."""
    definition = setup_ticket_layout().canonical_dict()
    definition["name"] = "Custom loan ticket starter"
    positions = {
        "borrower.display": (8, 62, 98, 20),
        "loan.principal": (8, 86, 64, 10),
        "loan.monthly_interest_rate": (76, 86, 64, 10),
        "loan.tenure": (8, 99, 132, 9),
        "collateral.items": (8, 112, 132, 35),
    }
    for block in definition["blocks"]:
        if block.get("binding") in positions:
            x, y, width, height = positions[block["binding"]]
            block.update(x_mm=x, y_mm=y, width_mm=width, height_mm=height)
        elif block["type"] == "signature":
            block.update(y_mm=179, height_mm=12)
    for binding, x, y in (
        ("borrower.photo", 114, 55),
        ("collateral.first_approved_photo", 114, 150),
    ):
        definition["blocks"].append(
            {
                "type": "image",
                "binding": binding,
                "x_mm": x,
                "y_mm": y,
                "width_mm": 24,
                "height_mm": 24,
            }
        )
    definition["blocks"].extend(
        [
            {
                "type": "qr",
                "binding": "loan.number",
                "x_mm": 8,
                "y_mm": 151,
                "width_mm": 20,
                "height_mm": 20,
            },
            {
                "type": "field",
                "binding": "loan.principal_words",
                "x_mm": 32,
                "y_mm": 151,
                "width_mm": 78,
                "height_mm": 22,
                "font_size_pt": 8,
                "overflow_policy": "SHRINK",
            },
        ]
    )
    return DocumentLayoutValidator.load(definition)


def sample_ticket_payload(*, workspace_id, case="standard"):
    """The Workspace ID binds assets only; every displayed value is fictional."""
    if case not in dict(TICKET_SAMPLE_CASES):
        raise ValueError("Choose an available fictional sample case.")
    registry = {**PawnLoanDocumentProjectionBuilder.FIELD_KEYS, **TICKET_FIELD_KEYS}
    values = {
        "workspace.name": "Sample Pawnbroker (fictional)",
        "workspace.source_id": f"Workspace:{workspace_id}",
        "license.display": "Sample licence - not valid",
        "license.source_id": "LoanLicense:0",
        "license.number": "SAMPLE-LICENCE",
        "license.business_name": "Sample Pawnbroker (fictional)",
        "license.business_address": "Sample address - not a real business",
        "license.proprietor_name": "Sample proprietor",
        "loan.source_id": "PawnLoan:0",
        "loan.number": "SAMPLE-00001",
        "loan.date": "2026-01-01",
        "loan.principal": "10000.00",
        "loan.principal_words": "Ten thousand rupees only",
        "loan.monthly_interest_rate": "2% (sample only)",
        "loan.tenure": "3 months (sample only)",
        "borrower.display": "Sample customer (fictional)",
        "borrower.name": "Sample customer (fictional)",
        "borrower.source_id": "Party:0",
        "borrower.address": "Sample address",
        "borrower.contact_block": "Sample customer (fictional)\nSample address",
        "approval.source_id": "PawnLoanApprovalSnapshot:0",
        "approval.fingerprint": "fictional-sample-not-approval-evidence",
        "document.generated_at": "01/01/2026 - fictional sample",
        "collateral.description_lines": "1. Sample gold chain",
        "collateral.net_weight_by_metal": "Gold: 5 g",
        "collateral.approved_appraisal_total": "20000.00",
        "loan.summary_label": "SAMPLE-00001 | 01/01/2026 | 10000.00 | 5 g\nSample customer | Sample gold chain",
    }
    rows = (("0", "Sample gold chain", "Gold", "5 g", "22K", "20000.00"),)
    if case == "long":
        values.update(
            {
                "borrower.display": "Sample customer with a deliberately long name for printing checks (fictional)",
                "borrower.contact_block": "Sample customer with a deliberately long name (fictional)\nSample relationship\nLong sample address, building and street, district and postcode\nPhone: sample only",
                "collateral.description_lines": "\n".join(
                    f"{i}. Sample gold chain with a long description, clasp and decorative links"
                    for i in range(1, 4)
                ),
                "collateral.net_weight_by_metal": "Gold: 15 g",
                "collateral.approved_appraisal_total": "60000.00",
                "loan.summary_label": "SAMPLE-00001 | 01/01/2026 | 10000.00 | 15 g\nLong fictional customer and collateral summary for wrapping checks",
            }
        )
        rows = tuple(
            (
                str(i),
                f"Sample gold chain {i} with decorative links and clasp",
                "Gold",
                "5 g",
                "22K",
                "20000.00",
            )
            for i in range(1, 4)
        )
    if case == "address":
        values.update(
            {
                "borrower.address": "Flat 12, Sample Building, Long Fictional Street, Sample District, Sample State 600001",
                "borrower.contact_block": "Sample customer (fictional)\nRelationship: Sample parent\nFlat 12, Sample Building, Long Fictional Street\nSample District, Sample State 600001\nPhone: fictional only",
            }
        )
    if case == "amount":
        values.update(
            {
                "loan.principal": "9876543.21",
                "loan.principal_words": "Ninety eight lakh seventy six thousand five hundred forty three rupees and twenty one paise only",
                "loan.summary_label": "SAMPLE-00001 | 9876543.21 | fictional large-amount check",
            }
        )
    if case == "tamil":
        values.update(
            {
                "borrower.display": "மாதிரி வாடிக்கையாளர்",
                "borrower.name": "மாதிரி வாடிக்கையாளர்",
                "borrower.contact_block": "மாதிரி வாடிக்கையாளர்\nமாதிரி முகவரி",
                "collateral.description_lines": "மாதிரி தங்க வளையல்கள்",
                "loan.summary_label": "SAMPLE-00001 | மாதிரி வாடிக்கையாளர்",
            }
        )
        rows = (("0", "மாதிரி தங்க வளையல்கள்", "Gold", "5 g", "22K", "20000.00"),)
    if case == "dense":
        rows = tuple(
            (
                str(i),
                f"Sample chain {i} with decorative links and clasp",
                "Gold",
                "5 g",
                "22K",
                "20000.00",
            )
            for i in range(1, 6)
        )
        values.update(
            {
                "collateral.description_lines": "\n".join(
                    f"{i}. Sample chain with decorative links and clasp"
                    for i in range(1, 6)
                ),
                "collateral.net_weight_by_metal": "Gold: 25 g",
                "collateral.approved_appraisal_total": "100000.00",
            }
        )
    labels = {key: label for label, key in registry.items()}
    return DocumentPayload(
        schema_version=1,
        document_type="loan_ticket",
        title="FICTIONAL SAMPLE - Pawn Loan Ticket",
        file_name="loan-ticket-fictional-sample.pdf",
        verification_id="SAMPLE ONLY - NOT AN OFFICIAL DOCUMENT",
        fields=tuple(
            DocumentField(key, labels.get(key, key), values.get(key, "Sample only"))
            for key in sorted(set(labels) | set(values))
        ),
        sections=(
            DocumentSection(
                "collateral.items",
                "Sample collateral (fictional)",
                (
                    (
                        "Item ID",
                        "Description",
                        "Metal",
                        "Net weight",
                        "Purity",
                        "Appraisal",
                    ),
                    *rows,
                ),
            ),
        ),
        # SAMPLE is deliberately never AVAILABLE/optional: only preview may render it.
        media=tuple(
            DocumentMedia(
                binding, "", "SAMPLE ABSENT" if case == "missing_photo" else "SAMPLE"
            )
            for binding in TICKET_MEDIA_KEYS.values()
        ),
    )


def classic_ticket_sample_payload(*, workspace_id, case="standard"):
    """Match the native built-in ticket's field order using fictional facts only."""
    if case == "tamil":
        raise ValueError(
            "The Classic A4 built-in uses its original fonts. Choose Compact A5 to test the Tamil sample."
        )
    payload = sample_ticket_payload(workspace_id=workspace_id, case=case)
    values = {field.key: field.value for field in payload.fields}
    labels = (
        "Workspace",
        "Workspace source ID",
        "Regulatory license",
        "License source ID",
        "License authority",
        "License validity",
        "Document",
        "Loan source ID",
        "Approval source ID",
        "Approval version",
        "Official loan number",
        "Loan date",
        "Lifecycle state",
        "Principal",
        "Monthly interest rate",
        "Tenure",
        "Borrower",
        "Borrower source ID",
        "Approval fingerprint",
    )
    values.update(
        {
            "workspace.source_id": "Workspace:0 (fictional)",
            "license.authority": "Sample authority - not valid",
            "license.validity": "2026-01-01 to 2026-12-31 (fictional)",
            "document.name": "Pawn loan ticket (fictional)",
            "approval.version": "1 (fictional)",
            "loan.lifecycle_state": "Approved (fictional)",
        }
    )
    section = payload.sections[0]
    return replace(
        payload,
        title="Pawn Loan Ticket",
        file_name="classic-a4-fictional-ticket.pdf",
        fields=tuple(
            DocumentField(
                PawnLoanDocumentProjectionBuilder.FIELD_KEYS[label],
                label,
                values[PawnLoanDocumentProjectionBuilder.FIELD_KEYS[label]],
            )
            for label in labels
        ),
        sections=(
            DocumentSection(
                section.key,
                "Collateral",
                tuple(
                    tuple(row) + ("Custody" if index == 0 else "Sample only",)
                    for index, row in enumerate(section.rows)
                ),
            ),
        ),
        media=(),
    )
