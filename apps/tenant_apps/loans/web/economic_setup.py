"""Economic, interest, fee and monitoring setup; policy rules remain in services."""

from decimal import Decimal

from apps.onboarding.navigation import setup_saved_redirect

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.core.paginator import Paginator
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.forms.models import model_to_dict
from django.http import Http404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.utils.translation import gettext as _

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.selectors.monitoring_policy import (
    LoanRiskAssessmentError,
    resolve_monitoring_policy,
)
from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
    save_current_lending_defaults,
)
from apps.tenant_apps.loans.web.economic_forms import (
    LoanMonitoringPolicyForm,
    PawnEconomicConfigurationForm,
    PawnFeePolicyForm,
)
from apps.tenant_apps.loans.services.monitoring_policies import cancellation_values
from apps.tenant_apps.loans.services.monitoring_policy_reviews import (
    preview_monitoring_policy,
    confirm_monitoring_policy,
)
from apps.tenant_apps.loans.services.economic_policy_reviews import (
    preview_economic_change,
    confirm_economic_change,
)
from apps.tenant_apps.loans.services.entry_purpose import (
    WorkspaceEntryPathConflict,
    new_loan_entry_purpose,
)
from apps.tenant_apps.loans.services.economic_policies import (
    PawnEconomicPolicyError,
    resolve_pawn_metal_interest_rate_policy,
)
from apps.tenant_apps.loans.models import (
    LoanMonitoringPolicy,
    PawnLoanEconomicPolicy,
    PawnLoanFeePolicy,
    PawnMetalInterestRatePolicy,
)
from apps.tenant_apps.loans.services import (
    create_loan_monitoring_policy,
    create_pawn_loan_fee_policy,
)
from .lending_setup_forms import (
    BusinessLendingTermsForm,
    CurrentLendingDefaultsForm,
    CurrentLendingScopeForm,
    LendingRatesForm,
    LendingTermsAmendForm,
    LoanEntryPreferenceForm,
    LendingTermsPreviewForm,
)
from apps.tenant_apps.loans.selectors.lending_terms import effective_lending_terms
from apps.tenant_apps.loans.services.legacy_repayment import (
    available_legacy_terms,
    enable_legacy_repayment,
    legacy_repayment_draft,
    LegacyTermsError,
)


def _effective_rule_summary(workspace, scope_form, defaults=None):
    license = scope_form.cleaned_data["license"]
    series = scope_form.cleaned_data["series"]
    license_id = license.pk if license else None
    if defaults is None:
        defaults = resolve_current_lending_defaults(
            workspace_id=workspace.pk,
            license_id=license_id,
            series_id=series.pk if series else None,
        )
    method = defaults.values.get("valuation_method")
    policy, monitoring_issue = None, ""
    try:
        policy = resolve_monitoring_policy(
            workspace_id=workspace.pk,
            license_id=license_id,
            as_of_date=timezone.localdate(),
        )
    except LoanRiskAssessmentError as exc:
        monitoring_issue = str(exc)
    return {
        "series": series,
        "license": license,
        "lending_method": dict(LoanMonitoringPolicy.ValuationBasis.choices).get(method),
        "lending_source": defaults.sources.get("valuation_method"),
        "lending_ltv": defaults.values.get("maximum_ltv_ratio"),
        "lending_ltv_source": defaults.sources.get("maximum_ltv_ratio"),
        "monitoring_policy": policy,
        "monitoring_issue": monitoring_issue,
    }


