"""Read-only subscription presentation. Never creates or reconciles a payment."""

from decimal import Decimal
from datetime import datetime, timezone as dt_timezone

from allauth.account.models import EmailAddress
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone

from .access_policy import workspace_activity
from .billing import effective_billing_state
from .models import BillingAccount, Invoice, RecurringAgreement, Subscription


def payment_progress(*, workspace, agreement):
    """Report this saved attempt using recorded capture AND current access evidence."""
    activity = workspace_activity(workspace)
    subscription = Subscription.objects.filter(company=workspace).first()
    cycles = agreement.cycles.select_related("invoice").order_by("-period_end", "-pk")
    captured = cycles.filter(
        invoice__status="paid",
        invoice__payment__status="captured",
        invoice__payment__refund_amount=0,
    )
    unresolved = captured.filter(
        access_action="review",
        access_resolution__isnull=True,
        invoice__billing_resolution__isnull=True,
    ).exists()
    current = captured.filter(
        period_start__lte=timezone.now(), period_end__gt=timezone.now()
    )
    applied = current.exclude(
        access_action="review", access_resolution__isnull=True
    ).exists()
    paid_active = bool(
        subscription
        and subscription.status == "active"
        and subscription.plan_id == agreement.binding.plan_id
        and effective_billing_state(subscription).commercially_available
        and activity.can_write
        and applied
    )
    if unresolved:
        state, message = (
            "review",
            "Payment received. This payment needs an access review; please contact billing support.",
        )
    elif paid_active:
        state, message = (
            "active",
            "Payment received. Your Workspace subscription is active.",
        )
    elif cycles.filter(
        period_end__gt=timezone.now(), invoice__payment__refund_amount__gt=0
    ).exists():
        state, message = (
            "refund",
            "A refund has been recorded. Current access is shown below; contact billing support before making another payment.",
        )
    elif captured.exists():
        state, message = (
            "recorded",
            "Payment recorded. Check your current access below; do not pay again to resolve an access issue.",
        )
    elif agreement.closed_at or agreement.provider_status in {
        "cancelled",
        "completed",
        "expired",
    }:
        state, message = (
            "ended",
            "Automatic payments have ended. Contact billing support before starting a replacement.",
        )
    elif agreement.events.filter(event_type="cancel.requested").exists():
        state, message = (
            "cancelling",
            "Cancellation requested. Waiting for Razorpay confirmation; please do not start another payment.",
        )
    elif agreement.provider_status in {"pending", "halted"}:
        state, message = (
            "attention",
            "Payment needs attention. Review this subscription or contact billing support before paying again.",
        )
    elif agreement.state != "verified":
        state, message = (
            "unknown",
            "We are checking your subscription setup. Please contact billing support before trying again.",
        )
    elif (
        agreement.provider_status == "created"
        and not agreement.events.filter(event_type="authorization.verified").exists()
    ):
        state, message = (
            "ready",
            "Your monthly subscription is ready. Continue to Razorpay to authorize automatic payments.",
        )
    else:
        state, message = (
            "pending",
            "Confirming your payment. Please do not pay again. You can safely leave and return to this page.",
        )
    return {
        "state": state,
        "message": message,
        "paid_until": subscription.end_date.isoformat() if paid_active else None,
    }


