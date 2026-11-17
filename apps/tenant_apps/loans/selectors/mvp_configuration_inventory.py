"""Aggregate-only MVP configuration evidence; never returns business identities or values."""

from django.db.models import BooleanField, Case, CharField, Count, Max, Value, When

from apps.tenant_apps.loans.models import (
    LoanDocumentIssue,
    LoanDocumentLayout,
    LoanDocumentLayoutAssignment,
    LoanDocumentLayoutRevision,
    LoanDocumentPrintProfile,
    LoanDocumentPrintProfileAssignment,
    LoanDocumentPrintProfileRevision,
    LoanProduct,
    LoanProductVersion,
    PawnLoan,
    PawnLoanEconomicPolicy,
    PawnLoanFeePolicy,
    PawnMetalInterestRatePolicy,
)


def _groups(queryset, *fields, dates=()):
    annotations = {"count": Count("pk")}
    annotations.update({f"latest_{field}": Max(field) for field in dates})
    return list(queryset.values(*fields).annotate(**annotations).order_by(*fields))


def _scope_annotation(*, include_series=True, include_license=True):
    cases = []
    if include_series:
        cases.append(When(series_id__isnull=False, then=Value("SERIES")))
    if include_license:
        cases.append(When(license_id__isnull=False, then=Value("LICENSE")))
    return Case(*cases, default=Value("WORKSPACE"), output_field=CharField())


def _custom_annotation(field):
    return Case(
        When(**{f"{field}__isnull": False}, then=Value(True)),
        default=Value(False),
        output_field=BooleanField(),
    )


def mvp_configuration_inventory():
    """Return only status/enums/counts and maximum dates for the active Workspace."""

    economic = PawnLoanEconomicPolicy.objects.annotate(scope=_scope_annotation())
    rates = PawnMetalInterestRatePolicy.objects.annotate(scope=_scope_annotation())
    fees = PawnLoanFeePolicy.objects.annotate(
        scope=_scope_annotation(include_series=False)
    )
    layout_assignments = LoanDocumentLayoutAssignment.objects.annotate(
        scope=_scope_annotation()
    )
    profile_assignments = LoanDocumentPrintProfileAssignment.objects.annotate(
        scope=_scope_annotation(include_license=False)
    )
    issues = LoanDocumentIssue.objects.annotate(
        uses_custom_layout=_custom_annotation("revision_id"),
        uses_custom_profile=_custom_annotation("print_profile_revision_id"),
    )

    return {
        "contract": "mvp-configuration-aggregate-inventory/1",
        "products": {
            "catalog": _groups(
                LoanProduct.objects.all(),
                "is_active",
                dates=("created_at", "updated_at"),
            ),
            "versions": _groups(
                LoanProductVersion.objects.all(),
                "status",
                "repayment_structure",
                "amortisation_method",
                "payment_frequency",
                "extra_payment_rule",
                dates=("created_at",),
            ),
            "loan_bindings": _groups(
                PawnLoan.objects.filter(product_version__isnull=False),
                "state",
                "product_version__status",
                "product_version__repayment_structure",
                dates=("created_at", "updated_at"),
            ),
            "unbound_loan_count": PawnLoan.objects.filter(
                product_version__isnull=True
            ).count(),
        },
        "policies": {
            "economic": _groups(
                economic,
                "scope",
                "is_active",
                "interest_method",
                "partial_month_method",
                "valuation_method",
                "default_entry_purpose",
                dates=("created_at", "effective_from", "effective_until"),
            ),
            "metal_rates": _groups(
                rates,
                "scope",
                "metal",
                "is_active",
                dates=("created_at", "effective_from", "effective_until"),
            ),
            "fees": _groups(
                fees,
                "scope",
                "calculation_type",
                "deducted_at_disbursal",
                "is_active",
                dates=("created_at", "effective_from", "effective_until"),
            ),
        },
        "documents": {
            "layouts": _groups(
                LoanDocumentLayout.objects.all(),
                "document_type",
                "is_retired",
                dates=("created_at",),
            ),
            "layout_revisions": _groups(
                LoanDocumentLayoutRevision.objects.all(),
                "layout__document_type",
                "state",
                dates=("created_at", "published_at", "retired_at"),
            ),
            "layout_assignments": _groups(
                layout_assignments,
                "document_type",
                "scope",
                "is_active",
                dates=("created_at",),
            ),
            "print_profiles": _groups(
                LoanDocumentPrintProfile.objects.all(),
                "document_type",
                "is_retired",
                dates=("created_at",),
            ),
            "print_profile_revisions": _groups(
                LoanDocumentPrintProfileRevision.objects.all(),
                "profile__document_type",
                "state",
                dates=("created_at", "published_at", "retired_at"),
            ),
            "print_profile_assignments": _groups(
                profile_assignments,
                "document_type",
                "scope",
                "is_active",
                dates=("created_at",),
            ),
            "issues": _groups(
                issues,
                "document_type",
                "issue_kind",
                "print_profile_source_scope",
                "uses_custom_layout",
                "uses_custom_profile",
                dates=("issued_at",),
            ),
            "assigned_layout_issue_count": LoanDocumentIssue.objects.filter(
                revision__isnull=False
            ).count(),
            "assigned_profile_issue_count": LoanDocumentIssue.objects.filter(
                print_profile_revision__isnull=False
            ).count(),
        },
    }


def merge_mvp_configuration_inventories(reports):
    """Merge Workspace reports without exposing a Workspace identifier or cohort."""

    reports = list(reports)
    merged = {
        "contract": "mvp-configuration-aggregate-inventory/1",
        "workspace_count": len(reports),
        "products": {},
        "policies": {},
        "documents": {},
    }
    for section, keys in {
        "products": ("catalog", "versions", "loan_bindings"),
        "policies": ("economic", "metal_rates", "fees"),
        "documents": (
            "layouts",
            "layout_revisions",
            "layout_assignments",
            "print_profiles",
            "print_profile_revisions",
            "print_profile_assignments",
            "issues",
        ),
    }.items():
        for key in keys:
            merged[section][key] = _merge_group_rows(
                report[section].get(key, ()) for report in reports
            )
    for section, keys in {
        "products": ("unbound_loan_count",),
        "documents": ("assigned_layout_issue_count", "assigned_profile_issue_count"),
    }.items():
        for key in keys:
            merged[section][key] = sum(
                report[section].get(key, 0) or 0 for report in reports
            )
    return merged


def _merge_group_rows(row_groups):
    grouped = {}
    for rows in row_groups:
        for row in rows:
            dimensions = tuple(
                sorted(
                    (key, value)
                    for key, value in row.items()
                    if key != "count" and not key.startswith("latest_")
                )
            )
            target = grouped.setdefault(
                dimensions,
                {key: value for key, value in dimensions} | {"count": 0},
            )
            target["count"] += row.get("count", 0)
            for key, value in row.items():
                if key.startswith("latest_") and value is not None:
                    target[key] = max(value, target.get(key) or value)
    return sorted(
        grouped.values(),
        key=lambda row: tuple(
            str(value)
            for key, value in sorted(row.items())
            if key != "count" and not key.startswith("latest_")
        ),
    )


__all__ = [
    "merge_mvp_configuration_inventories",
    "mvp_configuration_inventory",
]
