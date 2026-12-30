import hashlib
import json
from datetime import date
from dataclasses import dataclass, replace
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import F, Q
from django.utils import timezone

from apps.tenant_apps.loans.domain import detect_risk_transitions
from apps.tenant_apps.loans.domain import PawnLoanState
from apps.tenant_apps.loans.domain import ValuationMethod
from apps.tenant_apps.loans.models import (
    LoanRiskEvent,
    LoanRiskSnapshot,
    PawnLoan,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.selectors.assessment_evidence import (
    snapshot_coverage_usable,
)
from apps.tenant_apps.loans.selectors.collateral_valuation import (
    get_pawn_loan_collateral_valuation,
)
from apps.tenant_apps.loans.selectors.delinquency import get_pawn_loan_delinquency
from apps.tenant_apps.loans.selectors.exposure import (
    get_pawn_loan_exposure,
    require_consistent_exposure,
)
from apps.tenant_apps.loans.selectors.financial_inputs import (
    get_pawn_loan_financial_inputs,
)
from apps.tenant_apps.loans.selectors.current_position import (
    get_current_loan_position,
    get_current_state_position_overrides,
)
from apps.tenant_apps.loans.selectors.risk import get_pawn_loan_risk_assessment
from apps.tenant_apps.loans.selectors.risk_portfolio import (
    SNAPSHOT_CONTRACT,
    current_snapshot_filter,
    snapshot_is_current,
)
from apps.orgs.models import Company
from .risk_valuation import collateral_valuation_provenance, reusable_metal_valuation


class RiskSnapshotRefreshError(ValueError):
    pass


def require_current_assessment_date(as_of_date: date):
    """The single live projection and its alerts represent today's position."""
    today = timezone.localdate()
    if as_of_date != today:
        raise RiskSnapshotRefreshError(
            f"Live risk assessments can only be refreshed for today ({today.isoformat()}). "
            "Use read-only calculations to inspect another date."
        )


def _lock_for_publication(loan):
    snapshot = LoanRiskSnapshot.objects.select_for_update().filter(loan=loan).first()
    # No snapshot yet for the quote or policy writer to invalidate. Serialize
    # the first publication with their Workspace lock before checking inputs.
    # Never wait in reverse lock order while we hold the loan.
    if snapshot is None and not (
        Company.objects.select_for_update(no_key=True, skip_locked=True)
        .filter(pk=loan.workspace_id, lifecycle_state=Company.LifecycleState.ACTIVE)
        .exists()
    ):
        raise RiskSnapshotRefreshError(
            "Workspace busy or unavailable. Retry the first assessment."
        )
    return snapshot


def refresh_loan_risk_snapshot(loan_id: int, *, as_of_date: date):
    require_current_assessment_date(as_of_date)
    evidence_at = timezone.now()
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise RiskSnapshotRefreshError(
            "Risk refresh requires an explicit Workspace context."
        )
    _require_active_workspace(workspace_id)
    if not PawnLoan.objects.filter(
        pk=loan_id,
        workspace_id=workspace_id,
        state=PawnLoanState.ACTIVE.value,
    ).exists():
        raise RiskSnapshotRefreshError(
            "Only an active PawnLoan in the current workspace can be assessed."
        )
    before = _source_fingerprint(loan_id, workspace_id, as_of_date)
    exposure = None
    try:
        overrides = get_current_state_position_overrides(
            (loan_id,), as_of_date=as_of_date
        )
        if loan_id in overrides.errors:
            raise RiskSnapshotRefreshError(overrides.errors[loan_id])
        current_position = overrides.positions.get(loan_id)
        if current_position is None:
            inputs = get_pawn_loan_financial_inputs(loan_id, as_of_date=as_of_date)
            exposure = get_pawn_loan_exposure(
                loan_id, as_of_date=as_of_date, financial_inputs=inputs
            )
            delinquency = get_pawn_loan_delinquency(
                loan_id, as_of_date=as_of_date, financial_inputs=inputs
            )
            from apps.tenant_apps.loans.selectors.transaction_coverage import (
                recorded_position_coverage,
            )

            inputs = replace(
                inputs,
                transaction_coverage=recorded_position_coverage(
                    inputs.loan, as_of_date, financial_inputs=inputs, exposure=exposure
                ),
            )
            current_position = get_current_loan_position(
                loan_id,
                as_of_date=as_of_date,
                financial_inputs=inputs,
                exposure=exposure,
                delinquency=delinquency,
            )
        exposure = current_position.exposure
        collateral = reusable_metal_valuation(
            workspace_id=workspace_id,
            exposure=exposure,
            evidence_at=evidence_at,
            source_key=before.valuation,
        )
        if collateral is None:
            collateral = get_pawn_loan_collateral_valuation(
                loan_id,
                as_of_date=as_of_date,
                evidence_at=evidence_at,
                _exposure=exposure,
            )
        assessment = get_pawn_loan_risk_assessment(
            loan_id,
            as_of_date=as_of_date,
            _collateral=collateral,
            current_position=current_position,
        )
    except Exception as exc:
        _record_error(loan_id, workspace_id, as_of_date, before, exc, exposure=exposure)
        raise RiskSnapshotRefreshError(str(exc)) from exc
    with transaction.atomic():
        loan = PawnLoan.objects.select_for_update().get(
            pk=loan_id, workspace_id=workspace_id
        )
        require_current_assessment_date(as_of_date)
        if loan.state != PawnLoanState.ACTIVE.value:
            raise RiskSnapshotRefreshError(
                "Loan is no longer active; assessment discarded."
            )
        snapshot = _lock_for_publication(loan)
        after = _source_fingerprint(loan_id, workspace_id, as_of_date)
        if before != after:
            raise RiskSnapshotRefreshError(
                "Source evidence changed during assessment; retry refresh."
            )
        return _publish(loan, snapshot, current_position, collateral, assessment, after)


def _publish_review(workspace_id, day, loan_id, prepared):
    """Claim one loan. Never publish a page result across changed inputs."""
    if workspace_id != current_tenant_workspace_id():
        raise RiskSnapshotRefreshError("Review requires the active Workspace.")
    _require_active_workspace(workspace_id)
    require_current_assessment_date(day)
    loan = (
        PawnLoan.objects.select_for_update(skip_locked=True)
        .filter(workspace_id=workspace_id, pk=loan_id, state="ACTIVE")
        .only("workspace_id")
        .first()
    )
    if loan is None:
        return 0
    snapshot = _lock_for_publication(loan)
    if snapshot_is_current(snapshot, day):
        return 0
    before, live = prepared
    deadline = live.collateral.next_evidence_at
    if (
        not live.simulated
        and live.position.as_of_date == day
        and (deadline is None or deadline > timezone.now())
        and before == _source_fingerprint(loan_id, workspace_id, day)
    ):
        _publish(
            loan, snapshot, live.position, live.collateral, live.assessment, before
        )
        return 1
    return None  # Reclaim and recalculate from current evidence.


def _publish(loan, snapshot, current_position, collateral, assessment, after):
    """Caller holds the loan and publication locks through the final time check."""
    workspace_id = loan.workspace_id
    as_of_date = current_position.as_of_date
    current_position.require(loan.pk, as_of_date)
    old_projection = _projection(snapshot)
    exposure = current_position.exposure
    delinquency = current_position.delinquency
    values = _snapshot_values(
        workspace_id=workspace_id,
        as_of_date=as_of_date,
        exposure=exposure,
        delinquency=delinquency,
        collateral=collateral,
        assessment=assessment,
        input_fingerprint=after.assessment,
        assessed_at=timezone.now(),
    )
    if (
        after.valuation is not None
        and collateral.eligible_collateral_value
        and values["source_provenance"]["valuation"]["method"]
        == ValuationMethod.CALCULATED_METAL_VALUE
    ):
        values["source_provenance"]["valuation_source"] = {
            "key": after.valuation,
            "amount": str(collateral.eligible_collateral_value),
        }
    if current_position.financial_inputs is not None:
        values["source_provenance"][
            "transactions"
        ] = current_position.financial_inputs.transaction_coverage.evidence()
    if snapshot is None:
        snapshot = LoanRiskSnapshot.objects.create(loan=loan, **values)
    else:
        for key, value in values.items():
            setattr(snapshot, key, value)
        snapshot.save()
    _persist_transitions(snapshot, old_projection, _projection(snapshot))
    # Crossing a time boundary rolls back the projection and its transitions.
    require_current_assessment_date(as_of_date)
    if (
        collateral.next_evidence_at is not None
        and collateral.next_evidence_at <= timezone.now()
    ):
        raise RiskSnapshotRefreshError(
            "Scheduled valuation evidence became effective during assessment; retry refresh."
        )
    return snapshot


def _snapshot_values(
    *,
    workspace_id,
    as_of_date,
    exposure,
    delinquency,
    collateral,
    assessment,
    input_fingerprint,
    assessed_at,
):
    require_consistent_exposure(exposure)
    from .risk_scheduling import successful_due_at

    return dict(
        workspace_id=workspace_id,
        as_of_date=as_of_date,
        exposure=exposure.total_economic_exposure,
        due=exposure.due_now.total,
        overdue=exposure.overdue.total,
        days_past_due=delinquency.assessment.days_past_due,
        days_to_maturity=assessment.days_to_maturity,
        collateral_value=collateral.eligible_collateral_value,
        ltv_ratio=collateral.ltv.ltv_ratio,
        performance_class=assessment.performance_class,
        severity=assessment.severity,
        action_hint=assessment.action_hint,
        flags=list(assessment.flags),
        explanations=list(assessment.explanations),
        policy_identity=assessment.policy_identity,
        source_provenance={
            "calculation_contract": SNAPSHOT_CONTRACT,
            "financial": _financial_evidence(exposure),
            **collateral_valuation_provenance(collateral),
            "coverage": {
                "exposure": str(collateral.ltv.exposure),
                "basis": exposure.ltv_basis_label,
                "headroom": (
                    str(collateral.ltv.headroom)
                    if collateral.ltv.headroom is not None
                    else None
                ),
                "shortfall": (
                    str(collateral.ltv.full_shortfall)
                    if collateral.ltv.full_shortfall is not None
                    else None
                ),
                "status": collateral.ltv.status,
                "blockers": list(collateral.ltv.blockers),
            },
            "policy_identity": assessment.policy_identity,
        },
        assessment_fingerprint=assessment.fingerprint,
        input_fingerprint=input_fingerprint,
        status=LoanRiskSnapshot.Status.CURRENT,
        failure_count=0,
        refresh_due_at=successful_due_at(as_of_date, collateral.next_evidence_at),
        error_message="",
        assessed_at=assessed_at,
    )


def _financial_evidence(exposure):
    return {
        "projected_interest": format(exposure.projected_interest, "f"),
        "recorded_total_due": format(exposure.recorded_total_due, "f"),
        "fees_and_penalties": format(exposure.fees_and_penalties, "f"),
        "integrity_findings": list(exposure.integrity_findings),
        "calculation_status": (
            "INCONSISTENT" if exposure.integrity_findings else "SUPPORTED"
        ),
        "principal_history_basis": exposure.principal_history_basis,
        "history_from": (
            exposure.financial_history_from.isoformat()
            if exposure.financial_history_from
            else None
        ),
        "servicing_profile": exposure.servicing_profile,
    }


def reassess_pawn_loans_batch(
    *,
    workspace_id: int,
    as_of_date: date,
    batch_size=100,
    loan_ids=None,
    scheduled_only=False,
):
    batch_size = int(batch_size)
    if not 1 <= batch_size <= 1000:
        raise RiskSnapshotRefreshError("Batch size must be between 1 and 1000.")
    active_workspace_id = current_tenant_workspace_id()
    if active_workspace_id is None or int(workspace_id) != int(active_workspace_id):
        raise RiskSnapshotRefreshError(
            "Explicit workspace does not match the active tenant schema."
        )
    require_current_assessment_date(as_of_date)
    _require_active_workspace(workspace_id)
    with transaction.atomic():
        candidates = _pending_loans(
            PawnLoan.objects.select_for_update(skip_locked=True, of=("self",)),
            workspace_id,
            as_of_date,
            loan_ids=loan_ids,
            scheduled_only=scheduled_only,
        )
        candidate_ids = tuple(candidates.values_list("pk", flat=True)[:batch_size])
        result = {"selected": len(candidate_ids), "current": 0, "errors": []}
        for loan_id in candidate_ids:
            try:
                refresh_loan_risk_snapshot(loan_id, as_of_date=as_of_date)
                result["current"] += 1
            except RiskSnapshotRefreshError as exc:
                result["errors"].append({"loan_id": loan_id, "error": str(exc)})
        return result


def _pending_loans(
    queryset, workspace_id, as_of_date, *, loan_ids=None, scheduled_only=False
):
    current_ids = LoanRiskSnapshot.objects.filter(
        current_snapshot_filter(as_of_date),
        workspace_id=workspace_id,
    ).values("loan_id")
    if loan_ids is not None:
        # A per-loan claim must not scan every current snapshot in the Workspace.
        # Materialize once so generators constrain both sides identically.
        loan_ids = tuple(loan_ids)
        queryset = queryset.filter(pk__in=loan_ids)
        current_ids = current_ids.filter(loan_id__in=loan_ids)
    if scheduled_only:
        queryset = queryset.filter(
            Q(risk_snapshot__refresh_due_at__lte=timezone.now())
            | Q(risk_snapshot__refresh_due_at__isnull=True)
        )
    return (
        queryset.filter(workspace_id=workspace_id, state=PawnLoanState.ACTIVE.value)
        .exclude(pk__in=current_ids)
        .order_by(F("risk_snapshot__updated_at").asc(nulls_first=True), "pk")
    )


def _require_active_workspace(workspace_id):
    workspace = Company.objects.filter(
        pk=workspace_id, lifecycle_state=Company.LifecycleState.ACTIVE
    ).first()
    if workspace is None:
        raise RiskSnapshotRefreshError("Risk refresh requires an ACTIVE Workspace.")
    from apps.subscriptions.access_policy import require_business_write

    require_business_write(workspace)


def _record_error(
    loan_id, workspace_id, as_of_date, fingerprint, exc, *, exposure=None
):
    with transaction.atomic():
        loan = PawnLoan.objects.select_for_update().get(
            pk=loan_id, workspace_id=workspace_id
        )
        require_current_assessment_date(as_of_date)
        if loan.state != PawnLoanState.ACTIVE.value:
            return  # A concurrent closure ends monitoring, including error attempts.
        existing = _lock_for_publication(loan)
        old_projection = _projection(existing)
        from .risk_scheduling import failed_due_at

        now = timezone.now()
        # Discard failures from obsolete inputs. The committed source change
        # already invalidated the snapshot and made it eligible for a retry.
        if _source_fingerprint(loan_id, workspace_id, as_of_date) != fingerprint:
            return
        failures, due_at = failed_due_at(
            as_of_date, existing.failure_count if existing else 0, now
        )
        snapshot, _ = LoanRiskSnapshot.objects.update_or_create(
            loan=loan,
            defaults={
                "workspace_id": workspace_id,
                "as_of_date": as_of_date,
                "status": LoanRiskSnapshot.Status.ERROR,
                "failure_count": failures,
                "refresh_due_at": due_at,
                "input_fingerprint": fingerprint.assessment,
                "error_message": str(exc),
                "assessment_fingerprint": "",
                "exposure": None,
                "due": None,
                "overdue": None,
                "days_past_due": None,
                "days_to_maturity": None,
                "collateral_value": None,
                "ltv_ratio": None,
                "performance_class": "UNKNOWN",
                "severity": "HIGH",
                "action_hint": "PRIORITY_REVIEW",
                "flags": [],
                "explanations": [str(exc)],
                "assessed_at": timezone.now(),
                "source_provenance": {
                    "calculation_contract": SNAPSHOT_CONTRACT,
                    "financial": (
                        _financial_evidence(exposure)
                        if exposure is not None
                        else {"calculation_status": "FAILED"}
                    ),
                    "coverage": {
                        "status": "UNKNOWN",
                        "blockers": ["ASSESSMENT_FAILED"],
                    },
                },
            },
        )
        _persist_transitions(snapshot, old_projection, _projection(snapshot))


def _projection(snapshot):
    if snapshot is None:
        return None
    return {
        "status": snapshot.status,
        "days_past_due": snapshot.days_past_due,
        "performance_class": snapshot.performance_class,
        "severity": snapshot.severity,
        "policy_identity": snapshot.policy_identity,
        "flags": tuple(snapshot.flags or ()),
        "assessment_fingerprint": snapshot.assessment_fingerprint,
        "ltv_ratio": snapshot.ltv_ratio,
        "shortfall": (
            Decimal(str(snapshot.source_provenance["coverage"]["shortfall"])) > 0
            if snapshot_coverage_usable(snapshot)
            else None
        ),
    }


def _persist_transitions(snapshot, old, new):
    old_fp = old.get("assessment_fingerprint", "") if old else ""
    new_fp = new.get("assessment_fingerprint", "") if new else ""
    previous_event_id = (
        LoanRiskEvent.objects.filter(
            workspace_id=snapshot.workspace_id,
            loan_id=snapshot.loan_id,
        )
        .order_by("-pk")
        .values_list("pk", flat=True)
        .first()
    )
    transitions = detect_risk_transitions(old, new)
    events = []
    for transition in transitions:
        material = json.dumps(
            {
                "type": transition.event_type,
                "old_fp": old_fp,
                "new_fp": new_fp,
                "old": transition.old_value,
                "new": transition.new_value,
                "as_of": snapshot.as_of_date.isoformat(),
                "previous_event_id": previous_event_id,
            },
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        )
        trigger = hashlib.sha256(material.encode()).hexdigest()
        metadata = {
            "projection_status": snapshot.status,
            "previous_event_id": previous_event_id,
        }
        if transition.event_type.startswith("LTV_"):
            metadata.update(
                old_shortfall=old["shortfall"], new_shortfall=new["shortfall"]
            )
        events.append(
            LoanRiskEvent(
                workspace_id=snapshot.workspace_id,
                loan_id=snapshot.loan_id,
                trigger_key=trigger,
                snapshot_id=snapshot.pk,
                event_type=transition.event_type,
                as_of_date=snapshot.as_of_date,
                old_value={"value": transition.old_value},
                new_value={"value": transition.new_value},
                old_fingerprint=old_fp,
                new_fingerprint=new_fp,
                policy_identity=snapshot.policy_identity,
                metadata=metadata,
            )
        )
    # The loan lock serializes the chain. Every key includes the last committed
    # event ID. A retry sees either the new projection or the rolled-back chain.
    # PostgreSQL returns the new IDs in input order for the alert links.
    LoanRiskEvent.objects.bulk_create(events)
    from apps.tenant_apps.loans.services.risk_alerts import sync_risk_alerts

    sync_risk_alerts(snapshot, zip(transitions, events, strict=True))


@dataclass(frozen=True)
class RiskSourceFingerprints:
    assessment: str
    valuation: str | None


def _fingerprint(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str, separators=(",", ":")).encode()
    ).hexdigest()


