import re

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

_ABOUT_LABEL = re.compile(r"^\s*([^:\uff1a\n]{2,40}?)\s*[:\uff1a]\s*(\S.*)$", re.S)


@register.filter
def about_blocks(paragraphs, skip=0):
    """Split the paragraphs of an About section into display blocks.

    Lines written as "عنوان: توضیح" (values, goals...) become cards in one
    group; every other paragraph stays plain text. ``skip`` drops that many
    leading paragraphs (the first one is shown as the page lead):
    {% for b in section.paragraphs|about_blocks:forloop.first %}.
    """
    try:
        skip = max(int(skip or 0), 0)
    except (TypeError, ValueError):
        skip = 0
    blocks = []
    for raw in list(paragraphs or [])[skip:]:
        text = str(raw or "").strip()
        if not text:
            continue
        match = _ABOUT_LABEL.match(text)
        if (
            match
            and len(match.group(1).split()) <= 5
            and not re.search(r"[.!?\u061f\u06d4]", match.group(1))
            and not match.group(2).startswith("//")
        ):
            item = {"label": match.group(1).strip(), "text": match.group(2).strip()}
            if blocks and blocks[-1]["kind"] == "items":
                blocks[-1]["items"].append(item)
            else:
                blocks.append({"kind": "items", "items": [item]})
        else:
            blocks.append({"kind": "text", "text": text})
    return blocks

