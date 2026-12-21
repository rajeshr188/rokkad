from dataclasses import dataclass
from django.db import transaction
from django.utils import timezone

from apps.tenant_apps.loans.integrations.notice_delivery import (
    PawnNoticeDeliveryReceipt,
    create_operational_notice_job,
    deliver_pawn_notice_job,
)
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanOperationalNotice,
    PawnPhysicalVerificationObservation,
    PawnPhysicalVerificationSession,
    current_tenant_workspace_id,
)
from .action_access import require_setup_administration
from apps.orgs.access import resolve_workspace_access
from apps.orgs.models import Company
from apps.tenant_apps.loans.access import LOANS_OWNER_ACTION
from .notice_dispatch import dispatch_due_notices, dispatch_linked_notice


class LoanOperationalNoticeError(ValueError):
    pass


@dataclass(frozen=True)
class LoanOperationalNoticeDispatchResult:
    notice: LoanOperationalNotice
    delivery: PawnNoticeDeliveryReceipt


@transaction.atomic
def create_license_expiry_notice(
    license_id,
    *,
    request_key,
    scheduled_for=None,
    actor=None,
    dispatch_due=True,
):
    workspace_id = _workspace_id()
    require_setup_administration(workspace_id, actor)
    license = (
        LoanLicense.objects.select_for_update()
        .select_related("workspace__owner")
        .get(pk=license_id, workspace_id=workspace_id)
    )
    today = timezone.localdate()
    if license.is_legacy_reference:
        raise LoanOperationalNoticeError(
            "A legacy reference has no verified expiry date for an expiry notice."
        )
    days_remaining = (license.expires_on - today).days
    if days_remaining > 30:
        raise LoanOperationalNoticeError(
            "License expiry alerts are available within 30 days of expiry."
        )
    payload = {
        "event_key": LoanOperationalNotice.Kind.LICENSE_EXPIRY,
        "license": {
            "id": license.pk,
            "name": license.name,
            "number": license.license_number,
            "issuing_authority": license.issuing_authority,
            "expires_on": license.expires_on.isoformat(),
            "days_remaining": days_remaining,
        },
        "generated_at": timezone.now().isoformat(),
    }
    return _create(
        workspace=license.workspace,
        kind=LoanOperationalNotice.Kind.LICENSE_EXPIRY,
        request_key=request_key,
        scheduled_for=scheduled_for,
        payload=payload,
        source_license=license,
        actor=actor,
        dispatch_due=dispatch_due,
    )


@transaction.atomic
def create_verification_discrepancy_notice(
    observation_id,
    *,
    request_key,
    scheduled_for=None,
    actor=None,
    dispatch_due=True,
):
    workspace_id = _workspace_id()
    workspace = Company.objects.get(pk=workspace_id)
    resolve_workspace_access(actor=actor, workspace=workspace).require(
        LOANS_OWNER_ACTION
    )
    observation = PawnPhysicalVerificationObservation.objects.select_for_update().get(
        pk=observation_id, session__workspace_id=workspace_id
    )
    if observation.session.status != PawnPhysicalVerificationSession.Status.COMPLETED:
        raise LoanOperationalNoticeError(
            "Complete the verification session before sending a discrepancy alert."
        )
    if (
        observation.classification
        == PawnPhysicalVerificationObservation.Classification.FOUND
    ):
        raise LoanOperationalNoticeError(
            "Found collateral does not require a discrepancy alert."
        )
    payload = {
        "event_key": LoanOperationalNotice.Kind.VERIFICATION_DISCREPANCY,
        "verification": {
            "session_id": str(observation.session.public_id),
            "classification": observation.classification,
            "scope": observation.session.scope_label,
            "observed_location": (
                observation.observed_location.path_label
                if observation.observed_location_id
                else ""
            ),
            "notes": observation.notes,
        },
        "collateral": {
            "item_id": str(observation.collateral_item.public_id),
            "description": observation.collateral_item.description,
            "loan_number": observation.collateral_item.loan.loan_number,
        },
        "generated_at": timezone.now().isoformat(),
    }
    return _create(
        workspace=observation.session.workspace,
        kind=LoanOperationalNotice.Kind.VERIFICATION_DISCREPANCY,
        request_key=request_key,
        scheduled_for=scheduled_for,
        payload=payload,
        source_verification_observation=observation,
        actor=actor,
        dispatch_due=dispatch_due,
    )