def _history_markers(loan_ids, workspace_id):
    """Read independent histories without multiplying related rows."""
    if workspace_id is None or workspace_id != current_tenant_workspace_id():
        raise ValueError("Monitoring history requires the active Workspace.")
    parts, params = [], []
    markers = {pk: {} for pk in loan_ids}
    for name, relation in (
        ("collateral_corrections", PawnLoan.change_log),
        ("transaction_reviews", PawnLoan.transaction_reviews),
        ("events", PawnLoan.loan_events),
        ("schedules", PawnLoan.repayment_schedules),
        ("obligations", PawnLoan.repayment_obligations),
        ("allocations", PawnLoan.obligation_allocations),
        ("schedule_changes", PawnLoan.repayment_schedule_changes),
    ):
        table = connection.ops.quote_name(relation.rel.related_model._meta.db_table)
        query = f"SELECT loan_id, %s::text, COUNT(*), MAX(id) FROM {table} WHERE workspace_id = %s AND loan_id = ANY(%s)"
        params.extend((name, workspace_id, list(markers)))
        if name == "collateral_corrections":
            query += " AND event_kind = %s"
            params.append("COLLATERAL_CORRECTED")
        else:
            for row in markers.values():
                row[name] = {"count": 0, "max_pk": None}
        parts.append(query + " GROUP BY loan_id")
    with connection.cursor() as cursor:
        cursor.execute(" UNION ALL ".join(parts), params)
        for pk, name, count, max_pk in cursor.fetchall():
            markers[pk][name] = {"count": count, "max_pk": max_pk}
    return markers


