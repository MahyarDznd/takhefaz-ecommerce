"""
Static product catalog used by the navbar, hero and (later) landing sections.

This is a temporary data source. When the backend phase starts, replace it with
models + a selector/service that returns the same dict shape, so templates
do not change.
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

# --- SAMPLE DATA (replace with real content / DB models later) --------------

# Best sellers. "sub" is a sub-category slug (or a top-level slug) used for the image and the link.
BEST_SELLERS = [
    {"title": "درب ویلایی CNC مدرن", "sub": "door-cnc", "category": "درب ویلایی", "hot": True,
     "points": ["طرح اختصاصی با برش CNC", "رنگ کوره‌ای مقاوم"]},
    {"title": "حفاظ شاخ گوزنی آبشاری", "sub": "antler-waterfall", "category": "حفاظ روی دیوار", "hot": True,
     "points": ["مناسب بالای دیوار و نرده", "ساخت بر اساس طول دیوار"]},
    {"title": "درب آکاردئونی پارکینگ", "sub": "accordion-door", "category": "درب آکاردئونی", "hot": True,
     "points": ["کشویی و تاشو، صرفه‌جویی در فضا", "مناسب ورودی و پارکینگ"]},
    {"title": "حفاظ پنجره فرفورژه", "sub": "window-wrought", "category": "حفاظ جلو پنجره", "hot": False,
     "points": ["طرح‌های فرفورژه کلاسیک", "امنیت و زیبایی هم‌زمان"]},
    {"title": "درب فرفورژه ویلایی", "sub": "door-wrought", "category": "درب ویلایی", "hot": False,
     "points": ["نقش‌های برجسته و دست‌ساز", "نمای ورودی شاخص"]},
    {"title": "حفاظ پنجره کشویی", "sub": "window-sliding", "category": "حفاظ جلو پنجره", "hot": False,
     "points": ["باز و بسته شدن آسان", "مناسب بالکن و پنجره‌های بزرگ"]},
]

# Installed projects carousel (placeholders: swap images/text for real projects).
PROJECTS = [
    {"id": "P-101", "title": "درب CNC و حفاظ دیوار ویلا", "client": "آقای احمدی", "year": "۱۴۰۴", "location": "مازندران – نوشهر", "image": "img/projects/p1.webp"},
    {"id": "P-102", "title": "حفاظ شاخ گوزنی آبشاری", "client": "آقای رضایی", "year": "۱۴۰۴", "location": "تهران – لواسان", "image": "img/projects/p2.webp"},
    {"id": "P-103", "title": "درب فرفورژه دو لنگه", "client": "خانم موسوی", "year": "۱۴۰۳", "location": "گیلان – رشت", "image": "img/projects/p3.webp"},
    {"id": "P-104", "title": "حفاظ پنجره و بالکن", "client": "آقای کریمی", "year": "۱۴۰۳", "location": "مازندران – عباس‌آباد", "image": "img/projects/p4.webp"},
    {"id": "P-105", "title": "درب آکاردئونی پارکینگ", "client": "آقای نوری", "year": "۱۴۰۴", "location": "اصفهان – نجف‌آباد", "image": "img/projects/p5.webp"},
    {"id": "P-106", "title": "درب ورودی ویلایی سفارشی", "client": "خانم صادقی", "year": "۱۴۰۴", "location": "البرز – کرج", "image": "img/projects/p6.webp"},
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

# Sample partners — set "logo" (e.g. "img/partners/arian.png") to show a real logo instead of the monogram.
PARTNERS = [
    {"name": "گروه ساختمانی آرین", "logo": ""},
    {"name": "آتلیه معماری نقش", "logo": ""},
    {"name": "شرکت عمران سازه", "logo": ""},
    {"name": "برج‌سازان شمال", "logo": ""},
    {"name": "طراحی داخلی پارس", "logo": ""},
    {"name": "مجتمع مسکونی الوند", "logo": ""},
    {"name": "گروه معماری رها", "logo": ""},
    {"name": "شرکت کاوش ساخت", "logo": ""},
]

# Sample posts — replace with a Post model later (url should point to the post page).
BLOG_POSTS = [
    {"title": "راهنمای انتخاب حفاظ روی دیوار؛ شاخ گوزنی یا میل‌گرد؟", "excerpt": "تفاوت طرح‌های آبشاری، بوته‌ای، لیلیوم و لاله‌ای و اینکه کدام برای دیوار حیاط شما مناسب‌تر است.", "category": "حفاظ روی دیوار", "date": "۱۴۰۵/۰۹/۱۸", "read": "۶ دقیقه", "image": "img/categories/wall-guard.webp", "url": "#blog"},
    {"title": "درب آکاردئونی یا کرکره؟ کدام برای پارکینگ بهتر است", "excerpt": "مقایسه فضای مورد نیاز، امنیت و هزینه نگهداری دو گزینه رایج برای ورودی پارکینگ.", "category": "درب آکاردئونی", "date": "۱۴۰۵/۰۹/۰۵", "read": "۵ دقیقه", "image": "img/categories/accordion-door.webp", "url": "#blog"},
    {"title": "تفاوت درب ویلایی CNC، فرفورژه و ساده چیست؟", "excerpt": "سه سبک رایج درب حیاط را از نظر ظاهر، استحکام و تناسب با نمای ساختمان بررسی می‌کنیم.", "category": "درب ویلایی", "date": "۱۴۰۵/۰۸/۲۲", "read": "۷ دقیقه", "image": "img/categories/villa-door.webp", "url": "#blog"},
    {"title": "اندازه‌گیری درست حفاظ پنجره؛ چند نکته که باید بدانید", "excerpt": "قبل از سفارش حفاظ پنجره، این نکات اندازه‌گیری را رعایت کنید تا نصب بدون مشکل انجام شود.", "category": "حفاظ جلو پنجره", "date": "۱۴۰۵/۰۸/۰۸", "read": "۴ دقیقه", "image": "img/categories/window-guard.webp", "url": "#blog"},
]


def categories_by_slug():
    return {c["slug"]: c for c in CATEGORIES}


def hero_hotspots():
    index = categories_by_slug()
    return [{**h, "category": index[h["slug"]]} for h in HERO_HOTSPOTS]


def product_options():
    """Flat list of product names (used by the consultation form suggestions)."""
    names = []
    for c in CATEGORIES:
        names.append(c["title"])
        names.extend(sub["title"] for sub in c["subs"])
    return names


def best_sellers():
    """Best sellers resolved with image + category link."""
    out = []
    flat = {}
    for c in CATEGORIES:
        flat[c["slug"]] = {"image": c["image"], "cat": c["slug"]}
        for sub in c["subs"]:
            flat[sub["slug"]] = {"image": sub["image"], "cat": c["slug"]}
    for item in BEST_SELLERS:
        ref = flat[item["sub"]]
        out.append({**item, "image": ref["image"], "cat_slug": ref["cat"]})
    return out
