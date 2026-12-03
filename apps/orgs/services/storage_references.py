"""Explicit reference inventory. New FileFields fail coverage closed until classified."""

from collections import defaultdict
import re

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.db.models import FileField

from apps.orgs.models import Company
from apps.tenancy.context import workspace_context

# No filename inference: ownership comes only from persisted Workspace records.
FILE_FIELDS = {
    ("loans.pledgebookreportjob", "artifact"): "temporary_reports",
    ("data_portability.businesspackagereceipt", "source"): "historical_evidence",
    ("data_portability.loanrestorebatch", "source"): "historical_evidence",
    ("loans.pledgebookbatch", "artifact"): "issued_documents",
    ("loans.statutoryauctionnotice", "artifact"): "issued_documents",
    ("loans.statutorynoticeevidence", "attachment"): "notification_artifacts",
    ("party.party", "profile_photo"): "customer_photos",
    ("party.partyphoto", "file"): "customer_photos",
    ("party.partydocument", "file"): "customer_documents",
    ("loans.pawncollateralphoto", "file"): "collateral_photos",
    ("loans.khatacollateralphoto", "file"): "collateral_photos",
    ("loans.historicalloanattachment", "file"): "historical_evidence",
    ("loans.loanlicenserevision", "supporting_document"): "licence_documents",
    ("loans.loandocumentasset", "file"): "template_assets",
    ("loans.loandocumentissue", "artifact"): "issued_documents",
    ("loans.khatadocumentissue", "artifact"): "issued_documents",
    ("notify_v2.notificationartifact", "file"): "notification_artifacts",
    ("orgs.company", "logo"): "workspace_logos",
    ("accounts.userprofile", "profile_picture"): "platform_avatars",
}

# Only digests of the stored object belong here, not payload or review digests.
FILE_SHA256_FIELDS = {
    ("loans.pledgebookreportjob", "artifact"): "artifact_sha256",
    ("data_portability.businesspackagereceipt", "source"): "source_file_sha256",
    ("data_portability.loanrestorebatch", "source"): "source_sha256",
    ("loans.pledgebookbatch", "artifact"): "artifact_sha256",
    ("loans.statutoryauctionnotice", "artifact"): "artifact_sha256",
    ("loans.statutorynoticeevidence", "attachment"): "attachment_sha256",
    ("loans.pawncollateralphoto", "file"): "sha256",
    ("loans.khatacollateralphoto", "file"): "sha256",
    ("loans.historicalloanattachment", "file"): "sha256",
    ("loans.loanlicenserevision", "supporting_document"): "sha256",
    ("loans.loandocumentasset", "file"): "sha256",
    ("loans.loandocumentissue", "artifact"): "pdf_hash",
    ("loans.khatadocumentissue", "artifact"): "artifact_sha256",
}


def validate_coverage():
    actual = {
        (model._meta.label_lower, field.name)
        for model in apps.get_models()
        for field in model._meta.concrete_fields
        if isinstance(field, FileField)
    }
    if actual != set(FILE_FIELDS):
        raise ValidationError(
            "Media reference registry requires review before reconciliation."
        )
    if any(
        apps.get_model(label)._meta.get_field(name).storage is not default_storage
        for label, name in actual
    ):
        raise ValidationError(
            "A media field uses separate storage; its inventory scope requires review."
        )
    return sorted(f"{model}.{field}" for model, field in actual)


def collect_references(workspace_ids):
    references, _ = _collect_reference_data(workspace_ids, include_hashes=False)
    return references


def collect_reference_hashes(workspace_ids):
    """Return a restore inventory, including keys with no saved byte digest."""
    validate_coverage()
    references, digests = _collect_reference_data(workspace_ids, include_hashes=True)
    return {name: digests.get(name) for name in references}


def _collect_reference_data(workspace_ids, *, include_hashes):
    references = defaultdict(set)
    digests = {}

    def add(name, workspace_id, category, digest=None):
        if name:
            # Preserve exact keys, including legacy names; never normalize two keys into one.
            if (
                not isinstance(name, str)
                or len(name) > 1024
                or name.startswith("/")
                or ".." in name.split("/")
            ):
                raise ValidationError(
                    "A stored media reference requires operator review."
                )
            references[name].add((workspace_id, category))
            if len(references) > 500000:
                raise ValidationError(
                    "Reference inventory exceeded its reviewed bound."
                )
            if include_hashes and digest:
                if not isinstance(digest, str) or not re.fullmatch(
                    r"[0-9a-fA-F]{64}", digest
                ):
                    raise ValidationError(
                        "A saved media checksum requires operator review."
                    )
                normalized = digest.lower()
                if digests.setdefault(name, normalized) != normalized:
                    raise ValidationError(
                        "Conflicting saved checksums refer to the same media object."
                    )

    for workspace_id in workspace_ids:
        with workspace_context(workspace_id):
            for (label, field), category in FILE_FIELDS.items():
                if label in {"orgs.company", "accounts.userprofile"}:
                    continue
                model = apps.get_model(label)
                digest_field = (
                    FILE_SHA256_FIELDS.get((label, field)) if include_hashes else None
                )
                queryset = model._base_manager.filter(workspace_id=workspace_id)
                if digest_field:
                    for name, digest in queryset.values_list(
                        field, digest_field
                    ).iterator():
                        add(name, workspace_id, category, digest)
                else:
                    for name in queryset.values_list(field, flat=True).iterator():
                        add(name, workspace_id, category)
            # Historical ticket photo references survive replacement of the current photo.
            issue = apps.get_model("loans.LoanDocumentIssue")
            for snapshot in (
                issue.objects.filter(workspace_id=workspace_id)
                .values_list("source_snapshot", flat=True)
                .iterator()
            ):
                if snapshot:
                    for value in snapshot.get("media", {}).values():
                        add(
                            value.get("file_name"),
                            workspace_id,
                            "historical_evidence",
                            (
                                value.get("sha256")
                                if value.get("status") == "AVAILABLE"
                                else None
                            ),
                        )
            # Admission receipts remain even after mutable attachment rows are removed.
            receipt = apps.get_model("data_portability.LegacyMediaReceipt")
            receipt_fields = (
                ("target", "source_evidence") if include_hashes else ("target",)
            )
            for target, *evidence in (
                receipt.objects.filter(workspace_id=workspace_id)
                .values_list(*receipt_fields)
                .iterator()
            ):
                digest = (
                    evidence[0].get("verified_source_file", {}).get("sha256")
                    if evidence
                    else None
                )
                for field in ("file_name", "document_name", "profile_name"):
                    add(target.get(field), workspace_id, "historical_evidence", digest)
    for workspace_id, name in Company.all_objects.values_list("pk", "logo").iterator():
        add(name, workspace_id, "workspace_logos")
    for name in (
        apps.get_model("accounts.UserProfile")
        .objects.values_list("profile_picture", flat=True)
        .iterator()
    ):
        # A user's selected workspace is a navigation preference, not file ownership.
        add(name, None, "platform_avatars")
    return references, digests