def retry_operational_notice(notice_id, *, actor):
    """Authorize a member-triggered retry; scheduled delivery stays internal."""
    require_setup_administration(_workspace_id(), actor)
    return dispatch_operational_notice(notice_id)


def dispatch_operational_notice(notice_id, *, delivery_handler=None, as_of=None):
    workspace_id = _workspace_id()
    notice = LoanOperationalNotice.objects.get(pk=notice_id, workspace_id=workspace_id)
    receipt = dispatch_linked_notice(
        notice,
        error_type=LoanOperationalNoticeError,
        as_of=as_of,
        delivery_handler=delivery_handler or deliver_pawn_notice_job,
        future_message="This operational notice is scheduled for later.",
    )
    return LoanOperationalNoticeDispatchResult(notice, receipt)


def dispatch_due_operational_notices(*, as_of=None, limit=100):
    workspace_id = _workspace_id()
    as_of = as_of or timezone.now()
    summary = dispatch_due_notices(
        LoanOperationalNotice.objects.filter(workspace_id=workspace_id),
        dispatch=lambda notice_id, as_of: dispatch_operational_notice(
            notice_id, as_of=as_of
        ).delivery,
        as_of=as_of,
        limit=limit,
    )
    return summary.due_count, summary.sent_count, summary.failed_count


def _create(
    *,
    workspace,
    kind,
    request_key,
    scheduled_for,
    payload,
    source_license=None,
    source_verification_observation=None,
    actor,
    dispatch_due,
):
    request_key = str(request_key or "").strip()
    if not request_key or len(request_key) > 120:
        raise LoanOperationalNoticeError(
            "A notice request key of at most 120 characters is required."
        )
    owner = workspace.owner
    recipient_email = (owner.email or "").strip()
    if not recipient_email:
        raise LoanOperationalNoticeError(
            "The workspace Owner needs an email address for operational alerts."
        )
    scheduled_for = scheduled_for or timezone.now()
    if timezone.is_naive(scheduled_for):
        scheduled_for = timezone.make_aware(scheduled_for)
    existing = LoanOperationalNotice.objects.filter(
        workspace=workspace, request_key=request_key
    ).first()
    if existing:
        source_matches = (
            existing.notice_kind == kind
            and existing.source_license_id == getattr(source_license, "pk", None)
            and existing.source_verification_observation_id
            == getattr(source_verification_observation, "pk", None)
        )
        if not source_matches:
            raise LoanOperationalNoticeError(
                "This operational notice request key was already used differently."
            )
        return existing
    notice = LoanOperationalNotice.objects.create(
        workspace=workspace,
        notice_kind=kind,
        request_key=request_key,
        scheduled_for=scheduled_for,
        recipient_name=owner.get_full_name() or owner.get_username(),
        recipient_email=recipient_email,
        payload_snapshot=payload,
        source_license=source_license,
        source_verification_observation=source_verification_observation,
        created_by=actor,
    )
    reference = create_operational_notice_job(notice)
    LoanOperationalNotice.objects.filter(pk=notice.pk).update(
        notification_event_id=reference.event_id,
        notification_job_id=reference.job_id,
    )
    notice.notification_event_id = reference.event_id
    notice.notification_job_id = reference.job_id
    if dispatch_due and scheduled_for <= timezone.now():
        transaction.on_commit(lambda: dispatch_operational_notice(notice.pk))
    return notice


def _workspace_id():
    workspace_id = current_tenant_workspace_id()
    if workspace_id is None:
        raise LoanOperationalNoticeError(
            "Operational notices require an active tenant schema."
        )
    return workspace_id


__all__ = [
    "LoanOperationalNoticeDispatchResult",
    "LoanOperationalNoticeError",
    "create_license_expiry_notice",
    "create_verification_discrepancy_notice",
    "dispatch_due_operational_notices",
    "dispatch_operational_notice",
    "retry_operational_notice",
]
