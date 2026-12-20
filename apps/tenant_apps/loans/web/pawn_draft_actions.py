from .counter_navigation import preserve_counter_return

"""Ordinary Django adapters for PawnLoan draft origination."""

from dataclasses import replace
from decimal import Decimal

from django.contrib import messages
from django import forms
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache

from apps.tenant_apps.loans.access import (
    legacy_pawn_origination_required,
    loans_workspace_required,
    loans_action_required,
)
from apps.tenant_apps.loans.domain import (
    CollateralEconomicsError,
    LoanDocumentKind,
    PawnLoanState,
)
from apps.tenant_apps.loans.forms import (
    collateral_draft_inputs,
    PawnCollateralDraftFormSet,
    PawnCollateralPhotoForm,
    PawnDraftForm,
    PawnDraftSplitForm,
    PawnTransitionReasonForm,
    PawnImmediateCompletionForm,
    PawnCurrentStateConfirmationForm,
)
from apps.tenant_apps.loans.domain.series_numbering import format_ticket_reference
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.services.origination_settings import (
    collateral_photos_required,
)
from apps.tenant_apps.loans.services import (
    CreatePawnDraftCommand,
    DraftCollateralPhotoInput,
    NumberAllocationError,
    PawnCollateralMediaError,
    PawnDraftError,
    PawnLifecycleError,
    UpdatePawnDraftCommand,
    append_collateral_photo,
    approve_pawn_loan,
    cancel_pawn_loan,
    preview_number,
    reopen_pawn_loan,
    resolve_pawn_draft_economics,
    update_pawn_draft_with_photos,
)
from apps.tenant_apps.loans.services.pawn_draft_split import (
    PawnDraftSplitError,
    preview_pawn_draft_split,
    split_pawn_draft,
)
from apps.tenant_apps.loans.services.draft_submissions import (
    draft_submission_id,
    new_draft_submission,
    saved_draft_submission,
    submit_new_draft,
    submit_and_complete_new_loan,
)
from apps.tenant_apps.loans.services.current_state_payout_review import (
    PayoutReviewRequired,
    payout_review_token,
)
from .routine_entry import routine_entry_context


def _pawn_loan_for_workspace(request, pk):
    return get_object_or_404(
        PawnLoan.objects.select_related(
            "borrower", "license", "series"
        ).prefetch_related("collateral_items", "collateral_items__photos"),
        pk=pk,
        workspace=request.loans_workspace,
    )


def _payout_quote_token(request, resolved, *, series_id, loan_date, submission):
    workspace = request.loans_workspace
    actor = request.user
    return payout_review_token(
        resolved,
        workspace_id=workspace.pk,
        series_id=series_id,
        loan_date=loan_date,
        actor_id=actor.pk,
        submission_id=draft_submission_id(submission, workspace=workspace, actor=actor),
    )


