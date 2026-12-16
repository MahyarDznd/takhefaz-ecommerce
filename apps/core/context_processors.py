from django.conf import settings

from .catalog import CATEGORIES

NAV_LINKS = [
    {"title": "صفحه اصلی", "url_name": "core:home"},
    {"title": "پروژه‌ها", "url_name": "core:projects"},
    {"title": "محصولات", "url_name": "core:products"},
    {"title": "درباره ما", "url_name": "core:about"},
    {"title": "تماس با ما", "url_name": "core:contact"},
]


def site(request):
    """Data every template needs: brand, navigation, categories."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_NAME_EN": settings.SITE_NAME_EN,
        "SITE_URL": settings.SITE_URL.rstrip("/"),
        "nav_categories": CATEGORIES,
        "nav_links": NAV_LINKS,
        "CONTACT": settings.CONTACT,
        "CATALOG_URL": settings.CATALOG_URL,
        "LICENSES": settings.LICENSES,
    }
