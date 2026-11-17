"""Loan-product catalog setup views; product rules remain in services."""

from apps.onboarding.navigation import setup_saved_redirect, setup_link

from django.contrib import messages
from django.db.models import Count, Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from apps.tenant_apps.loans.access import loans_setup_required
from apps.tenant_apps.loans.forms import LoanProductVersionDraftForm
from apps.tenant_apps.loans.models import LoanProduct, LoanProductVersion
from apps.tenant_apps.loans.services.product_catalog import (
    MVP_REPAYMENT_STRUCTURE,
    PRIMARY_PRODUCT_CODE,
)
from apps.tenant_apps.loans.services import (
    activate_product_version,
    create_product_version_draft,
    retire_product_version,
    seed_default_loan_products,
)


@loans_setup_required
def loan_product_list(request):
    products = list(
        LoanProduct.objects.filter(workspace=request.loans_workspace)
        .prefetch_related(
            Prefetch(
                "versions",
                queryset=LoanProductVersion.objects.annotate(
                    loan_count=Count("pawn_loans")
                ),
            )
        )
        .order_by("code")
    )
    primary, other = [], []
    for product in products:
        product.mvp_creation_supported = any(
            version.repayment_structure == MVP_REPAYMENT_STRUCTURE
            for version in product.versions.all()
        )
        if product.code == PRIMARY_PRODUCT_CODE or any(
            v.status == "ACTIVE" for v in product.versions.all()
        ):
            primary.append(product)
        else:
            other.append(product)
    primary.sort(key=lambda product: product.code != PRIMARY_PRODUCT_CODE)
    return render(
        request,
        "loans/setup/products/list.html",
        {
            "products": primary,
            "other_products": other,
            "has_flexible_product": any(
                p.code == PRIMARY_PRODUCT_CODE for p in products
            ),
        },
    )


@require_POST
@loans_setup_required
def loan_product_seed_defaults(request):
    try:
        seed_default_loan_products(actor=request.user, request=request)
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request,
            "The flexible bullet draft is ready. Review its allowed tenure and enable it for new loans.",
        )
    return redirect(
        setup_link(
            request,
            reverse(
                "workspace_loans:loan_product_list",
                kwargs={"workspace_slug": request.workspace.slug},
            ),
        )
    )


@require_POST
@loans_setup_required
def loan_product_version_activate(request, version_pk):
    try:
        version = activate_product_version(
            version_pk, actor=request.user, request=request
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request,
            f"{version.product.name} v{version.version} is active for new loans.",
        )
        guided = setup_saved_redirect(request, step="lending")
        if guided:
            return guided
    return redirect(
        setup_link(
            request,
            reverse(
                "workspace_loans:loan_product_list",
                kwargs={"workspace_slug": request.workspace.slug},
            ),
        )
    )


@require_POST
@loans_setup_required
def loan_product_version_retire(request, version_pk):
    try:
        version = retire_product_version(
            version_pk, actor=request.user, request=request
        )
    except ValueError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request,
            f"{version.product.name} v{version.version} is retired from new origination. Existing loans are unchanged.",
        )
    return redirect(
        setup_link(
            request,
            reverse(
                "workspace_loans:loan_product_list",
                kwargs={"workspace_slug": request.workspace.slug},
            ),
        )
    )


@loans_setup_required
def loan_product_version_create(request, product_pk):
    product = get_object_or_404(
        LoanProduct, pk=product_pk, workspace=request.loans_workspace
    )
    if not product.versions.filter(
        repayment_structure=MVP_REPAYMENT_STRUCTURE
    ).exists():
        messages.error(
            request,
            "This retained repayment type is read-only in the MVP; its saved versions remain available for history.",
        )
        return redirect(
            setup_link(
                request,
                reverse(
                    "workspace_loans:loan_product_list",
                    kwargs={"workspace_slug": request.workspace.slug},
                ),
            )
        )
    active = product.versions.filter(status="ACTIVE").first()
    initial = {}
    if active:
        for name in LoanProductVersionDraftForm.Meta.fields:
            initial[name] = getattr(active, name)
    form = LoanProductVersionDraftForm(request.POST or None, initial=initial)
    form.fields["repayment_structure"].choices = [
        choice
        for choice in form.fields["repayment_structure"].choices
        if choice[0] == MVP_REPAYMENT_STRUCTURE
    ]
    if request.method == "POST" and form.is_valid():
        try:
            version = create_product_version_draft(
                product.pk, actor=request.user, request=request, **form.cleaned_data
            )
        except ValueError as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(
                request,
                f"Created {product.name} v{version.version} as a draft. Review it before activation.",
            )
            return redirect(
                setup_link(
                    request,
                    reverse(
                        "workspace_loans:loan_product_list",
                        kwargs={"workspace_slug": request.workspace.slug},
                    ),
                )
            )
    return render(
        request,
        "loans/setup/products/version_form.html",
        {"form": form, "product": product, "active_version": active},
    )
