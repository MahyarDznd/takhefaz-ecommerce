from django.conf import settings
from django.urls import reverse

from . import cart as cart_service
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
        "CONTACT": settings.CONTACT,
        "CATALOG_URL": settings.CATALOG_URL,
        "LICENSES": settings.LICENSES,
        "mobile_nav": mobile_nav(request),
        "cart_count": cart_count,
        "organization_schema": organization_schema(),
        "fallback_webpage_schema": fallback_webpage_schema(request),
    }
