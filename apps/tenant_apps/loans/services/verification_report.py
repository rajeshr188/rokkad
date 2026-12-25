"""Completion snapshot signed with Django's application key."""

from collections import Counter
from hashlib import sha256

from django.core import signing

from ..selectors.physical_verification import packet_counts

SALT = "loans.vault-count.v1"


def sign_count(session):
    evidence = []
    totals = Counter()
    contributions = Counter()
    for obs in (
        session.observations.select_related(
            "expectation__expected_location",
            "observed_location",
            "recorded_by",
            "collateral_item__loan",
        )
        .order_by("pk")
        .iterator(chunk_size=250)
    ):
        expected = obs.expectation
        user = obs.recorded_by
        name = user.get_username() if user else "Unknown user"
        contributions[name] += 1
        totals[obs.classification] += 1
        evidence.append(
            {
                "id": obs.pk,
                "item": obs.collateral_item_id,
                "ticket": (
                    expected.loan_number_snapshot
                    if expected
                    else obs.collateral_item.loan.loan_number
                ),
                "description": (
                    expected.item_description_snapshot
                    if expected
                    else obs.collateral_item.description
                ),
                "packet": obs.sealed_packet,
                "expected": (
                    str(expected.expected_location)
                    if expected and expected.expected_location
                    else None
                ),
                "actual": str(obs.observed_location) if obs.observed_location else None,
                "result": obs.classification,
                "notes": obs.notes,
                "user": name,
                "user_id": obs.recorded_by_id,
                "time": obs.recorded_at.isoformat(),
            }
        )
    return signing.dumps(
        {
            "session": str(session.public_id),
            "workspace": session.workspace_id,
            "business": session.workspace.name,
            "scope": session.scope_label,
            "started": session.started_at.isoformat(),
            "started_by": session.started_by_id,
            "approved": session.completed_at.isoformat(),
            "owner": session.completed_by.get_username(),
            "owner_id": session.completed_by_id,
            "policy": session.count_policy,
            "events": session.count_events,
            "totals": dict(totals),
            "packets": packet_counts(session),
            "contributions": dict(contributions),
            "rows": evidence,
        },
        salt=SALT,
        compress=True,
    )


# The report is never re-signed. A separate receipt authenticates the new
# database identities after the source signature has been verified.
RESTORE_SALT = "loans.vault-count.restore.v1"


def _identity(session):
    return {
        "workspace": session.workspace_id,
        "session": str(session.public_id),
        "digest": sha256(session.signed_report.encode("ascii")).hexdigest(),
        "events": session.count_events,
        "policy": {k: v for k, v in session.count_policy.items() if k != "restore"},
    }


def _verified_rows(session):
    data = signing.loads(session.signed_report, salt=SALT)
    receipt = session.count_policy.get("restore")
    if receipt:
        binding = signing.loads(receipt, salt=RESTORE_SALT)
        if binding["identity"] != _identity(session) or session.counter_membership_ids:
            raise signing.BadSignature("Wrong restored verification session.")
        return data, binding["rows"]
    if (
        data["session"] != str(session.public_id)
        or data["workspace"] != session.workspace_id
        or data["policy"] != session.count_policy
        or data["events"] != session.count_events
    ):
        raise signing.BadSignature("Wrong verification session.")
    return data, [[row["id"], row["item"]] for row in data["rows"]]


def verified_count(session):
    return _verified_rows(session)[0]


def bind_restored_count(source, target, ids):
    """Map only authenticated history. No membership grants cross workspaces."""
    data, rows = _verified_rows(source)
    if (
        data["started_by"] != target.started_by_id
        or data["owner_id"] != target.completed_by_id
        or data["approved"] != target.completed_at.isoformat()
        or data["started"] != target.started_at.isoformat()
    ):
        raise signing.BadSignature("Count approval differs from the source.")
    observations = ids["PawnPhysicalVerificationObservation"]
    locations = ids["PawnStorageLocation"]
    mapped = [
        [observations[obs], ids["PawnCollateralItem"][item]] for obs, item in rows
    ]
    target.counter_membership_ids = []
    target.count_policy = {
        k: v for k, v in source.count_policy.items() if k != "restore"
    }
    for zone in target.count_policy.get("zones", {}).values():
        zone["locations"] = [locations[pk] for pk in zone["locations"]]
    for event in target.count_events:
        if "observation" in event:
            event["observation"] = observations[event["observation"]]
        if event.get("location_id"):
            event["location_id"] = locations[event["location_id"]]
    target.count_policy["restore"] = signing.dumps(
        {"identity": _identity(target), "rows": mapped},
        salt=RESTORE_SALT,
        compress=True,
    )


def check_restored_observations(session):
    data, rows = _verified_rows(session)
    expected = {
        pk: (
            item,
            row["result"],
            row["packet"],
            row["notes"],
            row["user_id"],
            row["time"],
        )
        for (pk, item), row in zip(rows, data["rows"], strict=True)
    }
    for obs in session.observations.iterator(chunk_size=250):
        if expected.pop(obs.pk, None) != (
            obs.collateral_item_id,
            obs.classification,
            obs.sealed_packet,
            obs.notes,
            obs.recorded_by_id,
            obs.recorded_at.isoformat(),
        ):
            raise signing.BadSignature(
                "Restored observation differs from the signed report."
            )
    if expected:
        raise signing.BadSignature("Incomplete restored observations.")
