from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from apps.subscriptions.access_policy import workspace_activity

from apps.tenant_apps.loans.access import (
    LOANS_SETUP_ACTION,
    LOANS_OWNER_ACTION,
    assert_loans_setup_access,
    loans_action_required,
    loans_workspace_required,
)
from apps.tenant_apps.loans.domain.assignment_handover import ASSIGNMENT_HANDOVER_FIELDS
from apps.tenant_apps.loans.models import (
    LoanRiskSnapshot,
    LoanDocumentIssue,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanPayment,
)
from apps.tenant_apps.loans.selectors.assessment_evidence import (
    snapshot_coverage_usable,
    snapshot_financial_usable,
)
from apps.tenant_apps.loans.selectors.loan_cash import (
    current_payout_cash,
    current_release_payment,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import snapshot_is_current
from apps.tenant_apps.loans.services.physical_verification import (
    unresolved_physical_verification_item_ids,
)
from apps.tenant_apps.loans.selectors.monitoring_inputs import (
    resolve_monitoring_valuation_inputs,
)
from apps.tenant_apps.loans.selectors.archive import loan_source_snapshots
from apps.tenant_apps.loans.selectors.navigation import get_pawn_loan_series_navigation
from apps.tenant_apps.loans.selectors.retained_agreement import (
    original_payout_deductions,
    retained_agreed_interest,
    retained_payout,
)
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.services.current_state_closure import (
    close_current_state_loan,
    release_custody_revision,
    set_current_state_release_hold,
)
from apps.tenant_apps.loans.services.current_state_cancellation import (
    cancel_mistaken_current_issuance,
    current_issuance_to_cancel,
    issuance_cancellations,
)
from apps.tenant_apps.loans.services.current_state_corrections import (
    confirm_current_state_interest,
    correct_current_state_collateral,
    correct_current_state_position,
)
from apps.tenant_apps.loans.services.current_state_payments import (
    CurrentStatePaymentError,
    record_current_state_payment,
    void_current_state_payment,
)
from apps.tenant_apps.loans.services.economic_policies import (
    resolve_pawn_metal_interest_rate_policy,
)
from apps.tenant_apps.loans.services.current_state_payoff import (
    suggest_current_state_interest,
)
from apps.tenant_apps.loans.services.origination_summary import calculation_terms
from apps.tenant_apps.loans.services.directory_actions import loan_selection_actions

from .counter_navigation import preserve_counter_return
from apps.tenant_apps.loans.services.pawn_auctions import (
    completed_auction_shortfall,
    current_pawn_auction_eligible_on,
    open_pawn_loan_auction,
)
from apps.tenant_apps.loans.services.risk_snapshots import refresh_loan_risk_snapshot
from apps.tenant_apps.party.selectors import party_identification
from apps.tenant_apps.party.services.missing_details import (
    missing_detail_forms,
    save_missing_detail,
)

from .current_state_forms import (
    CurrentStateAgentClosureForm,
    CurrentStateAssignmentClosureForm,
    CurrentStateClosureForm,
    CurrentStateLostTicketClosureForm,
    CurrentStateOwnershipClosureForm,
    CurrentStateRepresentativeClosureForm,
    CurrentStateCollateralCorrectionForm,
    CurrentStateCancellationForm,
    CurrentStateCollateralEditFormSet,
    CurrentStateLoanEditForm,
    CurrentStateInterestConfirmationForm,
    CurrentStatePaymentForm,
    CurrentStatePayoffForm,
    CurrentStatePositionCorrectionForm,
    CurrentStateReleaseHoldForm,
    CurrentStateVoidPaymentForm,
    OtherClaimantNotices,
    OwnershipNoticeForm,
)


def _require_enabled(request):
    if not current_state_lending_enabled(request.loans_workspace):
        raise Http404("Current-state lending is not enabled.")


def _loan(request, pk):
    loan = get_object_or_404(
        PawnLoan.objects.select_related("borrower", "series", "license", "created_by"),
        pk=pk,
        workspace=request.loans_workspace,
    )
    try:
        balance = PawnLoanCurrentBalance.objects.get(
            loan=loan, source=PawnLoanCurrentBalance.Source.CURRENT_STATE
        )
    except PawnLoanCurrentBalance.DoesNotExist as exc:
        raise Http404("This loan is not a current-state loan.") from exc
    return loan, balance


def _detail_url(request, loan):
    return redirect(
        "workspace_loans:current_state_detail",
        workspace_slug=request.loans_workspace.slug,
        pk=loan.pk,
    )


def _auction_payment_ids(shortfall):
    if shortfall is None:
        return ()
    return (
        shortfall.current_state_sale.get("payment_id"),
        (shortfall.current_state_remittance or {}).get("payment_id"),
    )


def _recent_changes(loan):
    labels = {
        "CURRENT_STATE_ORIGINATED": "Loan recorded",
        "CURRENT_STATE_ACTIVATED": "Current balance accepted",
        "CURRENT_STATE_CORRECTED": "Loan or collateral details corrected",
        "REPAYMENT_RECORDED": "Payment recorded",
        "REVERSAL_RECORDED": "Reversal recorded",
        "RELEASE_COMPLETED": "Collateral returned",
        "CANCELLED": "Mistaken issuance cancelled",
    }
    changes = (
        loan.change_log.filter(event_kind__in=labels)
        .select_related("actor")
        .order_by("-pk")[:10]
    )
    hold_labels = {
        "RELEASE_HOLD_PLACED": "Release hold recorded",
        "RELEASE_HOLD_LIFTED": "Release hold lifted",
    }
    correction_labels = {
        "current-state-payment-void/1": "Payment voided",
        "current-state-release-correction/1": "Mistaken release corrected",
    }
    return [
        (
            correction_labels.get(change.metadata.get("profile"))
            or hold_labels.get(
                change.metadata.get("action"), labels[change.event_kind]
            ),
            change,
        )
        for change in changes
    ]


@loans_action_required("loan.disburse")
@never_cache
@require_http_methods(["GET", "POST"])
def create(request):
    _require_enabled(request)
    from .pawn_draft_actions import pawn_loan_create

    return pawn_loan_create(request)


@loans_action_required("data.edit")
@never_cache
@require_http_methods(["GET", "POST"])
@preserve_counter_return
def edit(request, pk):
    loan, balance = _loan(request, pk)
    if loan.state != "ACTIVE":
        raise Http404("Only active loans can be edited.")
    if request.method == "GET" and "rate_for" in request.GET:
        try:
            day = date.fromisoformat(request.GET.get("loan_date", ""))
            if day > timezone.localdate():
                raise ValueError
            policy = resolve_pawn_metal_interest_rate_policy(
                workspace_id=loan.workspace_id,
                license_id=loan.license_id,
                series_id=loan.series_id,
                metal=request.GET["rate_for"],
                as_of_date=day,
            )
        except ValueError:
            return JsonResponse({"rate": None})
        return JsonResponse({"rate": str(policy.monthly_interest_rate)})
    data = request.POST if request.method == "POST" else None
    form = CurrentStateLoanEditForm(
        data,
        loan=loan,
        initial={
            "borrower": loan.borrower_id,
            "loan_number": loan.loan_number,
            "loan_date": loan.loan_date,
            "principal_amount": loan.principal_amount,
            "tenure_months": loan.tenure_months,
            "principal_outstanding": balance.principal_outstanding,
            "interest_outstanding": balance.interest_outstanding,
            "fees_outstanding": balance.fees_outstanding,
            "position_date": balance.position_date,
            "expected_revision": balance.revision,
        },
    )
    adding = request.method == "POST" and request.POST.get("action") == "add_collateral"
    if adding:
        request.loans_workspace_access.require("loan.disburse")
        data = data.copy()
        try:
            total = int(data.get("collateral-TOTAL_FORMS", ""))
        except ValueError:
            total = 0
        data["collateral-TOTAL_FORMS"] = str(total + 1)
    collateral = CurrentStateCollateralEditFormSet(
        data,
        prefix="collateral",
        initial=[
            {
                "item_id": item.pk,
                "description": item.description,
                "quantity": item.quantity,
                "metal": item.metal,
                "gross_weight": item.gross_weight,
                "net_weight": item.net_weight,
                "purity_percentage": item.purity_percentage,
                "appraised_value": item.latest_appraised_value,
                "allocated_principal": item.allocated_principal,
                "monthly_interest_rate": item.monthly_interest_rate,
            }
            for item in loan.collateral_items.order_by("pk")
        ],
    )
    if (
        data is not None
        and form.is_valid()
        and form.cleaned_data["expected_revision"] != balance.revision
    ):
        form.add_error(None, "The current row changed; review it again.")
    if (
        request.method == "POST"
        and not adding
        and form.is_valid()
        and collateral.is_valid()
    ):
        values = form.cleaned_data.copy()
        borrower = values.pop("borrower")
        try:
            correct_current_state_position(
                loan.pk,
                actor=request.user,
                borrower_id=borrower.pk,
                monthly_interest_rate=loan.monthly_interest_rate,
                collateral=collateral.cleaned_data,
                **values,
            )
        except IntegrityError as exc:
            if getattr(
                getattr(exc.__cause__, "diag", None), "constraint_name", None
            ) != ("loans_pawn_workspace_number_uniq"):
                raise
            form.add_error("loan_number", "Another loan already uses this number.")
        except ValidationError as exc:
            if hasattr(exc, "error_dict") and "loan_number" in exc.error_dict:
                form.add_error("loan_number", exc.error_dict["loan_number"])
            else:
                form.add_error(None, exc.messages)
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            if any(not row.get("item_id") for row in collateral.cleaned_data):
                from apps.tenant_apps.loans.services.risk_snapshots import (
                    RiskSnapshotRefreshError,
                    refresh_loan_risk_snapshot,
                )

                messages.info(
                    request,
                    "Check the added articles in Vault and assign their storage location. Review interest and reprint the corrected ticket.",
                )
                try:
                    refresh_loan_risk_snapshot(loan.pk, as_of_date=timezone.localdate())
                except RiskSnapshotRefreshError:
                    messages.warning(
                        request,
                        "Monitoring needs a fresh assessment. Check valuation and prices.",
                    )
            messages.success(request, "Loan changes saved.")
            return _detail_url(request, loan)
    return render(
        request,
        "loans/pawn/routine_entry.html",
        {
            "loan": loan,
            "form": form,
            "formset": collateral,
            "editing_current_loan": True,
            "can_add_article": request.loans_workspace_access.can("loan.disburse"),
            "balance": balance,
        },
    )


@loans_workspace_required
@never_cache
@require_http_methods(["GET", "POST"])
@preserve_counter_return
def detail(request, pk):
    loan, balance = _loan(request, pk)
    borrower_form = None
    borrower_detail = None
    forms = _forms(loan, balance)
    shortfall = completed_auction_shortfall(loan)
    auction_payment_ids = _auction_payment_ids(shortfall)
    can_confirm_interest = (
        request.loans_workspace_access.can("data.edit") and not shortfall
    )
    interest_initial = {
        "expected_revision": balance.revision,
        "position_date": balance.position_date,
        "interest_outstanding": balance.interest_outstanding,
    }
    opening_items = (
        forms["items"]
        if can_confirm_interest
        and balance.interest_position is None
        and (loan.agreed_interest_terms or {}).get("interest_method") == "SIMPLE"
        and loan.advance_interest_deducted is not None
        and all(
            item.allocated_principal is not None
            and item.monthly_interest_rate is not None
            for item in forms["items"]
        )
        and (
            balance.position_date != loan.loan_date
            or balance.principal_outstanding != loan.principal_amount
            or balance.revision > 1
        )
        else ()
    )
    interest_options = {
        "prefix": "interest",
        "opening_items": opening_items,
        "show_advance": bool(loan.advance_interest_deducted),
    }
    payoff_form = CurrentStatePayoffForm(
        request.GET if "payoff_date" in request.GET else None
    )
    if payoff_form.is_bound and payoff_form.is_valid():
        interest_initial["position_date"] = payoff_form.cleaned_data["payoff_date"]
        try:
            interest = suggest_current_state_interest(
                loan, balance, payoff_date=payoff_form.cleaned_data["payoff_date"]
            )
        except ValueError as exc:
            payoff_form.add_error("payoff_date", str(exc))
        else:
            interest_initial["interest_outstanding"] = (
                balance.interest_outstanding + interest
            )
            forms["suggested_interest"] = interest
            forms["estimated_payoff"] = balance.total_due + interest
    forms["interest_form"] = CurrentStateInterestConfirmationForm(
        initial=interest_initial, **interest_options
    )
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "add-borrower-detail":
                borrower_detail = request.POST.get("detail_kind")
                borrower_form = save_missing_detail(
                    party=loan.borrower,
                    kind=borrower_detail,
                    data=request.POST,
                    files=request.FILES,
                    actor=request.user,
                )
                if borrower_form is None:
                    messages.success(request, "Borrower details saved.")
                    return redirect(
                        reverse(
                            "workspace_loans:current_state_detail",
                            args=[request.loans_workspace.slug, loan.pk],
                            fragment="borrower-heading",
                        )
                    )
            elif action == "refresh-monitoring":
                assert_loans_setup_access(request)
                refresh_loan_risk_snapshot(loan.pk, as_of_date=timezone.localdate())
                messages.success(request, "Loan monitoring refreshed.")
                return _detail_url(request, loan)
            elif action == "confirm-interest":
                form = CurrentStateInterestConfirmationForm(
                    request.POST, **interest_options
                )
                forms["interest_form"] = form
                if form.is_valid():
                    confirm_current_state_interest(
                        loan.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(
                        request,
                        "Outstanding interest confirmed. No payment was recorded.",
                    )
                    return _detail_url(request, loan)
            elif action == "payment":
                form = CurrentStatePaymentForm(request.POST, prefix="payment")
                forms["payment_form"] = form
                if form.is_valid():
                    try:
                        record_current_state_payment(
                            loan.pk, actor=request.user, **form.cleaned_data
                        )
                    except CurrentStatePaymentError as exc:
                        form.add_error(exc.field, str(exc))
                    else:
                        messages.success(request, "Payment recorded.")
                        return redirect(
                            reverse(
                                "workspace_loans:current_state_detail",
                                args=[request.loans_workspace.slug, loan.pk],
                                query={"tab": "payments"},
                                fragment="payments",
                            )
                        )
            elif action == "position-correction":
                form = CurrentStatePositionCorrectionForm(
                    request.POST, prefix="position"
                )
                forms["position_form"] = form
                if form.is_valid():
                    correct_current_state_position(
                        loan.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(request, "Current loan position corrected.")
                    return _detail_url(request, loan)
            elif action == "collateral-correction":
                item = get_object_or_404(
                    loan.collateral_items, pk=request.POST.get("item_id")
                )
                form = CurrentStateCollateralCorrectionForm(
                    request.POST, prefix=f"item-{item.pk}"
                )
                forms["collateral_forms"][item.pk] = form
                forms["corrected_item_id"] = item.pk
                if form.is_valid():
                    correct_current_state_collateral(
                        item.pk, actor=request.user, **form.cleaned_data
                    )
                    messages.success(request, "Collateral details corrected.")
                    return _detail_url(request, loan)
            elif action in {
                "close",
                "close-agent",
                "close-lost-ticket",
                "close-representative",
                "close-assignment",
                "close-ownership",
            }:
                prefix, form_key, form_type = {
                    "close": ("close", "closure_form", CurrentStateClosureForm),
                    "close-agent": (
                        "agent",
                        "agent_closure_form",
                        CurrentStateAgentClosureForm,
                    ),
                    "close-lost-ticket": (
                        "lost-ticket",
                        "lost_ticket_closure_form",
                        CurrentStateLostTicketClosureForm,
                    ),
                    "close-representative": (
                        "representative",
                        "representative_closure_form",
                        CurrentStateRepresentativeClosureForm,
                    ),
                    "close-assignment": (
                        "assignment",
                        "assignment_closure_form",
                        CurrentStateAssignmentClosureForm,
                    ),
                    "close-ownership": (
                        "ownership",
                        "ownership_closure_form",
                        CurrentStateOwnershipClosureForm,
                    ),
                }[action]
                if action != "close":
                    request.loans_workspace_access.require("workspace.settings.manage")
                form = form_type(
                    request.POST, prefix=prefix, auction=forms["open_auction"]
                )
                forms[form_key] = form
                adding_notice = False
                notices_valid = True
                ownership = None
                if action == "close-ownership":
                    borrower_notice = OwnershipNoticeForm(
                        request.POST, prefix="ownership-borrower"
                    )
                    claimants = OtherClaimantNotices(
                        request.POST, prefix="ownership-others"
                    )
                    adding_notice = "add_claimant_notice" in request.POST
                    if adding_notice and claimants.management_form.is_valid():
                        if claimants.total_form_count() < claimants.max_num:
                            data = request.POST.copy()
                            data["ownership-others-TOTAL_FORMS"] = str(
                                claimants.total_form_count() + 1
                            )
                            claimants = OtherClaimantNotices(
                                data, prefix=claimants.prefix
                            )
                    forms["ownership_borrower_notice"] = borrower_notice
                    forms["ownership_claimant_notices"] = claimants
                    if not adding_notice:
                        notices_valid = all(
                            (borrower_notice.is_valid(), claimants.is_valid())
                        )
                if not adding_notice and form.is_valid() and notices_valid:
                    representative = None
                    assignment = None
                    if action == "close-representative":
                        representative = {
                            "name": form.cleaned_data["representative_name"],
                            "court_order_reference": form.cleaned_data[
                                "court_order_reference"
                            ],
                            "declaration_reference": form.cleaned_data[
                                "declaration_reference"
                            ],
                            "bond_reference": form.cleaned_data["bond_reference"],
                        }
                    if action == "close-assignment":
                        assignment = {
                            field: form.cleaned_data[field]
                            for field in ASSIGNMENT_HANDOVER_FIELDS
                        }
                    if action == "close-ownership":
                        ownership = {
                            "name": form.cleaned_data["name"],
                            "declaration_reference": form.cleaned_data[
                                "declaration_reference"
                            ],
                            "borrower_notice": borrower_notice.cleaned_data,
                            "claimant_notices": [
                                notice for notice in claimants.cleaned_data if notice
                            ],
                        }
                    result = close_current_state_loan(
                        loan.pk,
                        actor=request.user,
                        effective_date=form.cleaned_data["effective_date"],
                        expected_revision=form.cleaned_data["expected_revision"],
                        settlement_amount=form.cleaned_data["settlement_amount"],
                        expected_custody_revision=form.cleaned_data[
                            "expected_custody_revision"
                        ],
                        confirmed_borrower_id=form.cleaned_data["expected_borrower_id"],
                        paid_by=form.cleaned_data["paid_by"],
                        agent_name=form.cleaned_data.get("agent_name", ""),
                        agent_declaration_reference=form.cleaned_data.get(
                            "agent_declaration_reference", ""
                        ),
                        lost_ticket_declaration_reference=form.cleaned_data.get(
                            "lost_ticket_declaration_reference", ""
                        ),
                        lost_ticket_security_reference=form.cleaned_data.get(
                            "lost_ticket_security_reference", ""
                        ),
                        representative_evidence=representative,
                        assignment_evidence=assignment,
                        ownership_evidence=ownership,
                        expected_auction_id=form.cleaned_data.get(
                            "expected_auction_id"
                        ),
                        auction_clearance_reference=form.cleaned_data.get(
                            "auction_clearance_reference", ""
                        ),
                        request_key=None,
                    )
                    messages.success(request, "Loan closed and collateral returned.")
                    return redirect(
                        reverse(
                            "workspace_loans:current_state_detail",
                            args=[request.loans_workspace.slug, loan.pk],
                            query={"tab": "documents", "release": result.release.pk},
                            fragment="release-complete",
                        )
                    )
            elif action in {"place-release-hold", "lift-release-hold"}:
                form = CurrentStateReleaseHoldForm(request.POST, prefix="hold")
                forms["release_hold_form"] = form
                if form.is_valid():
                    held = action == "place-release-hold"
                    set_current_state_release_hold(
                        loan.pk, actor=request.user, held=held, **form.cleaned_data
                    )
                    messages.success(
                        request,
                        "Release hold recorded." if held else "Release hold lifted.",
                    )
                    return redirect(
                        reverse(
                            "workspace_loans:current_state_detail",
                            args=[request.loans_workspace.slug, loan.pk],
                            query={"tab": "payments"},
                        )
                    )
            else:
                raise ValueError("Choose a supported current-state action.")
        except (ValueError, ValidationError) as exc:
            forms["action_error"] = str(exc)
    forms["collateral_rows"] = [
        (item, forms["collateral_forms"][item.pk]) for item in forms["items"]
    ]
    access = request.loans_workspace_access
    borrower_identity = party_identification(loan.borrower)
    can_edit_borrower = access.can("contact.edit") or access.can("data.edit")
    borrower_forms = (
        missing_detail_forms(loan.borrower, borrower_identity)
        if can_edit_borrower and workspace_activity(request.loans_workspace).can_write
        else {}
    )
    if borrower_form is not None:
        borrower_forms[borrower_detail] = borrower_form
    custody = {item.custody_state for item in forms["items"]}
    risk = (
        LoanRiskSnapshot.objects.filter(loan=loan).first()
        if loan.state == "ACTIVE"
        else None
    )
    today = timezone.localdate()
    risk_is_current = bool(risk and snapshot_is_current(risk, today))
    monitoring_inputs = (
        resolve_monitoring_valuation_inputs(loan, as_of_date=today)
        if loan.state == "ACTIVE"
        else None
    )
    if risk_is_current:
        valuation = risk.source_provenance.get("valuation", {})
        policy_id = monitoring_inputs.policy.pk if monitoring_inputs.policy else None
        risk_is_current = valuation.get(
            "monitoring_policy_id"
        ) == policy_id and valuation.get("method", "") == (
            monitoring_inputs.method or ""
        )
    blocked_ids = unresolved_physical_verification_item_ids(
        item.pk for item in forms["items"]
    )
    forms["blocked_ids"] = blocked_ids
    if request.method == "POST" and request.POST.get("action", "").startswith("close"):
        # Every unsuccessful handover needs a fresh physical confirmation.
        for key, bound in forms.items():
            if key.endswith("closure_form") and bound.is_bound:
                data = bound.data.copy()
                for name in bound.fields:
                    if name.endswith("_handover_confirmed"):
                        data.pop(bound.add_prefix(name), None)
                bound.data = data
                if bound.errors:
                    forms.setdefault(
                        "action_error", "Check the handover details and confirm again."
                    )
    can_close = (
        not blocked_ids
        and access.can("loan.release")
        and not balance.release_hold_reference
        and (balance.total_due == 0 or access.can("loan.repay"))
        and bool(forms["items"])
        and all(item.custody_state == "IN_VAULT" for item in forms["items"])
    )
    show_saved_confirmation = (
        request.method == "GET"
        and request.session.get("current_state_loan_saved") == loan.pk
    )
    if show_saved_confirmation:
        request.session.pop("current_state_loan_saved")
    tabs = (
        ("overview", "Overview"),
        ("payments", "Payments"),
        ("collateral", "Collateral"),
        ("documents", "Documents & history"),
    )
    active_tab = request.GET.get("tab", "overview")
    if active_tab not in dict(tabs):
        active_tab = "overview"
    if borrower_form is not None:
        active_tab = "overview"
    elif request.POST.get("action") == "collateral-correction":
        active_tab = "collateral"
    elif payoff_form.is_bound or request.POST.get("action") in {
        "payment",
        "close",
        "close-agent",
        "close-lost-ticket",
        "close-representative",
        "close-assignment",
        "close-ownership",
        "confirm-interest",
        "place-release-hold",
        "lift-release-hold",
    }:
        active_tab = "payments"
    elif request.POST.get("action") == "position-correction":
        active_tab = "overview"
    releases = loan.releases.order_by("-pk").select_related("reversal")
    completed_release = None
    release_id = request.GET.get("release")
    if active_tab == "documents" and loan.state == "CLOSED" and release_id:
        completed_release = next(
            (
                release
                for release in releases
                if str(release.pk) == release_id
                and release.loan_event_id is None
                and not getattr(release, "reversal", None)
            ),
            None,
        )
    payout = retained_payout(loan)
    interest_terms = loan.agreed_interest_terms or retained_agreed_interest(
        loan, payout
    )
    advance_deducted, fees_deducted = original_payout_deductions(loan, payout)
    cash_paid = None
    if active_tab == "overview" and loan.state != "CANCELLED":
        origin = loan.change_log.filter(
            event_kind="CURRENT_STATE_ORIGINATED",
            metadata__payout__isnull=False,
        ).first()
        if origin is not None:
            cash_paid = current_payout_cash(origin).paid
    can_void_payment = (
        access.can("workspace.settings.manage") and loan.state == "ACTIVE"
    )
    can_correct_payments = can_void_payment and any(
        payment.status == PawnLoanPayment.Status.RECORDED
        and payment.pk not in auction_payment_ids
        for payment in forms["payments"]
    )
    voided_payment_key = request.GET.get("voided_payment")
    replacement_available = (
        can_void_payment
        and bool(voided_payment_key)
        and any(
            str(payment.pk) == voided_payment_key
            and payment.status == PawnLoanPayment.Status.VOID
            for payment in forms["payments"]
        )
    )
    return render(
        request,
        "loans/current_state/detail.html",
        {
            "loan": loan,
            "borrower_identity": borrower_identity,
            "borrower_detail_forms": borrower_forms,
            "agreed_calculation_rules": (
                calculation_terms(interest_terms, include_context=False)
                if interest_terms
                else ()
            ),
            "advance_interest_deducted": advance_deducted,
            "fees_deducted_at_payout": fees_deducted,
            "original_cash_paid": cash_paid,
            "series_navigation": get_pawn_loan_series_navigation(loan),
            "source_snapshots": (
                loan_source_snapshots(loan) if access.can("data.view") else ()
            ),
            "tabs": tabs,
            "active_tab": active_tab,
            "can_edit_borrower": can_edit_borrower,
            "can_manage_storage": access.can(LOANS_OWNER_ACTION),
            "balance": balance,
            "can_cancel_issuance": access.can("workspace.settings.manage")
            and current_issuance_to_cancel(loan, balance) is not None,
            "issuance_cancellation": (
                issuance_cancellations().filter(loan=loan).first()
                if loan.state == "CANCELLED"
                else None
            ),
            "risk": risk,
            "risk_is_current": risk_is_current,
            "risk_financial_usable": risk_is_current
            and snapshot_financial_usable(risk),
            "risk_coverage_usable": not blocked_ids
            and risk_is_current
            and snapshot_coverage_usable(risk),
            "monitoring_inputs": monitoring_inputs,
            "can_record_payment": (
                access.can("loan.repay")
                and balance.total_due > 0
                and not balance.interest_review_required
            ),
            "can_close": can_close,
            "can_print_second_reminder": "second_reminder"
            in loan_selection_actions(
                loan,
                has_items=bool(custody),
                has_outstanding_items=bool(custody - {"WITH_CUSTOMER"}),
                pledge_sold="AUCTION_DISPOSED" in custody,
            ),
            "auction_shortfall": shortfall,
            "auction_payment_ids": auction_payment_ids,
            "auctions": loan.auctions.order_by("-attempt_number"),
            "can_prepare_auction": (
                access.can("workspace.settings.manage")
                and loan.state == "ACTIVE"
                and loan.loan_date
                and balance.total_due
                and not balance.release_hold_reference
                and not forms["open_auction"]
                and all(item.custody_state == "IN_VAULT" for item in forms["items"])
                and today >= current_pawn_auction_eligible_on(loan)
            ),
            "can_manage_release_hold": access.can("workspace.settings.manage"),
            "can_renew": (
                loan.state == "ACTIVE"
                and balance.principal_outstanding > 0
                and not balance.release_hold_reference
                and not blocked_ids
                and current_state_lending_enabled(request.loans_workspace)
                and all(
                    access.can(action)
                    for action in ("data.create", "loan.disburse", "loan.release")
                )
                and bool(forms["items"])
                and all(item.custody_state == "IN_VAULT" for item in forms["items"])
            ),
            "renewed_to": getattr(loan, "renewal_as_source", None),
            "renewed_from": getattr(loan, "origin_renewal", None),
            "can_void_payment": can_void_payment,
            "can_correct_payments": can_correct_payments,
            "replacement_available": replacement_available,
            "posted_action": request.POST.get("action"),
            "selected_action": request.GET.get("action"),
            "show_saved_confirmation": show_saved_confirmation,
            "can_record_another": request.loans_workspace_access.can("loan.disburse"),
            "payoff_form": payoff_form,
            "can_confirm_interest": can_confirm_interest,
            "can_view_loan_health": request.loans_workspace_access.can(
                LOANS_SETUP_ACTION
            ),
            "releases": releases,
            "completed_release": completed_release,
            "completed_release_payment": (
                current_release_payment(completed_release)
                if completed_release
                else None
            ),
            "recent_changes": _recent_changes(loan),
            "issued_tickets": (
                LoanDocumentIssue.objects.filter(
                    workspace_id=loan.workspace_id,
                    source_type="PawnLoan",
                    source_id=str(loan.pk),
                    document_type="loan_ticket",
                    issue_kind=LoanDocumentIssue.Kind.OFFICIAL,
                )
                .only("issued_at", "source_fingerprint")
                .order_by("-issued_at", "-pk")
                if active_tab == "documents"
                else ()
            ),
            **forms,
        },
    )


@loans_action_required("workspace.settings.manage")
@never_cache
@require_http_methods(["GET", "POST"])
@preserve_counter_return
def cancel_issuance(request, pk):
    loan, balance = _loan(request, pk)
    if request.method == "GET" and current_issuance_to_cancel(loan, balance) is None:
        raise Http404("This loan does not support mistaken issuance cancellation.")
    items = list(loan.collateral_items.order_by("pk"))
    form = CurrentStateCancellationForm(
        request.POST if request.method == "POST" else None,
        initial={
            "expected_revision": balance.revision,
            "expected_custody_revision": release_custody_revision(items),
        },
    )
    if form.is_valid():
        try:
            cancel_mistaken_current_issuance(
                loan.pk, actor=request.user, **form.cleaned_data
            )
        except (ValueError, ValidationError) as exc:
            form.add_error(
                None, exc.messages if isinstance(exc, ValidationError) else str(exc)
            )
        else:
            messages.success(
                request, "Mistaken issuance cancelled. The ticket number is retained."
            )
            return _detail_url(request, loan)
    return render(
        request,
        "loans/current_state/issuance_cancellation.html",
        {
            "loan": loan,
            "balance": balance,
            "items": items,
            "form": form,
        },
    )


@loans_action_required("workspace.settings.manage")
@never_cache
@require_http_methods(["GET", "POST"])
@preserve_counter_return
def void_payment(request, pk, payment_pk):
    loan, balance = _loan(request, pk)
    payment = get_object_or_404(PawnLoanPayment, pk=payment_pk, loan=loan)
    form = CurrentStateVoidPaymentForm(
        request.POST if request.method == "POST" else None,
        initial={"expected_revision": balance.revision},
    )
    if form.is_valid():
        try:
            void_current_state_payment(
                payment.pk, actor=request.user, **form.cleaned_data
            )
        except (ValueError, ValidationError) as exc:
            errors = exc.messages if isinstance(exc, ValidationError) else [str(exc)]
            for message in errors:
                form.add_error(None, message)
            payment.refresh_from_db()
            balance.refresh_from_db()
            loan.refresh_from_db()
        else:
            balance.refresh_from_db(fields=("interest_review_required",))
            if balance.interest_review_required:
                messages.warning(
                    request,
                    "Payment voided. Confirm outstanding interest before taking another payment or releasing collateral.",
                )
            else:
                messages.success(
                    request, "Payment voided and accepted balance restored."
                )
            return redirect(
                reverse(
                    "workspace_loans:current_state_detail",
                    args=[request.workspace.slug, loan.pk],
                    query={
                        "tab": "payments",
                        "action": "correct-payment",
                        "voided_payment": payment.pk,
                    },
                    fragment=f"payment-{payment.pk}",
                )
            )
    blocked_reason = ""
    if payment.status != PawnLoanPayment.Status.RECORDED:
        blocked_reason = "This payment is already voided."
    elif loan.state != "ACTIVE":
        blocked_reason = "Only active loan payments can be voided here."
    elif payment.pk in _auction_payment_ids(completed_auction_shortfall(loan)):
        blocked_reason = "Review the auction record to correct its remittance."
    return render(
        request,
        "loans/current_state/payment_void.html",
        {
            "loan": loan,
            "payment": payment,
            "balance": balance,
            "form": form,
            "blocked_reason": blocked_reason,
            "projected_total": balance.total_due + payment.total_paid,
        },
    )


def _forms(loan, balance):
    position_initial = {
        "loan_date": loan.loan_date,
        "principal_amount": loan.principal_amount,
        "monthly_interest_rate": loan.monthly_interest_rate,
        "tenure_months": loan.tenure_months,
        "principal_outstanding": balance.principal_outstanding,
        "interest_outstanding": balance.interest_outstanding,
        "fees_outstanding": balance.fees_outstanding,
        "position_date": balance.position_date,
        "expected_revision": balance.revision,
    }
    items = list(
        loan.collateral_items.select_related(
            "current_storage_location__parent__parent__parent__parent"
        )
        .order_by("pk")
        .prefetch_related("photos")
    )
    collateral_forms = {
        item.pk: CurrentStateCollateralCorrectionForm(
            prefix=f"item-{item.pk}",
            initial={
                "description": item.description,
                "quantity": item.quantity,
                "metal": item.metal,
                "gross_weight": item.gross_weight,
                "net_weight": item.net_weight,
                "purity_percentage": item.purity_percentage,
                "appraised_value": item.latest_appraised_value,
                "expected_revision": balance.revision,
            },
        )
        for item in items
    }
    closure_initial = {
        "expected_revision": balance.revision,
        "settlement_amount": balance.total_due,
        "expected_custody_revision": release_custody_revision(items),
        "expected_borrower_id": loan.borrower_id,
    }
    auction = open_pawn_loan_auction(loan) if loan.state == "ACTIVE" else None
    return {
        "items": items,
        "open_auction": auction,
        "payments": loan.current_state_payments.order_by("-payment_date", "-pk"),
        "payment_form": CurrentStatePaymentForm(
            prefix="payment", initial={"expected_revision": balance.revision}
        ),
        "position_form": CurrentStatePositionCorrectionForm(
            prefix="position", initial=position_initial
        ),
        "collateral_forms": collateral_forms,
        "closure_form": CurrentStateClosureForm(
            prefix="close",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "agent_closure_form": CurrentStateAgentClosureForm(
            prefix="agent",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "lost_ticket_closure_form": CurrentStateLostTicketClosureForm(
            prefix="lost-ticket",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "representative_closure_form": CurrentStateRepresentativeClosureForm(
            prefix="representative",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "assignment_closure_form": CurrentStateAssignmentClosureForm(
            prefix="assignment",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "ownership_closure_form": CurrentStateOwnershipClosureForm(
            prefix="ownership",
            initial=closure_initial.copy(),
            auction=auction,
        ),
        "ownership_borrower_notice": OwnershipNoticeForm(prefix="ownership-borrower"),
        "ownership_claimant_notices": OtherClaimantNotices(prefix="ownership-others"),
        "action_error": "",
        "release_hold_form": CurrentStateReleaseHoldForm(
            prefix="hold", initial={"expected_revision": balance.revision}
        ),
    }
