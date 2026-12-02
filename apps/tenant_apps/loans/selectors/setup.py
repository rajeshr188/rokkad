"""Read-only first-loan setup guidance; loan commands retain final validation."""

from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.db.models import Q
from django.utils import timezone

from apps.tenant_apps.loans.domain import LoanDocumentKind, ValuationMethod
from apps.tenant_apps.loans.services.number_allocation import EarlierTicketGapsOnlyError
from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.services.product_catalog import (
    LoanProductCatalogError,
    current_state_product_version,
)
from apps.tenant_apps.loans.services.economic_policies import (
    resolve_pawn_loan_fee_policies,
)
from apps.tenant_apps.loans.services.current_lending_settings import (
    POLICY_FIELDS,
    RATE_FIELDS,
    resolve_current_lending_defaults,
)
from apps.tenant_apps.loans.services.origination_summary import policy_source
from .rate_readiness import get_metal_rate_readiness
from .monitoring_policy import LoanRiskAssessmentError, resolve_monitoring_policy
from apps.tenant_apps.loans.models import (
    LoanLicense,
    LoanProductVersion,
    LoanSeries,
    current_tenant_workspace_id,
)
from apps.tenant_apps.loans.services import (
    NumberAllocationError,
    preview_number,
    resolve_pawn_loan_economic_policy,
    resolve_pawn_metal_interest_rate_policy,
)


def _setup_requirement_steps(
    workspace, licenses, *, today, series_ready, economics_ready
):
    def url(name, **kwargs):
        return reverse(
            "workspace_loans:" + name,
            kwargs={"workspace_slug": workspace.slug, **kwargs},
        )

    license_choices = list(licenses[:2])
    series_url = (
        url("license_detail", pk=license_choices[0].pk)
        if len(license_choices) == 1
        else url("license_list") + "#license-register"
    )
    current = current_state_lending_enabled(workspace)
    first_series = (
        current
        and len(license_choices) == 1
        and not LoanSeries.objects.filter(license=license_choices[0]).exists()
    )
    if first_series:
        series_url = url("series_create", license_pk=license_choices[0].pk)
    if current:
        try:
            current_state_product_version(workspace.pk, today)
        except LoanProductCatalogError as exc:
            product_ready, product_description = False, str(exc)
        else:
            product_ready = True
            product_description = _(
                "New Loan and Renewal select flexible partial payment automatically."
            )
    else:
        product_ready = (
            LoanProductVersion.objects.filter(
                workspace=workspace,
                product__workspace=workspace,
                product__is_active=True,
                status="ACTIVE",
            )
            .filter(Q(available_from__isnull=True) | Q(available_from__lte=today))
            .filter(Q(available_until__isnull=True) | Q(available_until__gte=today))
            .exists()
        )
        product_description = _(
            "Review and enable the flexible bullet repayment type. Principal part-payments are allowed before final closure. Existing other products remain available. Check the allowed tenure and availability dates."
        )
    return [
        {
            "key": "license",
            "title": _("License"),
            "complete": bool(license_choices),
            "description": _(
                "Add an active, unexpired license and its supporting evidence. Review evidence warnings in the license register."
            ),
            "action_label": (
                _("Review licenses") if license_choices else _("Add license")
            ),
            "action_url": (
                url("license_list") + "#license-register"
                if license_choices
                else url("license_create")
            ),
        },
        {
            "key": "series",
            "title": _("Numbering series"),
            "complete": series_ready,
            "description": _(
                "Open a license and add a running series with available loan numbers. Configure release numbering there too."
            ),
            "action_label": _("Add a series") if first_series else _("Set up a series"),
            "action_url": series_url,
        },
        {
            "key": "economics",
            "title": _("Lending rules and monthly interest"),
            "complete": economics_ready,
            "description": (
                _(
                    "Save defaults for new loans, including a monthly interest rate for the metals you accept."
                )
                if current
                else _(
                    "Set policies effective today, including monthly interest, for the metals you lend against in at least one usable series. Review fees if your business charges them."
                )
            ),
            "action_label": (
                _("Set lending defaults") if current else _("Set up lending rules")
            ),
            "action_url": url("pawn_economics_setup"),
        },
        {
            "key": "product",
            "title": _("Repayment type"),
            "complete": product_ready,
            "description": product_description,
            "action_label": _("Review repayment type"),
            "action_url": url("loan_product_list"),
        },
    ]


