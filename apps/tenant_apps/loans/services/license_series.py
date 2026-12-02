from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max, Min
from django.utils import timezone

from .action_access import require_setup_administration
from apps.orgs.audit import AuditLog
from apps.orgs.models import Company
from apps.tenant_apps.loans.domain import LoanDocumentKind
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanLicenseRevision,
    LoanNumberSequence,
    LoanSeries,
    PawnLoan,
    current_tenant_workspace_id,
)


class LicenseSeriesError(ValueError):
    """Raised when a license, series, or sequence operation is not allowed."""


MAX_LICENSE_DOCUMENT_BYTES = 10 * 1024 * 1024


@transaction.atomic
def create_legacy_license_reference(
    *, workspace, name, source_label, evidence_reference, actor
):
    """Retain a reviewed historical grouping, never authorize new lending."""
    from .history_setup import require_history_setup_access, _text

    require_history_setup_access(workspace.pk, actor)
    _text(evidence_reference, "Legacy licence evidence", 255)
    _text(source_label, "Legacy licence label", 100)
    license = LoanLicense(
        workspace=workspace,
        name=name,
        license_number=source_label,
        issued_on=None,
        expires_on=None,
        is_active=False,
        is_legacy_reference=True,
        notes=evidence_reference,
        created_by=actor,
        updated_by=actor,
    )
    license.full_clean()
    license.save()
    revision = _record_license_revision(
        license, kind=LoanLicenseRevision.Kind.LEGACY_REFERENCE, actor=actor
    )
    _audit_license_revision(revision, actor=actor)
    return license


def _require_verified_license(license):
    if license.is_legacy_reference:
        raise LicenseSeriesError(
            "A legacy reference has unknown validity. Use Verify for new lending with license and numbering evidence first."
        )


@transaction.atomic
def create_license(
    *,
    workspace,
    name: str,
    license_number: str,
    issued_on: date,
    expires_on: date,
    actor=None,
    issuing_authority: str = "",
    business_name: str = "",
    proprietor_name: str = "",
    business_address: str = "",
    notes: str = "",
    supporting_document=None,
    request=None,
) -> LoanLicense:
    _require_active_workspace(workspace.pk)
    require_setup_administration(workspace.pk, actor)
    license = LoanLicense(
        workspace=workspace,
        name=name,
        license_number=license_number,
        business_name=business_name,
        proprietor_name=proprietor_name,
        business_address=business_address,
        issuing_authority=issuing_authority,
        issued_on=issued_on,
        expires_on=expires_on,
        notes=notes,
        created_by=actor,
        updated_by=actor,
    )
    license.full_clean()
    license.save()
    revision = _record_license_revision(
        license,
        kind=LoanLicenseRevision.Kind.INITIAL,
        actor=actor,
        supporting_document=supporting_document,
    )
    _audit_license_revision(revision, actor=actor, request=request)
    return license


@transaction.atomic
def update_license(
    license: LoanLicense,
    *,
    actor=None,
    supporting_document=None,
    request=None,
    **changes,
) -> LoanLicense:
    allowed = {
        "name",
        "business_name",
        "proprietor_name",
        "business_address",
        "license_number",
        "issuing_authority",
        "issued_on",
        "expires_on",
        "notes",
    }
    unexpected = set(changes) - allowed
    if unexpected:
        raise LicenseSeriesError(
            f"Unsupported license fields: {', '.join(sorted(unexpected))}."
        )
    _require_active_workspace(license.workspace_id)
    require_setup_administration(license.workspace_id, actor)
    license = LoanLicense.objects.select_for_update().get(pk=license.pk)
    _require_verified_license(license)
    for field, value in changes.items():
        setattr(license, field, value)
    license.updated_by = actor
    license.full_clean()
    license.save(update_fields=[*changes, "updated_by", "updated_at"])
    revision = _record_license_revision(
        license,
        kind=LoanLicenseRevision.Kind.AMENDMENT,
        actor=actor,
        supporting_document=supporting_document,
    )
    _audit_license_revision(revision, actor=actor, request=request)
    return license


