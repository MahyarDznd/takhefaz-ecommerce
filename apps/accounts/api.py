"""Account API (v1): OTP register/login, profile, saved addresses.

OTP codes are issued with the same ``OTPCode`` model and verified with
``services.verify_otp`` as the website. Delivering the SMS stays behind
``send_otp_sms()`` so the provider can be plugged in later.
"""

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .authentication import IsLoggedIn
from .models import Address, OTPCode, Profile
from .serializers import (
    AddressSerializer,
    OTPVerifySerializer,
    PhoneSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    ResendSerializer,
)
from .services import OTPError, verify_otp


def _error(detail, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    body = {"detail": detail}
    if errors:
        body["errors"] = errors
    return Response(body, status=status_code)


def _flatten(serializer):
    return {key: str(values[0]) for key, values in serializer.errors.items()}


def _user_payload(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return {
        "phone": user.username,
        "full_name": (profile.full_name or "").strip(),
        "email": (profile.email or "").strip(),
        "created_at": profile.created_at,
    }


def _otp_payload(otp, phone, purpose):
    return {
        "ok": True,
        "phone": phone,
        "purpose": purpose,
        "expires_in": settings.OTP_TTL_SECONDS,
        "resend_in": settings.OTP_RESEND_SECONDS,
        "debug_code": otp.code if settings.DEBUG else "",
        "message": "کد تایید به شماره شما پیامک شد.",
    }


def _throttled(wait):
    message = f"کد قبلی هنوز معتبر است. {wait} ثانیه دیگر تلاش کنید."
    return Response(
        {"detail": message, "errors": {"phone": message}, "retry_after": wait},
        status=status.HTTP_429_TOO_MANY_REQUESTS,
    )


class RegisterOTPView(APIView):
    """POST /api/v1/auth/register/ - create a pending account and send a code."""

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return _error("اطلاعات وارد شده معتبر نیست.", _flatten(serializer))
        phone = serializer.validated_data["phone"]
        full_name = (serializer.validated_data.get("full_name") or "").strip()

        user = User.objects.filter(username=phone).first()
        if user is not None and user.is_active:
            message = "این شماره قبلاً ثبت‌نام کرده است. وارد شوید."
            return _error(message, {"phone": message}, status.HTTP_409_CONFLICT)

        if user is None:
            user = User.objects.create_user(username=phone, is_active=False)
        profile, _ = Profile.objects.get_or_create(user=user)
        if full_name:
            profile.full_name = full_name[:120]
            profile.save(update_fields=["full_name"])

        otp, wait = OTPCode.issue(phone, OTPCode.Purpose.REGISTER)
        if otp is None:
            return _throttled(wait)
        return Response(_otp_payload(otp, phone, OTPCode.Purpose.REGISTER))


class LoginOTPView(APIView):
    """POST /api/v1/auth/login/ - send a login code to an active account."""

    def post(self, request):
        serializer = PhoneSerializer(data=request.data)
        if not serializer.is_valid():
            return _error("اطلاعات وارد شده معتبر نیست.", _flatten(serializer))
        phone = serializer.validated_data["phone"]

        user = User.objects.filter(username=phone).first()
        if user is None:
            message = "حسابی با این شماره ثبت نشده است. ابتدا ثبت‌نام کنید."
            return _error(message, {"phone": message})
        if not user.is_active:
            message = "این شماره ثبت‌نام کرده ولی حساب آن تایید نشده است. کد تایید را بگیرید."
            return _error(message, {"phone": message})

        otp, wait = OTPCode.issue(phone, OTPCode.Purpose.LOGIN)
        if otp is None:
            return _throttled(wait)
        return Response(_otp_payload(otp, phone, OTPCode.Purpose.LOGIN))


class ResendOTPView(APIView):
    """POST /api/v1/auth/otp/resend/ - send a new code (respects the resend wait)."""

    def post(self, request):
        serializer = ResendSerializer(data=request.data)
        if not serializer.is_valid():
            return _error("اطلاعات وارد شده معتبر نیست.", _flatten(serializer))
        phone = serializer.validated_data["phone"]
        purpose = serializer.validated_data["purpose"]
        user = User.objects.filter(username=phone).first()

        if purpose == OTPCode.Purpose.LOGIN:
            if user is None:
                message = "حسابی با این شماره ثبت نشده است. ابتدا ثبت‌نام کنید."
                return _error(message, {"phone": message})
            if not user.is_active:
                message = "این شماره ثبت‌نام کرده ولی حساب آن تایید نشده است. کد تایید را بگیرید."
                return _error(message, {"phone": message})
        else:
            if user is not None and user.is_active:
                message = "این شماره قبلاً ثبت‌نام کرده است. وارد شوید."
                return _error(message, {"phone": message}, status.HTTP_409_CONFLICT)

        otp, wait = OTPCode.issue(phone, purpose)
        if otp is None:
            return _throttled(wait)
        return Response(_otp_payload(otp, phone, purpose))


class VerifyOTPView(APIView):
    """POST /api/v1/auth/verify/ - check the code and return a login token."""

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if not serializer.is_valid():
            return _error("اطلاعات وارد شده معتبر نیست.", _flatten(serializer))
        phone = serializer.validated_data["phone"]
        code = serializer.validated_data["code"]
        purpose = (serializer.validated_data.get("purpose") or "").strip()

        if not purpose:
            latest = (
                OTPCode.objects.filter(phone=phone, is_used=False)
                .order_by("-created_at")
                .first()
            )
            if latest is None:
                message = "کد تایید پیدا نشد. دوباره درخواست کد بدهید."
                return _error(message, {"code": message})
            purpose = latest.purpose

        was_active = User.objects.filter(username=phone, is_active=True).exists()
        try:
            user = verify_otp(phone, purpose, code)
        except OTPError as exc:
            return _error(str(exc), {"code": str(exc)})

        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            {
                "ok": True,
                "token": token.key,
                "purpose": purpose,
                "registered": not was_active,
                "user": _user_payload(user),
            }
        )


class MeView(APIView):
    """GET / PATCH /api/v1/auth/me/ - the signed-in user's profile."""

    permission_classes = [IsLoggedIn]

    def get(self, request):
        return Response({"user": _user_payload(request.user)})

    def patch(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return _error("اطلاعات وارد شده معتبر نیست.", _flatten(serializer))
        data = serializer.validated_data
        update_fields = []
        if "full_name" in data:
            profile.full_name = data["full_name"]
            update_fields.append("full_name")
        if "email" in data:
            profile.email = data["email"]
            update_fields.append("email")
        if update_fields:
            profile.save(update_fields=update_fields)
        return Response({"ok": True, "user": _user_payload(request.user)})


class LogoutView(APIView):
    """POST /api/v1/auth/logout/ - revoke the current token."""

    permission_classes = [IsLoggedIn]

    def post(self, request):
        if request.auth is not None:
            request.auth.delete()
        return Response({"ok": True})


class AddressListView(APIView):
    """GET / POST /api/v1/addresses/ - saved delivery addresses of the account."""

    permission_classes = [IsLoggedIn]

    def get(self, request):
        rows = Address.objects.filter(user=request.user)
        data = AddressSerializer(rows, many=True).data
        return Response({"count": len(data), "results": data})

    def post(self, request):
        serializer = AddressSerializer(data=request.data)
        if not serializer.is_valid():
            return _error("اطلاعات آدرس معتبر نیست.", _flatten(serializer))
        with transaction.atomic():
            address = serializer.save(user=request.user)
        return Response(AddressSerializer(address).data, status=status.HTTP_201_CREATED)


class AddressDetailView(APIView):
    """GET / PATCH / PUT / DELETE /api/v1/addresses/<id>/"""

    permission_classes = [IsLoggedIn]

    @staticmethod
    def _find(request, pk):
        return Address.objects.filter(pk=pk, user=request.user).first()

    @staticmethod
    def _not_found():
        return _error("آدرس پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)

    def get(self, request, pk):
        address = self._find(request, pk)
        if address is None:
            return self._not_found()
        return Response(AddressSerializer(address).data)

    def _save(self, request, pk, partial):
        address = self._find(request, pk)
        if address is None:
            return self._not_found()
        serializer = AddressSerializer(address, data=request.data, partial=partial)
        if not serializer.is_valid():
            return _error("اطلاعات آدرس معتبر نیست.", _flatten(serializer))
        with transaction.atomic():
            address = serializer.save()
        return Response(AddressSerializer(address).data)

    def patch(self, request, pk):
        return self._save(request, pk, partial=True)

    def put(self, request, pk):
        return self._save(request, pk, partial=False)

    def delete(self, request, pk):
        address = self._find(request, pk)
        if address is None:
            return self._not_found()
        with transaction.atomic():
            address.delete()
            if not Address.objects.filter(user=request.user, is_default=True).exists():
                first = Address.objects.filter(user=request.user).first()
                if first is not None:
                    Address.objects.filter(pk=first.pk).update(is_default=True)
        return Response(status=status.HTTP_204_NO_CONTENT)
