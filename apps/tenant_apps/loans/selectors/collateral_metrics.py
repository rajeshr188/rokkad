"""Read-only custody and portfolio aggregates for the collateral metrics page."""

from decimal import Decimal

from django.db.models import (
    Case,
    Count,
    DecimalField,
    Exists,
    ExpressionWrapper,
    F,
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
from apps.tenant_apps.loans.domain.ltv import calculate_ltv_ratio
from .rate_impact import get_loan_coverage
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
    loans = PawnLoan.objects.filter(workspace=workspace, state="ACTIVE")
    for name, value in (("license", licence), ("series", series)):
        if value:
            items = items.filter(**{f"loan__{name}": value})
            loans = loans.filter(**{name: value})

    held = items.filter(loan_id=OuterRef("pk"), custody_state__in=HELD_CUSTODY)
    gold = Exists(held.filter(metal="GOLD"))
    silver = Exists(held.filter(metal="SILVER"))
    other = Exists(held.exclude(metal__in=("GOLD", "SILVER")))
    groups = {
        "GOLD": gold & ~silver & ~other,
        "SILVER": silver & ~gold & ~other,
        "MIXED": (gold & silver) | ((gold | silver) & other),
        "OTHER": other & ~gold & ~silver,
        "NO_HELD": ~Exists(held),
    }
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
        loans.filter(groups["GOLD"] | groups["SILVER"])
        .order_by()
        .annotate(cohort=Case(When(gold, then=Value("GOLD")), default=Value("SILVER")))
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
        loans = loans.filter(groups[metal])
    coverage = get_loan_coverage(loans, workspace_id=workspace.pk, today=today)
    bands = {key: [] for key, _ in BANDS}
    exposure = collateral = warning_exposure = Decimal(0)
    warning_count = 0
    oldest_saved = None
    for pk, row in coverage.items():
        if row.ltv is None:
            bands["unavailable"].append(pk)
            continue
        exposure += row.exposure
        collateral += row.collateral
        if row.saved_at and (oldest_saved is None or row.saved_at < oldest_saved):
            oldest_saved = row.saved_at
        if row.warning:
            warning_count += 1
            warning_exposure += row.exposure
        if row.exposure > row.collateral:
            bands["shortfall"].append(pk)
        elif row.warning:
            bands["warning"].append(pk)
        else:
            bands["within"].append(pk)
    assessed = len(coverage) - len(bands["unavailable"])
    return {
        "today": today,
        "inventory": held_metal_weights(items),
        "principal": principal,
        "totals": dict(
            active=len(coverage),
            assessed=assessed,
            warning_count=warning_count,
            warning_exposure=warning_exposure if warning_count else None,
            collateral=collateral if assessed else None,
            exposure=exposure if assessed else None,
            ltv=calculate_ltv_ratio(exposure, collateral),
            oldest_assessment=oldest_saved,
        ),
        "bands": [
            {"key": key, "label": label, "count": len(bands[key])}
            for key, label in BANDS
        ],
        "band_ids": bands,
        "coverage": coverage,
    }