@loans_workspace_required
@never_cache
@require_POST
def pawn_draft_amounts(request):
    """Non-mutating quote using the same forms and calculator as Save/Review."""
    loan = None
    if request.POST.get("draft"):
        request.loans_workspace_access.require("data.edit")
        loan = get_object_or_404(
            PawnLoan,
            workspace=request.loans_workspace,
            pk=(
                request.POST.get("draft")
                if request.POST.get("draft", "").isdecimal()
                else 0
            ),
            state=PawnLoanState.DRAFT.value,
        )
    else:
        request.loans_workspace_access.require("data.create")
    from apps.tenant_apps.loans.current_state_rollout import (
        current_state_lending_enabled,
    )

    current_entry = loan is None and current_state_lending_enabled(
        request.loans_workspace
    )
    identity = forms.IntegerField(min_value=0)
    try:
        key = identity.clean(request.POST.get("request_key"))
        count = forms.IntegerField(min_value=1, max_value=100).clean(
            request.POST.get("collateral-TOTAL_FORMS")
        )
    except ValidationError:
        return render(
            request,
            "loans/pawn/_draft_amounts.html",
            {
                "amounts_state": "attention",
                "amounts_errors": ["Check the collateral rows and try again."],
            },
            status=400,
        )
    # Only scope/date and collateral affect this calculation. Customer/product
    # validation still belongs to the eventual Save/Review command.
    form = PawnDraftForm(
        request.POST,
        workspace=request.loans_workspace,
        instance=loan,
        confirm_ltv=current_entry,
        can_override_ltv=request.loans_workspace_access.can("loan.ltv.override"),
    )
    for name in ("borrower", "product_version", "tenure_months"):
        del form.fields[name]
    items = {str(item.pk): item for item in loan.collateral_items.all()} if loan else {}
    initial = []
    for index in range(count):
        item_id = request.POST.get(f"collateral-{index}-collateral_item_id", "")
        if item_id and item_id not in items:
            return render(
                request,
                "loans/pawn/_draft_amounts.html",
                {
                    "request_key": key,
                    "amounts_state": "attention",
                    "amounts_errors": [
                        "A collateral item no longer matches this draft. Reload the draft before continuing."
                    ],
                },
            )
        item = items.get(item_id)
        initial.append(
            {
                "interest_rate_override": item.interest_rate_override if item else None,
                "interest_override_reason": (
                    item.interest_override_reason if item else ""
                ),
            }
        )
    formset = PawnCollateralDraftFormSet(
        request.POST,
        prefix="collateral",
        initial=initial,
        form_kwargs={
            "can_override_interest": request.loans_workspace_access.can("loan.approve")
        },
    )
    context = {
        "request_key": key,
        "amounts_state": "incomplete",
        "amounts_errors": [],
        "current_state_entry": current_entry,
    }
    form_valid, rows_valid = form.is_valid(), formset.is_valid()
    if not form_valid or not rows_valid:
        errors = []
        attention = False
        for bound, prefix in [
            (form, ""),
            *(
                (row, f"Item {i + 1} · ")
                for i, row in enumerate(formset.forms)
                if not row.cleaned_data.get("DELETE")
            ),
        ]:
            for name, messages_ in bound.errors.as_data().items():
                for error in messages_:
                    attention |= error.code != "required"
                    label = (
                        bound.fields[name].label
                        if name in bound.fields
                        else "Collateral"
                    )
                    errors.extend(
                        f"{prefix}{label}: {message}" for message in error.messages
                    )
        if formset.non_form_errors():
            attention = True
            errors.extend(formset.non_form_errors())
        context.update(
            amounts_state="attention" if attention else "incomplete",
            amounts_errors=errors,
        )
    else:
        try:
            collateral = collateral_draft_inputs(formset)
            if not collateral:
                raise ValueError("Add at least one collateral item.")
            series = form.cleaned_data["series"]
            context["economics_preview"] = resolve_pawn_draft_economics(
                workspace_id=request.loans_workspace.pk,
                license_id=series.license_id,
                series_id=series.pk,
                as_of_date=form.cleaned_data["loan_date"],
                collateral=collateral,
                ltv_override_ratio=form.cleaned_data.get("ltv_override_ratio"),
                ltv_override_reason=form.cleaned_data.get("ltv_override_reason", ""),
                confirm_ltv_exception=form.cleaned_data.get(
                    "confirm_ltv_exception", False
                ),
                current_settings=current_entry,
            )
            if (
                current_entry
                and request.POST.get("submission_token")
                and request.loans_workspace_access.can("loan.disburse")
            ):
                context["payout_review"] = _payout_quote_token(
                    request,
                    context["economics_preview"],
                    series_id=series.pk,
                    loan_date=form.cleaned_data["loan_date"],
                    submission=request.POST["submission_token"],
                )
        except (ValueError, ValidationError) as exc:
            context.update(amounts_state="attention", amounts_errors=[str(exc)])
        else:
            context["amounts_state"] = "calculated"
    return render(request, "loans/pawn/_draft_amounts.html", context)