@transaction.atomic
def renew_license(
    license: LoanLicense,
    *,
    issued_on: date,
    expires_on: date,
    supporting_document=None,
    actor=None,
    issuing_authority: str | None = None,
    license_number: str | None = None,
    notes: str = "",
    request=None,
) -> LoanLicense:
    """Append renewal evidence and update the current license projection."""
    _require_active_workspace(license.workspace_id)
    require_setup_administration(license.workspace_id, actor)
    if supporting_document is None:
        raise LicenseSeriesError(
            "A supporting license document is required for renewal."
        )
    if expires_on < timezone.localdate():
        raise LicenseSeriesError("A renewal cannot already be expired.")
    license = LoanLicense.objects.select_for_update().get(pk=license.pk)
    _require_verified_license(license)
    license.issued_on = issued_on
    license.expires_on = expires_on
    if issuing_authority is not None:
        license.issuing_authority = issuing_authority
    if license_number is not None:
        license.license_number = license_number
    license.notes = notes
    license.is_active = True
    license.updated_by = actor
    license.full_clean()
    license.save(
        update_fields=[
            "issued_on",
            "expires_on",
            "issuing_authority",
            "license_number",
            "notes",
            "is_active",
            "updated_by",
            "updated_at",
        ]
    )
    revision = _record_license_revision(
        license,
        kind=LoanLicenseRevision.Kind.RENEWAL,
        actor=actor,
        supporting_document=supporting_document,
    )
    _audit_license_revision(revision, actor=actor, request=request)
    return license


def activate_license(
    license: LoanLicense, *, actor=None, as_of_date: date | None = None
) -> LoanLicense:
    _require_active_workspace(license.workspace_id)
    require_setup_administration(license.workspace_id, actor)
    _require_verified_license(license)
    if license.is_expired(as_of_date):
        raise LicenseSeriesError("An expired license cannot be activated.")
    if not license.is_active:
        license.is_active = True
        license.updated_by = actor
        license.save(update_fields=["is_active", "updated_by", "updated_at"])
    return license


def expire_license(license: LoanLicense, *, actor=None) -> LoanLicense:
    _require_active_workspace(license.workspace_id)
    require_setup_administration(license.workspace_id, actor)
    if license.is_active:
        license.is_active = False
        license.updated_by = actor
        license.save(update_fields=["is_active", "updated_by", "updated_at"])
    return license


def create_series(
    *, license: LoanLicense, name: str, code: str, is_active: bool = True, actor=None
) -> LoanSeries:
    _require_active_workspace(license.workspace_id)
    require_setup_administration(license.workspace_id, actor)
    series = LoanSeries(license=license, name=name, code=code, is_active=is_active)
    series.full_clean()
    series.save()
    return series


def update_series(
    series: LoanSeries, *, name: str | None = None, code: str | None = None, actor=None
) -> LoanSeries:
    _require_active_workspace(series.workspace_id)
    require_setup_administration(series.workspace_id, actor)
    update_fields = ["updated_at"]
    if name is not None:
        series.name = name
        update_fields.append("name")
    if code is not None:
        series.code = code
        update_fields.append("code")
    series.full_clean()
    series.save(update_fields=update_fields)
    return series


@transaction.atomic
def set_series_active(series: LoanSeries, *, is_active: bool, actor=None) -> LoanSeries:
    _require_active_workspace(series.workspace_id)
    require_setup_administration(series.workspace_id, actor)
    # Acquire the audit's Workspace dependency before the series. NO KEY UPDATE
    # remains compatible with financial rows' foreign-key checks.
    Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)
    locked = LoanSeries.objects.select_for_update().get(
        pk=series.pk, workspace_id=series.workspace_id
    )
    if locked.is_active != is_active:
        before = locked.is_active
        locked.is_active = is_active
        locked.save(update_fields=["is_active", "updated_at"])
        AuditLog.log(
            "SETTINGS_UPDATE",
            user=actor,
            company=series.license.workspace,
            description=f"Series {series.code}: {'opened' if is_active else 'stopped'} for new loans.",
            data={
                "entity": "loan_series_availability",
                "series_id": series.pk,
                "before": before,
                "after": is_active,
            },
            success=True,
        )
    series.is_active = locked.is_active
    return series


@transaction.atomic
def create_configured_series(
    *,
    license: LoanLicense,
    name: str,
    code: str,
    is_active: bool,
    pawn_loan_prefix: str,
    release_prefix: str,
    number_width: int,
    maximum_number: int,
    starting_number=None,
    live_start_date=None,
    minimum_number=None,
    release_number_width=None,
    release_maximum_number=None,
    actor=None,
    request=None,
) -> LoanSeries:
    """Create a series and both required document sequences atomically."""
    require_setup_administration(license.workspace_id, actor)
    Company.objects.select_for_update(no_key=True).get(pk=license.workspace_id)
    if minimum_number is not None and (
        starting_number is not None or live_start_date is not None
    ):
        raise LicenseSeriesError(
            "A chronological register does not use a live starting boundary."
        )
    if starting_number is not None or live_start_date is not None:
        if (
            type(starting_number) is not int
            or not 1 <= starting_number <= maximum_number
        ):
            raise LicenseSeriesError(
                "Starting number must be within the configured range."
            )
        if type(live_start_date) is not date:
            raise LicenseSeriesError("Enter the live start date.")

    series = create_series(
        license=license, name=name, code=code, is_active=is_active, actor=actor
    )
    _configure_required_sequences(
        series,
        pawn_loan_prefix=pawn_loan_prefix,
        release_prefix=release_prefix,
        number_width=number_width,
        maximum_number=maximum_number,
        actor=actor,
        request=request,
        starting_number=starting_number,
        live_start_date=live_start_date,
        release_number_width=release_number_width,
        release_maximum_number=release_maximum_number,
    )
    if minimum_number is not None:
        from .chronological_issuance import enable_chronological_tickets

        enable_chronological_tickets(series, minimum=minimum_number, actor=actor)
    return series


