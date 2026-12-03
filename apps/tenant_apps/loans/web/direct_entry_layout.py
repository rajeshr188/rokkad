"""Read-only standing-policy guidance for the direct New loan editor."""

from django.core.exceptions import ValidationError
from django.db.models import Q

from apps.tenant_apps.loans.services.current_lending_settings import (
    resolve_entry_lending_context,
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
    )
    try:
        series = form.fields["series"].clean(form["series"].value())
        day = form.fields["loan_date"].clean(form["loan_date"].value())
    except ValidationError:
        return result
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
        terms, monthly_rate = resolve_entry_lending_context(
            **scope, as_of_date=day, current_settings=form.automatic_product
        )
    except ValueError:
        return result
    tenure = terms["default_tenure_months"]
    result.update(
        direct_standing_tenure=tenure,
        direct_valuation_method=terms["valuation_method"],
        direct_upfront_periods=terms["advance_interest_periods"],
    )
    result["direct_tenure_open"] = (
        bool(form["tenure_months"].errors)
        or not tenure
        or str(form["tenure_months"].value()) != str(tenure)
    )
    for metal in ("GOLD", "SILVER", "BRONZE"):
        try:
            rate = monthly_rate(metal)
        except ValueError:
            continue
        result["direct_" + metal.lower() + "_rate"] = rate
    return result
