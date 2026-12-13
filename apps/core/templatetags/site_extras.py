from django import template

from ..utils import jalali_date, to_persian_digits

register = template.Library()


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
