"""
Static page content that is not managed in the database: category cards and
hero hotspots, site stats, perks and the consultation product shortlist.
Products, projects, companies and articles come from the database.
"""

CATEGORIES = [
    {
        "slug": "wall-guard",
        "title": "حفاظ روی دیوار",
        "short": "حفاظ دیوار",
        "icon": "i-wall",
        "image": "img/categories/wall-guard.webp",
        "caption": "دسته‌بندی حفاظ روی دیوار",
        "description": "شاخ گوزنی در چهار طرح برای بالای دیوار و نرده.",
        "subs": [
            {"slug": "antler-waterfall", "image": "img/products/antler-waterfall.webp", "title": "شاخ گوزنی آبشاری", "icon": "i-antler-waterfall"},
            {"slug": "antler-bush", "image": "img/products/antler-bush.webp", "title": "شاخ گوزنی بوته‌ای", "icon": "i-antler-bush"},
            {"slug": "antler-lily", "image": "img/products/antler-lily.webp", "title": "شاخ گوزنی لیلیوم", "icon": "i-antler-lily"},
            {"slug": "antler-tulip", "image": "img/products/antler-tulip.webp", "title": "شاخ گوزنی لاله‌ای", "icon": "i-antler-tulip"},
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
        "subs": [],
    },
    {
        "slug": "window-guard",
        "title": "حفاظ جلو پنجره",
        "short": "حفاظ پنجره",
        "icon": "i-window",
        "image": "img/categories/window-guard.webp",
        "caption": "دسته‌بندی حفاظ جلو پنجره",
        "description": "حفاظ امنیتی پنجره و بالکن در سه سبک.",
        "subs": [
            {"slug": "window-wrought", "image": "img/products/window-wrought.webp", "title": "فرفورژه", "icon": "i-window-wrought"},
            {"slug": "window-sliding", "image": "img/products/window-sliding.webp", "title": "کشویی", "icon": "i-window-sliding"},
            {"slug": "window-classic", "image": "img/products/window-classic.webp", "title": "کلاسیک", "icon": "i-window-classic"},
        ],
    },
    {
        "slug": "villa-door",
        "title": "درب ویلایی",
        "short": "درب ویلایی",
        "icon": "i-door",
        "image": "img/categories/villa-door.webp",
        "caption": "دسته‌بندی درب ویلایی",
        "description": "درب ورودی حیاط با طرح CNC، فرفورژه و ساده.",
        "subs": [
            {"slug": "door-cnc", "image": "img/products/door-cnc.webp", "title": "درب CNC", "icon": "i-door-cnc"},
            {"slug": "door-wrought", "image": "img/products/door-wrought.webp", "title": "درب فرفورژه", "icon": "i-door-wrought"},
            {"slug": "door-plain", "image": "img/products/door-plain.webp", "title": "درب ساده", "icon": "i-door-plain"},
        ],
    },
]

# Pin positions on the hero image, in percent of the image box (x from the left, y from the top).
# Each pin points to the category with the same slug. Tweak here, not in CSS.
#   side: "up" / "down"  -> where the label sits relative to the dot
#   gap:  distance between dot and label, in % of the image width (keeps labels off the products)
HERO_HOTSPOTS = [
    {"slug": "wall-guard", "x": 17.5, "y": 41.0, "side": "up", "gap": 9},
    {"slug": "window-guard", "x": 52.0, "y": 29.0, "side": "up", "gap": 11},
    {"slug": "accordion-door", "x": 30.5, "y": 64.0, "side": "down", "gap": 12},
    {"slug": "villa-door", "x": 79.5, "y": 64.5, "side": "down", "gap": 12},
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

def categories_by_slug():
    return {c["slug"]: c for c in CATEGORIES}


def hero_hotspots():
    index = categories_by_slug()
    return [{**h, "category": index[h["slug"]]} for h in HERO_HOTSPOTS]
