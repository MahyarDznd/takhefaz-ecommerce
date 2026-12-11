import secrets

from django.conf import settings
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from .forms import LoginForm, LoginOTPForm, RegisterForm, VerifyForm
from .models import OTPCode


def _next_url(request, fallback="core:home"):
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, {request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return redirect(fallback).url


def _start_otp(request, phone, purpose):
    request.session["otp_phone"] = phone
    request.session["otp_purpose"] = purpose


class LoginView(View):
    template_name = "accounts/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("core:home")
        mode = "otp" if request.GET.get("mode") == "otp" else "password"
        return render(
            request,
            self.template_name,
            {
                "mode": mode,
                "form": LoginForm(),
                "otp_form": LoginOTPForm(),
                "next": _next_url(request),
            },
        )

    def post(self, request):
        mode = request.POST.get("mode", "password")
        nxt = _next_url(request)

        if mode == "otp":
            form = LoginOTPForm(request.POST)
            if form.is_valid():
                phone = form.cleaned_data["phone"]
                user = User.objects.filter(username=phone, is_active=True).first()
                if not user:
                    form.add_error("phone", "حسابی با این شماره پیدا نشد. ابتدا ثبت‌نام کنید.")
                else:
                    otp, wait = OTPCode.issue(phone, OTPCode.Purpose.LOGIN)
                    if otp is None:
                        form.add_error("phone", f"کد قبلی هنوز معتبر است. {wait} ثانیه دیگر تلاش کنید.")
                    else:
                        _start_otp(request, phone, OTPCode.Purpose.LOGIN)
                        request.session["otp_next"] = nxt
                        return redirect("accounts:verify")
            return render(
                request,
                self.template_name,
                {"mode": "otp", "form": LoginForm(), "otp_form": form, "next": nxt},
            )

        form = LoginForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]
            user = authenticate(request, username=phone, password=password)
            if user is None:
                form.add_error(None, "شماره موبایل یا رمز عبور درست نیست.")
            else:
                login(request, user)
                return redirect(nxt)
        return render(
            request,
            self.template_name,
            {"mode": "password", "form": form, "otp_form": LoginOTPForm(), "next": nxt},
        )


class RegisterView(View):
    template_name = "accounts/register.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("core:home")
        return render(request, self.template_name, {"form": RegisterForm()})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]

            existing = User.objects.filter(username=phone).first()
            if existing and existing.is_active:
                form.add_error("phone", "این شماره قبلاً ثبت‌نام کرده است. وارد شوید.")
            else:
                if existing:
                    existing.set_password(password)
                    existing.save(update_fields=["password"])
                else:
                    User.objects.create_user(username=phone, password=password, is_active=False)

                otp, wait = OTPCode.issue(phone, OTPCode.Purpose.REGISTER)
                if otp is None:
                    form.add_error(None, f"کد قبلی هنوز معتبر است. {wait} ثانیه دیگر تلاش کنید.")
                else:
                    _start_otp(request, phone, OTPCode.Purpose.REGISTER)
                    request.session["otp_next"] = _next_url(request)
                    return redirect("accounts:verify")

        return render(request, self.template_name, {"form": form})


def _verify_context(request, form=None):
    phone = request.session.get("otp_phone")
    purpose = request.session.get("otp_purpose")
    if not phone or purpose not in OTPCode.Purpose.values:
        return None

    otp = OTPCode.objects.filter(phone=phone, purpose=purpose).first()
    is_dev = settings.DEBUG and otp and otp.is_usable
    return {
        "form": form or VerifyForm(),
        "phone": phone,
        "purpose": purpose,
        "resend_in": otp.resend_wait if otp else 0,
        "debug_code": otp.code if is_dev else "",
    }


class VerifyView(View):
    template_name = "accounts/verify.html"

    def get(self, request):
        ctx = _verify_context(request)
        if ctx is None:
            return redirect("accounts:login")
        return render(request, self.template_name, ctx)

    def post(self, request):
        ctx = _verify_context(request)
        if ctx is None:
            return redirect("accounts:login")

        form = VerifyForm(request.POST)
        phone, purpose = ctx["phone"], ctx["purpose"]

        if form.is_valid():
            otp = OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).first()
            if otp is None or otp.is_expired:
                form.add_error("code", "کد منقضی شده است. کد جدید بگیرید.")
            elif otp.attempts >= settings.OTP_MAX_ATTEMPTS:
                form.add_error("code", "تعداد تلاش‌ها زیاد شد. کد جدید بگیرید.")
            elif not secrets.compare_digest(otp.code, form.cleaned_data["code"]):
                otp.attempts += 1
                otp.save(update_fields=["attempts"])
                left = settings.OTP_MAX_ATTEMPTS - otp.attempts
                form.add_error("code", f"کد وارد شده درست نیست. {left} تلاش دیگر باقی مانده است.")
            else:
                otp.is_used = True
                otp.save(update_fields=["is_used"])
                user = User.objects.filter(username=phone).first()
                if user is None:
                    form.add_error("code", "حسابی با این شماره پیدا نشد. دوباره ثبت‌نام کنید.")
                else:
                    if not user.is_active:
                        user.is_active = True
                        user.save(update_fields=["is_active"])
                    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                    nxt = request.session.pop("otp_next", None)
                    request.session.pop("otp_phone", None)
                    request.session.pop("otp_purpose", None)
                    return redirect(nxt or _next_url(request))

        ctx["form"] = form
        return render(request, self.template_name, ctx)


class ResendOTPView(View):
    def post(self, request):
        phone = request.session.get("otp_phone")
        purpose = request.session.get("otp_purpose")
        if not phone or purpose not in OTPCode.Purpose.values:
            return redirect("accounts:login")

        OTPCode.issue(phone, purpose)
        return redirect("accounts:verify")