@loans_action_required("data.create")
@never_cache
@preserve_counter_return
def pawn_loan_create(request):
    from apps.tenant_apps.loans.current_state_rollout import (
        current_state_lending_enabled,
    )

    from .entry_presentation import entry_presentation, presentation_errors

    current_state = current_state_lending_enabled(request.loans_workspace)
    selected, presentation = entry_presentation(request, current_state=current_state)
    request.loan_entry_presentation = presentation
    if presentation["entry_path_blocked"]:
        return render(
            request,
            "loans/pawn/entry_path_setup_required.html",
            {
                "message": presentation["entry_change_error"],
                "can_manage_loan_setup": request.loans_workspace_access.can(
                    "workspace.settings.manage"
                ),
            },
        )
    if selected == "paper":
        from .recorded_history import paper_history_entry

        return paper_history_entry(request)
    token = (
        request.POST.get("submission_token", "") if request.method == "POST" else None
    )
    token_error = None
    if request.method == "POST" and not presentation["entry_changing"]:
        try:
            saved = saved_draft_submission(
                workspace=request.loans_workspace, actor=request.user, token=token
            )
        except ValueError as exc:
            token_error = str(exc)
        else:
            if saved is not None:
                return _draft_submission_redirect(request, saved, created=False)
    readiness = get_pawn_draft_readiness(request.loans_workspace)
    if not readiness["ready"]:
        return render(
            request,
            "loans/pawn/blocked.html",
            {
                "readiness": readiness,
                "can_manage_loan_setup": request.loans_workspace_access.can(
                    "workspace.settings.manage"
                ),
            },
        )
    initial = {"loan_date": timezone.localdate()}
    if request.method == "GET" and request.GET.get("party"):
        initial["borrower"] = request.GET["party"]
    if request.method == "GET" and request.GET.get("series"):
        initial["series"] = request.GET["series"]
    form = PawnDraftForm(
        request.POST if request.method == "POST" else None,
        workspace=request.loans_workspace,
        initial=initial,
        confirm_ltv=current_state,
        automatic_product=current_state,
        can_override_ltv=request.loans_workspace_access.can("loan.ltv.override"),
    )
    if (
        presentation["entry_changing"]
        and not form.recorded_terms
        and not form.data.get("tenure_months")
    ):
        try:
            series = form.fields["series"].clean(form.data.get("series"))
            loan_date = form.fields["loan_date"].clean(form.data.get("loan_date"))
        except ValidationError:
            pass
        else:
            if series:
                from apps.tenant_apps.loans.services.current_lending_settings import (
                    resolve_entry_lending_terms,
                )
                from apps.tenant_apps.loans.services.economic_policies import (
                    PawnEconomicPolicyError,
                )

                try:
                    terms = resolve_entry_lending_terms(
                        workspace_id=request.loans_workspace.pk,
                        license_id=series.license_id,
                        series_id=series.pk,
                        as_of_date=loan_date,
                        current_settings=current_state,
                    )
                except PawnEconomicPolicyError:
                    pass
                else:
                    tenure = terms["default_tenure_months"]
                    if tenure:
                        form.data = form.data.copy()
                        form.data["tenure_months"] = str(tenure)
    from .direct_entry_layout import direct_entry_layout_context

    layout_context = direct_entry_layout_context(request, form)
    collateral_post = request.POST.copy() if request.method == "POST" else None
    adding = (
        collateral_post is not None
        and collateral_post.get("action") == "add_collateral"
    )
    if adding:
        try:
            collateral_post["collateral-TOTAL_FORMS"] = str(
                min(100, int(collateral_post.get("collateral-TOTAL_FORMS", "1")) + 1)
            )
        except ValueError:
            pass
    formset = PawnCollateralDraftFormSet(
        collateral_post,
        request.FILES or None,
        prefix="collateral",
        form_kwargs={
            "can_override_interest": request.loans_workspace_access.can("loan.approve"),
            "recorded_terms": form.recorded_terms,
        },
    )
    can_complete_new_loan = (
        request.loans_workspace_access.can("loan.disburse")
        if current_state
        else _can_review_payout(request)
    )
    completion_data = (
        request.POST
        if request.method == "POST" and request.POST.get("action") == "complete"
        else None
    )
    completion_form = (
        PawnCurrentStateConfirmationForm(
            completion_data,
            recorded_terms=form.recorded_terms,
            initial=(
                {
                    name: request.POST.get(name)
                    for name in (
                        PawnCurrentStateConfirmationForm.balance_fields
                        + PawnCurrentStateConfirmationForm.calculation_fields
                        + PawnCurrentStateConfirmationForm.payout_fields
                    )
                }
                if form.recorded_terms and completion_data is None
                else None
            ),
        )
        if current_state
        else PawnImmediateCompletionForm(
            completion_data, initial={"effective_date": timezone.localdate()}
        )
    )
    economics_preview = None
    payout_review = ""
    if request.method == "GET" or (presentation["entry_changing"] and not token):
        token = new_draft_submission(
            workspace=request.loans_workspace, actor=request.user
        )
    if token_error:
        form.add_error(None, token_error)
    if presentation["entry_changing"]:
        presentation_errors(form, formset)
    if (
        request.method == "POST"
        and not adding
        and not presentation["entry_changing"]
        and form.is_valid()
        and formset.is_valid()
    ):
        command = _create_command(request.loans_workspace.pk, form, formset)
        loan = None
        try:
            if request.POST.get("action") == "preview":
                if form.recorded_terms:
                    raise ValueError(
                        "Review the original agreement and accepted balance before saving."
                    )
                economics_preview = resolve_pawn_draft_economics(
                    workspace_id=request.loans_workspace.pk,
                    license_id=command.license_id,
                    series_id=command.series_id,
                    as_of_date=command.loan_date,
                    collateral=command.collateral,
                    ltv_override_ratio=command.ltv_override_ratio,
                    ltv_override_reason=command.ltv_override_reason,
                    confirm_ltv_exception=command.confirm_ltv_exception,
                    current_settings=current_state,
                )
                if current_state and can_complete_new_loan:
                    payout_review = _payout_quote_token(
                        request,
                        economics_preview,
                        series_id=command.series_id,
                        loan_date=command.loan_date,
                        submission=token,
                    )
            elif request.POST.get("action") == "complete":
                if current_state:
                    request.loans_workspace_access.require("loan.disburse")
                if completion_form.is_valid():
                    if form.recorded_terms:
                        command = replace(
                            command,
                            agreed_interest_terms=completion_form.cleaned_data.get(
                                "agreed_interest_terms"
                            ),
                            advance_interest_deducted=completion_form.cleaned_data.get(
                                "advance_interest_deducted"
                            ),
                            fees_deducted_at_payout=completion_form.cleaned_data.get(
                                "fees_deducted_at_payout"
                            ),
                        )
                    loan, created = submit_and_complete_new_loan(
                        command,
                        photos=_draft_photo_inputs(formset),
                        actor=request.user,
                        token=token,
                        effective_date=(
                            command.loan_date
                            if current_state
                            else completion_form.cleaned_data["effective_date"]
                        ),
                        current_state=current_state,
                        sequence_number=form.cleaned_data.get("sequence_number"),
                        accepted_balance_date=completion_form.cleaned_data.get(
                            "accepted_balance_date"
                        ),
                        accepted_principal=completion_form.cleaned_data.get(
                            "accepted_principal"
                        ),
                        initial_interest=completion_form.cleaned_data.get(
                            "initial_interest"
                        ),
                        initial_fees=completion_form.cleaned_data.get("initial_fees"),
                        historical_net_payout=completion_form.cleaned_data.get(
                            "historical_net_payout"
                        ),
                        payout_review=request.POST.get("payout_review", ""),
                    )
            elif current_state:
                raise ValueError("Confirm the payout to record this loan.")
            else:
                loan, created = submit_new_draft(
                    command,
                    photos=_draft_photo_inputs(formset),
                    actor=request.user,
                    token=token,
                )
        except PayoutReviewRequired as exc:
            economics_preview, payout_review = exc.preview, exc.review_token
            completion_form.data = completion_form.data.copy()
            completion_form.data.pop("confirmed", None)
            presentation["entry_photo_reselect"] = bool(request.FILES)
            form.add_error(None, str(exc))
        except (PawnDraftError, ValidationError, ValueError) as exc:
            _add_pawn_draft_error(form, formset, exc)
        else:
            if loan is not None:
                if current_state:
                    request.session["current_state_loan_saved"] = loan.pk
                    return redirect(
                        "workspace_loans:current_state_detail",
                        pk=loan.pk,
                        workspace_slug=request.workspace.slug,
                    )
                if request.POST.get("action") == "complete":
                    messages.success(
                        request,
                        f"{loan.display_reference} saved, approved and paid out. You can now print its documents.",
                    )
                    return redirect(
                        "workspace_loans:pawn_loan_detail",
                        pk=loan.pk,
                        workspace_slug=request.workspace.slug,
                    )
                return _draft_submission_redirect(request, loan, created=created)
    return render(
        request,
        "loans/pawn/routine_entry.html",
        {
            "form": form,
            "entry_purpose": "direct",
            "formset": formset,
            "completion_form": completion_form,
            "can_complete_new_loan": can_complete_new_loan,
            "current_state_entry": current_state,
            "can_manage_loan_setup": request.loans_workspace_access.can(
                "workspace.settings.manage"
            ),
            "economics_preview": economics_preview,
            "payout_review": payout_review,
            "submission_token": token,
            "photos_required": collateral_photos_required(request.loans_workspace.pk),
            "can_review_loan": True,
            "submission_reference_error": token_error,
            **_pawn_number_preview_context(
                form,
                current_state=current_state,
                entry_changing=presentation["entry_changing"],
            ),
            **routine_entry_context(request, form, purpose="direct"),
            **layout_context,
            **presentation,
        },
    )


