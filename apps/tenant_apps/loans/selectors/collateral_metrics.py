"""Read-only custody and portfolio aggregates for the collateral metrics page."""

from decimal import Decimal

from django.db.models import (
    Case,
    Count,
    DecimalField,
    Exists,
    ExpressionWrapper,
    F,
    Min,
    OuterRef,
    Q,
    Subquery,
    Sum,
    Value,
    When,
)
from django.utils import timezone

from apps.tenant_apps.loans.domain.vocabulary import CollateralCustodyState
from apps.tenant_apps.loans.models import (
    PawnCollateralItem,
    PawnLoan,
    PawnLoanCurrentBalance,
)
from apps.tenant_apps.loans.selectors.assessment_evidence import (
    usable_coverage_assessment,
    with_assessment_amounts,
)
from apps.tenant_apps.loans.selectors.risk_portfolio import _active_portfolio
from apps.tenancy.context import current_workspace_id

HELD_CUSTODY = (
    CollateralCustodyState.IN_VAULT.value,
    CollateralCustodyState.WITH_FUNDING_LENDER.value,
)
METALS = (("GOLD", "Gold"), ("SILVER", "Silver"))
COHORTS = (
    *METALS,
    ("MIXED", "Mixed metal"),
    ("OTHER", "Other metals"),
    ("NO_HELD", "No held items"),
)
BANDS = (
    ("within", "Below LTV warning"),
    ("warning", "LTV warning or higher"),
    ("shortfall", "Coverage shortfall"),
    ("unavailable", "Assessment unavailable"),
)
MEASURED_WEIGHT = Q(
    net_weight__gt=0, purity_percentage__gt=0, purity_percentage__lte=100
)
PURE_GRAMS = ExpressionWrapper(
    F("net_weight") * F("purity_percentage") / Decimal(100),
    output_field=DecimalField(max_digits=28, decimal_places=10),
)
BORROWER_TILE_LIMIT = 16


def active_borrower_tiles(*, workspace, licence, series):
    if current_workspace_id() != workspace.pk:
        raise ValueError("Borrower metrics require the matching Workspace context.")
    loans = PawnLoan.objects.filter(workspace=workspace, state="ACTIVE")
    if licence:
        loans = loans.filter(license=licence)
    if series:
        loans = loans.filter(series=series)
    rows = list(
        loans.values("borrower_id", "borrower__display_name")
        .annotate(active_count=Count("pk"))
        .order_by("-active_count", "borrower__display_name", "borrower_id")[
            : BORROWER_TILE_LIMIT + 1
        ]
    )
    return rows[:BORROWER_TILE_LIMIT], len(rows) > BORROWER_TILE_LIMIT


def held_metal_weights(items):
    """Group before pagination. Unknown measurements remain visible as item counts."""
    return list(
        items.filter(custody_state__in=HELD_CUSTODY)
        .order_by()
        .values("metal")
        .annotate(
            gross_grams=Sum("gross_weight", filter=Q(gross_weight__gt=0)),
            net_grams=Sum("net_weight", filter=Q(net_weight__gt=0)),
            gross_unknown=Count("pk", filter=~Q(gross_weight__gt=0)),
            net_unknown=Count("pk", filter=~Q(net_weight__gt=0)),
            pure_grams=Sum(PURE_GRAMS, filter=MEASURED_WEIGHT),
            item_count=Count("pk"),
            unknown_count=Count("pk", filter=~MEASURED_WEIGHT),
        )
        .order_by("metal")
    )


def collateral_portfolio(*, workspace, licence, series, metal):
    if current_workspace_id() != workspace.pk:
        raise ValueError("Collateral metrics require the matching Workspace context.")
    today = timezone.localdate()
    items = PawnCollateralItem.objects.filter(workspace=workspace)
    loans = _active_portfolio(today)
    for name, value in (("license", licence), ("series", series)):
        if value:
            items = items.filter(**{f"loan__{name}": value})
            loans = loans.filter(**{name: value})

    held = items.filter(loan_id=OuterRef("pk"), custody_state__in=HELD_CUSTODY)
    gold = Exists(held.filter(metal="GOLD"))
    silver = Exists(held.filter(metal="SILVER"))
    other = Exists(held.exclude(metal__in=("GOLD", "SILVER")))
    loans = loans.alias(
        metal_group=Case(
            When(gold & ~silver & ~other, then=Value("GOLD")),
            When(silver & ~gold & ~other, then=Value("SILVER")),
            When(gold | silver, then=Value("MIXED")),
            When(other, then=Value("OTHER")),
            default=Value("NO_HELD"),
        )
    )
    pure_weight = (
        held.order_by()
        .values("loan_id")
        .annotate(grams=Sum(PURE_GRAMS))
        .values("grams")
    )
    accepted = Q(
        current_balance__source=PawnLoanCurrentBalance.Source.CURRENT_STATE,
        current_balance__position_date__lte=today,
    ) & ~Exists(held.filter(~MEASURED_WEIGHT))
    principal_rows = (
        loans.filter(metal_group__in=("GOLD", "SILVER"))
        .order_by()
        .annotate(cohort=F("metal_group"))
        .values("cohort")
        .annotate(
            active=Count("pk"),
            included=Count("pk", filter=accepted),
            principal=Sum("current_balance__principal_outstanding", filter=accepted),
            grams=Sum(Subquery(pure_weight), filter=accepted),
        )
    )
    principal = {row["cohort"]: row for row in principal_rows}
    for row in principal.values():
        row["per_gram"] = row["principal"] / row["grams"] if row["grams"] else None

    if metal:
        loans = loans.filter(metal_group=metal)
    loans = with_assessment_amounts(loans)
    loans = loans.alias(
        has_coverage=Case(
            When(
                usable_coverage_assessment() & Q(risk_snapshot__collateral_value__gt=0),
                then=Value(True),
            ),
            default=Value(False),
        )
    )
    usable = Q(has_coverage=True)
    warning = (
        Q(risk_snapshot__flags__contains=["LTV_WARNING"])
        | Q(risk_snapshot__flags__contains=["LTV_BREACH"])
        | Q(risk_snapshot__flags__contains=["LTV_CRITICAL"])
    )
    shortfall = Q(shortfall__gt=0)
    band_filters = {
        "within": usable & ~warning & ~shortfall,
        "warning": usable & warning & ~shortfall,
        "shortfall": usable & shortfall,
        "unavailable": ~usable,
    }
    totals = loans.aggregate(
        active=Count("pk"),
        assessed=Count("pk", filter=usable),
        warning_count=Count("pk", filter=usable & warning),
        warning_exposure=Sum("coverage_exposure", filter=usable & warning),
        collateral=Sum("risk_snapshot__collateral_value", filter=usable),
        exposure=Sum("coverage_exposure", filter=usable),
        oldest_assessment=Min("risk_snapshot__assessed_at", filter=usable),
        **{
            f"band_{key}": Count("pk", filter=value)
            for key, value in band_filters.items()
        },
    )
    totals["ltv"] = (
        totals["exposure"] / totals["collateral"] if totals["collateral"] else None
    )
    return {
        "today": today,
        "inventory": held_metal_weights(items),
        "principal": principal,
        "totals": totals,
        "bands": [
            {"key": key, "label": label, "count": totals[f"band_{key}"]}
            for key, label in BANDS
        ],
        "band_loans": {
            key: loans.filter(condition) for key, condition in band_filters.items()
        },
    }
