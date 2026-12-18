"""
Static page content that is not managed in the database: category cards and
hero hotspots, site stats, perks and the consultation product shortlist.
Products, projects, companies and articles come from the database.
"""

CATEGORIES = [
    {
        "slug": "guard-on-the-wall",
        "title": "حفاظ روی دیوار",
        "short": "حفاظ دیوار",
        "icon": "i-wall",
        "image": "img/categories/wall-guard.webp",
        "caption": "دسته‌بندی حفاظ روی دیوار",
        "description": "شاخ گوزنی در چهار طرح برای بالای دیوار و نرده.",
        "subs": [
            {"slug": "antler-bush", "image": "img/products/antler-bush.webp", "title": "حفاظ شاخ گوزنی بوته‌ای", "icon": "i-antler-bush"},
            {"slug": "antler-waterfall", "image": "img/products/antler-waterfall.webp", "title": "حفاظ شاخ گوزنی آبشاری", "icon": "i-antler-waterfall"},
            {"slug": "antler-lily", "image": "img/products/antler-lily.webp", "title": "حفاظ شاخ گوزنی لیلیوم", "icon": "i-antler-lily"},
            {"slug": "antler-tulip", "image": "img/products/antler-tulip.webp", "title": "حفاظ شاخ گوزنی لاله‌ای", "icon": "i-antler-tulip"},
        ],
    },
    {
        "slug": "accordion-door",
        "title": "درب آکاردئونی",
        "short": "درب آکاردئونی",
        "icon": "i-accordion",
        "image": "img/categories/accordion-door.webp",
        "caption": "دسته‌بندی درب آکاردئونی",
        "description": "درب کشویی تاشو برای ورودی و پارکینگ.",
        "subs": [
            {"slug": "accordion-modern", "image": "img/categories/accordion-door.webp", "title": "درب آکاردئونی مدرن", "icon": "i-accordion"},
            {"slug": "accordion-simple", "image": "img/categories/accordion-door.webp", "title": "درب آکاردئونی ساده", "icon": "i-accordion"},
        ],
    },
    {
        "slug": "window-protection",
        "title": "حفاظ جلو پنجره",
        "short": "حفاظ پنجره",
        "icon": "i-window",
        "image": "img/categories/window-guard.webp",
        "caption": "دسته‌بندی حفاظ جلو پنجره",
        "description": "حفاظ امنیتی پنجره و بالکن در چهار سبک.",
        "subs": [
            {"slug": "window-simple", "image": "img/categories/window-guard.webp", "title": "حفاظ پنجره ساده", "icon": "i-window"},
            {"slug": "window-wrought", "image": "img/products/window-wrought.webp", "title": "حفاظ پنجره فرفورژه", "icon": "i-window-wrought"},
            {"slug": "window-sliding", "image": "img/products/window-sliding.webp", "title": "حفاظ پنجره کشویی", "icon": "i-window-sliding"},
            {"slug": "window-classic", "image": "img/products/window-classic.webp", "title": "حفاظ پنجره کلاسیک", "icon": "i-window-classic"},
        ],
    },
    {
        "slug": "villa-door",
        "title": "درب ویلایی",
        "short": "درب ویلایی",
        "icon": "i-door",
        "image": "img/categories/villa-door.webp",
        "caption": "دسته‌بندی درب ویلایی",
        "description": "درب ورودی حیاط با طرح CNC، فرفورژه و مدرن.",
        "subs": [
            {"slug": "door-cnc", "image": "img/products/door-cnc.webp", "title": "درب CNC", "icon": "i-door-cnc"},
            {"slug": "door-wrought", "image": "img/products/door-wrought.webp", "title": "درب فرفورژه", "icon": "i-door-wrought"},
            {"slug": "door-modern", "image": "img/products/door-plain.webp", "title": "درب مدرن", "icon": "i-door-plain"},
        ],
    },
]

# Sample numbers — replace with the real figures.
STATS = [
    {"value": 12, "label": "سال تجربه", "icon": "i-award"},
    {"value": 850, "label": "پروژه موفق", "icon": "i-check-circle"},
    {"value": 600, "label": "مشتری راضی", "icon": "i-users"},
    {"value": 25, "label": "نفر تیم حرفه‌ای", "icon": "i-wrench"},
]

PERKS = [
    {"title": "ارسال به سراسر کشور", "icon": "i-truck"},
    {"title": "تنوع محصولات", "icon": "i-layers"},
    {"title": "کیفیت بی‌نظیر", "icon": "i-shield"},
    {"title": "خدمات پس از فروش", "icon": "i-wrench"},
]

