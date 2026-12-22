"""Completion snapshot signed with Django's application key."""

from collections import Counter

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
                "ticket": expected.loan_number_snapshot
                if expected
                else obs.collateral_item.loan.loan_number,
                "description": expected.item_description_snapshot
                if expected
                else obs.collateral_item.description,
                "packet": obs.sealed_packet,
                "expected": str(expected.expected_location)
                if expected and expected.expected_location
                else None,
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


def verified_count(session):
    data = signing.loads(session.signed_report, salt=SALT)
    if (
        data["session"] != str(session.public_id)
        or data["workspace"] != session.workspace_id
    ):
        raise signing.BadSignature("Wrong verification session.")
    return data
