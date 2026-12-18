from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views import View

from apps.core.schema import account_page_schemas

from .forms import LoginForm, LoginOTPForm, ProfileForm, RegisterForm, VerifyForm
from .models import OTPCode, Profile
from .services import OTPError, verify_otp


def _next_url(request, fallback="accounts:dashboard"):
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, {request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return reverse(fallback)


def _start_otp(request, phone, purpose):
    request.session["otp_phone"] = phone
    request.session["otp_purpose"] = purpose


class LoginView(View):
    template_name = "accounts/login.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("accounts:dashboard")
        mode = "otp" if request.GET.get("mode") == "otp" else "password"
        return render(
            request,
            self.template_name,
            {
                "mode": mode,
                "form": LoginForm(),
                "otp_form": LoginOTPForm(),
                "next": _next_url(request),
                "schemas": account_page_schemas(
                    request,
                    "ورود به حساب کاربری",
                    f"ورود به حساب کاربری در {settings.SITE_NAME}؛ خرید و سفارش حفاظ و درب فلزی.",
                ),
            },
        )

    def post(self, request):
        mode = request.POST.get("mode", "password")
        nxt = _next_url(request)

        if mode == "otp":
            form = LoginOTPForm(request.POST)
            if form.is_valid():
                phone = form.cleaned_data["phone"]
                user = User.objects.filter(username=phone).first()
                if user is None:
                    form.add_error("phone", "حسابی با این شماره ثبت نشده است. ابتدا ثبت‌نام کنید.")
                    form.register_hint = True
                elif not user.is_active:
                    form.add_error("phone", "این شماره ثبت‌نام کرده ولی حساب آن تایید نشده است. کد تایید را بگیرید.")
                    form.otp_hint = True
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
                {
                    "mode": "otp",
                    "form": LoginForm(),
                    "otp_form": form,
                    "next": nxt,
                    "schemas": account_page_schemas(
                        request,
                        "ورود به حساب کاربری",
                        f"ورود به حساب کاربری در {settings.SITE_NAME}؛ خرید و سفارش حفاظ و درب فلزی.",
                    ),
                },
            )

        form = LoginForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]
            user = User.objects.filter(username=phone).first()
            if user is None:
                form.add_error(
                    None, "حسابی با این شماره موبایل ثبت نشده است. اول ثبت‌نام کنید."
                )
                form.register_hint = True
            elif not user.is_active:
                form.add_error(
                    None, "این شماره ثبت‌نام کرده ولی حساب آن تایید نشده است. با کد یکبار مصرف وارد شوید."
                )
                form.otp_hint = True
            elif authenticate(request, username=phone, password=password) is None:
                form.add_error("password", "رمز عبور درست نیست. دوباره وارد کنید.")
            else:
                login(request, user)
                return redirect(nxt)
        return render(
            request,
            self.template_name,
            {
                "mode": "password",
                "form": form,
                "otp_form": LoginOTPForm(),
                "next": nxt,
                "schemas": account_page_schemas(
                    request,
                    "ورود به حساب کاربری",
                    f"ورود به حساب کاربری در {settings.SITE_NAME}؛ خرید و سفارش حفاظ و درب فلزی.",
                ),
            },
        )


class RegisterView(View):
    template_name = "accounts/register.html"

    def get(self, request):
        if request.user.is_authenticated:
            return redirect("accounts:dashboard")
        return render(
            request,
            self.template_name,
            {
                "form": RegisterForm(),
                "schemas": account_page_schemas(
                    request,
                    "ثبت نام",
                    f"ساخت حساب کاربری جدید در {settings.SITE_NAME}؛ خرید و سفارش حفاظ و درب فلزی.",
                ),
            },
        )

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]

            existing = User.objects.filter(username=phone).first()
            if existing and existing.is_active:
                form.add_error("phone", "این شماره قبلاً ثبت‌نام کرده است. وارد شوید.")
                form.login_hint = True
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

        return render(
            request,
            self.template_name,
            {
                "form": form,
                "schemas": account_page_schemas(
                    request,
                    "ثبت نام",
                    f"ساخت حساب کاربری جدید در {settings.SITE_NAME}؛ خرید و سفارش حفاظ و درب فلزی.",
                ),
            },
        )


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
        ctx["schemas"] = account_page_schemas(
            request,
            "تایید شماره موبایل",
            f"تایید شماره موبایل برای ورود یا ثبت‌نام در {settings.SITE_NAME}.",
        )
        return render(request, self.template_name, ctx)

    def post(self, request):
        ctx = _verify_context(request)
        if ctx is None:
            return redirect("accounts:login")

        form = VerifyForm(request.POST)
        phone, purpose = ctx["phone"], ctx["purpose"]

        if form.is_valid():
            try:
                user = verify_otp(phone, purpose, form.cleaned_data["code"])
            except OTPError as exc:
                form.add_error("code", str(exc))
            else:
                login(request, user, backend="django.contrib.auth.backends.ModelBackend")
                nxt = request.session.pop("otp_next", None)
                request.session.pop("otp_phone", None)
                request.session.pop("otp_purpose", None)
                return redirect(nxt or _next_url(request))

        ctx["form"] = form
        ctx["schemas"] = account_page_schemas(
            request,
            "تایید شماره موبایل",
            f"تایید شماره موبایل برای ورود یا ثبت‌نام در {settings.SITE_NAME}.",
        )
        return render(request, self.template_name, ctx)