def _current_lending_setup(request):
    workspace = request.loans_workspace
    scope_form = CurrentLendingScopeForm(request.GET, workspace=workspace)
    form = None
    context = {}
    if scope_form.is_valid():
        license = scope_form.cleaned_data["license"]
        series = scope_form.cleaned_data["series"]
        scope = {
            "license_id": license.pk if license else None,
            "series_id": series.pk if series else None,
        }
        defaults = resolve_current_lending_defaults(workspace_id=workspace.pk, **scope)
        form = CurrentLendingDefaultsForm(
            request.POST if request.method == "POST" else None,
            defaults=defaults,
            can_inherit=license is not None,
        )
        if form.is_valid():
            changes = dict(form.cleaned_data)
            revision = changes.pop("revision")
            try:
                save_current_lending_defaults(
                    workspace=workspace,
                    actor=request.user,
                    overrides=changes,
                    expected_revision=revision,
                    **scope,
                )
            except (ValidationError, ValueError) as exc:
                form.add_error(
                    None,
                    ValidationError(
                        exc.messages if isinstance(exc, ValidationError) else str(exc)
                    ),
                )
            else:
                messages.success(request, "Lending defaults saved for new loans.")
                return setup_saved_redirect(request, step="terms") or redirect(
                    request.get_full_path()
                )
        context = {
            "effective_rules": _effective_rule_summary(workspace, scope_form, defaults),
            "defaults_scope": (
                "Register" if series else "Licence" if license else "Workspace"
            ),
            "defaults_can_inherit": license is not None,
            "defaults_configured": defaults.has_settings
            or defaults.legacy_policy is not None,
            "common_defaults": tuple(form.setting_rows(form.common_settings, defaults)),
            "additional_defaults": tuple(
                form.setting_rows(form.additional_settings, defaults)
            ),
            "parent_interest_method": (
                defaults.parent_values.get("interest_method", "")
            ),
            "parent_partial_month_method": (
                defaults.parent_values.get("partial_month_method", "")
            ),
        }
    return render(
        request,
        "loans/setup/economics.html",
        {
            "setup_section": "defaults",
            "show_current_defaults": True,
            "scope_form": scope_form,
            "current_defaults_form": form,
            **context,
        },
    )


