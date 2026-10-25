"""Optional self-test preview and separately consented address-save rehearsal."""

from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from .access import party_action_required
from .models import Party, PartySandboxKYCUsage
from .sandbox_forms import SandboxAddressReviewForm
from .services.sandbox_address_review import prepare_review, read_review, save_review
from .services.sandbox_kyc import (
    cancel_session,
    check_session,
    current_session,
    sandbox_available,
    start_session,
)
from .services.surepass_sandbox import SurepassSandboxError


@never_cache
@sensitive_post_parameters()
@sensitive_variables()
@party_action_required("edit")
@require_http_methods(["GET", "POST"])
def party_sandbox_kyc(request, pk):
    if not sandbox_available(request.workspace.pk, request.user.pk):
        raise PermissionDenied("DigiLocker sandbox is not enabled for this workspace.")
    party = get_object_or_404(Party, pk=pk, workspace_id=request.workspace.pk)
    context = {"party": party}
    status = 200
    if request.method == "POST":
        try:
            if request.POST.get("action") == "start":
                attempt, url, message = start_session(
                    workspace_id=request.workspace.pk,
                    party_id=party.pk,
                    actor=request.user,
                    acknowledged=request.POST.get("self_test_consent") == "yes",
                )
                context.update(session=attempt, hosted_url=url, result_message=message)
            elif request.POST.get("action") in ("check", "cancel"):
                reference = request.POST.get("session_id", "")
                if (
                    not reference.isascii()
                    or not reference.isdigit()
                    or len(reference) > 18
                ):
                    raise SurepassSandboxError("Invalid sandbox session.")
                if request.POST.get("action") == "cancel":
                    attempt = cancel_session(
                        workspace_id=request.workspace.pk,
                        party_id=party.pk,
                        session_id=int(reference),
                        actor=request.user,
                    )
                    context.update(
                        session=attempt,
                        result_message=(
                            "This test is stopped in Rokkad. Further retrieval and saving are blocked. "
                            "This does not cancel the government/provider session or delete their records."
                        ),
                    )
                    preview = None
                else:
                    attempt, preview, message = check_session(
                        workspace_id=request.workspace.pk,
                        party_id=party.pk,
                        session_id=int(reference),
                        actor=request.user,
                    )
                    context.update(
                        session=attempt, preview=preview, result_message=message
                    )
                if preview is not None:
                    token, values = prepare_review(attempt=attempt, preview=preview)
                    context.update(
                        review_token=token,
                        review_form=SandboxAddressReviewForm(initial=values),
                    )
            elif request.POST.get("action") == "save_address":
                token = request.POST.get("review_token", "")
                read_review(
                    token=token,
                    workspace_id=request.workspace.pk,
                    party_id=party.pk,
                    actor=request.user,
                )
                form = SandboxAddressReviewForm(request.POST)
                if form.is_valid():
                    save_review(
                        workspace_id=request.workspace.pk,
                        party_id=party.pk,
                        actor=request.user,
                        token=token,
                        values=form.cleaned_data,
                        acknowledged=form.cleaned_data["retain_address_consent"],
                    )
                    context["result_message"] = (
                        "Reviewed test address saved separately as KYC, without a verified badge. "
                        "Your name, HOME address and default choices are unchanged."
                    )
                else:
                    context.update(review_token=token, review_form=form)
                    status = 400
            else:
                raise SurepassSandboxError("Choose a sandbox action.")
        except SurepassSandboxError as exc:
            context["error"] = str(exc)
            status = 400
    if "session" not in context:
        context["session"] = current_session(party=party, actor=request.user)
    context["retrieval_history"] = list(
        PartySandboxKYCUsage.objects.filter(
            workspace_id=request.workspace.pk,
            session__party=party,
            session__created_by=request.user,
        ).values("session_id", "retrieved_at")[:10]
    )
    response = render(request, "party/sandbox_kyc.html", context, status=status)
    # Native form POSTs under no-referrer can carry Origin: null and fail CSRF.
    # Keep same-origin form submissions working without leaking cross-origin URLs.
    response["Referrer-Policy"] = "same-origin"
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
