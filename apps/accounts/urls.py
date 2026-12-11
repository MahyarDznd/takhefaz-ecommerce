from django.urls import path

from .views import LoginView, RegisterView, ResendOTPView, VerifyView

app_name = "accounts"

urlpatterns = [
    path("login/", LoginView.as_view(), name="login"),
    path("register/", RegisterView.as_view(), name="register"),
    path("verify/", VerifyView.as_view(), name="verify"),
    path("verify/resend/", ResendOTPView.as_view(), name="resend"),
]
