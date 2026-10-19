"""One loan's explicit lending exception; standing and monitoring policy stay separate."""

from decimal import Decimal, InvalidOperation

PROFILE = "loan-ltv-exception/1"
ACTION = "loan.ltv.override"


def effective_ltv(base, ratio=None, reason=""):
    try:
        base = Decimal(str(base))
    except InvalidOperation:
        raise ValueError("The normal lending limit is invalid.") from None
    if not base.is_finite() or not 0 < base <= 1:
        raise ValueError("The normal lending limit is invalid.")
    if not isinstance(reason, str) or len(reason) > 500:
        raise ValueError("Use an LTV exception reason of at most 500 characters.")
    reason = (reason or "").strip()
    if ratio is None:
        if reason:
            raise ValueError("An LTV exception reason requires an exception limit.")
        return base
    try:
        value = Decimal(str(ratio))
    except InvalidOperation:
        raise ValueError("Enter a valid LTV exception ratio.") from None
    if not value.is_finite() or not base < value <= 1:
        raise ValueError(
            "The LTV exception must exceed the normal limit and be at most 100%. Clear it if the normal policy now covers this loan."
        )
    if not reason:
        raise ValueError("Explain why this loan needs a higher LTV limit.")
    return value


def require_change(workspace, actor, ratio, reason, *, loan=None):
    from .action_access import require_workspace_action

    before = (
        getattr(loan, "ltv_override_ratio", None),
        getattr(loan, "ltv_override_reason", ""),
    )
    after = (ratio, (reason or "").strip())
    if before != after:
        require_workspace_action(workspace, actor, ACTION)


def validate_evidence(economics):
    """Validate frozen exception evidence without consulting today's setup."""
    evidence = economics.get("ltv_exception")
    if evidence is None:
        return
    if (
        not isinstance(evidence, dict)
        or set(evidence)
        != {
            "profile",
            "normal_ltv_ratio",
            "approved_ltv_ratio",
            "reason",
        }
        or evidence["profile"] != PROFILE
        or not all(
            isinstance(evidence[key], str)
            for key in ("normal_ltv_ratio", "approved_ltv_ratio", "reason")
        )
    ):
        raise ValueError("The frozen LTV exception evidence is incomplete.")
    value = effective_ltv(
        evidence["normal_ltv_ratio"], evidence["approved_ltv_ratio"], evidence["reason"]
    )
    try:
        saved = Decimal(str(economics["maximum_ltv_ratio"]))
    except KeyError, InvalidOperation:
        raise ValueError("The saved exceptional loan limit is incomplete.") from None
    if not saved.is_finite() or value != saved:
        raise ValueError(
            "The approved LTV exception differs from the saved loan limit."
        )


def validate_source_loans(document):
    """Reconcile current portable proposals with the actual frozen loan policy."""
    tables = document["tables"]
    snapshots = {row["id"]: row for row in tables["PawnLoanDisbursalSnapshot"]}
    policies = {row["id"]: row for row in tables["LoanPolicySnapshot"]}
    approvals = {row["id"]: row for row in tables["PawnLoanApprovalSnapshot"]}
    for loan in tables["PawnLoan"]:
        snapshot = snapshots.get(loan["disbursal_snapshot_id"])
        approval = approvals.get(snapshot["approval_snapshot_id"]) if snapshot else None
        economics = (
            approval["payload"].get("collateral_economics", {}) if approval else {}
        )
        exception = economics.get("ltv_exception")
        ratio = loan.get("ltv_override_ratio")
        reason = loan.get("ltv_override_reason", "")
        if exception is None:
            if ratio is not None or reason:
                raise ValueError(
                    "Portable loan exception lacks its genuine frozen approval."
                )
            continue
        validate_evidence(economics)
        policy = policies[snapshot["policy_snapshot_id"]]
        if (
            ratio is None
            or Decimal(ratio) != Decimal(exception["approved_ltv_ratio"])
            or reason != exception["reason"]
            or Decimal(policy["maximum_ltv_ratio"]) != Decimal(ratio)
        ):
            raise ValueError(
                "Portable loan LTV inputs differ from the saved agreement."
            )
