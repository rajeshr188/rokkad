"""Validate correction bindings before remapping a servicing-bundle/10 graph."""

from .mistaken_closures import PROFILE, _facts
from .recorded_history import _digest
from .servicing_bundle_contract import require


def validate_corrections(document):
    tables = document["tables"]
    events = {row["id"]: row for row in tables["PawnLoanEvent"]}
    releases = {row["id"]: row for row in tables["PawnLoanRelease"]}
    items = {row["id"]: row for row in tables["PawnCollateralItem"]}
    custody = {row["id"]: row for row in tables["PawnCollateralCustodyEvent"]}
    logs = tables["LoanChangeLog"]
    corrections = set()
    for event in events.values():
        detail = event["payload"].get("mistaken_closure")
        if detail is None:
            continue
        require(
            isinstance(detail, dict) and detail.get("profile") == PROFILE,
            "Unknown whole-closure correction evidence.",
        )
        source = events.get(detail.get("source_event_id"))
        release = releases.get(detail.get("release_id"))
        require(
            source
            and release
            and source["loan_id"] == event["loan_id"] == release["loan_id"]
            and release["loan_event_id"] == source["id"]
            and release["is_full_release"]
            and event["event_kind"] == "REVERSAL"
            and event["reversal_of_id"] == source["id"]
            and source["event_kind"] == "RELEASE_RECEIPT"
            and event["effective_date"] == source["effective_date"]
            and event["payload"]["values"] == source["payload"]["values"],
            "Mistaken closure has missing or foreign financial evidence.",
        )
        require(
            detail.get("cash_received") is False
            and detail.get("collateral_never_left") is True,
            "Whole-closure correction requires explicit non-receipt and continuous custody.",
        )
        original = detail.get("source", {})
        facts = _facts(original.get("facts"))
        require(
            original.get("facts_sha256") == _digest(facts)
            and all(
                detail.get(key) == facts[key]
                for key in (
                    "reason",
                    "reference",
                    "request_key",
                    "cash_received",
                    "collateral_never_left",
                )
            ),
            "Whole-closure correction source facts differ.",
        )
        checked = [row.get("collateral_item_id") for row in detail.get("items", [])]
        released_items = {
            row["collateral_item_id"]
            for row in tables["PawnLoanReleaseItem"]
            if row["release_id"] == release["id"]
        }
        require(
            checked
            and set(checked) == released_items
            and len(checked) == len(set(checked)) == len(facts["item_ids"])
            and all(
                pk in items and items[pk]["loan_id"] == event["loan_id"]
                for pk in checked
            ),
            "Whole-closure correction item identity differs.",
        )
        source_ids = detail.get("custody_event_ids")
        require(
            isinstance(source_ids, list)
            and set(source_ids)
            == {
                row["id"]
                for row in custody.values()
                if row["release_id"] == release["id"]
                and row["release_reversal_id"] is None
            }
            and len(source_ids) == len(set(source_ids))
            and len(source_ids) in {len(checked), 2 * len(checked)}
            and all(
                pk in custody
                and custody[pk]["release_id"] == release["id"]
                and custody[pk]["collateral_item_id"] in checked
                and custody[pk]["release_reversal_id"] is None
                for pk in source_ids
            ),
            "Whole-closure correction custody sources differ.",
        )
        reversals = [
            r
            for r in tables["PawnLoanReleaseReversal"]
            if r["loan_event_id"] == event["id"]
        ]
        require(
            len(reversals) == 1
            and reversals[0]["release_id"] == release["id"]
            and reversals[0]["reason"] == detail["reason"],
            "Whole-closure reversal document differs.",
        )
        restored = [
            r
            for r in custody.values()
            if r["release_reversal_id"] == reversals[0]["id"]
        ]
        require(
            len(restored) == len(checked)
            and {r["collateral_item_id"] for r in restored} == set(checked)
            and all(
                r["to_state"] == "IN_VAULT"
                and r["release_id"] == release["id"]
                and r["effective_date"] == event["effective_date"]
                for r in restored
            ),
            "Whole-closure restored custody differs.",
        )
        for pk in checked:
            chain = sorted(
                (
                    custody[ref]
                    for ref in source_ids
                    if custody[ref]["collateral_item_id"] == pk
                ),
                key=lambda r: r["id"],
            )
            require(
                chain
                and chain[0]["from_state"] == "IN_VAULT"
                and chain[0]["effective_date"] == event["effective_date"]
                and chain[-1]["to_state"] in {"PAPER_CLOSED", "WITH_CUSTOMER"}
                and (
                    len(chain) == 1
                    or (
                        len(chain) == 2
                        and chain[0]["to_state"]
                        == chain[1]["from_state"]
                        == "PAPER_CLOSED"
                    )
                )
                and next(r for r in restored if r["collateral_item_id"] == pk)[
                    "from_state"
                ]
                == chain[-1]["to_state"],
                "Whole-closure custody chain differs.",
            )
        audit = [
            r
            for r in logs
            if r["metadata"].get("reversal_event_id") == event["id"]
            and r["metadata"].get("mistaken_closure") == detail
        ]
        require(
            len(audit) == 1
            and audit[0]["loan_id"] == event["loan_id"]
            and audit[0]["from_state"] == "CLOSED"
            and audit[0]["to_state"] == "ACTIVE",
            "Whole-closure audit binding differs.",
        )
        corrections.add(event["id"])
    require(corrections, "Version 10 requires a retained whole-closure correction.")
    require(
        all(
            r["metadata"].get("reversal_event_id") in corrections
            for r in logs
            if r["metadata"].get("mistaken_closure")
        ),
        "Unbound whole-closure audit evidence.",
    )
