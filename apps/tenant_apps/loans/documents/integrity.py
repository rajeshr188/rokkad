"""Read-only integrity diagnostics for configurable document evidence."""

import hashlib
from dataclasses import dataclass

from apps.tenant_apps.loans.documents.layouts import DocumentLayoutValidator
from apps.tenant_apps.loans.documents.print_profiles import (
    PrintProfileValidator,
    built_in_print_profile,
)
from apps.tenant_apps.loans.documents.renderers import ConfigurableDocumentRenderer
from apps.tenant_apps.loans.models import (
    LoanDocumentAsset,
    LoanDocumentIssue,
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfileAssignment,
    LoanDocumentPrintProfileRevision,
    LoanSeries,
    current_tenant_workspace_id,
)


@dataclass(frozen=True)
class DocumentIntegrityFinding:
    category: str
    object_type: str
    object_id: int
    message: str


def get_document_integrity_findings():
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise ValueError("Document integrity checks require an active tenant schema.")
    findings = []
    revisions = LoanDocumentLayoutRevision.objects.filter(
        layout__workspace_id=workspace_id
    ).select_related("layout")
    for revision in revisions:
        try:
            parsed = DocumentLayoutValidator.load(revision.definition)
        except ValueError as exc:
            findings.append(
                DocumentIntegrityFinding(
                    "LAYOUT_INVALID", "revision", revision.pk, str(exc)
                )
            )
        else:
            try:
                parsed.validate_signature_backgrounds(
                    {asset.key: asset for asset in revision.assets.all()}
                )
            except ValueError as exc:
                findings.append(
                    DocumentIntegrityFinding(
                        "SIGNATURE_BACKGROUND", "revision", revision.pk, str(exc)
                    )
                )
            if revision.content_hash != parsed.content_hash:
                findings.append(
                    DocumentIntegrityFinding(
                        "LAYOUT_HASH",
                        "revision",
                        revision.pk,
                        "Stored layout hash does not match its canonical definition.",
                    )
                )
            if parsed.document_type != revision.layout.document_type:
                findings.append(
                    DocumentIntegrityFinding(
                        "LAYOUT_SCOPE",
                        "revision",
                        revision.pk,
                        "Revision document type differs from its layout.",
                    )
                )
    for asset in LoanDocumentAsset.objects.filter(
        workspace_id=workspace_id
    ).select_related("revision__layout"):
        if asset.revision.layout.workspace_id != asset.workspace_id:
            findings.append(
                DocumentIntegrityFinding(
                    "ASSET_SCOPE",
                    "asset",
                    asset.pk,
                    "Asset workspace differs from its revision.",
                )
            )
            continue
        try:
            asset.file.open("rb")
            content = asset.file.read()
            asset.file.close()
        except Exception:
            findings.append(
                DocumentIntegrityFinding(
                    "ASSET_MISSING",
                    "asset",
                    asset.pk,
                    "Asset file is missing or unreadable.",
                )
            )
        else:
            if hashlib.sha256(content).hexdigest() != asset.sha256:
                findings.append(
                    DocumentIntegrityFinding(
                        "ASSET_HASH",
                        "asset",
                        asset.pk,
                        "Asset bytes do not match the stored hash.",
                    )
                )
    profile_revisions = LoanDocumentPrintProfileRevision.objects.filter(
        profile__workspace_id=workspace_id
    ).select_related("profile")
    for revision in profile_revisions:
        try:
            profile = PrintProfileValidator.load(revision.definition)
        except ValueError as exc:
            findings.append(
                DocumentIntegrityFinding(
                    "PRINT_PROFILE_INVALID",
                    "print_profile_revision",
                    revision.pk,
                    str(exc),
                )
            )
        else:
            if revision.content_hash != profile.content_hash:
                findings.append(
                    DocumentIntegrityFinding(
                        "PRINT_PROFILE_HASH",
                        "print_profile_revision",
                        revision.pk,
                        "Stored print profile hash does not match its canonical definition.",
                    )
                )
            if profile.document_type != revision.profile.document_type:
                findings.append(
                    DocumentIntegrityFinding(
                        "PRINT_PROFILE_SCOPE",
                        "print_profile_revision",
                        revision.pk,
                        "Print profile revision document type differs from its profile.",
                    )
                )
    profile_assignments = LoanDocumentPrintProfileAssignment.objects.filter(
        workspace_id=workspace_id,
        is_active=True,
    ).select_related("revision__profile", "series__license")
    for assignment in profile_assignments:
        if (
            assignment.revision.state
            != LoanDocumentPrintProfileRevision.State.PUBLISHED
            or assignment.revision.profile.workspace_id != workspace_id
            or assignment.revision.profile.document_type != assignment.document_type
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "PRINT_PROFILE_ASSIGNMENT",
                    "print_profile_assignment",
                    assignment.pk,
                    "Active print profile assignment has an invalid state or scope.",
                )
            )
            continue
        try:
            profile = PrintProfileValidator.load(assignment.revision.definition)
        except ValueError:
            continue
        if assignment.document_type == "loan_ticket" and not {
            "ORIGINAL_FRONT",
            "DUPLICATE_FRONT",
        }.issubset(profile.included_surfaces):
            findings.append(
                DocumentIntegrityFinding(
                    "PILOT_PRINT_PROFILE_COPY_BUNDLE",
                    "print_profile_assignment",
                    assignment.pk,
                    "The active pilot print profile must include Original and Duplicate fronts.",
                )
            )
    layout_assignments = LoanDocumentLayoutAssignment.objects.filter(
        workspace_id=workspace_id,
        document_type="loan_ticket",
        is_active=True,
        revision__state=LoanDocumentLayoutRevision.State.PUBLISHED,
    ).select_related("revision__layout", "license", "series__license")
    profile_assignment_list = tuple(profile_assignments)
    layout_assignment_list = tuple(layout_assignments)
    for series in LoanSeries.objects.filter(
        license__workspace_id=workspace_id
    ).select_related("license"):
        layout_assignment = _resolve_layout_assignment(layout_assignment_list, series)
        if layout_assignment is None:
            continue
        profile_assignment = _resolve_profile_assignment(
            profile_assignment_list, series
        )
        try:
            layout = DocumentLayoutValidator.load(layout_assignment.revision.definition)
            profile = (
                PrintProfileValidator.load(profile_assignment.revision.definition)
                if profile_assignment
                else built_in_print_profile()
            )
            ConfigurableDocumentRenderer.assert_print_profile_compatible(
                layout, profile
            )
        except ValueError as exc:
            findings.append(
                DocumentIntegrityFinding(
                    "PRINT_PROFILE_LAYOUT_PAIR",
                    "series",
                    series.pk,
                    f"Resolved loan-ticket layout/profile pair is incompatible: {exc}",
                )
            )
    for issue in LoanDocumentIssue.objects.filter(
        workspace_id=workspace_id
    ).select_related(
        "revision__layout", "prior_issue", "print_profile_revision__profile"
    ):
        if (
            issue.revision_id
            and issue.revision.layout.workspace_id != issue.workspace_id
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "ISSUE_SCOPE",
                    "issue",
                    issue.pk,
                    "Issue revision belongs to another workspace.",
                )
            )
        if (
            issue.prior_issue_id
            and issue.prior_issue.workspace_id != issue.workspace_id
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "ISSUE_LINEAGE",
                    "issue",
                    issue.pk,
                    "Prior issue belongs to another workspace.",
                )
            )
        profile_values = (
            issue.print_profile_name,
            issue.print_profile_version,
            issue.print_profile_hash,
            issue.print_profile_source_scope,
        )
        if any(value not in (None, "") for value in profile_values) and not all(
            value not in (None, "") for value in profile_values
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "ISSUE_PRINT_PROFILE",
                    "issue",
                    issue.pk,
                    "Issue print profile evidence is incomplete.",
                )
            )
        if issue.print_profile_revision_id:
            revision = issue.print_profile_revision
            if (
                revision.profile.workspace_id != issue.workspace_id
                or revision.profile.document_type != issue.document_type
                or revision.content_hash != issue.print_profile_hash
                or revision.version != issue.print_profile_version
                or revision.profile.name != issue.print_profile_name
            ):
                findings.append(
                    DocumentIntegrityFinding(
                        "ISSUE_PRINT_PROFILE",
                        "issue",
                        issue.pk,
                        "Issue print profile evidence differs from its immutable revision.",
                    )
                )
        try:
            issue.artifact.open("rb")
            content = issue.artifact.read()
            issue.artifact.close()
        except Exception:
            findings.append(
                DocumentIntegrityFinding(
                    "ISSUE_MISSING",
                    "issue",
                    issue.pk,
                    "Issued PDF artifact is missing or unreadable.",
                )
            )
        else:
            if hashlib.sha256(content).hexdigest() != issue.pdf_hash:
                findings.append(
                    DocumentIntegrityFinding(
                        "ISSUE_HASH",
                        "issue",
                        issue.pk,
                        "Issued PDF bytes do not match the immutable hash.",
                    )
                )
    assignments = LoanDocumentLayoutAssignment.objects.filter(
        workspace_id=workspace_id,
        document_type__in=("loan_ticket", "release_memo"),
        is_active=True,
        revision__state=LoanDocumentLayoutRevision.State.PUBLISHED,
    ).select_related("revision", "revision__layout")
    for assignment in assignments:
        try:
            layout = DocumentLayoutValidator.load(assignment.revision.definition)
        except ValueError:
            continue
        if (
            assignment.document_type == "loan_ticket"
            and not _includes_original_and_duplicate(layout)
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "PILOT_TICKET_COPY_BUNDLE",
                    "assignment",
                    assignment.pk,
                    "The active pilot loan-ticket layout must provide both Original and Duplicate logical fronts. Legacy layouts require a BOTH/side-by-side preset or Original/Duplicate copy mode.",
                )
            )
        if (
            assignment.document_type == "loan_ticket"
            and not _includes_required_ticket_signatures(layout)
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "PILOT_TICKET_SIGNATURES",
                    "assignment",
                    assignment.pk,
                    "The active pilot loan-ticket layout must provide borrower/customer and authorized staff signature labels on both Original and Duplicate fronts.",
                )
            )
        if (
            assignment.document_type == "release_memo"
            and not _includes_required_ticket_signatures(layout)
        ):
            findings.append(
                DocumentIntegrityFinding(
                    "PILOT_RELEASE_SIGNATURES",
                    "assignment",
                    assignment.pk,
                    "The active pilot release memo layout must provide borrower/customer and authorized staff signature labels.",
                )
            )
    return tuple(findings)