def _draft_submission_redirect(request, loan, *, created):
    if request.POST.get("action") == "review" and loan.state == "DRAFT":
        if created:
            messages.info(
                request,
                f"{loan.display_reference} saved. Check the agreement before confirming payout.",
            )
        else:
            messages.info(
                request,
                f"{loan.display_reference} was already saved; this repeated form applied no changes. "
                "Check the saved agreement before confirming payout, or use Edit draft to edit it.",
            )
        return redirect(
            "workspace_loans:pawn_loan_review_disburse",
            pk=loan.pk,
            workspace_slug=request.workspace.slug,
        )
    if created:
        messages.success(
            request,
            f"{loan.display_reference} created. Use Edit draft to update this same loan.",
        )
    else:
        messages.info(
            request,
            f"This form already saved loan {loan.display_reference} ({loan.get_state_display()}). "
            "No changes were applied and no additional loan was created. Use Edit draft with edit access to change a saved draft.",
        )
    return redirect(
        "workspace_loans:pawn_loan_detail",
        pk=loan.pk,
        workspace_slug=request.workspace.slug,
    )


def _can_review_payout(request, loan=None):
    from apps.subscriptions.access_policy import workspace_activity
    from apps.tenant_apps.loans.services.loan_workflow import combined_payout_actions

    return (
        workspace_activity(request.loans_workspace).can_write
        and request.loans_workspace.loan_workflow == "SIMPLE"
        and all(
            request.loans_workspace_access.can(action)
            for action in combined_payout_actions(loan)
        )
    )