# Visual fallback for categories that come from the old WordPress database.
# The title, slug, description and products always come from the database;
# these only provide the icon and the local cover picture of the new design.
CATEGORY_VISUALS = {
    "wall-guard": {"icon": "i-wall", "image": "img/categories/wall-guard.webp", "caption": "دسته‌بندی حفاظ روی دیوار"},
    "guard-on-the-wall": {"icon": "i-wall", "image": "img/categories/wall-guard.webp", "caption": "دسته‌بندی حفاظ روی دیوار"},
    "deer-antler-guard": {"icon": "i-antler-waterfall", "image": "img/products/antler-waterfall.webp", "caption": "دسته‌بندی حفاظ شاخ گوزنی"},
    "spearhead-guard": {"icon": "i-antler-tulip", "image": "img/products/antler-tulip.webp", "caption": "دسته‌بندی حفاظ سرنیزه‌ای"},
    "accordion-door": {"icon": "i-accordion", "image": "img/categories/accordion-door.webp", "caption": "دسته‌بندی درب آکاردئونی"},
    "window-guard": {"icon": "i-window", "image": "img/categories/window-guard.webp", "caption": "دسته‌بندی حفاظ جلو پنجره"},
    "window-protection": {"icon": "i-window", "image": "img/categories/window-guard.webp", "caption": "دسته‌بندی حفاظ جلو پنجره"},
    "villa-door": {"icon": "i-door", "image": "img/categories/villa-door.webp", "caption": "دسته‌بندی درب ویلایی"},
}


def category_visual(slug="", title=""):
    """Icon and local cover for a category slug; never returns None."""
    data = CATEGORY_VISUALS.get((slug or "").strip().lower(), {})
    return {
        "icon": data.get("icon") or "i-layers",
        "image": data.get("image") or "img/categories/wall-guard.webp",
        "caption": data.get("caption") or f"دسته‌بندی {title}".strip(),
    }


def categories_by_slug():
    return {c["slug"]: c for c in CATEGORIES}


def static_sub_visuals():
    """Static sub-category pictures keyed by slug (for seeded demo data)."""
    out = {}
    for cat in CATEGORIES:
        for sub in cat.get("subs", []):
            out[sub["slug"]] = {"image": sub.get("image", ""), "icon": sub.get("icon", "")}
    return out


# Callouts on the hero picture, in percent of the image box.
#   target    -> the dot on the product (x, y)
#   label_at  -> the center of the label button (x, y)
#   line      -> polyline points from the dot to the label (same L-shaped routes as the design guide)
# Each pin tries the real database slugs first and falls back to the slugs used by
# the original seeded catalog; a pin may override the category title/icon with its own label.
HERO_PINS = [
    {
        "key": "railing", "label": "نرده", "icon": "i-railing",
        "candidates": ["guard-on-the-wall", "wall-guard", "deer-antler-guard"],
        "target": (30.0, 38.0), "label_at": (21.3, 23.5),
        "line": [(30.0, 38.0), (21.3, 38.0), (21.3, 23.5)],
    },
    {
        "key": "window-guard",
        "candidates": ["window-protection", "window-guard"],
        "target": (70.5, 25.0), "label_at": (79.8, 11.5),
        "line": [(70.5, 25.0), (79.8, 25.0), (79.8, 11.5)],
    },
    {
        "key": "accordion-door",
        "candidates": ["accordion-door"],
        "target": (27.5, 60.0), "label_at": (28.0, 48.5),
        "line": [(27.5, 60.0), (28.0, 48.5)],
    },
    {
        "key": "wall-guard",
        "candidates": ["guard-on-the-wall", "wall-guard", "deer-antler-guard"],
        "target": (54.0, 55.5), "label_at": (55.0, 75.5),
        "line": [(54.0, 55.5), (55.0, 75.5)],
    },
    {
        "key": "villa-door",
        "candidates": ["villa-door"],
        "target": (74.2, 72.0), "label_at": (79.5, 67.5),
        "line": [(74.2, 72.0), (79.5, 72.0), (79.5, 67.5)],
    },
]


def hero_hotspots(categories=None):
    """Hero pins bound to the categories that really exist in the database."""
    if categories is None:
        from .products import category_list

        categories = category_list()
    index = {c["slug"]: c for c in categories}
    pins = []
    for pin in HERO_PINS:
        slug = next((s for s in pin["candidates"] if s in index), None)
        if slug:
            pins.append({
                **pin,
                "slug": slug,
                "category": index[slug],
                "label": pin.get("label") or index[slug]["title"],
                "icon": pin.get("icon") or index[slug].get("icon") or "i-layers",
                "line_points": " ".join(f"{x:g},{y:g}" for x, y in pin["line"]),
            })
    return pins
