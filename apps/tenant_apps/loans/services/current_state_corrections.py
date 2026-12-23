"""Owner corrections for accepted current loan, balance and collateral rows."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.domain.collateral_economics import weighted_monthly_rate
from apps.tenant_apps.loans.domain.series_numbering import TicketNumberError
from apps.tenant_apps.loans.models import (
    LoanChangeLog,
    LoanSeries,
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.selectors.series_chronology import read_ticket_register
from apps.tenant_apps.loans.services.action_access import require_loan_action
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.services.current_state_payoff import (
    accepted_opening_interest_position,
    project_managed_interest,
    store_interest_position,
)
from .risk_scheduling import invalidate_loan_monitoring


class CurrentStateCorrectionError(ValueError):
    pass


def _decimal(value, label, quantum):
    try:
        result = Decimal(str(value)).quantize(quantum)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise CurrentStateCorrectionError(f"{label} must be a valid number.") from exc
    if not result.is_finite():
        raise CurrentStateCorrectionError(f"{label} must be finite.")
    return result


def _reason(value):
    result = str(value or "").strip()
    if len(result) > 500:
        raise CurrentStateCorrectionError(
            "Use at most 500 characters for the edit note."
        )
    return result


def _locked_balance(loan, expected_revision):
    try:
        balance = PawnLoanCurrentBalance.objects.select_for_update().get(loan=loan)
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise CurrentStateCorrectionError(
            "The loan has no current-state balance."
        ) from exc
    if balance.source != PawnLoanCurrentBalance.Source.CURRENT_STATE:
        raise CurrentStateCorrectionError("A legacy shadow cannot be corrected here.")
    if balance.revision != expected_revision:
        raise CurrentStateCorrectionError("The current row changed; review it again.")
    return balance


def _values(loan, balance):
    return {
        "borrower_id": loan.borrower_id,
        "loan_number": loan.loan_number,
        "loan_date": loan.loan_date.isoformat(),
        "principal_amount": format(loan.principal_amount, "f"),
        "monthly_interest_rate": format(loan.monthly_interest_rate, "f"),
        "tenure_months": loan.tenure_months,
        "principal_outstanding": format(balance.principal_outstanding, "f"),
        "interest_outstanding": format(balance.interest_outstanding, "f"),
        "fees_outstanding": format(balance.fees_outstanding, "f"),
        "position_date": balance.position_date.isoformat(),
    }


def _invalidate(loan):
    invalidate_loan_monitoring(
        loan,
        message="Current loan facts changed; refresh monitoring.",
    )


@transaction.atomic
def correct_current_state_position(
    loan_id: int,
    *,
    actor,
    reason="",
    expected_revision: int,
    loan_date: date,
    principal_amount,
    monthly_interest_rate,
    tenure_months: int,
    principal_outstanding,
    interest_outstanding,
    fees_outstanding,
    position_date: date,
    borrower_id=None,
    loan_number=None,
    collateral=None,
    use_suggested_principal=False,
    confirmed_interest_position=None,
    interest_confirmed=False,
):
    reason = _reason(reason)
    if actor is None:
        raise CurrentStateCorrectionError("Correction requires an authorized actor.")
    if type(loan_date) is not date or type(position_date) is not date:
        raise CurrentStateCorrectionError("Correction dates must be business dates.")
    if type(tenure_months) is not int or tenure_months <= 0:
        raise CurrentStateCorrectionError("Tenure months must be positive.")
    if not loan_date <= position_date <= timezone.localdate():
        raise CurrentStateCorrectionError(
            "Position date must be between the loan date and today."
        )

    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "data.edit")
    if loan.state != "ACTIVE":
        raise CurrentStateCorrectionError(
            "Only an active current-state loan can be corrected."
        )
    balance = _locked_balance(loan, expected_revision)
    if loan.sequence_number is not None:
        if loan_number is not None and loan_number != loan.loan_number:
            raise ValidationError(
                {"loan_number": "An issued numeric ticket number cannot be changed."}
            )
        if loan_date != loan.loan_date:
            LoanSeries.objects.select_for_update().get(
                workspace_id=loan.workspace_id, pk=loan.series_id
            )
            try:
                register = read_ticket_register(
                    workspace_id=loan.workspace_id,
                    series_id=loan.series_id,
                    exclude_loan_id=loan.pk,
                )
                if register.cutoff is None or loan.sequence_number >= register.minimum:
                    register.validate(loan.sequence_number, loan_date)
            except TicketNumberError as exc:
                raise CurrentStateCorrectionError(str(exc)) from exc
    latest_payment = (
        PawnLoanPayment.objects.filter(loan=loan).order_by("-payment_date").first()
    )
    if (
        loan_date != loan.loan_date
        and PawnLoanPayment.objects.filter(
            loan=loan, payment_date__lt=loan_date
        ).exists()
    ):
        raise CurrentStateCorrectionError(
            "Loan date cannot follow an existing payment."
        )
    if loan_date != loan.loan_date and (
        loan.releases.filter(effective_date__lt=loan_date).exists()
        or loan.change_log.filter(
            event_kind="CURRENT_STATE_ORIGINATED",
            metadata__payout__date__lt=loan_date.isoformat(),
        ).exists()
    ):
        raise CurrentStateCorrectionError(
            "Loan date cannot follow its recorded payout or release."
        )
    if latest_payment is not None and latest_payment.payment_date > position_date:
        raise CurrentStateCorrectionError(
            "Position date cannot precede an existing payment."
        )

    original = _values(loan, balance)
    principal = _decimal(principal_amount, "Principal amount", Decimal("0.01"))
    additions = []
    if collateral is not None:
        additions = [row for row in collateral if row.get("item_id") is None]
        if additions:
            require_loan_action(loan, actor, "loan.disburse")
            if not reason:
                raise CurrentStateCorrectionError(
                    "Explain the omitted article and original amount paid in the edit note."
                )
            if borrower_id != loan.borrower_id or loan_date != loan.loan_date:
                raise CurrentStateCorrectionError(
                    "Correct the borrower or loan date separately before adding articles."
                )
        original["collateral"], revised_items, principal, monthly_interest_rate = (
            _edit_items(loan, collateral)
        )
        if use_suggested_principal:
            principal_outstanding = (
                balance.principal_outstanding + principal - loan.principal_amount
            )
        if not Party.objects.filter(
            workspace_id=loan.workspace_id, pk=borrower_id
        ).exists():
            raise CurrentStateCorrectionError("Choose a borrower in this workspace.")
        if loan_number != loan.loan_number:
            from .recorded_numbers import identity, licence_ticket_references
            from apps.tenant_apps.loans.models import LoanLicense

            LoanLicense.objects.select_for_update(no_key=True).get(
                workspace_id=loan.workspace_id, pk=loan.license_id
            )
            if (
                identity(loan_number) != identity(loan.loan_number)
                and identity(loan_number) in licence_ticket_references(loan.series)
            ) or PawnLoan.objects.filter(
                workspace_id=loan.workspace_id,
                loan_number=loan_number,
                sequence_number__isnull=True,
            ).exclude(
                pk=loan.pk
            ).exists():
                raise ValidationError(
                    {"loan_number": "Another loan already uses this number."}
                )
        loan.borrower_id = borrower_id
        loan.loan_number = loan_number
    rate = _decimal(monthly_interest_rate, "Monthly interest rate", Decimal("0.000001"))
    outstanding = _decimal(
        principal_outstanding, "Principal outstanding", Decimal("0.01")
    )
    interest = _decimal(interest_outstanding, "Interest outstanding", Decimal("0.01"))
    fees = _decimal(fees_outstanding, "Fees outstanding", Decimal("0.01"))
    if (
        principal <= 0
        or rate < 0
        or any(value < 0 for value in (outstanding, interest, fees))
    ):
        raise CurrentStateCorrectionError(
            "Principal must be positive and rate and balances must be nonnegative."
        )
    if additions and (
        outstanding != balance.principal_outstanding + principal - loan.principal_amount
        or interest != balance.interest_outstanding
        or fees != balance.fees_outstanding
        or position_date != balance.position_date
    ):
        raise CurrentStateCorrectionError(
            "Use the suggested principal and keep the recorded interest, fees and balance date. Correct other balances separately."
        )
    if outstanding > principal:
        raise CurrentStateCorrectionError(
            "Principal outstanding cannot exceed the corrected principal amount."
        )

    original_interest_position = balance.interest_position
    interest_review_cleared = interest_confirmed and balance.interest_review_required
    corrected_opening = False
    if additions:
        from .current_state_payoff import is_managed_opening

        corrected_opening = is_managed_opening(loan, balance)
        # Keep previously accepted payments, period bases and rounding intact
        # when the original allocations have not been redistributed.
        balance.interest_position = None
        if (
            original_interest_position
            and not loan.advance_interest_deducted
            and all(
                old["allocated_principal"] is not None
                and Decimal(old["allocated_principal"])
                == Decimal(new["allocated_principal"])
                for old, new in zip(original["collateral"], revised_items)
            )
        ):
            from copy import deepcopy

            updated = deepcopy(original_interest_position)
            for item in revised_items[len(original["collateral"]) :]:
                updated["items"][str(item["item_id"])] = {
                    "principal": item["allocated_principal"],
                    "period_principal": item["allocated_principal"],
                    "advance_remaining": "0",
                }
            balance.interest_position = updated
    if interest_confirmed:
        balance.interest_review_required = False
    if confirmed_interest_position is not None:
        balance.interest_position = confirmed_interest_position
    elif not additions and (
        loan_date != loan.loan_date
        or principal != loan.principal_amount
        or rate != loan.monthly_interest_rate
        or outstanding != balance.principal_outstanding
        or interest != balance.interest_outstanding
        or position_date != balance.position_date
        or (
            collateral is not None
            and any(
                old[field] != new[field]
                for old, new in zip(original["collateral"], revised_items, strict=True)
                for field in ("allocated_principal", "monthly_interest_rate")
            )
        )
    ):
        balance.interest_position = None
    loan.loan_date = loan_date
    loan.principal_amount = principal
    loan.monthly_interest_rate = rate
    loan.tenure_months = tenure_months
    loan.updated_by = actor
    loan.full_clean()
    balance.principal_outstanding = outstanding
    balance.interest_outstanding = interest
    balance.fees_outstanding = fees
    balance.position_date = position_date
    balance.revise_accepted(loan.state, actor=actor)
    current = _values(loan, balance)
    if collateral is not None:
        current["collateral"] = revised_items
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_CORRECTED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "profile": (
                "current-state-loan-edit/1"
                if collateral is not None
                else "current-state-position-correction/1"
            ),
            "before": original,
            "after": current,
            **(
                {
                    "interest_position_before": original_interest_position,
                    "interest_position_after": balance.interest_position,
                }
                if original_interest_position != balance.interest_position
                else {}
            ),
            **({"corrected_opening": True} if corrected_opening else {}),
            **(
                {"omitted_articles": revised_items[len(original["collateral"]) :]}
                if additions
                else {}
            ),
            "balance_revision": balance.revision,
            **({"interest_review_cleared": True} if interest_review_cleared else {}),
        },
    )
    loan.save(
        update_fields=(
            "borrower",
            "loan_number",
            "loan_date",
            "principal_amount",
            "monthly_interest_rate",
            "tenure_months",
            "updated_by",
            "updated_at",
        )
    )
    balance.save()
    _invalidate(loan)
    return balance


@transaction.atomic
def confirm_current_state_interest(
    loan_id,
    *,
    actor,
    reason,
    expected_revision,
    interest_outstanding,
    position_date,
    opening_items=None,
):
    from .pawn_auctions import completed_auction_shortfall

    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    require_loan_action(loan, actor, "data.edit")
    if completed_auction_shortfall(loan):
        raise CurrentStateCorrectionError(
            "Review the recorded auction shortfall to correct the remaining debt."
        )
    balance = _locked_balance(loan, expected_revision)
    if type(position_date) is not date or position_date < balance.position_date:
        raise CurrentStateCorrectionError(
            "Interest confirmation cannot precede the recorded balance date."
        )
    confirmed_position = None
    if opening_items is not None:
        confirmed_position = accepted_opening_interest_position(
            loan, balance, through=position_date, item_amounts=opening_items
        )
    else:
        projected = project_managed_interest(loan, balance, payoff_date=position_date)
        if projected is not None:
            _, next_position, item_ids = projected
            confirmed_position = store_interest_position(next_position, item_ids)
    if confirmed_position is not None:
        confirmed_position["confirmed_revision"] = balance.revision + 1
    return correct_current_state_position(
        loan_id,
        actor=actor,
        reason=reason,
        expected_revision=expected_revision,
        loan_date=loan.loan_date,
        principal_amount=loan.principal_amount,
        monthly_interest_rate=loan.monthly_interest_rate,
        tenure_months=loan.tenure_months,
        principal_outstanding=balance.principal_outstanding,
        interest_outstanding=interest_outstanding,
        fees_outstanding=balance.fees_outstanding,
        position_date=position_date,
        confirmed_interest_position=confirmed_position,
        interest_confirmed=True,
    )


def _edit_items(loan, rows):
    items = list(loan.collateral_items.select_for_update().order_by("pk"))
    existing = len(items)
    if [item.pk for item in items] != [
        row.get("item_id") for row in rows[:existing]
    ] or any(row.get("item_id") is not None for row in rows[existing:]):
        raise CurrentStateCorrectionError(
            "The collateral list changed. Reopen Edit Loan."
        )
    before, after = [], []
    terms_changed = False
    if len(rows) > existing:
        from .physical_verification import assert_physical_verification_clear

        if any(item.custody_state != "IN_VAULT" for item in items):
            raise CurrentStateCorrectionError(
                "Review returned or transferred collateral first."
            )
        assert_physical_verification_clear(
            [item.pk for item in items], operation="Adding omitted collateral"
        )
        used = {item.packet_number for item in items}
        available = iter(n for n in range(1, 1000) if n not in used)
        for row in rows[existing:]:
            if (
                any(
                    row.get(k) is None
                    for k in (
                        "quantity",
                        "gross_weight",
                        "net_weight",
                        "purity_percentage",
                        "allocated_principal",
                        "monthly_interest_rate",
                    )
                )
                or row["quantity"] < 1
            ):
                raise CurrentStateCorrectionError(
                    "Complete the measurements, principal and rate for each added article."
                )
            packet = next(available, None)
            if packet is None:
                raise CurrentStateCorrectionError(
                    "No free packet number for this loan."
                )
            items.append(
                PawnCollateralItem(
                    workspace_id=loan.workspace_id, loan=loan, packet_number=packet
                )
            )
    for item, row in zip(items, rows, strict=True):
        if item.pk:
            before.append(_item_values(item))
        missing = [
            field
            for field in ("quantity", "gross_weight", "net_weight", "purity_percentage")
            if row[field] is None
        ]
        if any(getattr(item, field) is not None for field in missing):
            raise CurrentStateCorrectionError(
                "Keep the recorded quantity, weights and purity or enter corrected values."
            )
        if row["allocated_principal"] == 0 and item.allocated_principal != 0:
            raise CurrentStateCorrectionError(
                "Split the principal across articles. Each new allocation must be positive."
            )
        old_rate = item.monthly_interest_rate
        old_metal = item.metal
        terms_changed |= (item.allocated_principal, old_rate) != (
            row["allocated_principal"],
            row["monthly_interest_rate"],
        )
        for field in (
            "description",
            "quantity",
            "metal",
            "gross_weight",
            "net_weight",
            "purity_percentage",
            "allocated_principal",
            "monthly_interest_rate",
        ):
            setattr(item, field, row[field])
        item.latest_appraised_value = row["appraised_value"]
        if old_rate != item.monthly_interest_rate:
            item.interest_rate_policy = None
            item.interest_rate_override = None
            item.interest_override_reason = ""
        elif old_metal != item.metal and item.interest_rate_policy_id:
            item.interest_rate_policy = None
        revised = _item_values(item)
        if not item.pk or revised != before[-1]:
            item.full_clean(exclude=missing)
            item.save()
        after.append(_item_values(item))

    principal, rate = loan.principal_amount, loan.monthly_interest_rate
    if terms_changed:
        if not items or any(
            item.allocated_principal is None or item.monthly_interest_rate is None
            for item in items
        ):
            raise CurrentStateCorrectionError(
                "Enter the principal and rate for every collateral item."
            )
        principal = sum(item.allocated_principal for item in items)
        if principal <= 0:
            raise CurrentStateCorrectionError("Loan principal must be positive.")
        rate = weighted_monthly_rate(
            ((item.allocated_principal, item.monthly_interest_rate) for item in items),
            principal=principal,
        )
    return before, after, principal, rate


def _item_values(item):
    return {
        "item_id": item.pk,
        "packet_number": item.packet_number,
        "custody_state": item.custody_state,
        "allocated_principal": (
            str(item.allocated_principal)
            if item.allocated_principal is not None
            else None
        ),
        "monthly_interest_rate": (
            str(item.monthly_interest_rate)
            if item.monthly_interest_rate is not None
            else None
        ),
        "interest_rate_policy_id": item.interest_rate_policy_id,
        "interest_rate_override": (
            str(item.interest_rate_override)
            if item.interest_rate_override is not None
            else None
        ),
        "interest_override_reason": item.interest_override_reason,
        "description": item.description,
        "quantity": item.quantity,
        "metal": item.metal,
        "gross_weight": (
            str(item.gross_weight) if item.gross_weight is not None else None
        ),
        "net_weight": str(item.net_weight) if item.net_weight is not None else None,
        "purity_percentage": (
            str(item.purity_percentage) if item.purity_percentage is not None else None
        ),
        "appraised_value": (
            str(item.latest_appraised_value)
            if item.latest_appraised_value is not None
            else None
        ),
    }


@transaction.atomic
def correct_current_state_collateral(
    item_id: int,
    *,
    actor,
    reason="",
    expected_revision: int,
    description,
    quantity: int,
    metal,
    gross_weight,
    net_weight,
    purity_percentage,
    appraised_value,
):
    reason = _reason(reason)
    if actor is None:
        raise CurrentStateCorrectionError("Correction requires an authorized actor.")
    loan_id = PawnCollateralItem.objects.values_list("loan_id", flat=True).get(
        pk=item_id
    )
    loan = PawnLoan.objects.select_for_update().get(pk=loan_id)
    item = PawnCollateralItem.objects.select_for_update().get(pk=item_id, loan=loan)
    require_loan_action(loan, actor, "data.edit")
    if loan.state != "ACTIVE":
        raise CurrentStateCorrectionError(
            "Only active-loan collateral can be corrected."
        )
    balance = _locked_balance(loan, expected_revision)
    if type(quantity) is not int or not 1 <= quantity <= 10000:
        raise CurrentStateCorrectionError(
            "Collateral quantity must be between 1 and 10,000."
        )
    description = str(description).strip()
    if not description or len(description) > 255:
        raise CurrentStateCorrectionError(
            "Collateral description is required up to 255 characters."
        )

    before = _item_values(item)
    item.description = description
    item.quantity = quantity
    item.metal = str(metal).strip().upper()
    item.gross_weight = _decimal(gross_weight, "Gross weight", Decimal("0.0001"))
    item.net_weight = _decimal(net_weight, "Net weight", Decimal("0.0001"))
    item.purity_percentage = _decimal(
        purity_percentage, "Purity percentage", Decimal("0.0001")
    )
    item.latest_appraised_value = _decimal(
        appraised_value, "Appraised value", Decimal("0.01")
    )
    if (
        item.metal != before["metal"]
        and item.interest_rate_policy_id
        and item.interest_rate_policy.metal != item.metal
    ):
        item.interest_rate_policy = None
    item.full_clean()
    item.save()

    balance.revise_accepted(loan.state, actor=actor)
    balance.save(
        update_fields=(
            "revision",
            "updated_by",
            "source_fingerprint",
            "updated_at",
        )
    )
    after = _item_values(item)
    LoanChangeLog.objects.create(
        workspace_id=loan.workspace_id,
        loan=loan,
        event_kind="CURRENT_STATE_CORRECTED",
        from_state=loan.state,
        to_state=loan.state,
        reason=reason,
        actor=actor,
        metadata={
            "profile": "current-state-collateral-correction/1",
            "collateral_id": str(item.public_id),
            "before": before,
            "after": after,
            "balance_revision": balance.revision,
        },
    )
    _invalidate(loan)
    return item
