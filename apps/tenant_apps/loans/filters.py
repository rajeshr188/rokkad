from uuid import UUID

import django_filters
from django import forms
from django.db.models import BooleanField, Case, Q, Value, When
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from apps.tenant_apps.party.models import Party
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.widgets import LoanBorrowerAutocompleteWidget

from apps.tenant_apps.loans.integrations.notice_delivery import (
    get_pawn_notice_delivery_states,
)

from apps.tenant_apps.loans.models import (
    LoanDocumentIssue,
    LoanLicense,
    LoanSeries,
    PawnLoan,
    PawnCollateralItem,
    PawnLoanEvent,
    PawnLoanNotice,
    PawnPhysicalVerificationSession,
    PawnStorageLocation,
    HistoricalLoanImport,
)


def _within_storage_hierarchy(field_prefix, location):
    return (
        Q(**{f"{field_prefix}pk": location.pk})
        | Q(**{f"{field_prefix}parent_id": location.pk})
        | Q(**{f"{field_prefix}parent__parent_id": location.pk})
        | Q(**{f"{field_prefix}parent__parent__parent_id": location.pk})
        | Q(**{f"{field_prefix}parent__parent__parent__parent_id": location.pk})
    )


def _storage_text_query(field_prefix, value):
    query = Q(**{f"{field_prefix}code__icontains": value}) | Q(
        **{f"{field_prefix}name__icontains": value}
    )
    parent_prefix = f"{field_prefix}parent__"
    for _ in range(4):
        query |= Q(**{f"{parent_prefix}code__icontains": value})
        query |= Q(**{f"{parent_prefix}name__icontains": value})
        parent_prefix += "parent__"
    return query


class PawnLoanSearchForm(forms.Form):
    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("loan_date_from"), cleaned.get("loan_date_to")
        if start and end and start > end:
            self.add_error(
                "loan_date_to", _("End date must be on or after start date.")
            )
        return cleaned