class ResendOTPView(View):
    def post(self, request):
        phone = request.session.get("otp_phone")
        purpose = request.session.get("otp_purpose")
        if not phone or purpose not in OTPCode.Purpose.values:
            return redirect("accounts:login")

        OTPCode.issue(phone, purpose)
        return redirect("accounts:verify")


class DashboardView(LoginRequiredMixin, View):
    template_name = "accounts/dashboard.html"

    def get(self, request):
        from django.db.models import Q

        from django.templatetags.static import static

        from apps.core.models import Order, SupportTicket
        from apps.core.utils import jalali_date, to_persian_digits, toman_text

        profile, _ = Profile.objects.get_or_create(user=request.user)
        phone = request.user.username

        my_orders = (
            Order.objects.filter(Q(user=request.user) | Q(phone=phone))
            .prefetch_related("items")
            .order_by("-created_at")
        )
        order_count = my_orders.count()
        orders = []
        for order in my_orders[:4]:
            items = list(order.items.all())
            first = items[0] if items else None
            extra = max(0, len(items) - 1)
            title = first.title if first else f"سفارش {order.code}"
            if extra:
                title = f"{title} و {to_persian_digits(extra)} قلم دیگر"
            orders.append(
                {
                    "code": order.code,
                    "url": reverse("core:order", args=[order.code]),
                    "image": first.image_url if first else static("img/og-image.jpg"),
                    "title": title,
                    "date": jalali_date(order.created_at),
                    "price": toman_text(order.total_amount),
                    "status": order.get_status_display(),
                    "tone": order.status_tone,
                }
            )

        ticket_count = SupportTicket.objects.filter(
            Q(user=request.user) | Q(phone=phone)
        ).count()

        steps = [bool(profile.full_name.strip()), bool(profile.email.strip())]
        completion = int(sum(steps) / len(steps) * 100)
        return render(
            request,
            self.template_name,
            {
                "active": "dashboard",
                "profile": profile,
                "phone": phone,
                "orders": orders,
                "completion": completion,
                "schemas": account_page_schemas(
                    request,
                    "داشبورد",
                    f"داشبورد کاربری {settings.SITE_NAME}؛ مدیریت سفارش‌ها و حساب کاربری.",
                ),
                "stats": [
                    {"value": to_persian_digits(order_count), "label": "سفارش ثبت شده", "icon": "i-bag", "tone": "blue"},
                    {"value": to_persian_digits(ticket_count), "label": "تیکت پشتیبانی", "icon": "i-headset", "tone": "gold"},
                    {"value": "فعال", "label": "حساب کاربری", "icon": "i-shield", "tone": "green", "dot": True},
                    {"value": f"{to_persian_digits(completion)}٪", "label": "تکمیل پروفایل", "icon": "i-user-edit", "tone": "violet"},
                ],
            },
        )


class OrdersView(LoginRequiredMixin, View):
    """Purchased products: every order of the signed-in account with its items."""

    template_name = "accounts/orders.html"
    PAGE_SIZE = 5

    def get(self, request):
        from django.core.paginator import Paginator
        from django.db.models import Q

        from apps.core.models import Order

        phone = request.user.username
        all_orders = list(
            Order.objects.filter(Q(user=request.user) | Q(phone=phone))
            .prefetch_related("items")
            .order_by("-created_at")
        )
        item_count = sum(order.item_count for order in all_orders)
        paid_total = sum(order.total_amount for order in all_orders if order.is_paid)

        paginator = Paginator(all_orders, self.PAGE_SIZE)
        page_obj = paginator.get_page(request.GET.get("page"))
        return render(
            request,
            self.template_name,
            {
                "active": "orders",
                "orders": page_obj.object_list,
                "page_obj": page_obj,
                "page_range": paginator.get_elided_page_range(page_obj.number),
                "order_count": len(all_orders),
                "item_count": item_count,
                "paid_total": paid_total,
                "schemas": account_page_schemas(
                    request,
                    "محصولات خریداری شده",
                    f"فهرست سفارش‌ها و محصولات خریداری شده در {settings.SITE_NAME}.",
                ),
            },
        )


class ProfileView(LoginRequiredMixin, View):
    template_name = "accounts/profile.html"

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(initial={"full_name": profile.full_name, "email": profile.email})
        return render(
            request,
            self.template_name,
            {
                "active": "profile",
                "profile": profile,
                "phone": request.user.username,
                "form": form,
                "schemas": account_page_schemas(
                    request,
                    "ویرایش پروفایل",
                    f"ویرایش نام و ایمیل حساب کاربری در {settings.SITE_NAME}.",
                ),
            },
        )

    def post(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(request.POST)
        if form.is_valid():
            profile.full_name = form.cleaned_data["full_name"]
            profile.email = form.cleaned_data["email"]
            profile.save(update_fields=["full_name", "email"])
            return redirect(f"{reverse('accounts:profile')}?saved=1")

        return render(
            request,
            self.template_name,
            {
                "active": "profile",
                "profile": profile,
                "phone": request.user.username,
                "form": form,
                "schemas": account_page_schemas(
                    request,
                    "ویرایش پروفایل",
                    f"ویرایش نام و ایمیل حساب کاربری در {settings.SITE_NAME}.",
                ),
            },
        )


class LogoutView(View):
    def post(self, request):
        logout(request)
        return redirect("core:home")

    def get(self, request):
        return redirect("accounts:dashboard")