def get_pawn_setup_requirements(workspace):
    """Blocking new-lending facts only; detailed guidance belongs to setup pages."""
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Loan setup must belong to the active Workspace.")
    today = timezone.localdate()
    licenses = LoanLicense.objects.filter(
        workspace=workspace,
        is_active=True,
        issued_on__lte=today,
        expires_on__gte=today,
        is_legacy_reference=False,
    )
    series_ready = economics_ready = False
    current = current_state_lending_enabled(workspace)
    for series in (
        LoanSeries.objects.filter(license__in=licenses, is_active=True)
        .select_related("license")
        .prefetch_related("number_sequences")
    ):
        try:
            preview_number(
                series=series,
                document_kind=LoanDocumentKind.PAWN_LOAN,
                skip_occupied_pawn_numbers=current,
            )
        except EarlierTicketGapsOnlyError:
            pass
        except NumberAllocationError, ValueError:
            continue
        series_ready = True
        scope = dict(
            workspace_id=workspace.pk,
            license_id=series.license_id,
            series_id=series.pk,
        )
        try:
            defaults = resolve_current_lending_defaults(**scope) if current else None
            if defaults is not None:
                defaults.require_policy()
            else:
                resolve_pawn_loan_economic_policy(**scope, as_of_date=today)
        except ValueError:
            continue
        for metal in ("GOLD", "SILVER", "BRONZE"):
            try:
                if defaults is not None:
                    defaults.monthly_rate(metal)
                else:
                    resolve_pawn_metal_interest_rate_policy(
                        **scope, metal=metal, as_of_date=today
                    )
            except ValueError:
                continue
            economics_ready = True
            break
        if economics_ready:
            break
    return _setup_requirement_steps(
        workspace,
        licenses,
        today=today,
        series_ready=series_ready,
        economics_ready=economics_ready,
    )