@transaction.atomic
def update_configured_series(
    series: LoanSeries,
    *,
    name: str,
    code: str,
    is_active: bool,
    pawn_loan_prefix: str,
    release_prefix: str,
    number_width: int,
    maximum_number: int,
    minimum_number=None,
    release_number_width=None,
    release_maximum_number=None,
    actor=None,
    request=None,
) -> LoanSeries:
    """Update series identity, availability, and both sequences atomically."""
    _require_active_workspace(series.workspace_id)
    require_setup_administration(series.workspace_id, actor)
    Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)

    update_series(series, name=name, code=code, actor=actor)
    set_series_active(series, is_active=is_active, actor=actor)
    _configure_required_sequences(
        series,
        pawn_loan_prefix=pawn_loan_prefix,
        release_prefix=release_prefix,
        number_width=number_width,
        maximum_number=maximum_number,
        minimum_number=minimum_number,
        release_number_width=release_number_width,
        release_maximum_number=release_maximum_number,
        actor=actor,
        request=request,
    )
    return series


def _configure_required_sequences(
    series,
    *,
    pawn_loan_prefix,
    release_prefix,
    number_width,
    maximum_number,
    actor,
    request,
    starting_number=None,
    live_start_date=None,
    minimum_number=None,
    release_number_width=None,
    release_maximum_number=None,
):
    common = {
        "series": series,
        "width": number_width,
        "maximum_number": maximum_number,
        "actor": actor,
        "request": request,
    }
    configure_sequence(
        document_kind=LoanDocumentKind.PAWN_LOAN,
        prefix=pawn_loan_prefix,
        starting_number=starting_number,
        live_start_date=live_start_date,
        minimum_number=minimum_number,
        **common,
    )
    configure_sequence(
        document_kind=LoanDocumentKind.PAWN_LOAN_RELEASE,
        prefix=release_prefix,
        **(
            common
            | {
                "width": (
                    number_width
                    if release_number_width is None
                    else release_number_width
                ),
                "maximum_number": (
                    maximum_number
                    if release_maximum_number is None
                    else release_maximum_number
                ),
            }
        ),
    )


