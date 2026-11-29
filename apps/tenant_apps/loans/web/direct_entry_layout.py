"""Read-only standing-policy guidance for the direct New loan editor."""

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_current_lending_defaults,
)
from apps.tenant_apps.loans.services.economic_policies import (
    resolve_pawn_loan_economic_policy,
    resolve_pawn_metal_interest_rate_policy,
)


def direct_entry_layout_context(request, form):
    if not request.loan_entry_presentation.get("direct_new_entry"):
        return {}
    result = dict(
        direct_standing_tenure=None,
        direct_upfront_periods=None,
        direct_valuation_method="",
        direct_gold_rate=None,
        direct_silver_rate=None,
        direct_bronze_rate=None,
        direct_product_compact=False,
        direct_tenure_open=True,
        direct_date_open=True,
    )
    try:
        series = form.fields["series"].clean(form["series"].value())
        day = form.fields["loan_date"].clean(form["loan_date"].value())
    except ValidationError:
        return result
    today = timezone.localdate()
    result["direct_date_open"] = bool(form["loan_date"].errors) or day != today
    if form.recorded_terms:
        return result
    if not form.automatic_product:
        products = list(
            form.fields["product_version"]
            .queryset.filter(
                Q(available_from__isnull=True) | Q(available_from__lte=day),
            )
            .filter(Q(available_until__isnull=True) | Q(available_until__gte=day))[:2]
        )
        if len(products) == 1 and str(form["product_version"].value()) == str(
            products[0].pk
        ):
            result.update(
                direct_product_compact=True, direct_selected_product=products[0]
            )
    scope = dict(
        workspace_id=request.loans_workspace.pk,
        license_id=series.license_id,
        series_id=series.pk,
    )
    try:
        defaults = (
            resolve_current_lending_defaults(**scope)
            if form.automatic_product and day == today
            else None
        )
        policy = (
            defaults.policy()
            if defaults is not None
            else resolve_pawn_loan_economic_policy(**scope, as_of_date=day)
        )
    except ValueError:
        return result
    result.update(
        direct_standing_tenure=policy.default_tenure_months,
        direct_valuation_method=policy.valuation_method,
        direct_upfront_periods=policy.advance_interest_periods,
    )
    result["direct_tenure_open"] = (
        bool(form["tenure_months"].errors)
        or not policy.default_tenure_months
        or (str(form["tenure_months"].value()) != str(policy.default_tenure_months))
    )
    for metal in ("GOLD", "SILVER", "BRONZE"):
        try:
            rate = (
                defaults.rate(metal)
                if defaults is not None
                else resolve_pawn_metal_interest_rate_policy(
                    **scope, as_of_date=day, metal=metal
                )
            )
        except ValueError:
            continue
        result["direct_" + metal.lower() + "_rate"] = rate.monthly_interest_rate
    return result
