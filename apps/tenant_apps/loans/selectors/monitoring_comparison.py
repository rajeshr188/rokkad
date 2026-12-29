"""Compare live coverage and current V14 evidence for one scoped batch."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    PawnLoan,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors.live_risk import live_risk, deferrable_midnights
from apps.tenant_apps.loans.selectors.rate_impact import (
    get_loan_coverage,
    projected_positions,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import current_snapshot_filter


def _coverage_matches(reading, directory, result):
    if (
        reading is None
        or directory is None
        or reading.saved_at is not None
        or directory.saved_at is not None
        or directory.ltv != reading.ltv
        or directory.exposure != reading.exposure
        or directory.collateral != reading.collateral
        or directory.ltv_flag != reading.ltv_flag
    ):
        return False
    ratio = result.collateral.ltv.ltv_ratio
    return (
        reading.recorded_due == result.exposure
        and reading.flags == result.assessment.flags
        and reading.reference_ltv == result.collateral.ltv.allowed_ltv_ratio
        and reading.days_past_due == result.days_past_due
        and reading.performance_class == result.assessment.performance_class
        and reading.ltv == ratio
        and reading.exposure == (result.exposure if ratio is not None else None)
        and reading.collateral
        == (result.collateral.eligible_collateral_value if ratio is not None else None)
    )


def aligned_positions(workspace_id, rows, day):
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Comparison requires the matching Workspace.")
    loans = PawnLoan.objects.filter(workspace_id=workspace_id, pk__in=rows)
    readings, _ = projected_positions(loans, today=day)
    directory = get_loan_coverage(loans, workspace_id=workspace_id, today=day)
    return {
        pk
        for pk, result in rows.items()
        if _coverage_matches(readings.get(pk), directory.get(pk), result)
    }


def compare_batch(workspace_id, batch, day, *, material=False):
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Comparison requires the matching Workspace.")
    counts = Counter()
    rows, errors = live_risk(batch)
    counts["active"] += len(batch)
    counts["excluded"] += len(errors)
    counts["historical"] += len(batch) - len(rows) - len(errors)
    if not rows:
        return counts, {}
    aligned = aligned_positions(workspace_id, rows, day)
    counts["coverage_matched"] += len(aligned)
    counts["coverage_different"] += len(rows) - len(aligned)
    saved = LoanRiskSnapshot.objects.filter(
        current_snapshot_filter(day),
        workspace_id=workspace_id,
        loan_id__in=rows,
    ).defer("source_provenance", "error_message", "explanations")
    counts["no_current_snapshot"] += len(rows) - len(saved)
    matched = {}
    for snapshot in saved:
        result = rows[snapshot.loan_id]
        ratio = result.collateral.ltv.ltv_ratio
        if ratio is not None:
            ratio = ratio.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        assessment = result.assessment
        same = (
            snapshot.exposure == result.exposure
            and snapshot.days_past_due == result.days_past_due
            and snapshot.days_to_maturity == assessment.days_to_maturity
            and snapshot.collateral_value == result.collateral.eligible_collateral_value
            and snapshot.ltv_ratio == ratio
            and snapshot.assessment_fingerprint == assessment.fingerprint
            and snapshot.performance_class == assessment.performance_class
            and snapshot.flags == list(assessment.flags)
            and snapshot.action_hint == assessment.action_hint
            and snapshot.severity == assessment.severity
        )
        counts["matched" if same else "different"] += 1
        if same and snapshot.loan_id in aligned:
            matched[snapshot.loan_id] = result
    return counts, deferrable_midnights(matched, day=day, material=material)


def open_alert_profile(workspace_id, day):
    """Aggregate operational evidence only. No contacts, amounts or identifiers."""
    from django.db.models import Case, OuterRef, Subquery, When
    from django.utils import timezone
    from apps.tenant_apps.loans.integrations.notice_delivery import (
        get_pawn_notice_delivery_states,
    )
    from apps.tenant_apps.loans.models import (
        LoanRiskAlert,
        LoanRiskEvent,
        PawnLoanNotice,
    )
    from apps.tenant_apps.loans.services.risk_alerts import expected_open_alerts
    from .risk_portfolio import snapshot_is_current
    from itertools import batched

    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Alert review requires the matching Workspace.")
    now = timezone.now()
    changes = (
        LoanRiskEvent.objects.filter(
            workspace_id=workspace_id,
            loan_id=OuterRef("loan_id"),
            occurred_at__gte=OuterRef("source_event__occurred_at"),
        )
        .exclude(event_type="STATUS_CHANGED")
        .order_by("-occurred_at", "-pk")
    )
    alerts = (
        LoanRiskAlert.objects.filter(
            workspace_id=workspace_id,
            status="OPEN",
        )
        .select_related("loan__risk_snapshot", "source_event")
        .annotate(
            last_transition=Case(
                *(
                    When(
                        alert_kind=kind,
                        then=Subquery(
                            changes.filter(event_type__in=events).values("occurred_at")[
                                :1
                            ]
                        ),
                    )
                    for kind, events in {
                        "MATURITY": (
                            "MATURITY_WARNING_ENTERED",
                            "MATURITY_WARNING_EXITED",
                            "PAST_MATURITY_ENTERED",
                            "PAST_MATURITY_CURED",
                        ),
                        "DPD_WORSENING": (
                            "DELINQUENCY_ENTERED",
                            "DPD_BUCKET_CHANGED",
                            "PERFORMANCE_CHANGED",
                            "DELINQUENCY_CURED",
                        ),
                        "LTV_BREACH": (
                            "LTV_BREACH_ENTERED",
                            "LTV_CRITICAL_ENTERED",
                            "LTV_CRITICAL_CURED",
                            "LTV_BREACH_CURED",
                            "VALUATION_ERROR_ENTERED",
                            "VALUATION_ERROR_CURED",
                        ),
                        "ASSESSMENT_FAILURE": (
                            "ASSESSMENT_ERROR_ENTERED",
                            "ASSESSMENT_ERROR_RECOVERED",
                        ),
                    }.items()
                )
            )
        )
        .order_by("pk")
    )

    def age(at):
        days = (day - timezone.localdate(at)).days
        if days < 0:
            return "future_review"
        for limit, label in ((0, "today"), (7, "1-7d"), (30, "8-30d"), (90, "31-90d")):
            if days <= limit:
                return label
        return "90d+"

    def deadline(at):
        if not at:
            return "none_recorded"
        return "due" if at <= now else timezone.localdate(at).isoformat()

    groups = Counter()
    for batch in batched(alerts.iterator(chunk_size=500), 500):
        notices = list(
            PawnLoanNotice.objects.filter(
                workspace_id=workspace_id,
                source_risk_alert_id__in=[a.pk for a in batch],
            ).values_list(
                "source_risk_alert_id", "notification_job_id", "scheduled_for"
            )
        )
        states = get_pawn_notice_delivery_states(job for _, job, _ in notices)
        deadlines = {}
        for pk, job, due in notices:
            state = states.get(job)
            if not state or state.status not in {"CANCELLED", "SENT"}:
                deadlines[pk] = min(deadlines.get(pk, due), due)
        for alert in batch:
            row = getattr(alert.loan, "risk_snapshot", None)
            if alert.loan.state != "ACTIVE":
                validity = "inactive_review"
            elif not row:
                validity = "missing"
            elif row.status == "ERROR":
                validity = "assessment_failed"
            elif not snapshot_is_current(row, day):
                validity = "dated_or_invalid"
            elif alert.alert_kind == "LTV_BREACH" and (
                row.ltv_ratio is None or "VALUATION_UNKNOWN" in row.flags
            ):
                validity = "coverage_unknown"
            elif alert.alert_kind == "DPD_WORSENING" and row.days_past_due is None:
                validity = "dpd_unknown"
            elif expected_open_alerts(row).get(alert.alert_kind) == alert.severity:
                validity = "supported"
            else:
                validity = "review_condition_or_severity"
            groups[
                (
                    alert.alert_kind,
                    alert.severity,
                    age(alert.created_at),
                    validity,
                    age(alert.last_transition or alert.source_event.occurred_at),
                    deadline(row.refresh_due_at if row else None),
                    deadline(deadlines.get(alert.pk)),
                )
            ] += 1
    fields = (
        "kind",
        "severity",
        "age",
        "saved_evidence",
        "last_condition_transition_age",
        "next_assessment",
        "outstanding_notice",
    )
    from apps.tenant_apps.loans.services.risk_alerts import recommended_alert_action

    return [
        dict(
            zip(fields, key), owner_action=recommended_alert_action(key[0]), count=value
        )
        for key, value in sorted(groups.items())
    ]
