from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .access import notify_v2_admin_required
from .models import NotificationTemplate, WhatsAppAcceptanceRun
from .services.whatsapp_acceptance import (
    acceptance_status,
    confirm_acceptance,
    preview_acceptance,
)
from .services.whatsapp_integration import WhatsAppIntegrationError


class TestReviewForm(forms.Form):
    template = forms.ModelChoiceField(queryset=NotificationTemplate.objects.none())

    def __init__(self, *args, workspace_id, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["template"].queryset = NotificationTemplate.objects.filter(
            workspace_id=workspace_id,
            is_active=True,
            channel="WHATSAPP",
            event_type__domain="GENERAL",
        )
        self.fields["template"].widget.attrs["class"] = "form-select"


class TestConfirmationForm(forms.Form):
    token = forms.CharField(widget=forms.HiddenInput)
    consent = forms.BooleanField(
        label="Send this one connection test to my own paired WhatsApp number. This does not opt me or customers into other messages."
    )


@notify_v2_admin_required
@never_cache
@require_http_methods(["GET", "POST"])
def acceptance_setup(request):
    raise Http404("Workspace WhatsApp connection testing is outside the Notify MVP.")

    workspace = request.notify_v2_workspace
    form = TestReviewForm(
        request.POST if request.method == "POST" else None, workspace_id=workspace.pk
    )
    preview, confirmation = None, None
    if request.method == "POST":
        try:
            if request.POST.get("action") == "confirm":
                confirmation = TestConfirmationForm(request.POST)
                if confirmation.is_valid():
                    confirm_acceptance(
                        workspace_id=workspace.pk,
                        actor=request.user,
                        **confirmation.cleaned_data,
                    )
                    messages.success(
                        request,
                        "Test request saved. Sending awaits a separately approved operator window; nothing was sent by this page.",
                    )
                    return redirect(
                        "workspace_notify:notify_v2_whatsapp_acceptance",
                        workspace_slug=workspace.slug,
                    )
            elif request.POST.get("action") == "preview" and form.is_valid():
                preview, token = preview_acceptance(
                    workspace_id=workspace.pk,
                    actor=request.user,
                    template_id=form.cleaned_data["template"].pk,
                )
                confirmation = TestConfirmationForm(initial={"token": token})
        except (ValidationError, WhatsAppIntegrationError) as exc:
            form.add_error(None, "; ".join(getattr(exc, "messages", [str(exc)])))
    runs = WhatsAppAcceptanceRun.objects.filter(actor=request.user).select_related(
        "job"
    )[:10]
    return render(
        request,
        "notify_v2/whatsapp_acceptance.html",
        {
            "form": form,
            "preview": preview,
            "confirmation": confirmation,
            "runs": [(run, acceptance_status(run)) for run in runs],
        },
    )
