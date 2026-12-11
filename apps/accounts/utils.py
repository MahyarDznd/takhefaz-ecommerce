"""Small helpers shared by the account forms and views."""
import re

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_MOBILE = re.compile(r"^09\d{9}$")


def normalize_phone(raw: str) -> str:
    """Turn Persian/Arabic digits and +98 prefixes into a plain 09xxxxxxxxx string."""
    value = (raw or "").translate(_DIGITS)
    value = re.sub(r"[\s\-()]", "", value)
    if value.startswith("+98"):
        value = "0" + value[3:]
    elif value.startswith("0098"):
        value = "0" + value[4:]
    elif value.startswith("98") and len(value) == 12:
        value = "0" + value[2:]
    return value


def is_mobile(phone: str) -> bool:
    return bool(_MOBILE.match(phone))


def send_otp_sms(phone: str, code: str) -> None:
    """Delivery hook.

    Replace the print with the SMS provider call when the gateway is ready.
    The code is always printed in DEBUG so the flow can be tested without a gateway.
    """
    print(f"[OTP] {phone} -> {code}")
