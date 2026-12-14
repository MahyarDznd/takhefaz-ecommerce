"""
Product data for the products page.

The catalog lives in code (same source as the navbar and home page), so there is
one place to change a product. The two selector functions below are the only
things a database version has to replace; the view and template stay as they are.

All lookups are dict based and every category slug is checked against
CATEGORY_SLUGS, so a query string can never reach the template unchecked.
"""

from .catalog import CATEGORIES

_CATEGORY_INDEX = {c["slug"]: c for c in CATEGORIES}
CATEGORY_SLUGS = frozenset(_CATEGORY_INDEX)

# category slug, product name, design style, image
_PRODUCT_DATA = [
    ("wall-guard", "شاخ گوزنی آبشاری", "سبک مدرن، آبشاری", "img/products/antler-waterfall.webp"),
    ("wall-guard", "شاخ گوزنی بوته‌ای", "سبک کلاسیک، بوته", "img/products/antler-bush.webp"),
    ("wall-guard", "شاخ گوزنی لیلیوم", "سبک مدرن، لیلیوم", "img/products/antler-lily.webp"),
    ("wall-guard", "شاخ گوزنی لاله‌ای", "سبک ویلایی، لاله", "img/products/antler-tulip.webp"),
    ("accordion-door", "درب آکاردئونی پارکینگ", "سبک مدرن، تاشو", "img/categories/accordion-door.webp"),
    ("window-guard", "حفاظ پنجره فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/window-wrought.webp"),
    ("window-guard", "حفاظ پنجره کشویی", "سبک مدرن، کشویی", "img/products/window-sliding.webp"),
    ("window-guard", "حفاظ پنجره کلاسیک", "سبک کلاسیک، ساده", "img/products/window-classic.webp"),
    ("villa-door", "درب ویلایی CNC", "سبک مدرن، CNC", "img/products/door-cnc.webp"),
    ("villa-door", "درب ویلایی فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/door-wrought.webp"),
    ("villa-door", "درب ویلایی ساده", "سبک مدرن، مینیمال", "img/products/door-plain.webp"),
]

PRODUCTS = []
_counts = {}
for _category, _title, _style, _image in _PRODUCT_DATA:
    _counts[_category] = _counts.get(_category, 0) + 1
    PRODUCTS.append(
        {
            "slug": f"{_category}-{_counts[_category]}",
            "title": _title,
            "style": _style,
            "image": _image,
            "category": _category,
            "category_title": _CATEGORY_INDEX[_category]["title"],
            "icon": _CATEGORY_INDEX[_category]["icon"],
        }
    )
del _counts


def category_list():
    """Parent categories with their product count and sub-category names."""
    out = []
    for category in CATEGORIES:
        items = [p for p in PRODUCTS if p["category"] == category["slug"]]
        out.append(
            {
                "slug": category["slug"],
                "title": category["title"],
                "icon": category["icon"],
                "description": category["description"],
                "count": len(items),
                "subs": [sub["title"] for sub in category["subs"]],
            }
        )
    return out


def products_for(category_slug=""):
    """All products, or the products of one whitelisted category."""
    if not category_slug:
        return list(PRODUCTS)
    return [p for p in PRODUCTS if p["category"] == category_slug]
