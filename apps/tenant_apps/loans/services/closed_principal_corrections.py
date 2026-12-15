"""Accepted original principal for historical loans admitted with unknown terms."""

from decimal import Decimal, InvalidOperation

from django.db.models import Prefetch

from apps.tenant_apps.loans.models import LoanChangeLog

KIND = "OPENING_CORRECTION"
PROFILE = "legacy-closed-original-principal/1"


def principal_amount(value):
    try:
        amount = Decimal(value)
        if (
            amount.is_finite()
            and 0 < amount < 10**16
            and amount == amount.quantize(Decimal("0.01"))
        ):
            return amount.quantize(Decimal("0.01"))
    except InvalidOperation, TypeError, ValueError:
        pass
    raise ValueError(
        "Original principal must be a positive amount in rupees and paise."
    )


def corrections():
    return LoanChangeLog.objects.filter(event_kind=KIND, metadata__profile=PROFILE)


def correction_prefetch():
    return Prefetch(
        "change_log", queryset=corrections(), to_attr="closed_principal_corrections"
    )


def accepted_original_principal(loan):
    if loan.principal_amount is not None or not loan.is_imported_closed_position:
        return loan.principal_amount
    rows = getattr(loan, "closed_principal_corrections", None)
    if rows is None:
        rows = list(corrections().filter(workspace_id=loan.workspace_id, loan=loan)[:2])
    if not rows:
        return None
    if len(rows) != 1:
        raise ValueError("Closed loan has conflicting original principal corrections.")
    return principal_amount(rows[0].metadata["after"])
