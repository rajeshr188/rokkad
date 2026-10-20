"""Save unconfirmed completed-payout facts as ordinary PawnLoan drafts."""

from copy import deepcopy
from datetime import date
from decimal import Decimal
import hashlib
from uuid import uuid4

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from apps.orgs.models import Company
from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans import models as m
from apps.tenant_apps.party.models import Party
from .action_access import require_workspace_action
from .pawn_drafts import (
    DraftCollateralPhotoInput,
    _persist_draft_collateral,
    _draft_snapshot,
    _require_unconnected_preparation,
    _save_draft_with_photos,
)
from .recorded_history import _digest, _intent, validate_input
from .recorded_items import contract_items
from apps.tenant_apps.loans.domain.origination_capabilities import (
    supports_monthly_product,
)
from .draft_preparation import COMMON_FIELDS, ROW_STORAGE, recording_data

PROFILE = "completed-payout-preparation/1"


def require_preparation_access(workspace, actor, *, editing=False):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Preparation requires the matching active Workspace.")
    require_workspace_action(
        workspace, actor, "data.edit" if editing else "data.create"
    )


def is_recording_preparation(loan):
    return loan.recording_preparation.get("profile") == PROFILE


@transaction.atomic
def save_recording_preparation(
    *,
    workspace,
    actor,
    data,
    intent_token,
    draft_id=None,
    expected_revision=None,
    item_ids=(),
    photos=(),
):
    """No number claim, policy freeze, approval, payout, receipt or risk posting."""
    require_preparation_access(workspace, actor, editing=draft_id is not None)
    data = validate_input(data, preparation=True)
    # Preparation has one editable shape, even for callers using older admission
    # inputs with implicit zero fees and actual-cash proceeds.
    data.setdefault("document_charge", "0.00")
    data.setdefault("payout_basis", "CASH")
    data.setdefault("entry_note", "Saved original agreement")
    data = validate_input(data, preparation=True)
    rows = contract_items(data)
    if (draft_id is not None and not item_ids) or (
        item_ids and len(item_ids) != len(rows)
    ):
        raise ValueError("Review the saved collateral identities before saving.")
    ids = tuple(item_ids) if item_ids else (None,) * len(rows)
    uploads = dict(photos)
    if set(uploads) - set(range(1, len(rows) + 1)):
        raise ValueError("Photographs must identify a collateral row.")
    manifest = []
    for index, upload in sorted(uploads.items()):
        from .collateral_media import validate_collateral_photo

        validate_collateral_photo(upload)
        upload.seek(0)
        digest = hashlib.sha256()
        for chunk in upload.chunks():
            digest.update(chunk)
        upload.seek(0)
        manifest.append(dict(item=index, sha256=digest.hexdigest()))
    key = _intent(intent_token, workspace, actor, draft_id)
    Company.all_objects.select_for_update().get(pk=workspace.pk)
    if draft_id is None:
        existing = m.PawnLoan.objects.filter(
            workspace=workspace, creation_submission_id=key
        ).first()
        if existing:
            preparation = existing.recording_preparation
            if (
                existing.state == "DRAFT"
                and recording_data(existing) == data
                and preparation.get("photos", []) == manifest
            ):
                return existing
            raise ValueError(
                "This preparation was already saved or recorded. Open its existing draft or loan."
            )
    photo_inputs = tuple(
        DraftCollateralPhotoInput(item_id, uploads.get(index))
        for index, item_id in enumerate(ids, 1)
    )
    return _save_draft_with_photos(
        lambda: _save(
            workspace=workspace,
            actor=actor,
            data=data,
            intent_token=intent_token,
            draft_id=draft_id,
            expected_revision=expected_revision,
            item_ids=ids,
            photo_manifest=manifest,
        ),
        photos=photo_inputs,
        actor=actor,
    )


