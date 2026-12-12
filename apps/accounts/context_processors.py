from .models import Profile


def account(request):
    """Give every template the signed-in user's name and initial."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return {}
    profile, _ = Profile.objects.get_or_create(user=user)
    return {
        "account_profile": profile,
        "account_name": profile.display_name,
        "account_initial": profile.initial,
    }