def _includes_original_and_duplicate(layout):
    if layout.schema_version >= 3:
        # Schema-v3 layouts define both logical fronts; the independently
        # resolved pilot print profile owns the physical copy bundle.
        return True
    if layout.sheet is not None:
        return layout.sheet.composition in {
            "A5_BOTH_SIMPLEX",
            "A5_BOTH_DUPLEX",
            "A4_SIDE_BY_SIDE",
            "A4_SIDE_BY_SIDE_DUPLEX",
        }
    return layout.copy_mode in {
        "ORIGINAL_DUPLICATE",
        "ORIGINAL_DUPLICATE_DUPLEX",
    }


def _resolve_layout_assignment(assignments, series):
    for assignment in assignments:
        if assignment.series_id == series.pk:
            return assignment
    for assignment in assignments:
        if assignment.series_id is None and assignment.license_id == series.license_id:
            return assignment
    for assignment in assignments:
        if assignment.series_id is None and assignment.license_id is None:
            return assignment
    return None


def _resolve_profile_assignment(assignments, series):
    for assignment in assignments:
        if assignment.series_id == series.pk:
            return assignment
    for assignment in assignments:
        if assignment.series_id is None:
            return assignment
    return None


def _includes_required_ticket_signatures(layout):
    if layout.schema_version >= 4:
        for scope in ("ORIGINAL", "DUPLICATE"):
            if layout.signature_area(scope):
                continue
            text = " ".join(
                block.text.lower()
                for block in layout.blocks
                if block.type == "signature"
                and block.visible_when is None
                and block.copy_scope in {"BOTH", scope}
            )
            if not (
                any(word in text for word in ("borrower", "customer"))
                and any(word in text for word in ("staff", "pawnbroker", "authorized"))
            ):
                return False
        return True

    def walk(blocks):
        for block in blocks:
            yield block
            yield from walk(block.blocks)
            for column in block.columns:
                yield from walk(column.blocks)

    def has_required_roles(block):
        labels = tuple(
            label.strip().lower() for label in block.text.split("|") if label.strip()
        )
        return any(
            "borrower" in label or "customer" in label for label in labels
        ) and any(
            "staff" in label or "pawnbroker" in label or "authorized" in label
            for label in labels
        )

    signature_blocks = tuple(
        block
        for block in walk(layout.blocks)
        if block.type == "signature"
        and block.visible_when is None
        and has_required_roles(block)
    )
    return all(
        any(block.copy_scope in {"BOTH", copy_scope} for block in signature_blocks)
        for copy_scope in ("ORIGINAL", "DUPLICATE")
    )


__all__ = ["DocumentIntegrityFinding", "get_document_integrity_findings"]