@loans_setup_required
@never_cache
def pawn_economics_setup(request):
    action = request.POST.get("action") if request.method == "POST" else None
    section = request.GET.get("section")
    if section == "fees" and (request.method == "GET" or action == "fee"):
        return _fee_setup(request, action)
    if action == "monitoring" or (
        request.method == "GET"
        and (
            section == "monitoring"
            or section is None
            and any(
                name in request.GET
                for name in ("amend_monitoring", "cancel_monitoring", "new_monitoring")
            )
        )
    ):
        return _monitoring_setup(request, action)
    current_defaults = current_state_lending_enabled(request.loans_workspace)
    if action == "legacy_repayment":
        if current_defaults:
            raise Http404
        try:
            enabled = enable_legacy_repayment(
                workspace=request.loans_workspace,
                actor=request.user,
                request=request,
                reviewed_id=request.POST.get("reviewed_id"),
            )
        except LegacyTermsError as exc:
            messages.error(request, str(exc))
        else:
            if enabled:
                messages.success(request, _("Legacy repayment terms enabled."))
                guided = setup_saved_redirect(request, step="lending")
                if guided:
                    return guided
        return redirect(request.get_full_path() + "#legacy-repayment")
    if current_defaults and (
        action == "current_defaults"
        or (
            request.method == "GET"
            and not request.GET.get("copy_economics")
            and (
                section == "defaults"
                or section is None
                and not any(
                    key in request.GET
                    for key in ("economic_page", "rate_page", "fee_page", "edit_entry")
                )
            )
        )
    ):
        return _current_lending_setup(request)
    show_inline_fees = (
        not current_defaults or action == "fee" or "fee_page" in request.GET
    )
    terms_query = request.GET.copy()
    terms_query.setdefault("effective_from", timezone.localdate().isoformat())
    if action in {"rates", "terms", "entry"}:
        for name in ("license", "series", "effective_from"):
            terms_query[name] = request.POST.get(f"{action}-{name}", "")
    effective_form = LendingTermsPreviewForm(
        terms_query, workspace=request.loans_workspace
    )
    effective_terms = None
    entry_path_conflict = ""
    try:
        workspace_entry_purpose = new_loan_entry_purpose(
            workspace=request.loans_workspace
        )
    except WorkspaceEntryPathConflict as exc:
        workspace_entry_purpose = None
        entry_path_conflict = str(exc)
    scope_initial = {}
    if effective_form.is_valid():
        scope = effective_form.cleaned_data
        effective_terms = effective_lending_terms(
            workspace=request.loans_workspace,
            license=scope["license"],
            series=scope["series"],
            day=scope["effective_from"],
        )
        scope_initial = {
            "license": scope["license"],
            "series": scope["series"],
            "effective_from": max(timezone.localdate(), scope["effective_from"]),
        }
    configuration_initial = {"effective_from": timezone.localdate()}
    source_policy = None
    if request.method == "GET":
        copy_id = request.GET.get("copy_economics")
        policies = PawnLoanEconomicPolicy.objects.filter(
            workspace=request.loans_workspace
        )
        if copy_id:
            try:
                source_policy = get_object_or_404(policies, pk=int(copy_id))
            except (ValueError, TypeError) as exc:
                raise Http404("Calculation policy not found.") from exc
        elif scope_initial.get("license") or scope_initial.get("series"):
            source_policy = effective_terms.get("policy") if effective_terms else None
        else:
            source_policy = (
                policies.filter(
                    license__isnull=True,
                    series__isnull=True,
                    is_active=True,
                    effective_from__lte=timezone.localdate(),
                )
                .filter(
                    Q(effective_until__isnull=True)
                    | Q(effective_until__gte=timezone.localdate())
                )
                .order_by("-effective_from", "-revision", "-pk")
                .first()
            )
        if source_policy:
            configuration_initial.update(
                model_to_dict(
                    source_policy,
                    fields=tuple(PawnEconomicConfigurationForm.base_fields),
                )
            )
            configuration_initial["effective_from"] = max(
                timezone.localdate(), source_policy.effective_from
            )
            if not copy_id:
                configuration_initial.update(scope_initial)
            configured_metals = []
            for metal in ("GOLD", "SILVER", "BRONZE"):
                try:
                    rate = resolve_pawn_metal_interest_rate_policy(
                        workspace_id=request.loans_workspace.pk,
                        license_id=(
                            configuration_initial.get("license").pk
                            if hasattr(configuration_initial.get("license"), "pk")
                            else configuration_initial.get("license")
                        ),
                        metal=metal,
                        series_id=(
                            configuration_initial.get("series").pk
                            if hasattr(configuration_initial.get("series"), "pk")
                            else configuration_initial.get("series")
                        ),
                        as_of_date=configuration_initial["effective_from"],
                    )
                except PawnEconomicPolicyError:
                    continue
                configuration_initial[f"{metal.lower()}_monthly_interest_rate"] = (
                    rate.monthly_interest_rate
                )
                configured_metals.append(metal)
            if configured_metals:
                precious = [metal for metal in configured_metals if metal != "BRONZE"]
                configuration_initial["metals_to_configure"] = (
                    "BOTH"
                    if len(precious) == 2
                    else precious[0] if precious else "BRONZE"
                )
    configuration_form = BusinessLendingTermsForm(
        (
            request.POST
            if request.method == "POST"
            and action
            not in {"fee", "monitoring", "series_rates", "rates", "terms", "entry"}
            else None
        ),
        workspace=request.loans_workspace,
        initial=configuration_initial,
        prefix="configuration",
    )
    fee_form = (
        PawnFeePolicyForm(
            request.POST if action == "fee" else None,
            workspace=request.loans_workspace,
            initial={"effective_from": timezone.localdate()},
            prefix="fee",
        )
        if show_inline_fees
        else None
    )
    if request.method == "POST" and action not in {
        "configuration",
        "fee",
        "monitoring",
        "series_rates",
        "rates",
        "terms",
        "entry",
    }:
        configuration_form.add_error(
            None, _("Choose which policy to save and try again.")
        )
    configuration_review, configuration_review_token = None, ""
    if action == "configuration" and configuration_form.is_valid():
        data = configuration_form.cleaned_data
        try:
            if request.POST.get("economic_confirm") == "1":
                confirm_economic_change(
                    workspace=request.loans_workspace,
                    actor=request.user,
                    kind=action,
                    values=data,
                    token=request.POST.get("economic_review_token"),
                    acknowledged=request.POST.get("economic_acknowledged") == "on",
                )
                messages.success(
                    request,
                    "New calculation policy version saved. Earlier approved loans retain their agreed terms.",
                )
                return setup_saved_redirect(request, step="terms") or redirect(
                    "workspace_loans:pawn_economics_setup",
                    workspace_slug=request.workspace.slug,
                )
            configuration_review, configuration_review_token = preview_economic_change(
                workspace=request.loans_workspace,
                actor=request.user,
                kind=action,
                values=data,
            )
        except (ValidationError, ValueError) as exc:
            for message in (
                exc.messages if isinstance(exc, ValidationError) else [str(exc)]
            ):
                configuration_form.add_error(None, message)
    if action == "fee" and fee_form.is_valid():
        if _save_fee(request, fee_form):
            return setup_saved_redirect(request, step="terms") or redirect(
                "workspace_loans:pawn_economics_setup",
                workspace_slug=request.workspace.slug,
            )
    narrow_forms = []
    for kind, form_class, label in (
        ("rates", LendingRatesForm, "Monthly interest rates"),
        ("terms", LendingTermsAmendForm, "Tenure and upfront interest"),
        ("entry", LoanEntryPreferenceForm, "Workspace loan entry path"),
    ):
        initial = dict(scope_initial)
        if kind == "entry":
            initial["purpose"] = workspace_entry_purpose or "DIRECT"
        legacy_rates = kind == "rates" and action == "series_rates"
        review_kind = "series_rates" if legacy_rates else kind
        form_options = {"legacy_series_rates": True} if legacy_rates else {}
        form = form_class(
            request.POST if action == review_kind else None,
            workspace=request.loans_workspace,
            prefix="series-rates" if legacy_rates else kind,
            initial=initial,
            **form_options,
        )
        review, token = None, ""
        if action == review_kind and form.is_valid():
            try:
                if request.POST.get("economic_confirm") == "1":
                    confirm_economic_change(
                        workspace=request.loans_workspace,
                        actor=request.user,
                        kind=review_kind,
                        values=form.cleaned_data,
                        token=request.POST.get("economic_review_token"),
                        acknowledged=request.POST.get("economic_acknowledged") == "on",
                    )
                    messages.success(
                        request,
                        "Change saved. Existing agreements and monitoring retain their rules.",
                    )
                    return setup_saved_redirect(request, step="terms") or redirect(
                        "workspace_loans:pawn_economics_setup",
                        workspace_slug=request.workspace.slug,
                    )
                review, token = preview_economic_change(
                    workspace=request.loans_workspace,
                    actor=request.user,
                    kind=review_kind,
                    values=form.cleaned_data,
                )
            except (ValidationError, ValueError) as exc:
                form.add_error(None, str(exc))
        narrow_forms.append(
            dict(
                kind=kind,
                action=review_kind,
                form=form,
                label=label,
                review=review,
                token=token,
            )
        )
    needs_repayment = (
        not current_defaults
        and not available_legacy_terms(
            request.loans_workspace.pk, on=timezone.localdate()
        ).exists()
    )
    context = {
        "needs_repayment": needs_repayment,
        "repayment_draft": (
            legacy_repayment_draft(request.loans_workspace.pk)
            if needs_repayment
            else None
        ),
        "show_terms_first": bool(effective_terms and effective_terms.get("policy"))
        or action in {"series_rates", "rates", "terms", "entry"}
        or any(name in request.GET for name in ("license", "series", "effective_from")),
        "setup_section": "lending",
        "show_current_defaults": current_defaults,
        "show_inline_fees": show_inline_fees,
        "history_open": any(
            name in request.GET for name in ("economic_page", "rate_page", "fee_page")
        ),
        "narrow_forms": narrow_forms,
        "workspace_entry_purpose": workspace_entry_purpose,
        "entry_path_conflict": entry_path_conflict,
        "narrow_change_active": action in {"series_rates", "rates", "terms", "entry"},
        "effective_terms_form": effective_form,
        "effective_lending_terms": effective_terms,
        "can_manage_loan_workflow": request.loans_workspace_access.can(
            "workspace.transfer"
        ),
        "configuration_form": configuration_form,
        "configuration_source": source_policy,
        "configuration_review": configuration_review,
        "configuration_review_token": configuration_review_token,
        "fee_form": fee_form,
        "economic_history": _policy_history(
            request,
            PawnLoanEconomicPolicy.objects.filter(workspace=request.loans_workspace)
            .select_related("license", "series")
            .prefetch_related("series__number_sequences"),
            "economic_page",
            "lending",
        ),
        "rate_history": _policy_history(
            request,
            PawnMetalInterestRatePolicy.objects.filter(
                workspace=request.loans_workspace
            )
            .select_related("license", "series")
            .prefetch_related("series__number_sequences"),
            "rate_page",
            "lending",
        ),
    }
    if show_inline_fees:
        context["fee_history"] = _policy_history(
            request,
            PawnLoanFeePolicy.objects.filter(
                workspace=request.loans_workspace
            ).select_related("license"),
            "fee_page",
            "lending",
        )
    return render(request, "loans/setup/economics.html", context)


