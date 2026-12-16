"""Input validation and output shape for the account API."""

import re

from rest_framework import serializers

from apps.core.forms import _clean_phone
from apps.core.shop import PROVINCES

from .models import Address
from .utils import is_mobile, normalize_phone

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
PHONE_ERROR = "شماره موبایل معتبر نیست. مثال: ۰۹۱۲۱۲۳۴۵۶۷"


class PhoneSerializer(serializers.Serializer):
    phone = serializers.CharField(
        max_length=20,
        error_messages={
            "required": "شماره موبایل را وارد کنید.",
            "blank": "شماره موبایل را وارد کنید.",
            "max_length": "شماره موبایل بیش از حد طولانی است.",
        },
    )

    def validate_phone(self, value):
        phone = normalize_phone(value)
        if not is_mobile(phone):
            raise serializers.ValidationError(PHONE_ERROR)
        return phone


class RegisterSerializer(PhoneSerializer):
    full_name = serializers.CharField(
        max_length=120, required=False, allow_blank=True,
        error_messages={"max_length": "نام حداکثر ۱۲۰ کاراکتر است."},
    )

    def validate_full_name(self, value):
        name = (value or "").strip()
        if name and len(name) < 3:
            raise serializers.ValidationError("نام را کامل‌تر وارد کنید.")
        return name


class OTPVerifySerializer(PhoneSerializer):
    code = serializers.CharField(
        max_length=10,
        error_messages={
            "required": "کد تایید را وارد کنید.",
            "blank": "کد تایید را وارد کنید.",
        },
    )
    purpose = serializers.ChoiceField(
        choices=[("login", "ورود"), ("register", "ثبت‌نام")],
        required=False, allow_blank=True,
        error_messages={"invalid_choice": "کاربرد کد معتبر نیست."},
    )

    def validate_code(self, value):
        code = (value or "").translate(_DIGITS).replace(" ", "").strip()
        if not (code.isdigit() and len(code) == 6):
            raise serializers.ValidationError("کد باید ۶ رقم باشد.")
        return code


class ResendSerializer(PhoneSerializer):
    purpose = serializers.ChoiceField(
        choices=[("login", "ورود"), ("register", "ثبت‌نام")],
        error_messages={
            "required": "کاربرد کد را مشخص کنید.",
            "invalid_choice": "کاربرد کد معتبر نیست.",
        },
    )


class ProfileUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        max_length=120, required=False, allow_blank=True,
        error_messages={"max_length": "نام حداکثر ۱۲۰ کاراکتر است."},
    )
    email = serializers.EmailField(
        max_length=254, required=False, allow_blank=True,
        error_messages={"invalid": "ایمیل معتبر نیست."},
    )

    def validate_full_name(self, value):
        name = (value or "").strip()
        if name and len(name) < 3:
            raise serializers.ValidationError("نام باید حداقل ۳ کاراکتر باشد.")
        return name


class AddressSerializer(serializers.ModelSerializer):
    title = serializers.CharField(
        max_length=40, required=False, allow_blank=True,
        error_messages={"max_length": "عنوان آدرس حداکثر ۴۰ کاراکتر است."},
    )
    full_name = serializers.CharField(
        max_length=120,
        error_messages={
            "required": "نام و نام خانوادگی گیرنده را وارد کنید.",
            "blank": "نام و نام خانوادگی گیرنده را وارد کنید.",
        },
    )
    phone = serializers.CharField(
        max_length=20,
        error_messages={
            "required": "شماره موبایل گیرنده را وارد کنید.",
            "blank": "شماره موبایل گیرنده را وارد کنید.",
        },
    )
    province = serializers.ChoiceField(
        choices=[(p, p) for p in PROVINCES],
        error_messages={
            "required": "استان را انتخاب کنید.",
            "invalid_choice": "استان را از فهرست انتخاب کنید.",
        },
    )
    city = serializers.CharField(
        max_length=80,
        error_messages={"required": "نام شهر را وارد کنید.", "blank": "نام شهر را وارد کنید."},
    )
    address = serializers.CharField(
        max_length=400,
        error_messages={"required": "نشانی کامل را بنویسید.", "blank": "نشانی کامل را بنویسید."},
    )
    postal_code = serializers.CharField(
        max_length=12, required=False, allow_blank=True,
        error_messages={"max_length": "کد پستی باید ۱۰ رقم باشد."},
    )
    is_default = serializers.BooleanField(required=False)

    class Meta:
        model = Address
        fields = [
            "id", "title", "full_name", "phone", "province", "city", "address",
            "postal_code", "is_default", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_title(self, value):
        return (value or "").strip()

    def validate_full_name(self, value):
        name = (value or "").strip()
        if len(name) < 3:
            raise serializers.ValidationError("نام گیرنده را کامل‌تر وارد کنید.")
        return name

    def validate_phone(self, value):
        phone = _clean_phone(value)
        if not is_mobile(phone):
            raise serializers.ValidationError(PHONE_ERROR)
        return phone

    def validate_city(self, value):
        return (value or "").strip()

    def validate_address(self, value):
        text = (value or "").strip()
        if len(text) < 10:
            raise serializers.ValidationError("نشانی را کامل‌تر وارد کنید.")
        return text

    def validate_postal_code(self, value):
        code = re.sub(r"[\s\-]", "", (value or "").translate(_DIGITS))
        if code and not re.fullmatch(r"\d{10}", code):
            raise serializers.ValidationError("کد پستی باید ۱۰ رقم باشد.")
        return code