def configure_sequence(
    *,
    series: LoanSeries,
    document_kind: LoanDocumentKind | str,
    prefix: str,
    width: int = 5,
    maximum_number: int = 10000,
    actor=None,
    request=None,
    starting_number=None,
    live_start_date=None,
    minimum_number=None,
) -> LoanNumberSequence:
    _require_active_workspace(series.workspace_id)
    require_setup_administration(series.workspace_id, actor)
    kind = LoanDocumentKind(document_kind).value
    with transaction.atomic():
        if kind == LoanDocumentKind.PAWN_LOAN.value:
            Company.objects.select_for_update(no_key=True).get(pk=series.workspace_id)
            LoanSeries.objects.select_for_update().get(
                pk=series.pk, workspace_id=series.workspace_id
            )
        (
            sequence,
            created,
        ) = LoanNumberSequence.objects.select_for_update().get_or_create(
            series=series,
            document_kind=kind,
            defaults={
                "prefix": prefix,
                "width": width,
                "maximum_number": maximum_number,
                "updated_by": actor,
                "starting_number": starting_number,
                "live_start_date": live_start_date,
                "next_number": starting_number if starting_number is not None else 1,
            },
        )
        old_configuration = None
        if minimum_number is not None:
            if not sequence.chronological:
                raise LicenseSeriesError(
                    "Reconcile the register before changing its minimum."
                )
            if (
                type(minimum_number) is not int
                or not 1 <= minimum_number <= maximum_number
            ):
                raise LicenseSeriesError(
                    "The first number must be within the ticket range."
                )
        if not created:
            if starting_number is not None or live_start_date is not None:
                raise LicenseSeriesError("The live boundary cannot be changed here.")
            old_configuration = _sequence_configuration(sequence)
            if sequence.chronological:
                if (
                    sequence.chronological_cutoff is not None
                    and minimum_number is not None
                    and minimum_number != sequence.minimum_number
                ):
                    raise LicenseSeriesError(
                        "The first number of a forward-only register is fixed."
                    )
                issued = PawnLoan.objects.filter(
                    workspace_id=series.workspace_id,
                    series_id=series.pk,
                    loan_number__isnull=False,
                )
                if (prefix, width) != (
                    sequence.prefix,
                    sequence.width,
                ) and issued.exists():
                    raise LicenseSeriesError(
                        "The prefix and padding of an issued register are fixed."
                    )
                bounds = issued.aggregate(
                    smallest=Min("sequence_number"), largest=Max("sequence_number")
                )
                largest = bounds["largest"]
                if largest is not None and maximum_number < largest:
                    raise LicenseSeriesError(
                        "The maximum would exclude an issued ticket."
                    )
                if (
                    sequence.chronological_cutoff is None
                    and minimum_number is not None
                    and bounds["smallest"] is not None
                    and minimum_number > bounds["smallest"]
                ):
                    raise LicenseSeriesError(
                        "The minimum would exclude an issued ticket."
                    )
            sequence.prefix = prefix
            sequence.width = width
            sequence.maximum_number = maximum_number
            if minimum_number is not None:
                sequence.minimum_number = minimum_number
            sequence.updated_by = actor
            sequence.full_clean()
            sequence.save(
                update_fields=[
                    "prefix",
                    "width",
                    "maximum_number",
                    "minimum_number",
                    "updated_by",
                    "updated_at",
                ]
            )
        new_configuration = _sequence_configuration(sequence)

    _audit_sequence_configuration(
        sequence=sequence,
        actor=actor,
        request=request,
        created=created,
        old_configuration=old_configuration,
        new_configuration=new_configuration,
    )
    return sequence


@transaction.atomic
def reserve_sequence_through(
    *, series, document_kind, last_used_number, evidence_reference, actor
):
    """Reserve a reviewed historical range without issuing or recycling numbers."""
    _require_active_workspace(series.workspace_id)
    require_setup_administration(series.workspace_id, actor)
    if type(last_used_number) is not int or last_used_number < 0:
        raise LicenseSeriesError(
            "The last used number must be a nonnegative whole number."
        )
    if (
        not isinstance(evidence_reference, str)
        or not evidence_reference.strip()
        or len(evidence_reference) > 255
        or any(ord(c) < 32 or ord(c) == 127 for c in evidence_reference)
    ):
        raise LicenseSeriesError(
            "Supply a bounded evidence reference for the reserved range."
        )
    try:
        sequence = LoanNumberSequence.objects.select_for_update().get(
            workspace_id=series.workspace_id,
            series_id=series.pk,
            document_kind=LoanDocumentKind(document_kind).value,
        )
    except LoanNumberSequence.DoesNotExist as exc:
        raise LicenseSeriesError(
            "Configure the sequence before reserving its historical range."
        ) from exc
    if last_used_number > sequence.maximum_number:
        raise LicenseSeriesError(
            "The historical range exceeds the configured sequence maximum."
        )
    if sequence.chronological:
        raise LicenseSeriesError(
            "Chronological registers do not reserve ticket numbers."
        )
    before = sequence.next_number
    if before > last_used_number:
        return sequence
    if sequence.starting_number is not None:
        raise LicenseSeriesError(
            "A series with a live starting number cannot skip loan numbers."
        )
    sequence.next_number = last_used_number + 1
    sequence.updated_by = actor
    sequence.full_clean()
    sequence.save(update_fields=["next_number", "updated_by", "updated_at"])
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=series.license.workspace,
        description=f"Reserved historical {sequence.document_kind} numbers for series {series.code}.",
        data={
            "entity": "loan_number_sequence_reservation",
            "sequence_id": sequence.pk,
            "series_id": series.pk,
            "before": before,
            "after": sequence.next_number,
            "last_used_number": last_used_number,
            "evidence_reference": evidence_reference,
        },
        success=True,
    )
    return sequence


