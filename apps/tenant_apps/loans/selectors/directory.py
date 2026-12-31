"""Paged ordinary loans and retained closed source records, without admission."""

from django.core.paginator import Page, Paginator
from django.utils import timezone
from django.db.models import (
    BinaryField,
    BooleanField,
    Case,
    CharField,
    DecimalField,
    Exists,
    F,
    Func,
    IntegerField,
    OuterRef,
    Prefetch,
    Subquery,
    Q,
    Value,
    When,
)
from django.db.models.fields.json import KT
from django.db.models.functions import (
    Cast,
    Coalesce,
    Concat,
    Length,
    Lower,
    NullIf,
    Replace,
)

from apps.tenant_apps.loans.models import (
    HistoricalLoanEvidence,
    HistoricalLoanImport,
    PawnCollateralItem,
    PawnLoan,
)
from apps.tenant_apps.loans.models import current_tenant_workspace_id
from ..services.closed_principal_corrections import corrections
from .archive import closed_position_summaries, historical_loan_summary
from .directory_metrics import METRICS, ranked_references, sql_metric
from .loan_summary import collateral_preview

ARCHIVE_CANDIDATE_LIMIT = 500


def _source_bindings(prefix=""):
    system, source_id = F(prefix + "source_system"), F(prefix + "source_id")
    namespace_prefix = Concat(
        Value("legacy:"),
        Replace(
            Cast(F(prefix + "source_namespace"), CharField()), Value("-"), Value("")
        ),
        Value(":"),
    )
    valid_legacy = Q(
        **{
            prefix + "source_system__startswith": namespace_prefix,
            prefix
            + "source_system__regex": r"^legacy:[0-9a-f]{32}:[a-z][a-z0-9_]{0,62}$",
        }
    ) & ~Q(**{prefix + "source_system__endswith": ":public"})
    material = Concat(Cast(Length(system), CharField()), Value(":"), system, source_id)
    closed_key = Concat(
        Value("closed:"),
        Func(
            Func(
                Func(
                    material,
                    Value("UTF8"),
                    function="convert_to",
                    output_field=BinaryField(),
                ),
                function="sha256",
                output_field=BinaryField(),
            ),
            Value("hex"),
            function="encode",
            output_field=CharField(),
        ),
    )
    return dict(
        valid_binding=Case(
            When(
                valid_legacy | ~Q(**{prefix + "source_system__startswith": "legacy:"}),
                then=Value(True),
            ),
            default=Value(False),
            output_field=BooleanField(),
        ),
        # Invalid legacy bindings stay visible independently of admission. Their
        # derived key is never authority; keep validation out of this expression
        # so the valid-row anti-joins do not repeat the full legacy predicate.
        binding=Case(
            When(
                Q(**{prefix + "source_system__startswith": "legacy:"}),
                then=Concat(
                    Func(
                        system,
                        Value(":"),
                        Value(3),
                        function="split_part",
                        output_field=CharField(),
                    ),
                    Value(":"),
                    source_id,
                ),
            ),
            default=source_id,
            output_field=CharField(),
        ),
        closed_binding=Case(
            When(
                **{prefix + "source_system__startswith": "legacy:", "then": Value(None)}
            ),
            default=closed_key,
            output_field=CharField(),
        ),
    )