def _save_fee(request, form):
    try:
        create_pawn_loan_fee_policy(
            workspace=request.loans_workspace, actor=request.user, **form.cleaned_data
        )
    except (ValidationError, ValueError) as exc:
        form.add_error(None, str(exc))
        return False
    messages.success(request, "Loan fee saved.")
    return True


def _fee_setup(request, action):
    workspace = request.loans_workspace
    fees = PawnLoanFeePolicy.objects.filter(workspace=workspace).select_related(
        "license"
    )
    initial = {
        "effective_from": timezone.localdate(),
        "value": None,
        "name": "",
        "code": "",
    }
    revise_fee = request.GET.get("revise_fee") if request.method == "GET" else None
    if revise_fee:
        try:
            prior = get_object_or_404(fees, pk=int(revise_fee))
        except ValueError as exc:
            raise Http404("Loan fee not found.") from exc
        initial.update(
            model_to_dict(
                prior,
                fields=(
                    "license",
                    "name",
                    "code",
                    "calculation_type",
                    "deducted_at_disbursal",
                ),
            )
        )
    form = PawnFeePolicyForm(
        request.POST if action == "fee" else None,
        workspace=workspace,
        initial=initial,
        prefix="fee",
    )
    form.fields["value"].help_text = _(
        "Enter the fixed amount in rupees or the percentage, according to the calculation type."
    )
    form.fields["deducted_at_disbursal"].label = _("Deduct from payout")
    if form.is_valid() and _save_fee(request, form):
        return setup_saved_redirect(request, step="terms") or redirect(
            reverse("workspace_loans:pawn_economics_setup", args=[workspace.slug])
            + "?section=fees"
        )
    return render(
        request,
        "loans/setup/economics.html",
        {
            "setup_section": "fees",
            "show_current_defaults": current_state_lending_enabled(workspace),
            "fee_form": form,
            "revise_fee": revise_fee,
            "fee_history": _policy_history(
                request,
                fees,
                "fee_page",
                "fees",
            ),
        },
    )


