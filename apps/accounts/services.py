"""Shared one-time-code logic for the web views and the API."""

import secrets

from django.conf import settings
from django.contrib.auth.models import User

from .models import OTPCode, Profile


class OTPError(Exception):
    """The code was not accepted. The message is safe to show to the user."""


def verify_otp(phone: str, purpose: str, code: str) -> User:
    """Check an unused, unexpired code and return its user.

    Marks the code used and activates a pending account. Raises ``OTPError``
    with a Persian message when the code is missing, expired, locked or wrong.
    """
    otp = OTPCode.objects.filter(phone=phone, purpose=purpose, is_used=False).first()
    if otp is None or otp.is_expired:
        raise OTPError("کد منقضی شده است. کد جدید بگیرید.")
    if otp.attempts >= settings.OTP_MAX_ATTEMPTS:
        raise OTPError("تعداد تلاش‌ها زیاد شد. کد جدید بگیرید.")
    if not secrets.compare_digest(otp.code, code or ""):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        left = max(0, settings.OTP_MAX_ATTEMPTS - otp.attempts)
        raise OTPError(f"کد وارد شده درست نیست. {left} تلاش دیگر باقی مانده است.")

    otp.is_used = True
    otp.save(update_fields=["is_used"])
    user = User.objects.filter(username=phone).first()
    if user is None:
        raise OTPError("حسابی با این شماره پیدا نشد. دوباره ثبت‌نام کنید.")
    if not user.is_active:
        user.is_active = True
        user.save(update_fields=["is_active"])
    Profile.objects.get_or_create(user=user)
    return user
