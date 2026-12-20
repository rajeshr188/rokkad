from decimal import Decimal

from django import forms
from django.core.paginator import Paginator
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from apps.tenant_apps.loans.access import loans_workspace_required
from apps.tenant_apps.loans.selectors.rate_impact import get_live_rate_impact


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
    band = forms.ChoiceField(
        label="Show loans",
        required=False,
        choices=(
            ("", "All comparable"),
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
        impact = get_live_rate_impact(trial_rates=trial_rates)
        band = form.cleaned_data["band"]
        above = form.cleaned_data["above"]
        filtered = [
            row
            for row in impact.rows
            if (not band or row.movement == band)
            and (above is None or row.trial_ltv * 100 > above)
        ]
        context.update(
            impact=impact,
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
