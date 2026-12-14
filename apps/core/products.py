"""
Product data for the products page.

The catalog lives in code (same source as the navbar and home page), so there is
one place to change a product. The selector functions below are the only things
a database version has to replace; the view and template stay as they are.

All lookups are dict based and every category / sub-category slug is checked
against a whitelist, so a query string can never reach the template unchecked.
"""

from .catalog import CATEGORIES

_CATEGORY_INDEX = {c["slug"]: c for c in CATEGORIES}
CATEGORY_SLUGS = frozenset(_CATEGORY_INDEX)

# sub-category slug -> parent category slug (also the whitelist for ?sub=)
SUB_PARENT = {
    sub["slug"]: category["slug"] for category in CATEGORIES for sub in category["subs"]
}

# category slug, sub-category slug, product name, design style, image
_PRODUCT_DATA = [
    ("wall-guard", "antler-waterfall", "شاخ گوزنی آبشاری", "سبک مدرن، آبشاری", "img/products/antler-waterfall.webp"),
    ("wall-guard", "antler-bush", "شاخ گوزنی بوته‌ای", "سبک کلاسیک، بوته", "img/products/antler-bush.webp"),
    ("wall-guard", "antler-lily", "شاخ گوزنی لیلیوم", "سبک مدرن، لیلیوم", "img/products/antler-lily.webp"),
    ("wall-guard", "antler-tulip", "شاخ گوزنی لاله‌ای", "سبک ویلایی، لاله", "img/products/antler-tulip.webp"),
    ("accordion-door", "", "درب آکاردئونی پارکینگ", "سبک مدرن، تاشو", "img/categories/accordion-door.webp"),
    ("window-guard", "window-wrought", "حفاظ پنجره فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/window-wrought.webp"),
    ("window-guard", "window-sliding", "حفاظ پنجره کشویی", "سبک مدرن، کشویی", "img/products/window-sliding.webp"),
    ("window-guard", "window-classic", "حفاظ پنجره کلاسیک", "سبک کلاسیک، ساده", "img/products/window-classic.webp"),
    ("villa-door", "door-cnc", "درب ویلایی CNC", "سبک مدرن، CNC", "img/products/door-cnc.webp"),
    ("villa-door", "door-wrought", "درب ویلایی فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/door-wrought.webp"),
    ("villa-door", "door-plain", "درب ویلایی ساده", "سبک مدرن، مینیمال", "img/products/door-plain.webp"),
]

_SUB_TITLES = {
    sub["slug"]: sub["title"] for category in CATEGORIES for sub in category["subs"]
}

PRODUCTS = []
_counts = {}
for _category, _sub, _title, _style, _image in _PRODUCT_DATA:
    _counts[_category] = _counts.get(_category, 0) + 1
    PRODUCTS.append(
        {
            "slug": f"{_category}-{_counts[_category]}",
            "title": _title,
            "style": _style,
            "image": _image,
            "category": _category,
            "category_title": _CATEGORY_INDEX[_category]["title"],
            "sub": _sub,
            "sub_title": _SUB_TITLES.get(_sub, ""),
            "icon": _CATEGORY_INDEX[_category]["icon"],
        }
    )
del _counts


def category_list():
    """Parent categories with their own count and their sub-categories."""
    out = []
    for category in CATEGORIES:
        items = [p for p in PRODUCTS if p["category"] == category["slug"]]
        subs = []
        for sub in category["subs"]:
            count = sum(1 for p in items if p["sub"] == sub["slug"])
            if not count:
                continue
            subs.append(
                {
                    "slug": sub["slug"],
                    "title": sub["title"],
                    "icon": sub.get("icon") or category["icon"],
                    "count": count,
                }
            )
        out.append(
            {
                "slug": category["slug"],
                "title": category["title"],
                "icon": category["icon"],
                "description": category["description"],
                "count": len(items),
                "subs": subs,
            }
        )
    return out


def products_for(category_slug="", sub_slug=""):
    """All products, the products of one category, or of one sub-category."""
    if not category_slug:
        return list(PRODUCTS)
    return [
        p
        for p in PRODUCTS
        if p["category"] == category_slug and (not sub_slug or p["sub"] == sub_slug)
    ]
