"""Workspace collateral and immutable release browsing."""

from urllib.parse import urlencode, urlsplit

import django_filters
import django_tables2 as tables
from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q, CharField, Value, Prefetch
from django.db.models.functions import Cast, Replace
from django.http import Http404, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods
from django.views.decorators.vary import vary_on_headers
from apps.tenant_apps.loans.access import (
    loans_action_required,
    loans_workspace_required,
)
from apps.tenant_apps.loans.filters import _within_storage_hierarchy
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanSeries,
    PawnCollateralItem,
    PawnCollateralPhoto,
    PawnLoan,
    PawnLoanCurrentBalance,
    PawnLoanRelease,
    PawnStorageLocation,
)
from apps.tenant_apps.loans.selectors.collateral_metrics import (
    BANDS,
    COHORTS,
    HELD_CUSTODY,
    METALS,
    active_borrower_tiles,
    collateral_portfolio,
    held_metal_weights,
)
from apps.tenant_apps.loans.web.counter_navigation import (
    counter_return,
    with_counter_return,
)


class CollateralFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method="search", label="Search items, IDs, loans or borrowers"
    )
    metal = django_filters.ChoiceFilter(
        choices=PawnCollateralItem._meta.get_field("metal").choices,
        empty_label="All metals",
    )
    custody_state = django_filters.ChoiceFilter(
        choices=PawnCollateralItem._meta.get_field("custody_state").choices,
        label="Custody",
        empty_label="All custody states",
    )
    loan_state = django_filters.ChoiceFilter(
        field_name="loan__state",
        choices=PawnLoan._meta.get_field("state").choices,
        label="Loan status",
        empty_label="All loan statuses",
    )
    license = django_filters.ModelChoiceFilter(
        field_name="loan__license",
        queryset=LoanLicense.objects.none(),
        label="Licence",
    )
    series = django_filters.ModelChoiceFilter(
        field_name="loan__series",
        queryset=LoanSeries.objects.none(),
    )
    held = django_filters.ChoiceFilter(
        choices=(("1", "Held items only"),),
        empty_label="Any holding status",
        method="filter_held",
        label="Held items",
    )
    storage = django_filters.ModelChoiceFilter(
        queryset=PawnStorageLocation.objects.none(),
        method="storage_filter",
        label="Storage (including children)",
        empty_label="All storage locations",
    )

    class Meta:
        model = PawnCollateralItem
        fields = ()

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.filters["storage"].queryset = PawnStorageLocation.objects.filter(
            workspace=workspace
        )
        self.filters["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        self.filters["series"].queryset = LoanSeries.objects.filter(
            workspace=workspace
        ).select_related("license")

    def filter_held(self, queryset, name, value):
        return queryset.filter(custody_state__in=HELD_CUSTODY)

    def search(self, queryset, name, value):
        query = (
            Q(description__icontains=value)
            | Q(loan__loan_number__icontains=value)
            | Q(loan__borrower__display_name__icontains=value)
            | Q(loan__borrower__party_code__icontains=value)
        )
        identity = value.removeprefix("CI-").removeprefix("ci-").replace("-", "")
        if identity and all(c in "0123456789abcdefABCDEF" for c in identity):
            queryset = queryset.alias(
                item_identity=Replace(
                    Cast("public_id", CharField()), Value("-"), Value("")
                )
            )
            query |= Q(item_identity__istartswith=identity)
        return queryset.filter(query)

    def storage_filter(self, queryset, name, value):
        return queryset.filter(
            _within_storage_hierarchy("current_storage_location__", value)
        )


class ReleaseFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method="search", label="Search release, loan or borrower"
    )
    kind = django_filters.ChoiceFilter(
        method="filter_kind",
        choices=(("full", "Full"), ("partial", "Partial")),
        label="Release type",
        empty_label="All release types",
    )
    status = django_filters.ChoiceFilter(
        method="filter_status",
        choices=(("recorded", "Recorded"), ("reversed", "Reversed")),
        label="Status",
        empty_label="All statuses",
    )
    date_from = django_filters.DateFilter(
        field_name="effective_date",
        lookup_expr="gte",
        label="Release date from",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    date_to = django_filters.DateFilter(
        field_name="effective_date",
        lookup_expr="lte",
        label="Release date to",
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    class Meta:
        model = PawnLoanRelease
        fields = ()

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(release_number__icontains=value)
            | Q(loan__loan_number__icontains=value)
            | Q(loan__borrower__display_name__icontains=value)
            | Q(loan__borrower__party_code__icontains=value)
        )

    def filter_kind(self, queryset, name, value):
        return queryset.filter(is_full_release=value == "full")

    def filter_status(self, queryset, name, value):
        return queryset.filter(reversal__isnull=value == "recorded")


class CollateralTable(tables.Table):
    description = tables.TemplateColumn(
        template_name="loans/browse/_collateral_identity.html",
        verbose_name="Collateral",
        order_by="description",
    )
    borrower = tables.Column(
        accessor="loan.borrower.display_name", verbose_name="Borrower"
    )
    loan = tables.TemplateColumn(
        """<a hx-boost="false" href="{% url 'workspace_slug_loan_detail' request.workspace.slug record.loan_id %}">{{ record.loan.loan_number }}</a><div class="small text-muted">{{ record.loan.get_state_display }}</div>""",
        order_by="loan__loan_number",
    )

    class Meta:
        model = PawnCollateralItem
        fields = (
            "description",
            "borrower",
            "loan",
            "metal",
            "gross_weight",
            "net_weight",
            "purity_percentage",
            "latest_appraised_value",
            "custody_state",
            "current_storage_location",
        )
        template_name = "django_tables2/bootstrap5.html"
        attrs = {"class": "table table-hover align-middle"}
        empty_text = "No collateral matches these filters."


class ReleaseTable(tables.Table):
    release_number = tables.TemplateColumn(
        """{% load counter_navigation %}<a hx-boost="false" href="{% counter_url 'workspace_loans:pawn_release_detail' request.workspace.slug record.pk from_page=True %}">{{ record.release_number }}</a>""",
        order_by="release_number",
    )
    borrower = tables.Column(
        accessor="loan.borrower.display_name", verbose_name="Borrower"
    )
    loan = tables.TemplateColumn(
        """<a hx-boost="false" href="{% url 'workspace_slug_loan_detail' request.workspace.slug record.loan_id %}">{{ record.loan.loan_number }}</a>""",
        order_by="loan__loan_number",
    )
    kind = tables.TemplateColumn(
        """{% if record.is_full_release %}Full{% else %}Partial{% endif %}""",
        verbose_name="Type",
        order_by="is_full_release",
    )
    settlement_amount = tables.Column(verbose_name="Settlement (INR)", orderable=False)
    status = tables.TemplateColumn(
        """{% if record.reversal %}Reversed{% else %}Recorded{% endif %}""",
        orderable=False,
    )

    def render_settlement_amount(self, record):
        from apps.tenant_apps.loans.selectors.recorded_settlements import (
            restated_release,
        )

        current = restated_release(record)
        return f"{current.settlement_amount:,.2f}" + (
            " (corrected)" if getattr(current, "correction_status", "") else ""
        )

    class Meta:
        model = PawnLoanRelease
        fields = (
            "release_number",
            "borrower",
            "loan",
            "effective_date",
            "kind",
            "settlement_amount",
            "status",
        )
        template_name = "django_tables2/bootstrap5.html"
        attrs = {"class": "table table-hover align-middle"}
        empty_text = "No releases match these filters."


def _list(request, filterset, table_class, title, description, empty_message):
    for field in filterset.form.fields.values():
        field.widget.attrs["class"] = (
            "form-select" if isinstance(field.widget, forms.Select) else "form-control"
        )
    search = filterset.form.fields["q"]
    search.widget.input_type = "search"
    search.widget.attrs["placeholder"] = search.label
    valid_filters = filterset.is_valid()
    queryset = filterset.qs if valid_filters else filterset.queryset.none()
    table = table_class(queryset)
    tables.RequestConfig(request, paginate=False).configure(table)
    orders = {"": "Newest first"}
    for column in table.columns.iterorderable():
        if column.name == "effective_date":
            orders[column.name] = "Oldest first"
            orders["-effective_date"] = "Release date: newest first"
        else:
            orders[column.name] = f"{column.header} ascending"
            orders[f"-{column.name}"] = f"{column.header} descending"
    selected_order = request.GET.get(table.prefixed_order_by_field, "")
    if selected_order not in orders:
        selected_order = ""
    table.paginate(per_page=25)
    table.page = table.paginator.get_page(request.GET.get("page"))
    fragment = (
        request.headers.get("HX-Request") == "true"
        and request.headers.get("HX-History-Restore-Request") != "true"
    )
    return render(
        request,
        "loans/browse/_content.html" if fragment else "loans/browse/list.html",
        {
            "filter": filterset,
            "orders": orders,
            "selected_order": selected_order,
            "order_label": orders[selected_order],
            "has_filters": any(
                field.value() for field in filterset.form if field.name != "q"
            ),
            "table": table,
            "title": title,
            "description": description,
            "empty_message": (
                empty_message
                if valid_filters and not any(filterset.form.cleaned_data.values())
                else table.empty_text
            ),
            "valid_filters": valid_filters,
            "held_weights": (
                held_metal_weights(queryset)
                if isinstance(filterset, CollateralFilter) and valid_filters
                else None
            ),
        },
    )


@loans_workspace_required
@require_GET
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
def collateral_list(request):
    queryset = (
        PawnCollateralItem.objects.filter(workspace=request.loans_workspace)
        .select_related("loan__borrower", "current_storage_location")
        .prefetch_related(
            Prefetch(
                "photos",
                queryset=PawnCollateralPhoto.objects.order_by("-captured_at", "-pk")[
                    :1
                ],
                to_attr="list_photos",
            )
        )
        .order_by("-created_at", "-pk")
    )
    return _list(
        request,
        CollateralFilter(
            request.GET, queryset=queryset, workspace=request.loans_workspace
        ),
        CollateralTable,
        "Collateral",
        "Browse pledged items, their loan status and current custody. Weights are in grams; purity is a percentage.",
        "Collateral appears here after you record a loan with pledged items.",
    )


class CollateralMetricsFilter(forms.Form):
    license = forms.ModelChoiceField(
        LoanLicense.objects.none(),
        required=False,
        label="Licence",
        empty_label="All licences",
    )
    series = forms.ModelChoiceField(
        LoanSeries.objects.none(), required=False, empty_label="All series"
    )
    metal = forms.ChoiceField(
        choices=(("", "All collateral"), *COHORTS), required=False, label="LTV group"
    )
    band = forms.ChoiceField(
        choices=(("", "All assessments"), *BANDS),
        required=False,
        widget=forms.HiddenInput,
    )

    def __init__(self, data, *, workspace, borrower_view=False):
        super().__init__(data)
        self.fields["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        )
        self.fields["series"].queryset = LoanSeries.objects.filter(
            workspace=workspace
        ).select_related("license")
        for name in ("license", "series", "metal"):
            self.fields[name].widget.attrs["class"] = "form-select"
        if borrower_view:
            self.fields.pop("metal")
            self.fields.pop("band")

    def clean(self):
        values = super().clean()
        licence, series = values.get("license"), values.get("series")
        if licence and series and series.license_id != licence.pk:
            self.add_error("series", "Choose a series under the selected licence.")
        return values


@loans_workspace_required
@require_GET
@never_cache
def collateral_metrics(request):
    workspace = request.loans_workspace
    borrower_view = request.GET.get("view") == "borrowers"
    form = CollateralMetricsFilter(
        request.GET, workspace=workspace, borrower_view=borrower_view
    )
    context = {"workspace": workspace, "form": form, "borrower_view": borrower_view}
    if form.is_valid():
        licence = form.cleaned_data["license"]
        series = form.cleaned_data["series"]
        if borrower_view:
            tiles, more = active_borrower_tiles(
                workspace=workspace, licence=licence, series=series
            )
            loan_list = reverse("workspace_slug_loan_list", args=[workspace.slug])
            filters = {"state": "ACTIVE"}
            if licence:
                filters["license"] = licence.pk
            if series:
                filters["series"] = series.pk
            for tile in tiles:
                tile["url"] = (
                    loan_list
                    + "?"
                    + urlencode({**filters, "borrower": tile["borrower_id"]})
                )
            context.update(
                tiles=tiles,
                more_borrowers=more,
                active_loans_url=loan_list + "?" + urlencode(filters),
            )
            return render(request, "loans/browse/collateral_metrics.html", context)
        metal = form.cleaned_data["metal"]
        band = form.cleaned_data["band"]
        result = collateral_portfolio(
            workspace=workspace, licence=licence, series=series, metal=metal
        )
        if band:
            matches = Paginator(result["band_ids"][band], 25).get_page(
                request.GET.get("page")
            )
            loans = (
                PawnLoan.objects.filter(workspace=workspace, state="ACTIVE")
                .only("pk", "loan_number")
                .in_bulk(matches.object_list)
            )
            matches.object_list = [
                loans[pk] for pk in matches.object_list if pk in loans
            ]
            for loan in matches.object_list:
                loan.coverage_ratio = result["coverage"][loan.pk].ltv
            context["matches"] = matches
            context["band_label"] = dict(BANDS)[band]
            context["selected_band"] = band
        context.update(
            portfolio=result,
            principal_rows=[
                (label, result["principal"].get(code)) for code, label in METALS
            ],
        )
    return render(request, "loans/browse/collateral_metrics.html", context)


@loans_workspace_required
@require_GET
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
def release_list(request):
    queryset = (
        PawnLoanRelease.objects.filter(workspace=request.loans_workspace)
        .select_related("loan__borrower", "reversal")
        .order_by("-effective_date", "-pk")
    )
    return _list(
        request,
        ReleaseFilter(request.GET, queryset=queryset),
        ReleaseTable,
        "Releases",
        "Find full and partial releases, including reversed records.",
        "Releases appear here after you record a pledge handover.",
    )


def _release_navigation(request, release):
    slug = request.loans_workspace.slug
    list_url = reverse("workspace_loans:pawn_release_list", args=[slug])
    origin = counter_return(request)
    filters = urlsplit(origin)
    from_list = filters.path == list_url
    queryset = PawnLoanRelease.objects.filter(workspace_id=release.workspace_id)
    if from_list and filters.query:
        filtered = ReleaseFilter(QueryDict(filters.query), queryset=queryset)
        queryset = filtered.qs if filtered.is_valid() else queryset.none()
    same_day = Q(effective_date=release.effective_date)
    previous = (
        queryset.filter(
            Q(effective_date__gt=release.effective_date)
            | same_day & Q(pk__gt=release.pk)
        )
        .order_by("effective_date", "pk")
        .values("pk", "release_number")
        .first()
    )
    following = (
        queryset.filter(
            Q(effective_date__lt=release.effective_date)
            | same_day & Q(pk__lt=release.pk)
        )
        .order_by("-effective_date", "-pk")
        .values("pk", "release_number")
        .first()
    )
    for entry in (previous, following):
        if entry is not None:
            url = reverse(
                "workspace_loans:pawn_release_detail", args=[slug, entry["pk"]]
            )
            entry["url"] = with_counter_return(url, request) if from_list else url
    return {
        "back_url": origin if from_list else list_url,
        "previous": previous,
        "next": following,
    }


@loans_workspace_required
@require_GET
def release_detail(request, release_pk):
    from apps.tenant_apps.loans.selectors.loan_cash import current_release_payment
    from apps.tenant_apps.loans.selectors.recorded_settlements import restated_release
    from apps.tenant_apps.loans.services.paper_handover import confirmation_record_for

    release = get_object_or_404(
        PawnLoanRelease.objects.select_related(
            "loan__borrower", "created_by", "reversal__created_by"
        ).prefetch_related("items__collateral_item"),
        workspace=request.loans_workspace,
        pk=release_pk,
    )
    handover = confirmation_record_for(release)
    from apps.tenant_apps.loans.services.mistaken_closures import correction_for

    mistaken_closure = correction_for(release)
    from apps.tenant_apps.loans.services.current_release_corrections import (
        current_release_correction_source,
    )

    can_correct_release = (
        request.loans_workspace_access.can("workspace.settings.manage")
        and current_release_correction_source(release)
        and release.loan.state == "CLOSED"
        and not getattr(release, "reversal", None)
    )
    navigation = _release_navigation(request, release)
    release = restated_release(release)
    snapshot = release.valuation_snapshot or {}
    current_release = (
        release.loan_event_id is None
        and snapshot.get("profile") == "current-state-release/1"
    )
    payment = (
        current_release_payment(release)
        if current_release
        and not mistaken_closure
        and not getattr(release, "reversal", None)
        else None
    )
    return render(
        request,
        "loans/browse/release_detail.html",
        {
            "release": release,
            "release_navigation": navigation,
            "can_correct_release": can_correct_release,
            "handover_confirmation": handover,
            "mistaken_closure": mistaken_closure,
            "release_payment": payment,
            "release_without_payment": (
                current_release
                and release.settlement_amount == 0
                and snapshot.get("payment_id") is None
            ),
        },
    )


class CurrentReleaseCorrectionForm(forms.Form):
    no_payment_received = forms.BooleanField(
        label="No payment was received at this release"
    )
    collateral_never_left = forms.BooleanField(
        label="I checked each listed item and confirmed it never left our custody"
    )
    reason = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
    )
    expected_revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    expected_custody_revision = forms.CharField(max_length=64, widget=forms.HiddenInput)


@loans_action_required("workspace.settings.manage")
@never_cache
@require_http_methods(["GET", "POST"])
def correct_release(request, release_pk):
    from apps.tenant_apps.loans.services.current_release_corrections import (
        correct_mistaken_current_release,
        current_release_correction_source,
    )
    from apps.tenant_apps.loans.services.current_state_closure import (
        release_custody_revision,
    )

    release = get_object_or_404(
        PawnLoanRelease.objects.select_related("loan__borrower", "reversal"),
        workspace=request.loans_workspace,
        pk=release_pk,
    )
    if not current_release_correction_source(release):
        raise Http404("This release does not support current-state correction.")
    loan = release.loan
    if request.method == "GET" and getattr(release, "reversal", None):
        return redirect(
            "workspace_loans:pawn_release_detail", request.workspace.slug, release.pk
        )
    balance = get_object_or_404(
        PawnLoanCurrentBalance, loan=loan, source="CURRENT_STATE"
    )
    items = list(loan.collateral_items.order_by("pk"))
    form = CurrentReleaseCorrectionForm(
        request.POST if request.method == "POST" else None,
        initial={
            "expected_revision": balance.revision,
            "expected_custody_revision": release_custody_revision(items),
        },
    )
    if form.is_valid():
        try:
            correct_mistaken_current_release(
                release.pk, actor=request.user, **form.cleaned_data
            )
        except (ValueError, ValidationError) as exc:
            form.add_error(
                None, exc.messages if isinstance(exc, ValidationError) else str(exc)
            )
        else:
            messages.success(
                request, "Release corrected. The loan is open for servicing."
            )
            return redirect(
                "workspace_loans:pawn_release_detail",
                request.workspace.slug,
                release.pk,
            )
    return render(
        request,
        "loans/browse/release_correction.html",
        {
            "release": release,
            "items": items,
            "form": form,
            "needs_interest_review": "position_before"
            not in release.valuation_snapshot,
        },
    )
