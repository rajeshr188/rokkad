"""Common persisted preparation facts; never an agreement or financial position."""

from copy import deepcopy
import hashlib
import json

from .pawn_drafts import _draft_snapshot

ROW_STORAGE = "loan-rows/1"
COMMON_FIELDS = {
    "borrower_id",
    "series_id",
    "product_version_id",
    "license_revision_id",
    "date",
    "principal",
    "rate",
    "tenure",
    "collateral",
    "description",
    "metal",
    "quantity",
    "gross_weight",
    "net_weight",
    "purity",
}


def draft_revision(loan):
    """Detect stale headers, items and photos, including edits outside this form."""
    items = list(loan.collateral_items.order_by("pk"))
    from apps.tenant_apps.loans.models import PawnCollateralPhoto

    values = dict(
        workspace=loan.workspace_id,
        loan=loan.pk,
        state=loan.state,
        number=loan.loan_number,
        updated_at=loan.updated_at,
        draft=_draft_snapshot(loan, items),
        preparation=loan.recording_preparation,
        photos=list(
            PawnCollateralPhoto.objects.filter(collateral_item__loan=loan)
            .order_by("collateral_item_id", "pk")
            .values_list("collateral_item_id", "pk", "sha256")
        ),
    )
    return hashlib.sha256(
        json.dumps(values, sort_keys=True, default=str).encode()
    ).hexdigest()


def require_draft_revision(loan, expected):
    if not expected or expected != draft_revision(loan):
        raise ValueError("This draft changed. Reload it before saving your changes.")


def recording_data(loan):
    """Read both retained full-payload preparations and canonical row storage."""
    preparation = loan.recording_preparation
    data = deepcopy(preparation["data"])
    if preparation.get("storage") not in (None, ROW_STORAGE):
        raise ValueError("This preparation storage needs its supported reader.")
    if preparation.get("storage") is None:
        return data
    items = [
        dict(
            description=item.description,
            metal=item.metal,
            quantity=item.quantity,
            gross_weight=str(item.gross_weight),
            net_weight=str(item.net_weight),
            purity=str(item.purity_percentage),
            principal=str(item.allocated_principal),
            rate=str(item.monthly_interest_rate),
        )
        for item in loan.collateral_items.order_by("pk")
    ]
    if not items:
        raise ValueError("The saved draft needs collateral before it can be reviewed.")
    data.update(
        {
            name: items[0][name]
            for name in (
                "description",
                "metal",
                "quantity",
                "gross_weight",
                "net_weight",
                "purity",
            )
        }
    )
    data.update(
        borrower_id=loan.borrower_id,
        series_id=loan.series_id,
        product_version_id=loan.product_version_id,
        date=loan.loan_date.isoformat(),
        principal=str(loan.principal_amount),
        rate=str(loan.monthly_interest_rate),
        tenure=loan.tenure_months,
    )
    if loan.license_revision_id:
        data["license_revision_id"] = loan.license_revision_id
    if preparation["itemized"]:
        data["collateral"] = items
    from .recorded_history import validate_input

    return validate_input(data, preparation=True)
