from django.conf import settings
from django.urls import reverse

from . import cart as cart_service
from .legacy_seo import get_static_page
from .products import category_list
from .schema import fallback_webpage_schema, organization_schema

NAV_LINKS = [
    {"title": "صفحه اصلی", "url_name": "core:home"},
    {"title": "پروژه‌ها", "url_name": "core:projects"},
    {"title": "محصولات", "url_name": "core:products"},
    {"title": "مقالات", "url_name": "core:blog"},
    {"title": "درباره ما", "url_name": "core:about"},
    {"title": "تماس با ما", "url_name": "core:contact"},
]


def mobile_nav(request):
    """Bottom bar shown on phones: consultation, products, call."""
    match = getattr(request, "resolver_match", None)
    view_name = getattr(match, "view_name", "") or ""
    return {
        "consult_url": f"{reverse('core:contact')}#consult-form",
        "products_url": reverse("core:products"),
        "call_url": f"tel:{settings.CONTACT['mobile']}",
        "consult_active": view_name == "core:contact",
        "products_active": view_name in ("core:products", "core:product"),
        "blog_active": view_name in ("core:blog", "core:blog_detail"),
    }


def contact_info():
    """Contact details from settings, completed by the contact StaticPage row in the DB."""
    contact = dict(settings.CONTACT)
    contact.setdefault("factory_address", contact.get("address", ""))
    contact.setdefault("contact_email", contact.get("email", ""))
    page = get_static_page("contact")
    data = page.content if page is not None and isinstance(page.content, dict) else {}
    phone = str(data.get("phone") or "").strip()
    if phone:
        contact["phone"] = phone
        contact["phone_display"] = phone
        contact["mobile"] = phone
        contact["mobile_display"] = phone
    email = str(data.get("email") or "").strip()
    if email:
        contact["contact_email"] = email
    footer_email = str(data.get("footer_email") or "").strip()
    if footer_email:
        contact["email"] = footer_email
    address = str(data.get("address") or "").strip()
    if address:
        contact["address"] = address
    factory_address = str(data.get("factory_address") or "").strip()
    if factory_address:
        contact["factory_address"] = factory_address
    hours = str(data.get("hours") or "").strip()
    if hours:
        contact["hours"] = hours
    return contact


def site(request):
    """Data every template needs: brand, navigation, categories, cart count."""
    cart_count = 0
    if hasattr(request, "session"):
        cart_count = cart_service.summary(request.session)["count"]
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_NAME_EN": settings.SITE_NAME_EN,
        "SITE_URL": settings.SITE_URL.rstrip("/"),
        "nav_categories": category_list(),
        "nav_links": NAV_LINKS,
        "CONTACT": contact_info(),
        "CATALOG_URL": settings.CATALOG_URL,
        "LICENSES": settings.LICENSES,
        "mobile_nav": mobile_nav(request),
        "cart_count": cart_count,
        "organization_schema": organization_schema(),
        "fallback_webpage_schema": fallback_webpage_schema(request),
    }
