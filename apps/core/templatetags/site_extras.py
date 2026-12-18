from django import template
from django.conf import settings
from django.templatetags.static import static

from ..utils import jalali_date, to_persian_digits, toman_text

register = template.Library()


@register.filter
def asset_url(value):
    """A static path or an absolute URL (old WordPress uploads) as a usable src."""
    value = str(value or "").strip()
    if not value:
        return ""
    if value.startswith(("http://", "https://", "//", "/")):
        return value
    return static(value)


@register.filter
def absolute_url(value):
    """Absolute URL for meta tags; leaves existing http(s) URLs untouched."""
    value = str(value or "").strip()
    if not value:
        return ""
    if value.startswith(("http://", "https://")):
        return value
    return f"{settings.SITE_URL.rstrip('/')}/{value.lstrip('/')}"


@register.filter
def jalali(value):
    """Date in the Jalali calendar with Persian digits: {{ obj.created_at|jalali }}."""
    return jalali_date(value)


@register.filter
def jalali_time(value):
    """Jalali date and time: {{ obj.created_at|jalali_time }}."""
    return jalali_date(value, with_time=True)


@register.filter
def fa_digits(value):
    return to_persian_digits(value)


@register.filter
def toman(value):
    """Toman amount: {{ product.price|toman }} -> ۹۸۰٬۰۰۰ تومان."""
    return toman_text(value)
