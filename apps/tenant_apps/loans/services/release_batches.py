"""Exact full releases grouped atomically; individual releases remain authoritative."""

import hashlib
import json
import uuid
from datetime import date
from decimal import Decimal

from django.core import signing
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from apps.tenancy.context import current_workspace_id
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnCollateralCustodyEvent,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnReleaseBatch,
    PawnReleaseBatchLine,
)
from .action_access import require_workspace_action
from .current_state_closure import (
    ReleaseInterestConfirmationRequired,
    check_current_state_release_readiness,
    close_current_state_loan,
    release_custody_revision,
)
from .pawn_release import preview_pawn_loan_full_release, release_pawn_loan_in_full
from .pawn_auctions import open_pawn_loan_auction

MAX_BATCH_LOANS = 20
QUOTE_SALT = "loans.full-release-batch.v1"
QUOTE_SECONDS = 600


class AuctionClearanceRequired(ValueError):
    pass


def _authorize(workspace, actor):
    if current_workspace_id() != workspace.pk:
        raise PermissionDenied("Release requires the matching active workspace.")
    require_workspace_action(workspace, actor, "loan.release")


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def _ids(values):
    try:
        ids = [int(value) for value in values]
    except (TypeError, ValueError) as exc:
        raise ValueError("Select valid loan IDs.") from exc
    if (
        not 1 <= len(ids) <= MAX_BATCH_LOANS
        or len(set(ids)) != len(ids)
        or min(ids) < 1
    ):
        raise ValueError(f"Select 1–{MAX_BATCH_LOANS} different loans.")
    return sorted(ids)


def _loans(workspace, ids, *, lock=False):
    queryset = PawnLoan.objects.filter(workspace=workspace, pk__in=ids).order_by("pk")
    if lock:
        queryset = queryset.select_for_update(of=("self",))
    loans = list(
        queryset.select_related(
            "workspace", "borrower", "license", "series", "current_balance"
        ).prefetch_related(
            Prefetch(
                "collateral_items",
                queryset=PawnCollateralItem.objects.prefetch_related(
                    Prefetch("photos", to_attr="release_photos")
                ),
            )
        )
    )
    if len(loans) != len(ids):
        raise ValueError("One or more loans are unavailable in this workspace.")
    return loans


def _quote_row(loan, actor, *, effective_date):
    balance = PawnLoanCurrentBalance.accepted_for(loan)
    if balance is not None:
        items = list(loan.collateral_items.all())
        check_current_state_release_readiness(
            loan, balance, items, effective_date=effective_date
        )
        if open_pawn_loan_auction(loan):
            raise AuctionClearanceRequired(
                "Confirm auction clearance on the individual release screen."
            )
        if balance.total_due:
            require_workspace_action(loan.workspace, actor, "loan.repay")
        evidence = {
            "loan_id": loan.pk,
            "amount": str(balance.total_due),
            "revision": balance.revision,
            "custody_revision": release_custody_revision(items),
            "borrower": [loan.borrower_id, loan.borrower.display_name],
        }
        return evidence, {
            "amount": balance.total_due,
            "principal": balance.principal_outstanding,
            "interest": balance.interest_outstanding,
            "fees": balance.fees_outstanding,
            "current_state": True,
        }
    if effective_date != timezone.localdate():
        raise ValueError(
            "This loan has a legacy balance. Record its earlier settlement through the legacy release form."
        )
    quote = preview_pawn_loan_full_release(loan.pk, as_of_date=effective_date)
    if quote.blockers or quote.minimum_settlement is None:
        raise ValueError(
            "; ".join(blocker.message for blocker in quote.blockers)
            or "Settlement is unavailable."
        )
    # A changed financial event or collateral record requires another review even
    # when its net effect leaves the combined settlement unchanged.
    revision = _digest(
        {
            "date": effective_date,
            "loan": loan.pk,
            "updated": loan.updated_at,
            "borrower": (loan.borrower_id, loan.borrower.display_name),
            "events": list(
                loan.loan_events.order_by("pk").values_list("pk", "payload_fingerprint")
            ),
            "items": list(
                loan.collateral_items.order_by("pk").values_list(
                    "pk", "updated_at", "custody_state"
                )
            ),
            "amount": quote.minimum_settlement,
        }
    )
    return {
        "loan_id": loan.pk,
        "amount": str(quote.minimum_settlement),
        "revision": revision,
    }, {
        "amount": quote.minimum_settlement,
        "principal": quote.principal_reduction_required,
        "interest": quote.fees_and_interest_settlement - quote.fees_outstanding,
        "fees": quote.fees_outstanding,
    }