class PawnLoanFilter(django_filters.FilterSet):
    IMPORT_ALIAS_CANDIDATE_LIMIT = 500
    sort = django_filters.ChoiceFilter(
        method="filter_records",
        label=_("Sort by"),
        choices=[
            ("oldest", _("Loan date (oldest first)")),
            ("added", _("Recently added")),
            ("number", _("Loan number (ascending)")),
            ("number_desc", _("Loan number (descending)")),
            ("borrower", _("Borrower (A to Z)")),
            ("borrower_desc", _("Borrower (Z to A)")),
            ("outstanding_desc", _("Principal left (highest)")),
            ("outstanding", _("Principal left (lowest)")),
            ("interest_desc", _("Interest to date (highest)")),
            ("interest", _("Interest to date (lowest)")),
            ("ltv_desc", _("LTV (highest)")),
            ("ltv", _("LTV (lowest)")),
            ("principal_desc", _("Principal at entry (highest)")),
            ("principal", _("Principal at entry (lowest)")),
        ],
        empty_label=_("Loan date (newest first)"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    records = django_filters.ChoiceFilter(
        method="filter_records",
        label=_("Records"),
        choices=[
            ("ordinary", _("Loans only")),
            ("combined", _("Loans and retained source records")),
            ("review", _("Needs review")),
            ("historical", _("Unlinked source records")),
        ],
        empty_label=None,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    borrower = django_filters.ModelChoiceFilter(
        queryset=Party.objects.none(),
        label=_("Borrower"),
        widget=LoanBorrowerAutocompleteWidget(
            attrs={
                "data-placeholder": _("Search borrower by name, code or phone"),
                "data-minimum-input-length": 2,
                "data-ajax--delay": 300,
                "data-allow-clear": "true",
            }
        ),
    )
    borrower_q = django_filters.CharFilter(
        method="filter_borrower",
        label=_("Borrower name, code or phone"),
        widget=forms.HiddenInput(),
    )
    q = django_filters.CharFilter(
        method="filter_search",
        label=_("Find a loan"),
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "type": "search",
                "autocomplete": "off",
                "aria-describedby": "loan-search-help",
                "placeholder": _("Ticket, name or phone"),
            }
        ),
    )
    state = django_filters.ChoiceFilter(
        choices=[
            (value, _(label))
            for value, label in PawnLoan._meta.get_field("state").choices
        ],
        label=_("Loan status"),
        empty_label=_("All states"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    license = django_filters.ModelChoiceFilter(
        queryset=LoanLicense.objects.none(),
        label=_("License"),
        empty_label=_("All licenses"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    series = django_filters.ModelChoiceFilter(
        queryset=LoanSeries.objects.none(),
        empty_label=_("All series"),
        label=_("Series"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    ticket = django_filters.CharFilter(
        field_name="loan_number",
        lookup_expr="iexact",
        label=_("Exact printed ticket"),
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    metal = django_filters.ChoiceFilter(
        method="filter_metal",
        choices=PawnCollateralItem._meta.get_field("metal").choices,
        label=_("Pledged metal"),
        empty_label=_("All metals"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def filter_metal(self, queryset, name, value):
        items = PawnCollateralItem.objects.filter(workspace=self.workspace, metal=value)
        return queryset.filter(pk__in=items.values("loan_id"))

    loan_date_from = django_filters.DateFilter(
        field_name="loan_date",
        lookup_expr="gte",
        label=_("Loan date from"),
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    loan_date_to = django_filters.DateFilter(
        field_name="loan_date",
        lookup_expr="lte",
        label=_("Loan date to"),
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    performance = django_filters.ChoiceFilter(
        method="filter_performance",
        label=_("Performance"),
        choices=(
            ("overdue", _("Overdue")),
            ("non_performing", _("Non-performing")),
        ),
        empty_label=_("All performance"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = PawnLoan
        fields = ()
        form = PawnLoanSearchForm

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.workspace = workspace
        self.current_state = current_state_lending_enabled(workspace)
        self.filters["state"].field.choices = [
            (value, _("Awaiting payout") if value == "APPROVED" else label)
            for value, label in self.filters["state"].field.choices
            if value  # django-filter supplies the empty choice itself.
            and (not self.current_state or value in {"ACTIVE", "CLOSED", "CANCELLED"})
        ]
        # Include inactive borrowers: their outstanding loans still need servicing.
        self.filters["borrower"].queryset = Party.objects.filter(workspace=workspace)
        self.filters["borrower"].field.widget.data_url = reverse(
            "workspace_loans:loan_borrower_autocomplete", args=[workspace.slug]
        )
        self.filters["license"].queryset = LoanLicense.objects.filter(
            workspace=workspace
        ).order_by("license_number")
        self.filters["series"].queryset = (
            LoanSeries.objects.filter(license__workspace=workspace)
            .select_related("license")
            .prefetch_related("number_sequences")
            .order_by(
                "license__license_number",
                "code",
            )
        )
        self.filters["series"].field.label_from_instance = (
            lambda obj: f"{obj.license.license_number} / {obj.pawn_display_name}"
        )

    def filter_borrower(self, queryset, name, value):
        value = value.strip()
        return (
            queryset.filter(
                Q(borrower__display_name__icontains=value)
                | Q(borrower__party_code__icontains=value)
                | Q(borrower__primary_phone__icontains=value)
                | Q(
                    historical_import__archive_evidence__search_borrower_name__icontains=value
                )
            )
            if value
            else queryset
        )

    def filter_records(self, queryset, name, value):
        # The directory combines retained evidence with ordinary loans after
        # validating the shared form. This is not a financial model predicate.
        return queryset

    def filter_performance(self, queryset, name, value):
        active = queryset.filter(state="ACTIVE")
        if value == "overdue":
            from apps.tenant_apps.loans.selectors.counter_work import (
                get_workspace_counter_work,
            )

            queue = get_workspace_counter_work(
                workspace=self.workspace, queryset=active
            )
            return active.filter(
                pk__in=[row["loan"].pk for row in queue["queues"]["overdue"]["rows"]]
            )

        from apps.tenant_apps.loans.selectors.risk_portfolio import (
            filter_non_performing_loans,
        )

        return filter_non_performing_loans(active, as_of_date=timezone.localdate())

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        # Closed-position imports retain large source graphs. Their actual loan
        # number and compact source fields already cover these lookups. Keep the
        # older financial-profile aliases, scanning only those older origins.
        alias_predicate = (
            Q(document__loan__number__icontains=value)
            | Q(document__loan__book_reference__icontains=value)
            | Q(document__source_loan__loan_number__icontains=value)
            | Q(document__review__source__number__icontains=value)
        )
        # A plain joined flag filter lets the planner evaluate JSON first across
        # every import. CASE keeps legacy JSON evaluation behind that flag even
        # after a large closed-position batch, without changing matching rules.
        aliases = (
            HistoricalLoanImport.objects.filter(
                workspace_id=self.workspace.pk,
                loan__workspace_id=self.workspace.pk,
                loan__is_imported_closed_position=False,
            )
            .annotate(
                legacy_alias_match=Case(
                    When(loan__is_imported_closed_position=False, then=alias_predicate),
                    default=Value(False),
                    output_field=BooleanField(),
                )
            )
            .filter(legacy_alias_match=True)
            .values("loan_id")
        )
        # A small alias set avoids embedding expensive legacy JSON scans in both
        # directory count and page queries. Broad matches retain the complete
        # subquery; the limit is an optimization, never a result cap.
        alias_ids = list(
            aliases.order_by().values_list("loan_id", flat=True)[
                : self.IMPORT_ALIAS_CANDIDATE_LIMIT + 1
            ]
        )
        if len(alias_ids) <= self.IMPORT_ALIAS_CANDIDATE_LIMIT:
            aliases = alias_ids
        draft_query = Q(pk__in=[])
        reference = value[7:] if value.casefold().startswith("draft #") else value
        if (
            reference != value
            and reference.isascii()
            and reference.isdecimal()
            and len(reference) <= 18
        ):
            draft_query = Q(pk=int(reference), loan_number__isnull=True)
        return queryset.filter(
            draft_query
            | Q(loan_number__icontains=value)
            | Q(borrower__display_name__icontains=value)
            | Q(borrower__party_code__icontains=value)
            | Q(borrower__primary_phone__icontains=value)
            | Q(license__license_number__icontains=value)
            | Q(series__code__icontains=value)
            | Q(pk__in=aliases)
            | Q(historical_import__source_id__icontains=value)
            | Q(historical_import__archive_evidence__source_id__icontains=value)
            | Q(
                historical_import__archive_evidence__search_loan_number__icontains=value
            )
            | Q(
                historical_import__archive_evidence__search_borrower_name__icontains=value
            )
        )


class LoanDocumentIssueFilter(django_filters.FilterSet):
    loan = django_filters.CharFilter(method="filter_loan")

    def filter_loan(self, queryset, name, value):
        if not value.isascii() or not value.isdecimal() or len(value) > 19:
            return queryset.none()
        return queryset.filter(source_type="PawnLoan", source_id=str(int(value)))

    q = django_filters.CharFilter(
        method="filter_search",
        label="Search",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Issue, source, ticket number, or profile...",
            }
        ),
    )
    document_type = django_filters.ChoiceFilter(
        choices=LoanDocumentIssue._meta.get_field("document_type").choices,
        empty_label="All document types",
        label="Document type",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    issue_kind = django_filters.ChoiceFilter(
        choices=LoanDocumentIssue.Kind.choices,
        empty_label="All issue kinds",
        label="Issue kind",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    profile_scope = django_filters.ChoiceFilter(
        method="filter_profile_scope",
        choices=(
            *LoanDocumentIssue.PrintProfileSource.choices,
            ("NOT_RECORDED", "Historical / not recorded"),
        ),
        empty_label="All profile sources",
        label="Profile source",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    issued_date_from = django_filters.DateFilter(
        field_name="issued_at",
        lookup_expr="date__gte",
        label="Issued from",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    issued_date_to = django_filters.DateFilter(
        field_name="issued_at",
        lookup_expr="date__lte",
        label="Issued to",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

    class Meta:
        model = LoanDocumentIssue
        fields = ()

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        query = (
            Q(source_type__icontains=value)
            | Q(source_id__icontains=value)
            | Q(print_profile_name__icontains=value)
            | Q(**{"source_snapshot__fields__loan.number__icontains": value})
        )
        if value.isdigit():
            query |= Q(pk=int(value))
        return queryset.filter(query)

    def filter_profile_scope(self, queryset, name, value):
        if value == "NOT_RECORDED":
            return queryset.filter(print_profile_source_scope="")
        return queryset.filter(print_profile_source_scope=value)


class PawnStorageLocationFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method="filter_search",
        label="Search",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Location code, name, or path...",
            }
        ),
    )
    within = django_filters.ModelChoiceFilter(
        method="filter_within",
        queryset=PawnStorageLocation.objects.none(),
        empty_label="All locations",
        label="Within hierarchy",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    level = django_filters.ChoiceFilter(
        choices=PawnStorageLocation.Level.choices,
        empty_label="All levels",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = django_filters.ChoiceFilter(
        method="filter_status",
        choices=(("ACTIVE", "Active"), ("INACTIVE", "Inactive")),
        empty_label="All states",
        label="State",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = PawnStorageLocation
        fields = ()

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.filters["within"].queryset = PawnStorageLocation.objects.filter(
            workspace=workspace
        ).select_related(
            "parent",
            "parent__parent",
            "parent__parent__parent",
            "parent__parent__parent__parent",
        )

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        return queryset.filter(_storage_text_query("", value))

    def filter_within(self, queryset, name, value):
        return queryset.filter(_within_storage_hierarchy("", value))

    def filter_status(self, queryset, name, value):
        return queryset.filter(is_active=value == "ACTIVE")


class PawnPhysicalVerificationSessionFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method="filter_search",
        label="Search",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Session, scope, or operator...",
            }
        ),
    )
    within = django_filters.ModelChoiceFilter(
        method="filter_within",
        queryset=PawnStorageLocation.objects.none(),
        empty_label="All locations",
        label="Within hierarchy",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    status = django_filters.ChoiceFilter(
        choices=PawnPhysicalVerificationSession.Status.choices,
        empty_label="All statuses",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    started_date_from = django_filters.DateFilter(
        field_name="started_at",
        lookup_expr="date__gte",
        label="Started from",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    started_date_to = django_filters.DateFilter(
        field_name="started_at",
        lookup_expr="date__lte",
        label="Started to",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

    class Meta:
        model = PawnPhysicalVerificationSession
        fields = ()

    def __init__(self, *args, workspace, **kwargs):
        super().__init__(*args, **kwargs)
        self.filters["within"].queryset = PawnStorageLocation.objects.filter(
            workspace=workspace
        ).select_related(
            "parent",
            "parent__parent",
            "parent__parent__parent",
            "parent__parent__parent__parent",
        )

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        query = (
            _storage_text_query("scope_location__", value)
            | Q(started_by__username__icontains=value)
            | Q(completed_by__username__icontains=value)
        )
        try:
            public_id = UUID(value)
        except TypeError, ValueError:
            public_id = None
        if public_id is not None:
            query |= Q(public_id=public_id)
        return queryset.filter(query)

    def filter_within(self, queryset, name, value):
        return queryset.filter(_within_storage_hierarchy("scope_location__", value))


_NOTICE_DELIVERY_CHOICES = (
    ("QUEUED", "Queued"),
    ("RENDERED", "Rendered"),
    ("SENT", "Sent"),
    ("FAILED", "Failed"),
    ("CANCELLED", "Cancelled"),
    ("MISSING", "Missing delivery job"),
)


class PawnLoanNoticeFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(
        method="filter_search",
        label="Search",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Loan, recipient, or notice ID...",
            }
        ),
    )
    notice_kind = django_filters.ChoiceFilter(
        choices=PawnLoanNotice._meta.get_field("notice_kind").choices,
        empty_label="All notice kinds",
        label="Notice kind",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    channel = django_filters.ChoiceFilter(
        choices=PawnLoanNotice._meta.get_field("channel").choices,
        empty_label="All channels",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    delivery_status = django_filters.ChoiceFilter(
        method="filter_delivery_status",
        choices=_NOTICE_DELIVERY_CHOICES,
        empty_label="All delivery states",
        label="Delivery state",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    scheduled_date_from = django_filters.DateFilter(
        field_name="scheduled_for",
        lookup_expr="date__gte",
        label="Scheduled from",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    scheduled_date_to = django_filters.DateFilter(
        field_name="scheduled_for",
        lookup_expr="date__lte",
        label="Scheduled to",
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )

    class Meta:
        model = PawnLoanNotice
        fields = ()

    def filter_search(self, queryset, name, value):
        value = value.strip()
        if not value:
            return queryset
        query = (
            Q(loan__loan_number__icontains=value)
            | Q(loan__borrower__display_name__icontains=value)
            | Q(recipient_name__icontains=value)
            | Q(recipient_email__icontains=value)
            | Q(recipient_phone__icontains=value)
        )
        if value.isdigit():
            query |= Q(pk=int(value))
        return queryset.filter(query)

    def filter_delivery_status(self, queryset, name, value):
        job_ids = tuple(
            queryset.exclude(notification_job_id__isnull=True).values_list(
                "notification_job_id",
                flat=True,
            )
        )
        states = get_pawn_notice_delivery_states(job_ids)
        if value == "MISSING":
            return queryset.filter(
                Q(notification_job_id__isnull=True)
                | ~Q(notification_job_id__in=tuple(states))
            )
        matching_ids = tuple(
            job_id for job_id, state in states.items() if state.status == value
        )
        return queryset.filter(notification_job_id__in=matching_ids)
