"""Rates public facade for cross-app read access."""

from dataclasses import dataclass
from datetime import date, datetime
from apps.tenancy.context import current_workspace_id


@dataclass(frozen=True)
class CommodityRateLookupResult:
    status: str
    rate: object | None = None
    commodity_code: str = ""
    metal: str = ""
    currency: str = ""
    purity: str = ""
    next_effective_at: datetime | None = None


COMMODITY_TO_RATE_METAL = {
    "GOLD": "Gold",
    "SILVER": "Silver",
    "BRONZE": "Bronze",
}

RATE_FOUND = "FOUND"
RATE_MISSING = "MISSING_RATE"
RATE_UNSUPPORTED_COMMODITY = "UNSUPPORTED_COMMODITY"
RATE_UNSUPPORTED_CURRENCY = "UNSUPPORTED_CURRENCY"
RATE_UNSUPPORTED_PURITY = "UNSUPPORTED_PURITY"
_LATEST_QUOTE_ORDER = ("-effective_at", "-timestamp", "-pk")


def get_workspace_rate_dashboard_summary():
    from apps.tenant_apps.rates.models import RateSource

    quotes = get_current_workspace_quotes()
    return {
        "gold_rate": quotes.get("Gold"),
        "silver_rate": quotes.get("Silver"),
        "bronze_rate": quotes.get("Bronze"),
        "has_rate_sources": RateSource.objects.filter(
            workspace_id=current_workspace_id()
        ).exists(),
    }


def _matching_quotes(*, currency, purity):
    from apps.tenant_apps.rates.models import Rate

    return Rate.objects.filter(
        workspace_id=current_workspace_id(),
        currency=currency,
        purity=purity,
        successor__isnull=True,
        is_withdrawal=False,
    )


def get_current_workspace_quotes(*, as_of=None):
    """Read the latest effective lending reference quote for each supported metal."""
    from django.utils import timezone

    quotes = (
        _matching_quotes(currency="INR", purity="24k")
        .filter(
            metal__in=COMMODITY_TO_RATE_METAL.values(),
            effective_at__lte=as_of if as_of is not None else timezone.now(),
        )
        .order_by("metal", *_LATEST_QUOTE_ORDER)
        .distinct("metal")
    )
    return {quote.metal: quote for quote in quotes}


def get_latest_commodity_valuation_rate(
    *,
    commodity_code: str,
    as_of: date | datetime | None = None,
    currency: str = "INR",
    purity: str = "24k",
    include_next_effective_at: bool = False,
) -> CommodityRateLookupResult:
    from apps.tenant_apps.rates.models import Rate
    from django.utils import timezone

    normalized_code = (commodity_code or "").strip().upper()
    normalized_currency = (currency or "").strip().upper()
    normalized_purity = (purity or "").strip()
    metal = COMMODITY_TO_RATE_METAL.get(normalized_code)

    if not metal:
        return CommodityRateLookupResult(
            status=RATE_UNSUPPORTED_COMMODITY,
            commodity_code=normalized_code,
            currency=normalized_currency,
            purity=normalized_purity,
        )

    if normalized_currency not in {choice[0] for choice in Rate.Currency.choices}:
        return CommodityRateLookupResult(
            status=RATE_UNSUPPORTED_CURRENCY,
            commodity_code=normalized_code,
            metal=metal,
            currency=normalized_currency,
            purity=normalized_purity,
        )

    if normalized_purity not in {choice[0] for choice in Rate.Purity.choices}:
        return CommodityRateLookupResult(
            status=RATE_UNSUPPORTED_PURITY,
            commodity_code=normalized_code,
            metal=metal,
            currency=normalized_currency,
            purity=normalized_purity,
        )

    rates = _matching_quotes(
        currency=normalized_currency, purity=normalized_purity
    ).filter(metal=metal)
    as_of = as_of if as_of is not None else timezone.now()
    next_effective_at = None
    if include_next_effective_at:
        if not isinstance(as_of, datetime) or timezone.is_naive(as_of):
            raise ValueError(
                "Scheduled quote lookup requires an aware assessment instant."
            )
        next_effective_at = (
            rates.filter(effective_at__gt=as_of)
            .order_by("effective_at")
            .values_list("effective_at", flat=True)
            .first()
        )
    if isinstance(as_of, datetime):
        rates = rates.filter(effective_at__lte=as_of)
    else:
        rates = rates.filter(effective_at__date__lte=as_of)

    rate = rates.order_by(*_LATEST_QUOTE_ORDER).first()
    if not rate:
        return CommodityRateLookupResult(
            status=RATE_MISSING,
            commodity_code=normalized_code,
            metal=metal,
            currency=normalized_currency,
            purity=normalized_purity,
            next_effective_at=next_effective_at,
        )

    return CommodityRateLookupResult(
        status=RATE_FOUND,
        rate=rate,
        commodity_code=normalized_code,
        metal=metal,
        currency=normalized_currency,
        purity=normalized_purity,
        next_effective_at=next_effective_at,
    )