@loans_action_required("data.edit")
@never_cache
@preserve_counter_return
@legacy_pawn_origination_required
def pawn_loan_update(request, pk):
    from .direct_entry_layout import direct_entry_layout_context

    loan = _pawn_loan_for_workspace(request, pk)
    if loan.state != PawnLoanState.DRAFT.value:
        messages.error(request, "Only draft PawnLoans can be edited.")
        return redirect(
            "workspace_loans:pawn_loan_detail",
            pk=loan.pk,
            workspace_slug=request.workspace.slug,
        )
    if loan.recording_preparation:
        from .recorded_history import paper_history_entry

        request.loan_entry_presentation = {"entry_selection": "paper"}
        return paper_history_entry(request, draft=loan)
    form = PawnDraftForm(
        request.POST or None,
        workspace=request.loans_workspace,
        instance=loan,
        can_override_ltv=request.loans_workspace_access.can("loan.ltv.override"),
    )
    request.loan_entry_presentation = {"direct_new_entry": True}
    existing_items = tuple(loan.collateral_items.all())
    initial = [
        {
            "description": item.description,
            "quantity": item.quantity,
            "interest_rate_override": item.interest_rate_override,
            "interest_override_reason": item.interest_override_reason,
            "collateral_item_id": item.pk,
            "metal": item.metal,
            "gross_weight": item.gross_weight,
            "net_weight": item.net_weight,
            "purity_percentage": item.purity_percentage,
            "latest_appraised_value": item.latest_appraised_value,
            "allocated_principal": item.allocated_principal,
        }
        for item in existing_items
    ]
    collateral_post = request.POST.copy() if request.method == "POST" else None
    adding = (
        collateral_post is not None
        and collateral_post.get("action") == "add_collateral"
    )
    if adding:
        try:
            collateral_post["collateral-TOTAL_FORMS"] = str(
                min(100, int(collateral_post.get("collateral-TOTAL_FORMS", "1")) + 1)
            )
        except ValueError:
            pass
    formset = PawnCollateralDraftFormSet(
        collateral_post,
        request.FILES or None,
        prefix="collateral",
        initial=initial,
        form_kwargs={
            "can_override_interest": request.loans_workspace_access.can("loan.approve")
        },
    )
    _attach_existing_collateral(formset, existing_items)
    economics_preview = None
    if (
        request.method == "POST"
        and not adding
        and form.is_valid()
        and formset.is_valid()
    ):
        command = _update_command(
            form, formset, revision=request.POST.get("draft_revision", "")
        )
        try:
            if request.POST.get("action") == "preview":
                economics_preview = resolve_pawn_draft_economics(
                    workspace_id=request.loans_workspace.pk,
                    license_id=form.cleaned_data["series"].license_id,
                    series_id=form.cleaned_data["series"].pk,
                    as_of_date=command.loan_date,
                    collateral=command.collateral,
                    ltv_override_ratio=command.ltv_override_ratio,
                    ltv_override_reason=command.ltv_override_reason,
                )
            else:
                loan = update_pawn_draft_with_photos(
                    loan.pk,
                    command,
                    photos=_draft_photo_inputs(formset),
                    actor=request.user,
                )
        except (PawnDraftError, ValidationError, ValueError) as exc:
            _add_pawn_draft_error(form, formset, exc)
        else:
            if request.POST.get("action") != "preview":
                messages.success(request, f"{loan.display_reference} updated.")
                if request.POST.get("action") == "review":
                    return redirect(
                        "workspace_loans:pawn_loan_review_disburse",
                        pk=loan.pk,
                        workspace_slug=request.workspace.slug,
                    )
                return redirect(
                    "workspace_loans:pawn_loan_detail",
                    pk=loan.pk,
                    workspace_slug=request.workspace.slug,
                )
    return render(
        request,
        "loans/pawn/form.html",
        {
            "form": form,
            "formset": formset,
            "loan": loan,
            "entry_purpose": "direct",
            "draft_revision": _editor_revision(request, loan),
            "direct_new_entry": True,
            "can_review_loan": True,
            "economics_preview": economics_preview,
            "photos_required": collateral_photos_required(request.loans_workspace.pk),
            "can_add_customer": any(
                request.loans_workspace_access.can(p)
                for p in ("contact.create", "data.create")
            ),
            "can_manage_loan_setup": request.loans_workspace_access.can(
                "workspace.settings.manage"
            ),
            **routine_entry_context(request, form, purpose="direct"),
            **direct_entry_layout_context(request, form),
        },
    )


