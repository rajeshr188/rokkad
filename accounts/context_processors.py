"""Personal presentation preferences; never Workspace or action authority."""

from .models import UserProfile


def presentation_preferences(request):
    user = getattr(request, "user", None)
    density = UserProfile.Density.GUIDED
    if user is not None and user.is_authenticated:
        density = getattr(getattr(user, "profile", None), "ui_density", density)
    return {"ui_density": density}