def unadmitted_historical_records(workspace_id, *, candidate_ids=None):
    """Use the same scoped identity as find_source_origin; names never merge rows.

    Select one latest retained snapshot per exact source identity. Original archive
    pages retain all snapshots. Financially admitted identities are shown through
    their ordinary loan rather than as duplicate archive cards.
    """
    if current_tenant_workspace_id() != workspace_id:
        raise ValueError("Loan browsing requires the active Workspace.")
    rows = HistoricalLoanEvidence.objects.filter(workspace_id=workspace_id)
    newer = rows.filter(
        source_namespace=OuterRef("source_namespace"),
        source_system=OuterRef("source_system"),
        source_id=OuterRef("source_id"),
        pk__gt=OuterRef("pk"),
    )
    if candidate_ids is not None:
        rows = rows.filter(pk__in=candidate_ids)
    rows = rows.alias(**_source_bindings())
    origins = HistoricalLoanImport.objects.filter(
        workspace_id=workspace_id, source_namespace=OuterRef("source_namespace")
    ).annotate(
        old_id=KT("document__loan__id"),
        old_system=KT("document__loan__borrower__source_system"),
    )
    # Separate EXISTS lets PostgreSQL hash the two scoped identity sets instead
    # of rescanning every Workspace import for each retained archive snapshot.
    bound_matches = origins.filter(source_id=OuterRef("binding"))
    old_matches = origins.filter(
        loan__is_imported_closed_position=False,
        source_id=OuterRef("source_id"),
        old_id=OuterRef("source_id"),
        old_system=OuterRef("source_system"),
    )
    closed_matches = origins.filter(source_id=OuterRef("closed_binding"))
    # Keep the valid/invalid sets separate so PostgreSQL can use anti-joins for
    # admission checks. The former closed-snapshot exclusion repeated these
    # exact namespace/key checks and added a large join before the same test.
    valid = (
        rows.filter(valid_binding=True)
        .filter(~Exists(bound_matches), ~Exists(old_matches), ~Exists(closed_matches))
        .order_by()
        .values("pk")
    )
    invalid = rows.filter(valid_binding=False).order_by().values("pk")
    return rows.filter(~Exists(newer), pk__in=valid.union(invalid, all=True))


def _sort_keys(key, *, historical):
    """Match the displayed fields without joining borrowers for other orders."""
    if key == "principal":
        if historical:
            # The archive contract permits 12 whole and 6 fractional digits.
            amount = Cast(
                KT("document__facts__original_principal"),
                DecimalField(max_digits=18, decimal_places=6),
            )
        else:
            # Keep the same precedence as accepted_original_principal. A
            # non-unique scalar subquery must fail rather than choose a value.
            corrected = (
                corrections()
                .filter(workspace_id=OuterRef("workspace_id"), loan_id=OuterRef("pk"))
                .order_by()
                .values(value=KT("metadata__after"))
            )
            amount = Case(
                When(
                    is_imported_closed_position=True,
                    principal_amount__isnull=True,
                    then=Cast(
                        Subquery(corrected),
                        DecimalField(max_digits=18, decimal_places=2),
                    ),
                ),
                default=F("principal_amount"),
                output_field=DecimalField(max_digits=18, decimal_places=2),
            )
        return {"sort_amount": amount}
    if key == "borrower":
        name = "search_borrower_name" if historical else "borrower__display_name"
        return {"sort_name": Lower(NullIf(name, Value(""), output_field=CharField()))}
    if key == "number":
        # Group prefixes and compare the numeric suffix so A2 precedes A10.
        field = "search_loan_number" if historical else "loan_number"
        number = Lower(NullIf(field, Value(""), output_field=CharField()))
        digits = Value("[0-9]+$")
        return {
            "sort_prefix": Func(
                number,
                digits,
                Value(""),
                function="REGEXP_REPLACE",
                output_field=CharField(),
            ),
            "sort_suffix": Cast(
                Func(number, digits, function="SUBSTRING", output_field=CharField()),
                DecimalField(max_digits=120, decimal_places=0),
            ),
        }
    return {}


