"""Confirmation pages shared by document layouts and ticket paper settings."""

from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist
from django.http import HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.urls import reverse

from apps.tenant_apps.loans.services.document_revision_management import (
    apply_revision_action,
    revision_action_review,
)


def review_revision_action(request, *, revision, kind, action):
    routes = {
        "layout": ("document_layout_detail", "document_layout_list"),
        "paper": ("document_print_profile_detail", "document_print_profile_list"),
    }
    detail, listing = routes[kind]
    detail_url = reverse(
        f"workspace_loans:{detail}",
        kwargs={"workspace_slug": request.workspace.slug, "revision_pk": revision.pk},
    )
    error = ""
    if request.method == "POST":
        if request.POST.get("confirm") != "yes":
            return HttpResponseBadRequest(
                "Confirm the reviewed action before continuing."
            )
        try:
            apply_revision_action(
                revision=revision,
                action=action,
                review_token=request.POST.get("review_token", ""),
                actor=request.user,
                request=request,
            )
        except ObjectDoesNotExist:
            messages.warning(
                request,
                "This revision is no longer available. Review the saved revisions again.",
            )
            return redirect(
                f"workspace_loans:{listing}", workspace_slug=request.workspace.slug
            )
        except ValueError as exc:
            error = str(exc)
            try:
                revision.refresh_from_db()
            except ObjectDoesNotExist:
                return redirect(
                    f"workspace_loans:{listing}", workspace_slug=request.workspace.slug
                )
        else:
            messages.success(
                request,
                (
                    "Unused draft deleted."
                    if action == "delete"
                    else "Revision retired; the reviewed active assignments were disabled. Saved issued PDFs are unchanged."
                ),
            )
            if action == "delete":
                return redirect(
                    f"workspace_loans:{listing}", workspace_slug=request.workspace.slug
                )
            return redirect(detail_url)
    review = revision_action_review(
        revision=revision, action=action, actor=request.user
    )
    return render(
        request,
        "loans/setup/documents/revision_action.html",
        {
            "revision": revision,
            "revision_name": (
                revision.layout.name if kind == "layout" else revision.profile.name
            ),
            "kind": kind,
            "action": action,
            "review": review,
            "error": error,
            "detail_url": detail_url,
        },
        status=409 if error else 200,
    )