def subscription_context(*, workspace, actor):
    """Share truthful offer/access summaries across the owner's billing screens."""
    from .public_recurring import (
        selected_binding,
        require_public_owner,
        require_eligible,
    )
    from .public_prepaid import (
        selected_offer,
        require_eligible as require_annual_eligible,
    )

    subscription = (
        Subscription.objects.select_related("plan").filter(company=workspace).first()
    )
    agreement = (
        RecurringAgreement.objects.filter(workspace=workspace)
        .select_related("binding__plan")
        .order_by("-created_at", "-pk")
        .first()
    )
    activity = workspace_activity(workspace)
    context = {
        "current_subscription": subscription,
        "billing_agreement": agreement,
        "has_current_agreement": bool(agreement and not agreement.closed_at),
        "current_access": activity,
        "public_monthly_offer": None,
        "public_annual_offer": None,
        "monthly_eligible": False,
        "billing_is_owner": workspace.owner_id == actor.pk,
        "billing_owner_verified": bool(
            actor.email
            and EmailAddress.objects.filter(
                user=actor, email__iexact=actor.email, verified=True
            ).exists()
        ),
    }
    try:
        context["public_monthly_offer"] = selected_binding(workspace=workspace)
        require_public_owner(workspace=workspace, actor=actor)
        require_eligible(workspace)
        context["monthly_eligible"] = True
    except (ValidationError, PermissionDenied) as exc:
        context["monthly_guidance"] = (
            exc.messages[0] if isinstance(exc, ValidationError) else str(exc)
        )
    try:
        offer = selected_offer(workspace=workspace)
        require_public_owner(workspace=workspace, actor=actor)
        pending = (
            Invoice.objects.filter(
                subscription__company=workspace,
                checkout_snapshot__kind="annual_prepaid",
                status="issued",
            )
            .order_by("pk")
            .first()
        )
        require_annual_eligible(
            workspace,
            plan_id=offer["plan_id"],
            excluding_invoice=pending.pk if pending else None,
        )
        if pending and pending.checkout_snapshot.get("offer") != offer:
            raise ValidationError("Your saved annual payment needs review.")
        context["pending_annual_invoice"] = pending
        context["public_annual_offer"] = offer
    except ValidationError, PermissionDenied:
        pass
    context["paid_subscription_active"] = bool(
        subscription
        and subscription.status == "active"
        and effective_billing_state(subscription).commercially_available
    )
    account = BillingAccount.objects.filter(company=workspace).first()
    context["billing_contact_email"] = (
        account.billing_email if account else None
    ) or workspace.owner.email
    context["billing_contact_name"] = (
        account.contact_name if account else None
    ) or workspace.owner.get_full_name()
    if agreement:
        context["billing_price"] = Decimal(agreement.binding.snapshot["amount"]) / 100
        context["payment_progress"] = payment_progress(
            workspace=workspace, agreement=agreement
        )
        cancelled = agreement.events.filter(event_type="cancel.requested").exists()
        if agreement.closed_at or agreement.provider_status in {
            "cancelled",
            "completed",
            "expired",
        }:
            renewal = "Automatic renewals have stopped. Already-paid time is preserved."
        elif cancelled:
            renewal = "Cancellation requested. Renewals are not confirmed stopped yet."
        elif agreement.provider_status in {"pending", "halted"}:
            renewal = "Automatic payment needs attention. Razorpay may retry a pending payment."
        elif agreement.provider_status == "active":
            observation = (
                agreement.events.filter(
                    detail__observed_at=agreement.verified_at.isoformat(),
                    detail__provider_status="active",
                )
                .order_by("-created_at", "-pk")
                .first()
                if agreement.verified_at
                else None
            )
            next_charge_at = (
                observation.detail.get("next_charge_at") if observation else None
            )
            if (
                type(next_charge_at) is int
                and timezone.now().timestamp() < next_charge_at < 253402300799
            ):
                context["next_payment_at"] = datetime.fromtimestamp(
                    next_charge_at, tz=dt_timezone.utc
                )
                renewal = "Monthly AutoPay is on. Razorpay reports the next scheduled payment below."
            else:
                renewal = "Monthly AutoPay is on. Use Check subscription status in Manage subscription to check the next payment date."
        elif agreement.provider_status == "authenticated":
            renewal = "AutoPay authorized. Payment confirmation is separate."
        else:
            renewal = (
                "AutoPay setup is unfinished. Continue your saved subscription below."
            )
        context["renewal_summary"] = renewal
    return context