def _policy_history(request, rows, parameter, section):
    """Bound each history independently and retain the current query/scope."""
    page = Paginator(rows.order_by("-effective_from", "-pk"), 20).get_page(
        request.GET.get(parameter)
    )
    query = request.GET.copy()
    query["section"] = section

    def link(number):
        query[parameter] = str(number)
        return "?" + query.urlencode() + "#policy-history"

    return {
        "page": page,
        "previous_url": (
            link(page.previous_page_number()) if page.has_previous() else ""
        ),
        "next_url": link(page.next_page_number()) if page.has_next() else "",
    }


def _monitoring_setup(request, action):
    workspace = request.loans_workspace
    show_current_defaults = current_state_lending_enabled(workspace)
    scope_form = None
    if show_current_defaults:
        scope_form = CurrentLendingScopeForm(request.GET, workspace=workspace)
    scope_is_valid = scope_form is None or scope_form.is_valid()
    selected_license = (
        scope_form.cleaned_data["license"] if scope_form and scope_is_valid else None
    )
    monitoring_initial = {
        "license": selected_license,
        "effective_from": timezone.localdate(),
        "compliance_profile": "Workspace monitoring v1",
        "ltv_warning_ratio": Decimal("0.70"),
        "ltv_breach_ratio": Decimal("0.80"),
        "ltv_critical_ratio": Decimal("0.90"),
    }
    amendment = None
    amendment_id = request.GET.get("amend_monitoring") or request.GET.get(
        "cancel_monitoring"
    )
    if request.method == "GET":
        if amendment_id:
            try:
                amendment_id = int(amendment_id)
            except (ValueError, TypeError) as exc:
                raise Http404("Monitoring policy not found.") from exc
            amendment = get_object_or_404(
                LoanMonitoringPolicy,
                pk=amendment_id,
                workspace=request.loans_workspace,
                successor__isnull=True,
            )
        elif scope_is_valid and request.GET.get("new_monitoring") != "1":
            amendment = LoanMonitoringPolicy.objects.filter(
                workspace=workspace,
                license=selected_license,
                successor__isnull=True,
                effective_until__isnull=True,
            ).first()
        if amendment is not None:
            if scope_form is not None and (
                not scope_is_valid
                or amendment.license_id != getattr(selected_license, "pk", None)
            ):
                scope_form = CurrentLendingScopeForm(
                    {"license": amendment.license_id or ""}, workspace=workspace
                )
            monitoring_initial.update(
                model_to_dict(amendment, fields=LoanMonitoringPolicyForm.Meta.fields)
            )
            monitoring_initial.update(
                supersedes=amendment.pk,
                amendment_reason="",
                effective_from=max(timezone.localdate(), amendment.effective_from),
            )
            if request.GET.get("cancel_monitoring"):
                try:
                    monitoring_initial.update(cancellation_values(amendment))
                    monitoring_initial.update(
                        license=amendment.license_id,
                        supersedes=amendment.pk,
                        cancel_scheduled=True,
                    )
                except ValidationError as exc:
                    raise Http404(str(exc)) from exc
    monitoring_form = LoanMonitoringPolicyForm(
        request.POST if action == "monitoring" else None,
        workspace=request.loans_workspace,
        initial=monitoring_initial,
        actor=request.user,
        prefix="monitoring",
    )
    monitoring_review, monitoring_review_token = None, ""
    if action == "monitoring" and monitoring_form.is_valid():
        if scope_form is not None:
            policy_license = monitoring_form.cleaned_data["license"]
            if not scope_is_valid or policy_license != selected_license:
                scope_form = CurrentLendingScopeForm(
                    {"license": policy_license.pk if policy_license else ""},
                    workspace=workspace,
                )
                scope_is_valid = scope_form.is_valid()
        try:
            values = dict(monitoring_form.cleaned_data)
            cancelling = values.pop("cancel_scheduled", False)
            if cancelling:
                if not values.get("supersedes"):
                    raise ValidationError(
                        "Choose the latest scheduled policy before cancelling."
                    )
                values = dict(
                    cancellation_values(values["supersedes"]),
                    amendment_reason=values["amendment_reason"],
                )
            if request.POST.get("monitoring_confirm") == "1":
                confirm_monitoring_policy(
                    workspace=request.loans_workspace,
                    actor=request.user,
                    review_token=request.POST.get("monitoring_review_token"),
                    acknowledged=request.POST.get("monitoring_acknowledged") == "on",
                    **values,
                )
                messages.success(
                    request,
                    "Monitoring policy version saved. Earlier evidence is retained.",
                )
                query = {"section": "monitoring"}
                if show_current_defaults and values["license"]:
                    query["license"] = values["license"].pk
                    series = (
                        scope_form.cleaned_data["series"] if scope_is_valid else None
                    )
                    if series and series.license_id == values["license"].pk:
                        query["series"] = series.pk
                return setup_saved_redirect(request, step="terms") or redirect(
                    reverse(
                        "workspace_loans:pawn_economics_setup",
                        kwargs={"workspace_slug": request.workspace.slug},
                        query=query,
                    )
                )
            monitoring_review, monitoring_review_token = preview_monitoring_policy(
                workspace=request.loans_workspace, actor=request.user, **values
            )
        except (ValidationError, ValueError) as exc:
            monitoring_form.add_error(None, str(exc))
    context = {
        "setup_section": "monitoring",
        "show_current_defaults": show_current_defaults,
        "scope_form": scope_form,
        "effective_rules": (
            _effective_rule_summary(workspace, scope_form)
            if scope_form is not None and scope_form.is_valid()
            else None
        ),
        "history_open": "monitoring_page" in request.GET,
        "monitoring_form": monitoring_form,
        "monitoring_amendment": amendment,
        "monitoring_review": monitoring_review,
        "monitoring_review_token": monitoring_review_token,
        "monitoring_cancelling": (
            getattr(monitoring_form, "cleaned_data", {}).get("cancel_scheduled", False)
            if monitoring_form.is_bound
            else bool(monitoring_initial.get("cancel_scheduled", False))
        ),
        "monitoring_today": timezone.localdate(),
        "monitoring_history": _policy_history(
            request,
            LoanMonitoringPolicy.objects.filter(
                workspace=request.loans_workspace
            ).select_related("license", "successor", "created_by"),
            "monitoring_page",
            "monitoring",
        ),
    }
    return render(request, "loans/setup/economics.html", context)
