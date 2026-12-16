"""Small helpers for the site templates."""
from datetime import date, datetime

from django.utils import timezone

_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def to_persian_digits(value) -> str:
    return str(value).translate(_PERSIAN_DIGITS)


def toman_text(value) -> str:
    """Toman amount with Persian digits and thousands separator: ۹۸۰٬۰۰۰ تومان."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return ""
    text = f"{number:,}".replace(",", "٬")
    return f"{to_persian_digits(text)} تومان"


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    """Convert a Gregorian date to the Jalali (Solar Hijri) calendar."""
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        365 * gy
        + (gy2 + 3) // 4
        - (gy2 + 99) // 100
        + (gy2 + 399) // 400
        - 80
        + gd
        + g_d_m[gm - 1]
    )
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + (days - 186) % 30
    return jy, jm, jd


def jalali_date(value, with_time: bool = False) -> str:
    if not value:
        return ""
    if isinstance(value, datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        gy, gm, gd = value.year, value.month, value.day
        hour, minute = value.hour, value.minute
    elif isinstance(value, date):
        gy, gm, gd = value.year, value.month, value.day
        hour = minute = 0
    else:
        return ""
    jy, jm, jd = gregorian_to_jalali(gy, gm, gd)
    text = f"{jy}/{jm:02d}/{jd:02d}"
    if with_time:
        text += f" - {hour:02d}:{minute:02d}"
    return to_persian_digits(text)
