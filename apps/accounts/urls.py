from django.urls import path

from .views import (
    DashboardView,
    LoginView,
    LogoutView,
    OrdersView,
    ProfileView,
    RegisterView,
    ResendOTPView,
    VerifyView,
)

app_name = "accounts"

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("register/", RegisterView.as_view(), name="register"),
    path("verify/", VerifyView.as_view(), name="verify"),
    path("verify/resend/", ResendOTPView.as_view(), name="resend"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("dashboard/orders/", OrdersView.as_view(), name="orders"),
    path("dashboard/profile/", ProfileView.as_view(), name="profile"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
