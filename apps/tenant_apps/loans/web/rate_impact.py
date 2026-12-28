from decimal import Decimal

from django import forms
from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact
from apps.tenant_apps.loans.selectors.monitoring_policy import LoanRiskAssessmentError


class RateImpactForm(forms.Form):
    gold = forms.DecimalField(
        label="Trial gold buying price (₹/g)",
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    silver = forms.DecimalField(
        label="Trial silver buying price (₹/g)",
        min_value=Decimal("0.01"),
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    above = forms.DecimalField(
        label="LTV above (%)",
        min_value=0,
        decimal_places=2,
        max_digits=10,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    decline = forms.ChoiceField(
        label="Price fall",
        required=False,
        choices=[("", "Use prices above")]
        + [(str(n), f"{n}%") for n in (5, 10, 15, 20, 25)],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    metal = forms.ChoiceField(
        label="Apply fall to",
        required=False,
        choices=(("", "Both metals"), ("GOLD", "Gold"), ("SILVER", "Silver")),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def clean(self):
        data = super().clean()
        if data.get("decline") and (data.get("gold") or data.get("silver")):
            self.add_error(
                "decline", "Clear trial prices before applying a percentage fall."
            )
        return data

    band = forms.ChoiceField(
        label="Show loans",
        required=False,
        choices=(
            ("", "All comparable"),
            ("short", "Individual shortfall"),
            ("higher", "Moved to a higher band"),
            ("lower", "Moved to a lower band"),
        ),
        widget=forms.Select(attrs={"class": "form-select"}),
    )


@loans_workspace_required
@never_cache
@require_safe
def live_rate_impact(request):
    form = RateImpactForm(request.GET)
    context = {"workspace": request.loans_workspace, "form": form}
    if form.is_valid():
        trial_rates = {
            name.upper(): form.cleaned_data[name]
            for name in ("gold", "silver")
            if form.cleaned_data[name] is not None
        }
        try:
            impact = get_live_rate_impact(
                trial_rates=trial_rates,
                decline=form.cleaned_data["decline"],
                metal=form.cleaned_data["metal"],
            )
        except LoanRiskAssessmentError as exc:
            form.add_error(None, str(exc))
            return render(request, "loans/pawn/live_rate_impact.html", context)
        trial_rates = impact.trial_rates
        comparisons = [impact.comparison(trial=False)] if impact.rows else []
        if trial_rates and impact.rows:
            comparisons.append(impact.comparison(trial=True))
        if form.cleaned_data["decline"] and not trial_rates:
            form.add_error(
                "decline", "No matching price. Only current values are shown."
            )
        band = form.cleaned_data["band"]
        above = form.cleaned_data["above"]
        filtered = [
            row
            for row in impact.rows
            if (not band or row.movement == band or (band == "short" and row.shortfall))
            and (above is None or row.trial_ltv * 100 > above)
        ]
        context.update(
            impact=impact,
            comparisons=comparisons,
            other_unavailable=impact.unavailable_count - impact.stale_count,
            trial_rates=trial_rates,
            active_count=len(impact.rows)
            + impact.appraisal_count
            + impact.unavailable_count
            + impact.settled_count,
            higher_count=sum(row.movement == "higher" for row in impact.rows),
            lower_count=sum(row.movement == "lower" for row in impact.rows),
            page=Paginator(filtered, 25).get_page(request.GET.get("page")),
        )
    return render(request, "loans/pawn/live_rate_impact.html", context)