@loans_action_required("data.edit")
@loans_action_required("data.create")
@preserve_counter_return
@legacy_pawn_origination_required
def pawn_loan_split(request, pk):
    from apps.tenant_apps.loans.forms import PawnDraftSplitForm
    from apps.tenant_apps.loans.services.pawn_draft_split import (
        PawnDraftSplitError,
        preview_pawn_draft_split,
        split_pawn_draft,
    )

    loan = _pawn_loan_for_workspace(request, pk)
    if request.method == "GET" and request.GET.get("completed"):
        completed = loan.change_log.filter(
            metadata__draft_split_out__fingerprint=request.GET["completed"],
        ).first()
        if completed:
            ids = completed.metadata["draft_split_out"]["new_loan_ids"]
            loans = {
                item.pk: item
                for item in PawnLoan.objects.filter(
                    workspace=request.loans_workspace, pk__in=ids
                )
            }
            return render(
                request,
                "loans/pawn/split.html",
                {
                    "loan": loan,
                    "completed_loans": tuple(loans[identity] for identity in ids),
                },
            )
    if loan.state != PawnLoanState.DRAFT.value:
        messages.error(request, "Only a draft PawnLoan can be split.")
        return redirect(
            "workspace_loans:pawn_loan_detail",
            pk=loan.pk,
            workspace_slug=request.workspace.slug,
        )
    initial = {
        "series": loan.series_id,
        "product_version": loan.product_version_id,
        "loan_date": loan.loan_date,
        "tenure_months": loan.tenure_months,
    }
    if request.method == "GET" and request.GET.get("item"):
        initial["collateral_items"] = [request.GET["item"]]
    data = request.POST.copy() if request.method == "POST" else None
    if data is not None:
        data.setdefault("split_mode", "selected")
    form = PawnDraftSplitForm(
        data,
        workspace=request.loans_workspace,
        source=loan,
        initial=initial,
    )
    preview = None
    if request.method == "POST" and form.is_valid():
        values = form.cleaned_data
        try:
            arguments = dict(
                collateral_item_ids=tuple(
                    values["collateral_items"].values_list("pk", flat=True)
                ),
                series=values["series"],
                product_version=values["product_version"],
                loan_date=values["loan_date"],
                tenure_months=values["tenure_months"],
                split_each=values["split_mode"] == "each",
            )
            if request.POST.get("action") == "confirm":
                split_pawn_draft(
                    loan.pk,
                    **arguments,
                    expected_fingerprint=request.POST.get("fingerprint", ""),
                    actor=request.user,
                )
                url = reverse(
                    "workspace_loans:pawn_loan_split",
                    args=[request.workspace.slug, loan.pk],
                )
                return redirect(f"{url}?completed={request.POST['fingerprint']}")
            preview = preview_pawn_draft_split(loan.pk, **arguments)
        except (PawnDraftSplitError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
    template = (
        "loans/pawn/_split_form.html"
        if request.headers.get("HX-Request")
        else "loans/pawn/split.html"
    )
    return render(request, template, {"loan": loan, "form": form, "preview": preview})


@loans_action_required("data.edit")
@require_POST
@preserve_counter_return
def pawn_collateral_photo_delete(request, pk, item_pk, photo_pk):
    from apps.tenant_apps.loans.models import PawnCollateralPhoto
    from apps.tenant_apps.loans.services.collateral_media import (
        delete_draft_collateral_photo,
    )

    loan = _pawn_loan_for_workspace(request, pk)
    item = get_object_or_404(PawnCollateralItem, pk=item_pk, loan=loan)
    get_object_or_404(PawnCollateralPhoto, pk=photo_pk, collateral_item=item)
    try:
        delete_draft_collateral_photo(item.pk, photo_pk, actor=request.user)
    except (PawnCollateralMediaError, ValidationError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request,
            "Draft photograph deleted. Your workspace photo rule applies at approval.",
        )
    return redirect(
        f"{reverse('workspace_loans:pawn_loan_detail', args=[request.workspace.slug, loan.pk])}#collateral-{item.public_id}"
    )


@loans_action_required("data.edit")
@require_POST
@preserve_counter_return
def pawn_collateral_photo_add(request, pk, item_pk):
    loan = _pawn_loan_for_workspace(request, pk)
    item = get_object_or_404(PawnCollateralItem, pk=item_pk, loan=loan)
    form = PawnCollateralPhotoForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            append_collateral_photo(
                item.pk,
                upload=form.cleaned_data["photograph"],
                actor=request.user,
            )
        except (PawnCollateralMediaError, ValidationError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f"Photograph appended to {item.description}.")
    else:
        messages.error(request, "Select a valid collateral photograph.")
    if PawnLoanCurrentBalance.accepted_for(loan) is not None:
        url = reverse(
            "workspace_loans:current_state_detail",
            args=[request.workspace.slug, loan.pk],
        )
        return redirect(f"{url}?tab=collateral#collateral-{item.public_id}")
    return redirect(
        f"{reverse('workspace_loans:pawn_loan_detail', args=[request.workspace.slug, loan.pk])}#collateral-{item.public_id}"
    )


@loans_action_required("loan.approve")
@require_POST
@preserve_counter_return
@legacy_pawn_origination_required
def pawn_loan_approve(request, pk):
    loan = _pawn_loan_for_workspace(request, pk)
    try:
        approval = approve_pawn_loan(loan.pk, actor=request.user)
        messages.success(
            request,
            f"{approval.payload['loan_number']} approved. Its economic payload is frozen.",
        )
    except (PawnLifecycleError, ValidationError, ValueError) as exc:
        messages.error(request, str(exc))
    return redirect(
        "workspace_loans:pawn_loan_detail",
        pk=loan.pk,
        workspace_slug=request.workspace.slug,
    )


@loans_action_required("data.edit")
@preserve_counter_return
@legacy_pawn_origination_required
def pawn_loan_reopen(request, pk):
    return _reason_transition(request, pk, "reopen")


@loans_action_required("data.edit")
@preserve_counter_return
def pawn_loan_cancel(request, pk):
    return _reason_transition(request, pk, "cancel")


def _safe_preview(series, kind, *, current_state=False):
    try:
        preview = {
            "value": preview_number(
                series=series,
                document_kind=kind,
                skip_occupied_pawn_numbers=current_state,
            ).value
        }
        return preview
    except NumberAllocationError as exc:
        return {"error": str(exc)}
    except ValueError as exc:
        return {"error": str(exc)}


def get_pawn_draft_readiness(workspace):
    from apps.tenant_apps.party.models import Party

    from apps.tenant_apps.loans.selectors.setup import get_pawn_setup_requirements

    for step in get_pawn_setup_requirements(workspace):
        if not step["complete"] and step.get("blocking", True):
            return {
                "ready": False,
                "requires_setup": True,
                "message": step["description"],
                "action_label": step["action_label"],
                "action_url": step["action_url"],
            }
    if not Party.objects.filter(
        workspace=workspace,
        status=Party.PartyStatus.ACTIVE,
    ).exists():
        return {
            "ready": False,
            "message": "Add a customer before starting your first loan draft.",
            "action_label": "Add customer",
            "action_url": reverse(
                "workspace_party:party_create",
                kwargs={"workspace_slug": workspace.slug},
            ),
        }
    return {"ready": True}


def _add_pawn_draft_error(form, formset, exc):
    """Attach item-specific economic failures to the field an operator can fix."""

    if isinstance(exc, CollateralEconomicsError) and exc.reference and exc.field:
        try:
            item_form = formset.forms[int(exc.reference) - 1]
        except IndexError, TypeError, ValueError:
            pass
        else:
            if exc.field in item_form.fields:
                message = str(exc)
                if (
                    exc.eligible_value is not None
                    and "confirm_ltv_exception" in form.fields
                ):
                    if (
                        item_form.cleaned_data["allocated_principal"]
                        > exc.eligible_value
                    ):
                        message += " Reduce the principal to the eligible collateral value or less."
                    elif not form.cleaned_data.get("confirm_ltv_exception"):
                        message += " Tick Proceed above the LTV limit and save again, or reduce the principal."
                item_form.add_error(exc.field, message)
                return
    form.add_error(None, str(exc))


def _pawn_number_preview_context(form, *, current_state=False, entry_changing=False):
    """Preview selectable series without reserving or consuming a number."""
    series_rows = list(form.fields["series"].queryset)
    selected = str(form["series"].value() or "")
    chronological_preview = None
    suggested_number = form.data.get("suggested_sequence_number", "")
    if current_state and "sequence_number" in form.fields:
        series = next((row for row in series_rows if str(row.pk) == selected), None)
        sequence = series.pawn_ticket_sequence if series else None
        if sequence is not None and sequence.chronological:
            from apps.tenant_apps.loans.services.chronological_issuance import (
                chronological_ticket_proposal,
            )

            entered_number = form.data.get("sequence_number", "")
            refresh_suggestion = not form.is_bound or (
                entry_changing
                and (not entered_number or entered_number == suggested_number)
            )
            if refresh_suggestion:
                entered_number = suggested_number = ""
                if form.is_bound:
                    form.data = form.data.copy()
                    form.data["sequence_number"] = ""
            elif entered_number != suggested_number:
                suggested_number = ""
            try:
                number = form.fields["sequence_number"].clean(entered_number)
                day = (
                    None
                    if number is not None
                    else form.fields["loan_date"].clean(form["loan_date"].value())
                )
                number, bounds = chronological_ticket_proposal(
                    series, day=day, number=number, sequence=sequence
                )
            except (ValidationError, ValueError) as exc:
                chronological_preview = {
                    "error": (
                        exc.messages[0]
                        if isinstance(exc, ValidationError)
                        else str(exc)
                    )
                }
            else:
                if refresh_suggestion:
                    suggested_number = str(number)
                    if form.is_bound:
                        form.data["sequence_number"] = suggested_number
                    else:
                        form.initial["sequence_number"] = number
                chronological_preview = {
                    "value": format_ticket_reference(
                        number, sequence.prefix, sequence.width
                    ),
                    "earliest": bounds.earliest,
                    "latest": bounds.latest,
                    "suggested_date": bounds.latest if day is None else None,
                }
    previews = {}
    if chronological_preview is None:
        previews = {
            str(series.pk): _safe_preview(
                series, LoanDocumentKind.PAWN_LOAN, current_state=current_state
            )
            for series in series_rows
        }
    return {
        "number_previews": previews,
        "selected_number_preview": previews.get(selected),
        "chronological_preview": chronological_preview,
        "suggested_sequence_number": suggested_number,
    }


def _draft_photo_inputs(formset):
    return tuple(
        DraftCollateralPhotoInput(
            collateral_item_id=row.get("collateral_item_id"),
            upload=row.get("photograph"),
        )
        for row in formset.cleaned_data
        if row and not row.get("DELETE")
    )


def _attach_existing_collateral(formset, items):
    """Attach trusted persisted items to their draft forms for photo display."""

    items_by_id = {str(item.pk): item for item in items}
    for item_form in formset.forms:
        item_form.existing_collateral_item = items_by_id.get(
            str(item_form["collateral_item_id"].value() or "")
        )


def _create_command(workspace_id, form, formset):
    data = form.cleaned_data
    return CreatePawnDraftCommand(
        defer_approval_checks=True,
        use_recorded_terms=form.recorded_terms,
        workspace_id=workspace_id,
        borrower_id=data["borrower"].pk,
        license_id=data["series"].license_id,
        series_id=data["series"].pk,
        product_version_id=(
            None if form.automatic_product else data["product_version"].pk
        ),
        principal_amount=Decimal("0.01"),
        monthly_interest_rate=Decimal("0"),
        loan_date=data["loan_date"],
        tenure_months=data["tenure_months"],
        collateral=collateral_draft_inputs(formset),
        ltv_override_ratio=data.get("ltv_override_ratio"),
        ltv_override_reason=data.get("ltv_override_reason", ""),
        confirm_ltv_exception=data.get("confirm_ltv_exception", False),
    )


def _editor_revision(request, loan):
    from apps.tenant_apps.loans.services.draft_preparation import draft_revision

    # Retain an old browser's revision after errors; never silently refresh it.
    return (
        request.POST.get("draft_revision", "")
        if request.method == "POST"
        else draft_revision(loan)
    )


def _update_command(form, formset, *, revision=None):
    data = form.cleaned_data
    return UpdatePawnDraftCommand(
        defer_approval_checks=True,
        expected_revision=revision,
        borrower_id=data["borrower"].pk,
        principal_amount=Decimal("0.01"),
        monthly_interest_rate=Decimal("0"),
        loan_date=data["loan_date"],
        tenure_months=data["tenure_months"],
        collateral=collateral_draft_inputs(formset),
        series_id=data["series"].pk,
        product_version_id=data["product_version"].pk,
        ltv_override_ratio=data.get("ltv_override_ratio"),
        ltv_override_reason=data.get("ltv_override_reason", ""),
    )


def _reason_transition(request, pk, action):
    loan = _pawn_loan_for_workspace(request, pk)
    form = PawnTransitionReasonForm(request.POST or None)
    labels = {"reopen": "Return to draft", "cancel": "Cancel loan"}
    if request.method == "POST" and form.is_valid():
        try:
            if action == "reopen":
                reopen_pawn_loan(
                    loan.pk, reason=form.cleaned_data["reason"], actor=request.user
                )
            else:
                cancel_pawn_loan(
                    loan.pk, reason=form.cleaned_data["reason"], actor=request.user
                )
        except (PawnLifecycleError, ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f"{loan.display_reference}: {labels[action].lower()} completed.",
            )
            return redirect(
                "workspace_loans:pawn_loan_detail",
                pk=loan.pk,
                workspace_slug=request.workspace.slug,
            )
    return render(
        request,
        "loans/pawn/transition_form.html",
        {"loan": loan, "form": form, "action_label": labels[action]},
    )