def loan_directory_references(*, workspace_id, loan_filter, as_of_date=None):
    """One filter and ordering contract for paginated screens and full exports."""
    if current_tenant_workspace_id() != workspace_id:
        raise ValueError("Loan browsing requires the active Workspace.")
    archives = HistoricalLoanEvidence.objects.none()
    valid = loan_filter.is_valid()
    fields = loan_filter.form.cleaned_data if valid else {}
    mode = fields.get("records") or "ordinary"
    loans = (
        loan_filter.qs.filter(workspace_id=workspace_id)
        if valid
        else PawnLoan.objects.none()
    )
    if mode == "historical":
        loans = loans.none()
    elif mode == "review":
        # A closed position can be valid at zero debt while its entry amount
        # is unknown. Keep it in Loans, without repeating the source snapshot.
        loans = loans.filter(
            is_imported_closed_position=True, principal_amount__isnull=True
        ).filter(
            ~Exists(
                corrections().filter(workspace_id=workspace_id, loan_id=OuterRef("pk"))
            )
        )
    # An archive has no trusted local Party/licence/series FK. These filters cannot
    # establish that mapping from a name or from source-local database IDs.
    mapped_filters = any(
        fields.get(k) for k in ("borrower", "license", "series", "ticket", "metal")
    )
    if (
        valid
        and mode != "ordinary"
        and not fields.get("performance")
        and fields.get("state") in (None, "", "CLOSED")
        and not mapped_filters
    ):
        predicate = Q()
        query = (fields.get("q") or "").strip()
        if query:
            predicate &= (
                Q(source_id__icontains=query)
                | Q(search_loan_number__icontains=query)
                | Q(search_borrower_name__icontains=query)
            )
        borrower = (fields.get("borrower_q") or "").strip()
        if borrower:
            predicate &= Q(search_borrower_name__icontains=borrower)
        for field, lookup in (("loan_date_from", "gte"), ("loan_date_to", "lte")):
            if fields.get(field):
                predicate &= Q(
                    search_opened_on__isnull=False,
                    **{"search_opened_on__" + lookup: fields[field].isoformat()},
                )
        candidates = None
        if predicate:
            candidates = list(
                HistoricalLoanEvidence.objects.filter(workspace_id=workspace_id)
                .filter(predicate)
                .order_by()
                .values_list("pk", flat=True)[: ARCHIVE_CANDIDATE_LIMIT + 1]
            )
            if len(candidates) > ARCHIVE_CANDIDATE_LIMIT:
                candidates = None  # Complete SQL fallback, never truncated results.
        archives = unadmitted_historical_records(
            workspace_id, candidate_ids=candidates
        ).filter(predicate)
        if candidates is None:
            # After admission, only a few unresolved identities usually remain.
            # Reuse their fully checked IDs instead of repeating the expensive
            # source checks in both UNION count and page. Larger pending cohorts
            # keep the complete query; this bound never truncates real results.
            pending_ids = list(
                archives.order_by().values_list("pk", flat=True)[
                    : ARCHIVE_CANDIDATE_LIMIT + 1
                ]
            )
            if len(pending_ids) <= ARCHIVE_CANDIDATE_LIMIT:
                archives = HistoricalLoanEvidence.objects.filter(
                    workspace_id=workspace_id, pk__in=pending_ids
                )

    sort = fields.get("sort") or ""
    key = sort.removesuffix("_desc")
    keys = _sort_keys(key, historical=False)
    today = as_of_date or timezone.localdate()
    loans, metric = sql_metric(loans, key, today, workspace_id)
    if metric is not None:
        keys = {"metric": metric}
        archives = archives.annotate(metric=Value(None, output_field=DecimalField()))
    else:
        archives = archives.annotate(**_sort_keys(key, historical=True))
    loans = loans.annotate(**keys)
    ordering = [
        (
            F(k).desc(nulls_last=True)
            if sort.endswith("_desc")
            else F(k).asc(nulls_last=True)
        )
        for k in keys
    ]
    if sort != "added":
        ordering.append("directory_day" if sort == "oldest" else "-directory_day")

    columns = (
        "directory_kind",
        "directory_rank",
        "directory_day",
        "directory_at",
        "directory_pk",
        *keys,
    )
    ordinary = (
        loans.order_by()
        .annotate(
            directory_kind=Value("ordinary", output_field=CharField()),
            directory_rank=Case(
                When(state__in=("DRAFT", "APPROVED", "ACTIVE"), then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            ),
            directory_day=Coalesce(Cast("loan_date", CharField()), Value("")),
            directory_at=F("created_at"),
            directory_pk=F("pk"),
        )
        .values(*columns)
    )
    historical = (
        archives.order_by()
        .annotate(
            directory_kind=Value("historical", output_field=CharField()),
            directory_rank=Value(1, output_field=IntegerField()),
            directory_day=Coalesce(
                "search_opened_on", Value(""), output_field=CharField()
            ),
            directory_at=F("accepted_at"),
            directory_pk=F("pk"),
        )
        .values(*columns)
    )
    references = ordinary.union(historical, all=True).order_by(
        "directory_rank",
        *ordering,
        "-directory_at",
        "directory_kind",
        "-directory_pk",
    )
    if key in METRICS and metric is None:
        references = ranked_references(
            references,
            loans=loans,
            workspace_id=workspace_id,
            key=key,
            descending=sort.endswith("_desc"),
            today=today,
        )
    return references, bool(mapped_filters and mode != "ordinary")


def _directory_rows(workspace_id, selected, *, for_export=False):
    loan_ids = [
        r["directory_pk"] for r in selected if r["directory_kind"] == "ordinary"
    ]
    archive_ids = [
        r["directory_pk"] for r in selected if r["directory_kind"] == "historical"
    ]
    local = (
        PawnLoan.objects.filter(workspace_id=workspace_id, pk__in=loan_ids)
        .select_related("borrower", "license", "series", "current_balance")
        .prefetch_related("series__number_sequences")
    )
    local = local.prefetch_related(
        Prefetch(
            "collateral_items",
            queryset=PawnCollateralItem.objects.filter(
                workspace_id=workspace_id
            ).order_by("pk"),
        )
    )
    local = local.in_bulk()
    closed = closed_position_summaries(local.values())
    retained = HistoricalLoanEvidence.objects.filter(
        workspace_id=workspace_id, pk__in=archive_ids
    ).in_bulk()
    rows = []
    for reference in selected:
        if reference["directory_kind"] == "ordinary":
            loan = local[reference["directory_pk"]]
            preview = (
                None
                if for_export
                else collateral_preview(
                    loan.collateral_items.all(),
                    provisional=loan.state in {"DRAFT", "APPROVED", "CANCELLED"},
                )
            )
            rows.append(
                dict(
                    kind="ordinary",
                    loan=loan,
                    **closed.get(
                        loan.pk,
                        dict(
                            principal_at_entry=loan.principal_amount,
                            review_source=False,
                            pledged_articles=[],
                        ),
                    ),
                    collateral_preview=preview,
                    metric=reference.get("metric"),
                )
            )
        else:
            evidence = retained[reference["directory_pk"]]
            rows.append(
                dict(
                    kind="historical",
                    evidence=evidence,
                    summary=historical_loan_summary(evidence.document),
                )
            )
    return rows


def loan_directory_page(*, workspace_id, loan_filter, page):
    """Filter and order references, then hydrate only the selected 25 cards."""
    references, mapped_filters = loan_directory_references(
        workspace_id=workspace_id, loan_filter=loan_filter
    )
    paginator = Paginator(references, 25)
    if page in (None, "", 1, "1") and loan_filter.form.cleaned_data.get("q"):
        # Counter searches usually fit on one page. Bound the probe and reuse
        # the rows even when a broad search still needs an exact SQL count.
        first = list(references[: paginator.per_page + 1])
        if len(first) <= paginator.per_page:
            paginator = Paginator(first, paginator.per_page)
        result = Page(first[: paginator.per_page], 1, paginator)
    else:
        result = paginator.get_page(page)
    result.object_list = _directory_rows(workspace_id, list(result.object_list))
    return result, mapped_filters


def loan_directory_export_rows(*, workspace_id, loan_filter, as_of_date=None):
    """Every matching record, in screen order, with bounded model hydration."""
    from itertools import batched

    if not loan_filter.is_valid():
        raise ValueError("Correct the loan filters before exporting.")
    references, _ = loan_directory_references(
        workspace_id=workspace_id, loan_filter=loan_filter, as_of_date=as_of_date
    )
    stream = (
        references
        if isinstance(references, list)
        else references.iterator(chunk_size=250)
    )
    for selected in batched(stream, 250):
        yield from _directory_rows(workspace_id, selected, for_export=True)