def _source_fingerprint(loan_id, workspace_id, as_of_date):
    return _source_fingerprints((loan_id,), workspace_id, as_of_date)[loan_id]


def _source_fingerprints(loan_ids, workspace_id, as_of_date):
    """Read the same evidence on a review page and again under each loan lock."""
    from apps.tenant_apps.loans.models import CollateralAppraisal
    from apps.tenant_apps.rates.models import Rate
    from .physical_verification import unresolved_physical_verification_item_ids

    histories = _history_markers(loan_ids, workspace_id)
    if not histories:
        return {}
    # These fixed projections run thousands of times on repricing days.
    # Bind the values afresh on every call. Keep native dates and Decimals
    # and the original field names in the evidence, including absent balances.
    zone = timezone.get_current_timezone_name()
    payloads = {}
    item_loans = {}
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT l.id AS pk, l.state, l.loan_date, l.tenure_months,
                   l.product_version_id, l.license_id, l.updated_at,
                   l."policy_snapshot_id", l.principal_amount,
                   b.source AS current_balance__source,
                   b.revision AS current_balance__revision,
                   b.source_fingerprint AS current_balance__source_fingerprint,
                   b.interest_review_required AS current_balance__interest_review_required,
                   b.position_date AS current_balance__position_date,
                   b.principal_outstanding AS current_balance__principal_outstanding,
                   b.interest_outstanding AS current_balance__interest_outstanding,
                   b.fees_outstanding AS current_balance__fees_outstanding
              FROM "loans_pawnloan" l
              LEFT JOIN loans_pawnloancurrentbalance b
                ON b.loan_id = l.id AND b.workspace_id = l.workspace_id
             WHERE l.workspace_id = %s AND l.id = ANY(%s)
            """,
            [workspace_id, list(histories)],
        )
        names = [field[0] for field in cursor.description]
        for row in cursor.fetchall():
            pk = row[0]
            payload = histories[pk]
            payload.update(
                as_of=as_of_date.isoformat(),
                loan=dict(zip(names, row, strict=True)),
                items=[],
                appraisals={"count": 0, "max_pk": None},
            )
            payloads[pk] = payload
        if not payloads:
            return {}
        cursor.execute(
            """
            SELECT loan_id, id, metal, net_weight, purity_percentage, custody_state, updated_at
              FROM loans_pawncollateralitem
             WHERE workspace_id = %s AND loan_id = ANY(%s)
             ORDER BY id
            """,
            [workspace_id, list(payloads)],
        )
        for pk, *item in cursor.fetchall():
            payloads[pk]["items"].append(item)
            item_loans[item[0]] = pk
        for item_id in unresolved_physical_verification_item_ids(item_loans):
            payloads[item_loans[item_id]].setdefault("blocked", []).append(item_id)
        cursor.execute(
            """
            SELECT i.loan_id, COUNT(*), MAX(a.id)
              FROM loans_collateralappraisal a
              JOIN loans_pawncollateralitem i
                ON i.id = a.collateral_item_id AND i.workspace_id = a.workspace_id
             WHERE a.workspace_id = %s AND i.loan_id = ANY(%s)
               AND (a.effective_at AT TIME ZONE %s)::date <= %s AND a.status = %s
             GROUP BY i.loan_id
            """,
            [
                workspace_id,
                list(payloads),
                zone,
                as_of_date,
                CollateralAppraisal.Status.APPROVED,
            ],
        )
        for pk, count, last in cursor.fetchall():
            payloads[pk]["appraisals"] = {"count": count, "max_pk": last}
        scopes = {row["loan"]["license_id"] for row in payloads.values()}
        cursor.execute(
            """
            SELECT license_id, id FROM loans_loanmonitoringpolicy
             WHERE workspace_id = %s AND effective_from <= %s
               AND (license_id = ANY(%s) OR license_id IS NULL)
               AND (effective_until IS NULL OR effective_until >= %s)
             ORDER BY id
            """,
            [workspace_id, as_of_date, list(scopes), as_of_date],
        )
        policies = cursor.fetchall()
    rate_metals = {
        "GOLD": Rate.Metal.GOLD,
        "SILVER": Rate.Metal.SILVER,
        "BRONZE": Rate.Metal.BRONZE,
    }
    rates = {}
    result = {}
    for pk, payload in payloads.items():
        scope = payload["loan"]["license_id"]
        payload["policies"] = [
            policy for license_id, policy in policies if license_id in (None, scope)
        ]
        metals = frozenset(
            rate_metals[item[1]] for item in payload["items"] if item[1] in rate_metals
        )
        if metals not in rates:
            rates[metals] = _rate_markers(workspace_id, as_of_date, metals)
        payload["rates"] = rates[metals]
        result[pk] = _fingerprints(workspace_id, pk, payload)
    return result


def _rate_markers(workspace_id, as_of_date, applicable_metals):
    from apps.tenant_apps.rates.models import Rate

    # A correction to an applicable quote is evidence even when the new
    # quote itself would be outside the selected day or metal set.
    criteria = [
        list(applicable_metals),
        Rate.Currency.INR,
        Rate.Purity.K24,
        timezone.get_current_timezone_name(),
        as_of_date,
    ]
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*), MAX(r.id), MAX(r.timestamp)
              FROM rates_rate r
              LEFT JOIN rates_rate prior
                ON prior.id = r.supersedes_id AND prior.workspace_id = r.workspace_id
             WHERE r.workspace_id = %s AND (
                (r.metal = ANY(%s) AND r.currency = %s AND r.purity = %s
                 AND (r.effective_at AT TIME ZONE %s)::date <= %s)
                OR
                (prior.metal = ANY(%s) AND prior.currency = %s AND prior.purity = %s
                 AND (prior.effective_at AT TIME ZONE %s)::date <= %s)
             )
            """,
            [workspace_id, *criteria, *criteria],
        )
        count, last, latest = cursor.fetchone()
    return {"count": count, "max_pk": last, "latest": latest}


def _fingerprints(workspace_id, loan_id, payload):
    from apps.tenant_apps.loans.models import PawnLoanCurrentBalance

    loan = payload["loan"]
    valuation = None
    if (
        loan["current_balance__source"] == PawnLoanCurrentBalance.Source.CURRENT_STATE
        and not payload["appraisals"]["count"]
        and not payload.get("blocked")
    ):
        valuation = _fingerprint(
            {
                "version": "calculated-metal/1",
                "workspace": workspace_id,
                "loan": loan_id,
                "license": loan["license_id"],
                "recorded_policy": loan["policy_snapshot_id"],
                "items": [item[:-1] for item in payload["items"]],
                **{
                    key: payload.get(key)
                    for key in ("collateral_corrections", "policies", "rates")
                },
            }
        )
    return RiskSourceFingerprints(_fingerprint(payload), valuation)
