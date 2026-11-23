from decimal import Decimal

from django import forms
from django.core import signing
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from apps.tenant_apps.loans.current_state_rollout import current_state_lending_enabled
from apps.tenant_apps.loans.models import LoanProductVersion, LoanSeries
from apps.tenant_apps.loans.services.current_state_renewal import (
    preview_current_state_renewal,
    renew_current_state_loan,
)


class TopUpRenewalForm(forms.Form):
    top_up = forms.DecimalField(
        min_value=Decimal("0.01"), max_digits=18, decimal_places=2, label="Gross top-up"
    )
    series = forms.ModelChoiceField(queryset=LoanSeries.objects.none())
    product = forms.ModelChoiceField(queryset=LoanProductVersion.objects.none())
    tenure_months = forms.IntegerField(min_value=1, max_value=600)

    def __init__(self, *args, loan, **kwargs):
        super().__init__(
            *args,
            initial={
                "series": loan.series_id,
                "product": loan.product_version_id,
                "tenure_months": loan.tenure_months,
            },
            **kwargs,
        )
        today = timezone.localdate()
        self.fields["series"].queryset = LoanSeries.objects.filter(
            workspace_id=loan.workspace_id,
            is_active=True,
            license__is_active=True,
            license__is_legacy_reference=False,
            license__issued_on__lte=today,
            license__expires_on__gte=today,
        ).select_related("license")
        self.fields["product"].queryset = (
            LoanProductVersion.objects.filter(
                workspace_id=loan.workspace_id,
                product__is_active=True,
                status="ACTIVE",
                repayment_structure__in=(
                    "SINGLE_PAYMENT_BULLET",
                    "FLEXIBLE_PARTIAL_PAYMENT",
                ),
            )
            .filter(Q(available_from__isnull=True) | Q(available_from__lte=today))
            .filter(Q(available_until__isnull=True) | Q(available_until__gte=today))
            .select_related("product")
        )
        for field in self.fields.values():
            field.widget.attrs["class"] = (
                "form-select"
                if isinstance(field, forms.ModelChoiceField)
                else "form-control"
            )


@never_cache
@require_http_methods(["GET", "POST"])
def current_state_renewal(request, loan):
    if not current_state_lending_enabled(loan.workspace):
        raise Http404("Current-state renewal is unavailable.")
    for action in ("data.create", "loan.disburse", "loan.release"):
        request.loans_workspace_access.require(action)
    form = TopUpRenewalForm(request.POST or None, loan=loan)
    review = token = None
    if request.method == "POST" and form.is_valid():
        terms = {
            "top_up": form.cleaned_data["top_up"],
            "series_id": form.cleaned_data["series"].pk,
            "product_version_id": form.cleaned_data["product"].pk,
            "tenure_months": form.cleaned_data["tenure_months"],
        }
        try:
            if request.POST.get("action") == "renew":
                if request.POST.get("confirmed") != "on":
                    raise ValueError("Confirm the settlement and retained collateral.")
                signed = signing.loads(
                    request.POST.get("review_token", ""),
                    salt="current-state-renewal",
                    max_age=900,
                )
                if signed["loan"] != loan.pk:
                    raise ValueError("Review this loan before confirming renewal.")
                renewal = renew_current_state_loan(
                    loan.pk,
                    actor=request.user,
                    expected_revision=signed["revision"],
                    **terms,
                )
                return redirect(
                    "workspace_loans:current_state_detail",
                    loan.workspace.slug,
                    renewal.successor_loan_id,
                )
            review = preview_current_state_renewal(loan, actor=request.user, **terms)
            token = signing.dumps(
                {"loan": loan.pk, "revision": review.revision},
                salt="current-state-renewal",
            )
        except signing.BadSignature:
            form.add_error(None, "Review the settlement again before renewing.")
        except (ValidationError, ValueError) as exc:
            form.add_error(None, str(exc))
    return render(
        request,
        "loans/current_state/renew.html",
        {
            "loan": loan,
            "form": form,
            "review": review,
            "review_token": token,
            "balance": loan.current_balance,
        },
    )