def preview_release_batch(*, workspace, actor, loan_ids, effective_date=None):
    _authorize(workspace, actor)
    today = timezone.localdate()
    if effective_date is None:
        effective_date = today
    if type(effective_date) is not date or effective_date > today:
        raise ValueError("Choose a settlement date no later than today.")
    rows, signed_rows = [], []
    total = Decimal("0")
    for loan in _loans(workspace, _ids(loan_ids)):
        balance = getattr(loan, "current_balance", None)
        row = {
            "loan": loan,
            "earlier_legacy_release": effective_date < today
            and (
                balance is None
                or balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE
            ),
        }
        try:
            evidence, amounts = _quote_row(loan, actor, effective_date=effective_date)
            row.update(amounts)
            signed_rows.append(evidence)
            total += amounts["amount"]
        except PermissionDenied:
            row["error"] = "Payment permission is required to collect this balance."
        except ReleaseInterestConfirmationRequired as exc:
            row["error"] = str(exc)
            row["needs_interest_confirmation"] = True
        except AuctionClearanceRequired as exc:
            row["error"] = str(exc)
            row["needs_auction_clearance"] = True
        except (ValueError, ObjectDoesNotExist, ValidationError) as exc:
            row["error"] = str(exc)
        rows.append(row)
    if len(rows) > 1:
        closed = [r["loan"].pk for r in rows if r["loan"].state == "CLOSED"]
        returned = set(
            PawnCollateralCustodyEvent.objects.filter(
                workspace_id=workspace.pk,
                release__loan_id__in=closed,
                release__reversal__isnull=True,
                release__is_full_release=True,
                to_state="WITH_CUSTOMER",
            ).values_list("release__loan_id", flat=True)
        )
        for row in rows:
            loan = row["loan"]
            if PawnLoanCurrentBalance.accepted_for(loan) is None:
                continue
            items = list(loan.collateral_items.all())
            if (
                loan.pk in returned
                and items
                and all(i.custody_state == "WITH_CUSTOMER" for i in items)
            ):
                row["progress"] = "returned"
            elif row.get("error"):
                row["progress"] = "blocked"
            elif row["amount"] == 0:
                row["progress"] = "held"
            else:
                row["progress"] = "pending"
    ready = len(signed_rows) == len(rows)
    token = (
        signing.dumps(
            {
                "workspace_id": workspace.pk,
                "date": effective_date.isoformat(),
                "reviewed_on": today.isoformat(),
                "rows": signed_rows,
            },
            salt=QUOTE_SALT,
        )
        if ready
        else ""
    )
    return {
        "rows": rows,
        "total": total,
        "ready": ready,
        "quote_token": token,
        "date": effective_date,
        "previous_day": effective_date < today,
    }


def decode_quote(token, *, workspace):
    try:
        data = signing.loads(token, salt=QUOTE_SALT)
        if data["workspace_id"] != workspace.pk:
            raise ValueError("The release quote belongs to another workspace.")
        _ids([row["loan_id"] for row in data["rows"]])
        return data
    except (signing.BadSignature, KeyError, TypeError) as exc:
        raise ValueError(
            "The release quote is invalid. Select the loans again."
        ) from exc


def _text(value, label, limit, *, required=True):
    if (
        not isinstance(value, str)
        or len(value.strip()) > limit
        or (required and not value.strip())
    ):
        raise ValueError(f"Enter a valid {label} (up to {limit} characters).")
    return value.strip()


def claim_release_batch(
    workspace, actor, request_key, facts, day, total, paid_by, payment_reference
):
    """Call inside the same transaction as every release and batch line."""
    _authorize(workspace, actor)
    fingerprint = _digest(facts)
    # The unique key serializes identical concurrent submissions. Incomplete headers
    # are never committed: any error below rolls back this whole transaction.
    batch, created = PawnReleaseBatch.objects.get_or_create(
        workspace=workspace,
        request_key=request_key,
        defaults={
            "request_fingerprint": fingerprint,
            "effective_date": day,
            "total_amount": total,
            "paid_by": paid_by,
            "payment_reference": payment_reference,
            "created_by": actor,
        },
    )
    if not created and batch.request_fingerprint != fingerprint:
        raise ValueError("This batch request was already used with different details.")
    return batch, created