def get_pawn_setup_checklist(workspace):
    if current_tenant_workspace_id() != workspace.pk:
        raise ValueError("Loan setup must belong to the active Workspace.")
    today = timezone.localdate()
    current = current_state_lending_enabled(workspace)
    licenses = LoanLicense.objects.filter(
        workspace=workspace,
        is_active=True,
        issued_on__lte=today,
        expires_on__gte=today,
        is_legacy_reference=False,
    )
    series_ready = False
    economics_ready = False
    valuation_ready = False
    series_rows = []
    monitoring_by_license = {}
    quote_rows = get_metal_rate_readiness(
        workspace=workspace, as_of_date=today, metals=("GOLD", "SILVER", "BRONZE")
    )
    quotes = {row["metal"]: row for row in quote_rows}
    for series in (
        LoanSeries.objects.filter(license__in=licenses, is_active=True)
        .select_related("license")
        .prefetch_related("number_sequences")
    ):
        row = {
            "series": series,
            "terms": None,
            "metals": [],
            "ready": False,
        }
        try:
            row["loan_number"] = preview_number(
                series=series,
                document_kind=LoanDocumentKind.PAWN_LOAN,
                skip_occupied_pawn_numbers=current,
            ).value
        except EarlierTicketGapsOnlyError as exc:
            row["numbering_note"] = str(exc)
        except (NumberAllocationError, ValueError) as exc:
            if current:
                row["error"] = str(exc)
                series_rows.append(row)
            continue
        series_ready = True
        if series.license_id not in monitoring_by_license:
            try:
                monitoring_by_license[series.license_id] = (
                    resolve_monitoring_policy(
                        workspace_id=workspace.pk,
                        license_id=series.license_id,
                        as_of_date=today,
                    ),
                    "",
                )
            except LoanRiskAssessmentError as exc:
                monitoring_by_license[series.license_id] = (None, str(exc))
        row["monitoring_policy"], row["monitoring_error"] = monitoring_by_license[
            series.license_id
        ]
        try:
            row["release_number"] = preview_number(
                series=series, document_kind=LoanDocumentKind.PAWN_LOAN_RELEASE
            ).value
        except (NumberAllocationError, ValueError) as exc:
            row["release_error"] = str(exc)
        try:
            defaults = (
                resolve_current_lending_defaults(
                    workspace_id=workspace.pk,
                    license_id=series.license_id,
                    series_id=series.pk,
                )
                if current
                else None
            )
            if defaults:
                terms = defaults.require_policy()
            else:
                policy = resolve_pawn_loan_economic_policy(
                    workspace_id=workspace.pk,
                    license_id=series.license_id,
                    series_id=series.pk,
                    as_of_date=today,
                )
                terms = {name: getattr(policy, name) for name in POLICY_FIELDS}
        except ValueError as exc:
            row["error"] = str(exc)
            series_rows.append(row)
            continue
        row["terms"] = terms
        row["valuation_label"] = terms["valuation_method"].replace("_", " ").title()
        if current:
            row["source"] = (
                _("Current lending defaults")
                if defaults.has_settings
                else policy_source(defaults.legacy_policy)
            )
            row["fees"] = resolve_pawn_loan_fee_policies(
                workspace_id=workspace.pk,
                license_id=series.license_id,
                as_of_date=today,
            )
        for metal in ("GOLD", "SILVER", "BRONZE"):
            try:
                if defaults:
                    monthly_rate = defaults.monthly_rate(metal)
                else:
                    monthly_rate = resolve_pawn_metal_interest_rate_policy(
                        workspace_id=workspace.pk,
                        license_id=series.license_id,
                        series_id=series.pk,
                        metal=metal,
                        as_of_date=today,
                    ).monthly_interest_rate
            except ValueError:
                continue
            appraisal_only = (
                terms["valuation_method"] == ValuationMethod.LATEST_APPRAISAL.value
            )
            usable = appraisal_only or quotes[metal]["usable" if current else "fresh"]
            source = ""
            if defaults:
                source = (
                    defaults.sources[RATE_FIELDS[metal]]
                    if defaults.has_settings
                    else policy_source(defaults.legacy_rates[metal])
                )
            row["metals"].append(
                {
                    "metal": metal,
                    "label": _(metal.title()),
                    "monthly_rate": monthly_rate,
                    "quote": quotes[metal],
                    "ready": usable,
                    "appraisal_only": appraisal_only,
                    "source": source,
                }
            )
        economics_ready |= bool(row["metals"])
        row["ready"] = any(metal["ready"] for metal in row["metals"])
        valuation_ready |= row["ready"]
        series_rows.append(row)

    quote_description = "; ".join(
        (
            f"{row['label']}: INR {row['rate'].buying_rate}/g, dated {timezone.localtime(row['rate'].effective_at).date()}"
            if row["usable"]
            else f"{row['label']}: no usable INR pure-metal buying price"
        )
        for row in quote_rows
    )

    steps = _setup_requirement_steps(
        workspace,
        licenses,
        today=today,
        series_ready=series_ready,
        economics_ready=economics_ready,
    )
    steps.append(
        {
            "key": "metal_rates",
            "title": _("Metal buying prices for valuation"),
            "blocking": False,
            "complete": valuation_ready,
            "description": quote_description
            + (
                ". New Loan requires a usable buying price on the payout date only when its valuation method uses metal prices."
                if current
                else ". Add buying prices per gram at the 100% reference grade for the gold, silver or bronze you lend against. An appraisal-only policy does not require a price. Each loan checks its selected policy, date and metals. New lending checks the configured quote-age limit; active-loan monitoring uses its separate age limits."
            ),
            "action_label": _("Review metal prices"),
            "action_url": reverse(
                "workspace_rates:rate_list", kwargs={"workspace_slug": workspace.slug}
            ),
        }
    )
    monitoring_count = sum(
        row.get("monitoring_policy") is not None for row in series_rows
    )

    return {
        "steps": steps,
        "ready": all(step["complete"] for step in steps),
        "as_of_date": today,
        "series_rows": series_rows,
        "quote_rows": quote_rows,
        "monitoring": {
            "ready": bool(series_rows) and monitoring_count == len(series_rows),
            "available_count": monitoring_count,
            "total_count": len(series_rows),
        },
    }
