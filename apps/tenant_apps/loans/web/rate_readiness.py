"""Read-only price preflight; loan commands retain authoritative validation."""

from django import forms
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET
from django.utils import timezone

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.domain import ValuationMethod
from apps.tenant_apps.loans.models import LoanSeries
from apps.tenant_apps.loans.selectors.rate_readiness import get_metal_rate_readiness
from apps.tenant_apps.loans.selectors.origination_rates import (
    require_current_origination_date,
)
from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
)
from apps.tenant_apps.loans.services.origination_settings import maximum_quote_age_days
from apps.tenant_apps.loans.services.economic_policies import (
    resolve_pawn_loan_economic_policy,
    resolve_pawn_metal_interest_rate_policy,
)


class RateReadinessForm(forms.Form):
    series = forms.IntegerField(min_value=1)
    as_of = forms.DateField()
    metals = forms.CharField(max_length=40)
    request_key = forms.IntegerField(min_value=0)

    def clean_metals(self):
        metals = tuple(dict.fromkeys(self.cleaned_data["metals"].split(",")))
        if not metals or any(
            metal not in {"GOLD", "SILVER", "BRONZE"} for metal in metals
        ):
            raise forms.ValidationError("Select gold, silver or bronze collateral.")
        return metals


@loans_workspace_required
@require_GET
def pawn_valuation_readiness(request):
    if not request.loans_workspace_access.can("data.edit"):
        request.loans_workspace_access.require("data.create")
    form = RateReadinessForm(request.GET)
    context = {
        "request_key": request.GET.get("request_key", ""),
        "ready": False,
        "message": "Select a series, loan date and collateral metal to check prices.",
        "can_manage_loan_setup": request.loans_workspace_access.can(
            "workspace.settings.manage"
        ),
        "maximum_quote_age_days": maximum_quote_age_days(request.loans_workspace.pk),
    }
    if form.is_valid():
        values = form.cleaned_data
        today = timezone.localdate()
        current_state_entry = current_state_lending_enabled(
            request.loans_workspace
        ) and not request.GET.get("draft")
        if current_state_entry and values["as_of"] > today:
            context.update(date_error="Loan date cannot be in the future.", message="")
            response = render(request, "loans/pawn/_rate_readiness.html", context)
            response["Cache-Control"] = "no-store"
            return response
        series = get_object_or_404(
            LoanSeries, pk=values["series"], workspace=request.loans_workspace
        )
        scope = dict(
            workspace_id=request.loans_workspace.pk,
            license_id=series.license_id,
            series_id=series.pk,
        )
        defaults = None
        try:
            if current_state_entry and values["as_of"] == today:
                defaults = resolve_current_lending_defaults(**scope)
            if defaults is not None and (
                defaults.has_settings or defaults.legacy_policy
            ):
                valuation_method = defaults.require_policy()["valuation_method"]
            else:
                valuation_method = resolve_pawn_loan_economic_policy(
                    **scope, as_of_date=values["as_of"]
                ).valuation_method
        except ValueError:
            context["message"] = (
                f"No collateral valuation policy applies to {series.pawn_display_name} "
                f"on {values['as_of']:%d/%m/%Y}. Review Lending rules."
            )
        else:
            interest_rates = []
            missing_interest = []
            for metal in values["metals"]:
                try:
                    rate = (
                        defaults.monthly_rate(metal)
                        if defaults is not None
                        else resolve_pawn_metal_interest_rate_policy(
                            **scope, metal=metal, as_of_date=values["as_of"]
                        ).monthly_interest_rate
                    )
                except ValueError:
                    missing_interest.append(metal.title())
                else:
                    interest_rates.append(
                        {
                            "metal": metal,
                            "label": metal.title(),
                            "monthly_interest_rate": rate,
                        }
                    )
            context["interest_rates"] = interest_rates
            if missing_interest:
                context["missing_interest"] = True
                metals = ", ".join(missing_interest)
                context["message"] = (
                    f"No monthly interest policy for {metals} applies to {series.pawn_display_name} "
                    f"on {values['as_of']:%d/%m/%Y}. Review Lending rules."
                )
            needs_rates = valuation_method != ValuationMethod.LATEST_APPRAISAL.value
            if needs_rates and not current_state_entry:
                try:
                    require_current_origination_date(values["as_of"])
                except ValueError as exc:
                    context["date_error"] = str(exc)
            rows = (
                get_metal_rate_readiness(
                    workspace=request.loans_workspace,
                    as_of_date=values["as_of"],
                    metals=values["metals"],
                )
                if needs_rates
                else []
            )
            context.update(
                ready=not missing_interest
                and (not needs_rates or all(row["usable"] for row in rows)),
                needs_rates=needs_rates,
                rows=rows,
                as_of=values["as_of"],
                valuation_method=valuation_method,
                approval_ready=not needs_rates
                or (
                    all(row["usable"] for row in rows)
                    if current_state_entry
                    else values["as_of"] == today and all(row["fresh"] for row in rows)
                ),
                current_state_entry=current_state_entry,
                delayed_entry=current_state_entry and values["as_of"] < today,
                message=(
                    context["message"]
                    if missing_interest
                    else (
                        ""
                        if needs_rates
                        else "This policy uses staff appraisal only; a metal price is not required."
                    )
                ),
            )
    response = render(request, "loans/pawn/_rate_readiness.html", context)
    response["Cache-Control"] = "no-store"
    return response
