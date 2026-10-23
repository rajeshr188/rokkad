from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from django.http import JsonResponse
from django.utils.http import url_has_allowed_host_and_scheme

from apps.orgs.tenant_context import resolve_preferred_workspace

from .forms import DensityPreferenceForm, UserProfileForm
from .models import UserProfile


@login_required
@require_POST
@never_cache
def set_ui_density(request):
    """Save only the authenticated actor's presentation choice."""
    form = DensityPreferenceForm(request.POST)
    wants_json = request.headers.get("Accept") == "application/json"
    if not form.is_valid():
        if wants_json:
            return JsonResponse({"error": "Choose Guided or Compact."}, status=400)
        return render(
            request, "company/account_settings.html", {"density_form": form}, status=400
        )
    density = form.cleaned_data["ui_density"]
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    # A narrow update cannot overwrite a concurrent Workspace/profile edit.
    UserProfile.objects.filter(pk=profile.pk, user=request.user).update(
        ui_density=density
    )
    if wants_json:
        return JsonResponse({"ui_density": density})
    messages.success(request, "Application density saved for your account.")
    target = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        target = "account_settings"
    return redirect(target)


# views.py


@login_required
def userprofile_detail(request, pk):
    userprofile = get_object_or_404(UserProfile, pk=pk, user=request.user)
    return render(
        request, "account/userprofile_detail.html", {"userprofile": userprofile}
    )


@login_required
def userprofile_update(request, pk):
    userprofile = get_object_or_404(UserProfile, pk=pk, user=request.user)
    if request.method == "POST":
        form = UserProfileForm(
            request.POST,
            request.FILES,
            instance=userprofile,
            user=request.user,
        )
        if form.is_valid():
            form.save()
            return redirect("userprofile_detail", pk=userprofile.pk)
    else:
        form = UserProfileForm(instance=userprofile, user=request.user)
    return render(request, "account/userprofile_form.html", {"form": form})


# not relevant since userprofile
# @login_required
# def upload_profile_picture(request):
#     if request.method == "POST":
#         form = ProfilePictureForm(request.POST, request.FILES, instance=request.user)
#         if form.is_valid():
#             form.save()
#             return redirect("home")  # Redirect to a profile page or any other page
#     else:
#         form = ProfilePictureForm(instance=request.user)
#     return render(request, "upload_profile_picture.html", {"form": form})


@login_required
@require_POST
def switch_workspace(request, workspace_id):
    """
    Backward-compatible alias for canonical workspace switch view.
    """
    from apps.orgs.views import workspace_select

    return workspace_select(request, workspace_id=workspace_id)


@login_required
@require_POST
def clear_workspace(request):
    """Clear the user's selected Workspace navigation preference."""

    preferred_workspace = resolve_preferred_workspace(request.user)
    request.user.profile.set_workspace(None)

    from apps.orgs.models import AuditLog

    AuditLog.log(
        "WORKSPACE_CLEAR",
        user=request.user,
        company=preferred_workspace,
        description=f'Cleared workspace preference (was: {preferred_workspace.name if preferred_workspace else "None"})',
        request=request,
        success=True,
    )
    messages.success(request, "Workspace cleared. You can now select a different one.")
    return redirect("workspace_selector")


@login_required
def workspace_management(request):
    """Compatibility entry point for the single Workspace list."""
    return redirect("workspace_selector")


@login_required
@require_POST
def reset_workspace(request):
    """
    Backward-compatible alias for clear workspace.
    """
    return clear_workspace(request)
