import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from .utils import send_otp_sms


class Profile(models.Model):
    """Extra details for a user. The phone number stays in ``user.username``."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile"
    )
    full_name = models.CharField("نام و نام خانوادگی", max_length=120, blank=True)
    email = models.EmailField("ایمیل", blank=True)
    created_at = models.DateTimeField("زمان ساخت", auto_now_add=True)

    class Meta:
        verbose_name = "پروفایل"
        verbose_name_plural = "پروفایل‌ها"

    def __str__(self):
        return self.full_name or self.user.username

    @property
    def display_name(self) -> str:
        """Name for the navbar and dashboard; falls back to the phone number."""
        return self.full_name.strip() or self.user.username

    @property
    def initial(self) -> str:
        name = self.display_name
        return name[0] if name else "?"


class Address(models.Model):
    """A saved delivery address for an account (checkout and the app API)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="کاربر", on_delete=models.CASCADE, related_name="addresses"
    )
    title = models.CharField("عنوان آدرس", max_length=40, blank=True, help_text="مثلاً خانه یا محل کار")
    full_name = models.CharField("نام گیرنده", max_length=120)
    phone = models.CharField("شماره موبایل", max_length=15)
    province = models.CharField("استان", max_length=60)
    city = models.CharField("شهر", max_length=80)
    address = models.TextField("نشانی کامل", max_length=400)
    postal_code = models.CharField("کد پستی", max_length=10, blank=True)
    is_default = models.BooleanField("آدرس پیش‌فرض", default=False)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["-is_default", "-updated_at"]
        verbose_name = "آدرس"
        verbose_name_plural = "آدرس‌ها"

    def __str__(self):
        return f"{self.title or self.city} — {self.full_name}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_default:
            Address.objects.filter(user_id=self.user_id, is_default=True).exclude(pk=self.pk).update(is_default=False)
        elif not Address.objects.filter(user_id=self.user_id, is_default=True).exists():
            Address.objects.filter(pk=self.pk).update(is_default=True)
            self.is_default = True


class OTPCode(models.Model):
    """A one-time code sent by SMS for login or registration."""

    class Purpose(models.TextChoices):
        LOGIN = "login", "ورود"
        REGISTER = "register", "ثبت‌نام"

    phone = models.CharField("شماره موبایل", max_length=11, db_index=True)
    code = models.CharField("کد", max_length=6)
    purpose = models.CharField("کاربرد", max_length=10, choices=Purpose.choices)
    attempts = models.PositiveSmallIntegerField("تلاش‌ها", default=0)
    is_used = models.BooleanField("استفاده شده", default=False)
    created_at = models.DateTimeField("زمان ساخت", auto_now_add=True)
    expires_at = models.DateTimeField("انقضا")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "کد یکبار مصرف"
        verbose_name_plural = "کدهای یکبار مصرف"

    def __str__(self):
        return f"{self.phone} — {self.code}"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_usable(self):
        return (
            not self.is_used
            and not self.is_expired
            and self.attempts < settings.OTP_MAX_ATTEMPTS
        )

    @property
    def resend_wait(self) -> int:
        """Seconds the user must wait before asking for another code."""
        elapsed = (timezone.now() - self.created_at).total_seconds()
        return max(0, int(settings.OTP_RESEND_SECONDS - elapsed))

    @classmethod
    def issue(cls, phone: str, purpose: str):
        """Create a new code. Returns (code_obj, wait_seconds)."""
        latest = cls.objects.filter(phone=phone, purpose=purpose).first()
        if latest and latest.resend_wait > 0:
            return None, latest.resend_wait

        cls.objects.filter(phone=phone, is_used=False).update(is_used=True)
        code = f"{secrets.randbelow(1_000_000):06d}"
        obj = cls.objects.create(
            phone=phone,
            code=code,
            purpose=purpose,
            expires_at=timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS),
        )
        send_otp_sms(phone, code)
        return obj, 0