@transaction.atomic
def _save(
    *,
    workspace,
    actor,
    data,
    intent_token,
    draft_id,
    expected_revision,
    item_ids,
    photo_manifest,
):
    require_preparation_access(workspace, actor, editing=draft_id is not None)
    data = validate_input(data, preparation=True)
    if data.get("recording_mode") != "TRANSACTION_ENTRY":
        raise ValueError(
            "Save an ordinary completed-payout preparation; use archive review for historical imports."
        )
    if data.get("entry_photos"):
        raise ValueError(
            "Save current photographs with their draft items, not a previous review manifest."
        )
    key = _intent(intent_token, workspace, actor, draft_id)
    Company.all_objects.select_for_update().get(pk=workspace.pk)
    if draft_id is not None:
        loan = m.PawnLoan.objects.select_for_update().get(
            pk=draft_id, workspace=workspace
        )
    else:
        loan = (
            m.PawnLoan.objects.select_for_update()
            .filter(workspace=workspace, creation_submission_id=key)
            .first()
        )
        if loan:
            raise ValueError(
                "This submission is already saved. Open its existing draft."
            )
    before = None
    if loan:
        if loan.state != "DRAFT" or loan.loan_number is not None:
            raise ValueError(
                "Only an unnumbered draft can save unconfirmed payout facts."
            )
        _require_unconnected_preparation(loan)
        if loan.approval_snapshots.exists() or loan.policy_snapshot_id:
            raise ValueError(
                "Keep the retained agreement and use its existing completed-payout review."
            )
        preparation = loan.recording_preparation
        if preparation.get("revision") != expected_revision:
            from .draft_preparation import require_draft_revision

            require_draft_revision(loan, expected_revision)
        before = _draft_snapshot(loan, list(loan.collateral_items.order_by("pk")))
    series = m.LoanSeries.objects.select_related("license").get(
        pk=data["series_id"], workspace=workspace
    )
    product = m.LoanProductVersion.objects.get(
        pk=data["product_version_id"], workspace=workspace
    )
    if (
        not supports_monthly_product(product)
        or not product.minimum_tenor_months
        <= data["tenure"]
        <= product.maximum_tenor_months
        or (
            product.status != "ACTIVE"
            and (not loan or loan.product_version_id != product.pk)
        )
    ):
        raise ValueError(
            "Choose the supported product and tenure matching the actual agreement."
        )
    borrower = Party.objects.get(
        pk=data["borrower_id"], workspace=workspace, status="ACTIVE"
    )
    revision = None
    if data.get("license_revision_id"):
        revision = m.LoanLicenseRevision.objects.get(
            pk=data["license_revision_id"],
            workspace=workspace,
            license_id=series.license_id,
        )
        day = date.fromisoformat(data["date"])
        if revision.kind == "LEGACY_REFERENCE" and (
            not series.license.is_legacy_reference or series.license.is_active
        ):
            raise ValueError(
                "Legacy source evidence requires an inactive legacy licence."
            )
        if (
            revision.kind != "LEGACY_REFERENCE"
            and not revision.issued_on <= day <= revision.expires_on
        ):
            raise ValueError(
                "Source licence evidence must cover the actual payout date."
            )
    created = loan is None
    loan = loan or m.PawnLoan(
        workspace=workspace, created_by=actor, creation_submission_id=key
    )
    for name, value in dict(
        borrower=borrower,
        license=series.license,
        license_revision=revision,
        series=series,
        product_version=product,
        loan_date=date.fromisoformat(data["date"]),
        principal_amount=Decimal(data["principal"]),
        monthly_interest_rate=Decimal(data["rate"]),
        tenure_months=data["tenure"],
    ).items():
        setattr(loan, name, value)
    loan.recording_preparation = dict(
        profile=PROFILE,
        revision=uuid4().hex,
        storage=ROW_STORAGE,
        itemized="collateral" in data,
        data={
            name: deepcopy(value)
            for name, value in data.items()
            if name not in COMMON_FIELDS
        },
        request_sha256=_digest(data),
        photos=photo_manifest,
    )
    loan.updated_by = actor
    loan.updated_at = timezone.now()
    loan.full_clean()
    loan.save()
    existing = {row.pk: row for row in loan.collateral_items.select_for_update()}
    supplied = [pk for pk in item_ids if pk is not None]
    if len(supplied) != len(set(supplied)) or set(supplied) - set(existing):
        raise ValueError(
            "Collateral identities must belong to this draft exactly once."
        )
    if supplied != sorted(supplied) or any(
        pk is not None for pk in item_ids[len(supplied) :]
    ):
        raise ValueError(
            "Keep saved collateral in its existing order; add new rows after saved items."
        )
    items = []
    for facts, item_id in zip(contract_items(data), item_ids, strict=True):
        item = m.PawnCollateralItem(pk=item_id, loan=loan)
        if item_id is not None:
            item._state.adding = False
        for name, value in dict(
            description=facts["description"],
            quantity=facts["quantity"],
            metal=facts["metal"],
            gross_weight=Decimal(facts["gross_weight"]),
            net_weight=Decimal(facts["net_weight"]),
            purity_percentage=Decimal(facts["purity"]),
            allocated_principal=Decimal(facts["principal"]),
            monthly_interest_rate=Decimal(facts["rate"]),
        ).items():
            setattr(item, name, value)
        item.full_clean()
        items.append(item)
    items = _persist_draft_collateral(loan, items)
    m.LoanChangeLog.objects.create(
        loan=loan,
        event_kind="DRAFT_CREATED" if created else "DRAFT_UPDATED",
        from_state="" if created else "DRAFT",
        to_state="DRAFT",
        actor=actor,
        metadata={
            "draft": _draft_snapshot(loan, items),
            "before": before,
            "recording_preparation": deepcopy(loan.recording_preparation),
        },
    )
    return loan