def assert_series_can_issue(
    series: LoanSeries,
    *,
    as_of_date: date | None = None,
    document_kind=None,
    for_update=False,
) -> None:
    _require_active_workspace(series.workspace_id)
    # Closing an existing loan is servicing, not permission to lend again.
    if document_kind == LoanDocumentKind.PAWN_LOAN_RELEASE:
        return
    if for_update:
        series = (
            LoanSeries.objects.select_for_update(of=("self",))
            .select_related("license")
            .get(pk=series.pk, workspace_id=series.workspace_id)
        )
    if not series.is_active:
        raise LicenseSeriesError("The selected loan series is stopped for new loans.")
    if not series.license.is_active:
        raise LicenseSeriesError("The selected loan license is inactive.")
    latest = series.license.revisions.order_by("-revision_number").first()
    if latest is not None and latest.kind == LoanLicenseRevision.Kind.IMPORTED_SOURCE:
        raise LicenseSeriesError(
            "Review and save the imported licence in setup before issuing a new loan. Its source evidence is retained separately."
        )
    if series.license.is_expired(as_of_date):
        raise LicenseSeriesError("The selected loan license has expired.")
    if series.license.issued_on and series.license.issued_on > (
        as_of_date or timezone.localdate()
    ):
        raise LicenseSeriesError("The selected loan license is not yet valid.")


def _require_active_workspace(workspace_id: int) -> None:
    active_workspace_id = current_tenant_workspace_id()
    if active_workspace_id is None:
        raise LicenseSeriesError("License operations require an active tenant schema.")
    if workspace_id != active_workspace_id:
        raise LicenseSeriesError("The object must belong to the active workspace.")


def _record_license_revision(
    license: LoanLicense,
    *,
    kind,
    actor,
    supporting_document=None,
    verification_evidence=None,
) -> LoanLicenseRevision:
    document = _validated_license_document(supporting_document)
    latest = (
        LoanLicenseRevision.objects.filter(license=license).aggregate(
            value=Max("revision_number")
        )["value"]
        or 0
    )
    revision = LoanLicenseRevision(
        license=license,
        revision_number=latest + 1,
        kind=kind,
        name=license.name,
        business_name=license.business_name,
        proprietor_name=license.proprietor_name,
        business_address=license.business_address,
        license_number=license.license_number,
        issuing_authority=license.issuing_authority,
        issued_on=license.issued_on,
        expires_on=license.expires_on,
        notes=license.notes,
        verification_evidence=verification_evidence or {},
        created_by=actor,
    )
    if document is not None:
        content, filename, mime_type = document
        revision.original_filename = filename
        revision.mime_type = mime_type
        revision.sha256 = hashlib.sha256(content).hexdigest()
        revision.byte_size = len(content)
        revision.supporting_document.save(filename, ContentFile(content), save=False)
    revision.save()
    return revision


def _validated_license_document(uploaded):
    if uploaded is None:
        return None
    content = uploaded.read()
    try:
        uploaded.seek(0)
    except AttributeError, OSError:
        pass
    if not content:
        raise LicenseSeriesError("The supporting license document is empty.")
    if len(content) > MAX_LICENSE_DOCUMENT_BYTES:
        raise LicenseSeriesError("The supporting license document exceeds 10 MB.")
    if content.startswith(b"%PDF-"):
        mime_type = "application/pdf"
    elif content.startswith(b"\x89PNG\r\n\x1a\n"):
        mime_type = "image/png"
    elif content.startswith(b"\xff\xd8\xff"):
        mime_type = "image/jpeg"
    else:
        raise LicenseSeriesError(
            "Only PDF, PNG, or JPEG license documents are supported."
        )
    filename = Path(getattr(uploaded, "name", "license-document")).name[:255]
    return bytes(content), filename, mime_type


def _audit_license_revision(revision, *, actor, request=None):
    workspace = revision.license.workspace
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=workspace,
        description=(
            f"Recorded {revision.get_kind_display().lower()} evidence for "
            f"loan license {revision.license_number}."
        ),
        data={
            "entity": "loan_license_revision",
            "license_id": revision.license_id,
            "revision_id": revision.pk,
            "revision_number": revision.revision_number,
            "kind": revision.kind,
            "document_sha256": revision.sha256,
        },
        request=request,
        success=True,
    )


def _sequence_configuration(sequence: LoanNumberSequence) -> dict:
    return {
        "prefix": sequence.prefix,
        "width": sequence.width,
        "maximum_number": sequence.maximum_number,
        "minimum_number": sequence.minimum_number,
    }


def _audit_sequence_configuration(
    *, sequence, actor, request, created, old_configuration, new_configuration
) -> None:
    workspace = sequence.series.license.workspace
    AuditLog.log(
        "SETTINGS_UPDATE",
        user=actor,
        company=workspace,
        description=f"Configured {sequence.document_kind} numbering for series {sequence.series.code}.",
        data={
            "entity": "loan_number_sequence",
            "sequence_id": sequence.pk,
            "series_id": sequence.series_id,
            "created": created,
            "old": old_configuration,
            "new": new_configuration,
        },
        request=request,
        success=True,
    )
