"""Token authentication and login permission for the v1 API."""

from rest_framework.authentication import TokenAuthentication
from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated
from rest_framework.permissions import BasePermission


class ApiTokenAuthentication(TokenAuthentication):
    """``Authorization: Token <key>`` with a Persian error for a bad or old key."""

    keyword = "Token"

    def authenticate_credentials(self, key):
        try:
            return super().authenticate_credentials(key)
        except AuthenticationFailed:
            raise AuthenticationFailed("توکن ورود معتبر نیست یا منقضی شده است. دوباره وارد شوید.")


class IsLoggedIn(BasePermission):
    """Only signed-in users (a valid token in the Authorization header)."""

    message = "برای این بخش باید وارد حساب کاربری شوید."

    def has_permission(self, request, view):
        if request.user and request.user.is_authenticated:
            return True
        raise NotAuthenticated(
            "برای این بخش باید وارد حساب کاربری شوید. "
            "توکن ورود را در هدر Authorization: Token <token> بفرستید."
        )
