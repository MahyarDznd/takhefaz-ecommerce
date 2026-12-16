from django.urls import path

from .api import (
    AddressDetailView,
    AddressListView,
    LoginOTPView,
    LogoutView,
    MeView,
    RegisterOTPView,
    ResendOTPView,
    VerifyOTPView,
)

app_name = "account_api"

urlpatterns = [
    path("auth/register/", RegisterOTPView.as_view(), name="register"),
    path("auth/login/", LoginOTPView.as_view(), name="login"),
    path("auth/verify/", VerifyOTPView.as_view(), name="verify"),
    path("auth/otp/resend/", ResendOTPView.as_view(), name="resend"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("addresses/", AddressListView.as_view(), name="addresses"),
    path("addresses/<int:pk>/", AddressDetailView.as_view(), name="address"),
]