@transaction.atomic
def complete_release_batch(
    *,
    workspace,
    actor,
    request_key,
    quote_token,
    paid_by,
    payment_reference,
    collectors,
    payment_confirmed,
):
    _authorize(workspace, actor)
    if payment_confirmed is not True:
        raise ValueError("Confirm collection of the exact combined settlement.")
    try:
        request_key = uuid.UUID(str(request_key))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid batch request key.") from exc
    data = decode_quote(quote_token, workspace=workspace)
    ids = _ids([row["loan_id"] for row in data["rows"]])
    if not isinstance(collectors, (list, tuple)) or any(
        not isinstance(row, dict) for row in collectors
    ):
        raise ValueError("Confirm one collector for every selected loan.")
    if _ids([row.get("loan_id") for row in collectors]) != ids:
        raise ValueError("Confirm one collector for every selected loan.")
    normalized = []
    for row in sorted(collectors, key=lambda row: int(row["loan_id"])):
        if row.get("handover_confirmed") is not True:
            raise ValueError("Verify each collector and confirm collateral handover.")
        borrower = row.get("collector_is_borrower")
        if not isinstance(borrower, bool):
            raise ValueError("Select borrower or another collector for each loan.")
        normalized.append(
            {
                "loan_id": int(row["loan_id"]),
                "collector_is_borrower": borrower,
                "collector_name": (
                    ""
                    if borrower
                    else _text(row.get("collector_name"), "collector name", 255)
                ),
                "relationship": (
                    ""
                    if borrower
                    else _text(row.get("relationship"), "relationship", 100)
                ),
                "authorization_note": (
                    ""
                    if borrower
                    else _text(
                        row.get("authorization_note"), "authorization confirmation", 500
                    )
                ),
            }
        )
    paid_by = _text(paid_by, "payer name", 255, required=len(ids) == 1)
    payment_reference = _text(
        payment_reference, "payment reference", 100, required=False
    )
    facts = {
        "quote": data,
        "collectors": normalized,
        "paid_by": paid_by,
        "payment_reference": payment_reference,
    }
    total = sum((Decimal(row["amount"]) for row in data["rows"]), Decimal("0"))
    batch, created = claim_release_batch(
        workspace,
        actor,
        request_key,
        facts,
        data["date"],
        total,
        paid_by,
        payment_reference,
    )
    if not created:
        return batch
    try:
        signing.loads(quote_token, salt=QUOTE_SALT, max_age=QUOTE_SECONDS)
    except signing.SignatureExpired as exc:
        raise ValueError(
            "The quote has expired. Review the refreshed settlement and confirm again."
        ) from exc
    today = timezone.localdate()
    effective_date = date.fromisoformat(data["date"])
    if (
        data.get("reviewed_on", data["date"]) != today.isoformat()
        or effective_date > today
    ):
        raise ValueError("The business date changed. Review the settlement again.")
    loans = _loans(workspace, ids, lock=True)
    quoted = {row["loan_id"]: row for row in data["rows"]}
    for loan in loans:
        current, _ = _quote_row(loan, actor, effective_date=effective_date)
        if current != quoted[loan.pk]:
            raise ValueError(
                f"Loan {loan.loan_number} changed. Review the refreshed settlement and confirm again."
            )
    for loan, collector in zip(loans, normalized):
        row = quoted[loan.pk]
        release_key = f"batch:{request_key}:{loan.pk}"
        if "custody_revision" in row:
            if not collector["collector_is_borrower"]:
                raise ValueError(
                    f"Review exceptional collection for loan {loan.loan_number} on its individual release screen."
                )
            result = close_current_state_loan(
                loan.pk,
                actor=actor,
                effective_date=effective_date,
                settlement_amount=Decimal(row["amount"]),
                request_key=release_key,
                expected_revision=row["revision"],
                expected_custody_revision=row["custody_revision"],
                paid_by=paid_by,
            )
        else:
            result = release_pawn_loan_in_full(
                loan.pk,
                settlement_amount=row["amount"],
                request_key=release_key,
                actor=actor,
            )
        if str(result.release.effective_date) != data["date"]:
            raise ValueError("The date changed during release. Review the batch again.")
        PawnReleaseBatchLine.objects.create(
            workspace=workspace,
            batch=batch,
            release=result.release,
            borrower_name=loan.borrower.display_name,
            collector_name=(
                loan.borrower.display_name
                if collector["collector_is_borrower"]
                else collector["collector_name"]
            ),
            collector_is_borrower=collector["collector_is_borrower"],
            relationship=collector["relationship"],
            authorization_note=collector["authorization_note"],
        )
    return batch
