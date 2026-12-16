"""
Product data for the products page and the product detail page.

The catalog lives in code (same source as the navbar and home page), so there is
one place to change a product. The selector functions below are the only things
a database version has to replace; the views and templates stay as they are.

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

# category slug, sub-category slug, product name, design style, image, product slug
_PRODUCT_DATA = [
    ("wall-guard", "antler-waterfall", "شاخ گوزنی آبشاری", "سبک مدرن، آبشاری", "img/products/antler-waterfall.webp", "antler-waterfall"),
    ("wall-guard", "antler-bush", "شاخ گوزنی بوته‌ای", "سبک کلاسیک، بوته", "img/products/antler-bush.webp", "antler-bush"),
    ("wall-guard", "antler-lily", "شاخ گوزنی لیلیوم", "سبک مدرن، لیلیوم", "img/products/antler-lily.webp", "antler-lily"),
    ("wall-guard", "antler-tulip", "شاخ گوزنی لاله‌ای", "سبک ویلایی، لاله", "img/products/antler-tulip.webp", "antler-tulip"),
    ("accordion-door", "", "درب آکاردئونی پارکینگ", "سبک مدرن، تاشو", "img/categories/accordion-door.webp", "accordion-parking"),
    ("window-guard", "window-wrought", "حفاظ پنجره فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/window-wrought.webp", "window-wrought"),
    ("window-guard", "window-sliding", "حفاظ پنجره کشویی", "سبک مدرن، کشویی", "img/products/window-sliding.webp", "window-sliding"),
    ("window-guard", "window-classic", "حفاظ پنجره کلاسیک", "سبک کلاسیک، ساده", "img/products/window-classic.webp", "window-classic"),
    ("villa-door", "door-cnc", "درب ویلایی CNC", "سبک مدرن، CNC", "img/products/door-cnc.webp", "door-cnc"),
    ("villa-door", "door-wrought", "درب ویلایی فرفورژه", "سبک کلاسیک، فرفورژه", "img/products/door-wrought.webp", "door-wrought"),
    ("villa-door", "door-plain", "درب ویلایی ساده", "سبک مدرن، مینیمال", "img/products/door-plain.webp", "door-plain"),
]

_SUB_TITLES = {
    sub["slug"]: sub["title"] for category in CATEGORIES for sub in category["subs"]
}

# Shared text for every product of one category: usage, design, features, specs.
_CATEGORY_DETAIL = {
    "wall-guard": {
        "usage": "ساختمانی — ویلایی",
        "design": "مدرن — کلاسیک",
        "usage_text": "بالای دیوار حیاط، نرده، بالکن و ورودی مجتمع. روی دیوار آجری، بتنی و فلزی نصب می‌شود.",
        "design_text": "خطوط خم‌شده و تکرار منظم، حفاظ را به بخشی از نما تبدیل می‌کند. طرح آبشاری با نمای مدرن و طرح بوته‌ای با نمای کلاسیک هماهنگ‌تر است.",
        "features": [
            {"icon": "i-shield", "title": "امنیت واقعی", "text": "میله فولادی ST37 با خم سرد؛ بالا رفتن از دیوار را سخت می‌کند."},
            {"icon": "i-ruler", "title": "ساخت سفارشی", "text": "طول و ارتفاع دقیقاً بر اساس دیوار شما ساخته می‌شود."},
            {"icon": "i-layers", "title": "چهار طرح آماده", "text": "آبشاری، بوته‌ای، لیلیوم و لاله‌ای؛ انتخاب با شما."},
            {"icon": "i-check-circle", "title": "رنگ کوره‌ای", "text": "پوشش پودری مقاوم در برابر آفتاب، باران و زنگ."},
        ],
        "description": [
            {"title": "این حفاظ چه می‌کند؟", "text": "شاخ گوزنی روی تاج دیوار نصب می‌شود و ارتفاع دیوار را بدون بستن دید بالا می‌برد. خطوط باز آن جلوی نور و هوا را نمی‌گیرد، اما عبور از دیوار را برای فرد ناخوانده سخت می‌کند."},
            {"title": "ساخت و نصب", "text": "پس از اندازه‌گیری، هر قطعه در کارگاه خم و جوش می‌شود. رنگ‌آمیزی کوره‌ای پیش از ارسال انجام می‌شود. نصب با پیچ و مهره یا جوش در محل انجام می‌گیرد و معمولاً یک روز کاری زمان می‌برد."},
            {"title": "نگهداری", "text": "برای تمیز کردن، گرد و خاک را با آب و دستمال نرم بردارید. از مواد ساینده و تینر استفاده نکنید. اگر خط و خش عمیق دیدید، همان نقطه را با رنگ هم‌رنگ بپوشانید."},
        ],
        "specs": [
            {"label": "جنس", "value": "فولاد ST37"},
            {"label": "پوشش", "value": "رنگ کوره‌ای (پودری)"},
            {"label": "ارتفاع", "value": "۴۰ تا ۹۰ سانتی‌متر"},
            {"label": "طول", "value": "سفارشی، بر اساس دیوار"},
            {"label": "روش نصب", "value": "پیچ و مهره یا جوش"},
            {"label": "گارانتی رنگ", "value": "۵ سال"},
        ],
        "suitable": ["بالای دیوار حیاط", "نرده و بالکن", "ورودی مجتمع", "باغ و ویلا"],
    },
    "accordion-door": {
        "usage": "پارکینگ — ورودی",
        "design": "مدرن — مینیمال",
        "usage_text": "پارکینگ خانه و ویلا، ورودی مغازه و انبار. جایی که فضای باز شدن درب کم است، بهترین گزینه است.",
        "design_text": "لنگه‌های باریک و خطوط ساده، درب را سبک و جمع‌وجور نشان می‌دهد. رنگ تیره یا هم‌رنگ نما انتخاب می‌شود تا درب با ساختمان یکی شود.",
        "features": [
            {"icon": "i-accordion", "title": "بازشوی تاشو", "text": "لنگه‌ها روی هم تا می‌شوند و فضای کمی می‌گیرند."},
            {"icon": "i-shield", "title": "قفل و کلون", "text": "قفل مرکزی و کلون برای بستن کامل درب."},
            {"icon": "i-wrench", "title": "ریل روان", "text": "ریل بالا و پایین با غلطک مقاوم؛ باز و بسته شدن آسان."},
            {"icon": "i-ruler", "title": "اندازه سفارشی", "text": "عرض دهانه و ارتفاع پارکینگ شما اندازه‌گیری می‌شود."},
        ],
        "description": [
            {"title": "چرا آکاردئونی؟", "text": "درب آکاردئونی به جای چرخش، تا می‌شود. پس نه فضای داخل پارکینگ را می‌گیرد و نه فضای کوچه را. برای پارکینگ‌های باریک انتخاب اول است."},
            {"title": "ساخت و نصب", "text": "پروفیل و ورق فولادی بر اساس عرض دهانه برش می‌خورد. ریل بالا و پایین با تراز نصب می‌شود تا لنگه‌ها بدون گیر کردن حرکت کنند. در صورت نیاز، موتور برقی هم اضافه می‌شود."},
            {"title": "نگهداری", "text": "ریل را هر چند ماه از شن و برگ پاک کنید و غلطک‌ها را روغن‌کاری کنید. با این کار درب سال‌ها نرم باز و بسته می‌شود."},
        ],
        "specs": [
            {"label": "جنس", "value": "فولاد و پروفیل"},
            {"label": "عرض هر لنگه", "value": "۳۰ تا ۵۰ سانتی‌متر"},
            {"label": "ارتفاع", "value": "تا ۲۲۰ سانتی‌متر"},
            {"label": "حرکت", "value": "ریلی، تاشو"},
            {"label": "موتور برقی", "value": "اختیاری"},
            {"label": "پوشش", "value": "رنگ کوره‌ای"},
        ],
        "suitable": ["پارکینگ خانه", "ورودی ویلا", "مغازه و انبار", "دهانه‌های باریک"],
    },
    "window-guard": {
        "usage": "ساختمانی — مسکونی",
        "design": "کلاسیک — مدرن",
        "usage_text": "پنجره طبقه همکف، بالکن، پاسیو و نورگیر. برای پنجره‌های بزرگ به صورت چند لنگه ساخته می‌شود.",
        "design_text": "طرح فرفورژه برای نمای کلاسیک و طرح کشویی و ساده برای نمای مدرن مناسب است. رنگ مشکی مات بیشترین کاربرد را دارد و با پنجره‌های سفید و تیره هر دو می‌نشیند.",
        "features": [
            {"icon": "i-window", "title": "امنیت پنجره", "text": "میله‌بندی محکم که باز شدن پنجره از بیرون را ناممکن می‌کند."},
            {"icon": "i-ruler", "title": "اندازه دقیق", "text": "هر لنگه برای همان پنجره ساخته می‌شود."},
            {"icon": "i-layers", "title": "سه سبک", "text": "فرفورژه، کشویی و کلاسیک؛ هماهنگ با نمای ساختمان."},
            {"icon": "i-check-circle", "title": "پوشش مقاوم", "text": "رنگ کوره‌ای که در برابر باران و آفتاب رنگ نمی‌دهد."},
        ],
        "description": [
            {"title": "این حفاظ چه می‌کند؟", "text": "حفاظ پنجره لایه امنیتی دوم است؛ در کنار قفل پنجره، ورود از پنجره را سخت می‌کند. طرح باز آن جلوی نور و جریان هوا را نمی‌گیرد."},
            {"title": "ساخت و نصب", "text": "ابعاد هر پنجره جداگانه اندازه‌گیری می‌شود. حفاظ با پیچ و مهره در دیوار یا با بست در چهارچوب نصب می‌شود. برای خروج اضطراری می‌توان یک لنگه را قفل‌دار و بازشو ساخت."},
            {"title": "نگهداری", "text": "گرد و خاک را با آب و دستمال نرم پاک کنید. لولا و قفل لنگه بازشو را سالی یک بار روغن‌کاری کنید."},
        ],
        "specs": [
            {"label": "جنس", "value": "فولاد ST37"},
            {"label": "پوشش", "value": "رنگ کوره‌ای"},
            {"label": "ارتفاع", "value": "سفارشی، تا ۲۲۰ سانتی‌متر"},
            {"label": "تعداد لنگه", "value": "بر اساس عرض پنجره"},
            {"label": "روش نصب", "value": "پیچ و مهره در دیوار"},
            {"label": "گارانتی رنگ", "value": "۵ سال"},
        ],
        "suitable": ["پنجره طبقه همکف", "بالکن", "پاسیو و نورگیر", "پنجره بزرگ"],
    },
    "villa-door": {
        "usage": "ساختمانی — ویلایی",
        "design": "مدرن — مینیمال",
        "usage_text": "درب ورودی حیاط ویلا، مجتمع و ساختمان اداری. یک یا دو لنگه، با قفل و کلون.",
        "design_text": "طرح CNC با برش دقیق و خطوط هندسی برای نمای مدرن است. فرفورژه برای نمای کلاسیک و طرح ساده برای مینیمال انتخاب می‌شود.",
        "features": [
            {"icon": "i-door", "title": "نمای ورودی", "text": "اولین چیزی که مهمان می‌بیند؛ طرح آن با نما هماهنگ می‌شود."},
            {"icon": "i-shield", "title": "قفل و کلون", "text": "قفل امنیتی و کلون برای بستن دو لنگه."},
            {"icon": "i-ruler", "title": "ساخت سفارشی", "text": "عرض و ارتفاع دهانه ورودی اندازه‌گیری می‌شود."},
            {"icon": "i-check-circle", "title": "رنگ کوره‌ای", "text": "پوشش پودری که سال‌ها رنگ و جلای خود را نگه می‌دارد."},
        ],
        "description": [
            {"title": "انتخاب طرح", "text": "درب ویلایی بخش اصلی نمای ورودی است. طرح CNC خطوط هندسی و برش دقیق دارد، فرفورژه نقش‌های دست‌ساز و کلاسیک، و طرح ساده خطوط کم و مینیمال."},
            {"title": "ساخت و نصب", "text": "ورق و پروفیل بر اساس اندازه دهانه برش می‌خورد و جوشکاری می‌شود. رنگ کوره‌ای پیش از نصب اعمال می‌شود. نصب با پایه‌های فلزی در زمین یا دیوار انجام می‌گیرد."},
            {"title": "نگهداری", "text": "لولا و قفل را سالی یک بار روغن‌کاری کنید. برای تمیز کردن از آب و دستمال نرم استفاده کنید و از مواد ساینده پرهیز کنید."},
        ],
        "specs": [
            {"label": "جنس", "value": "فولاد ST37"},
            {"label": "ضخامت ورق", "value": "۱.۵ تا ۲ میلی‌متر"},
            {"label": "ارتفاع", "value": "۱۸۰ تا ۲۲۰ سانتی‌متر"},
            {"label": "عرض هر لنگه", "value": "تا ۱۲۰ سانتی‌متر"},
            {"label": "پوشش", "value": "رنگ کوره‌ای"},
            {"label": "قفل", "value": "قفل امنیتی و کلون"},
        ],
        "suitable": ["درب حیاط ویلا", "ورودی مجتمع", "ساختمان اداری", "حیاط خلوت"],
    },
}

# Text that only belongs to one product. Everything else comes from its category.
_PRODUCT_DETAIL = {
    "antler-waterfall": {
        "design": "مدرن — آبشاری",
        "summary": "شاخ گوزنی آبشاری با خم‌های پله‌ای؛ مناسب نمای مدرن و دیوارهای بلند.",
        "intro": "در این طرح میله‌ها پله‌پله کوتاه می‌شوند و مثل آبشار روی دیوار می‌ریزند. نتیجه، حفاظی سبک با خطوط منظم است که از فاصله دور هم دیده می‌شود.",
    },
    "antler-bush": {
        "design": "کلاسیک — بوته‌ای",
        "summary": "شاخ گوزنی بوته‌ای با شاخه‌های باز؛ مناسب نمای کلاسیک و دیوار آجری.",
        "intro": "شاخه‌ها از یک نقطه باز می‌شوند و شکل بوته می‌سازند. این طرح با دیوار آجری و نمای کلاسیک هماهنگ است و سایه‌های زیبایی روی دیوار می‌اندازد.",
    },
    "antler-lily": {
        "design": "مدرن — لیلیوم",
        "summary": "شاخ گوزنی لیلیوم با گلبرگ‌های باز؛ ترکیب امنیت و نمای تزئینی.",
        "intro": "گلبرگ‌های باز لیلیوم به حفاظ حالت تزئینی می‌دهند. برای ورودی ویلا و دیوارهایی که از نزدیک دیده می‌شوند انتخاب خوبی است.",
    },
    "antler-tulip": {
        "design": "ویلایی — لاله‌ای",
        "summary": "شاخ گوزنی لاله‌ای با فرم بسته و مرتب؛ مناسب باغ و ویلای کلاسیک.",
        "intro": "فرم لاله‌ای جمع‌تر و مرتب‌تر از طرح‌های باز است. برای دیوار باغ و ویلایی که نمای آرام می‌خواهد مناسب است.",
    },
    "accordion-parking": {
        "design": "مدرن — تاشو",
        "summary": "درب تاشو پارکینگ؛ فضای کم، بازشوی روان و امنیت بالا.",
        "intro": "لنگه‌های باریک روی ریل تا می‌شوند و کنار می‌روند. برای پارکینگ باریک و ورودی‌هایی که فضای چرخش درب ندارند ساخته شده است.",
    },
    "window-wrought": {
        "design": "کلاسیک — فرفورژه",
        "summary": "حفاظ پنجره فرفورژه با نقش‌های کلاسیک؛ امنیت و زیبایی هم‌زمان.",
        "intro": "نقش‌های فرفورژه دست‌ساز ساخته می‌شوند و به پنجره حالت سنتی می‌دهند. برای ساختمان‌های کلاسیک و بازسازی‌شده انتخاب اول است.",
    },
    "window-sliding": {
        "design": "مدرن — کشویی",
        "summary": "حفاظ پنجره کشویی با لنگه بازشو؛ مناسب بالکن و پنجره بزرگ.",
        "intro": "یک لنگه روی ریل باز می‌شود تا برای تمیز کردن شیشه و خروج اضطراری راه باز باشد. بقیه لنگه‌ها ثابت می‌مانند.",
    },
    "window-classic": {
        "design": "کلاسیک — ساده",
        "summary": "حفاظ پنجره کلاسیک با میله‌بندی ساده و منظم؛ اقتصادی و مقاوم.",
        "intro": "میله‌های عمودی منظم و کم‌هزینه‌ترین طرح حفاظ پنجره است. برای پنجره‌های کوچک و ساختمان‌های ساده مناسب است.",
    },
    "door-cnc": {
        "design": "مدرن — CNC",
        "summary": "درب ویلایی CNC با برش دقیق و خطوط هندسی؛ نمای مدرن و شاخص.",
        "intro": "برش CNC طرح‌های هندسی دقیق و تکرارشدنی می‌سازد. این درب برای نمای مدرن و ویلاهایی که ورودی شاخص می‌خواهند ساخته می‌شود.",
    },
    "door-wrought": {
        "design": "کلاسیک — فرفورژه",
        "summary": "درب ویلایی فرفورژه با نقش‌های برجسته و دست‌ساز؛ نمای کلاسیک.",
        "intro": "نقش‌های فرفورژه در کارگاه ساخته و جوش می‌شوند. نتیجه، دربی با جزئیات دست‌ساز است که با نمای آجری و سنتی هماهنگ می‌شود.",
    },
    "door-plain": {
        "design": "مدرن — مینیمال",
        "summary": "درب ویلایی ساده با خطوط کم و سطح صاف؛ مناسب نمای مینیمال.",
        "intro": "سطح صاف و خطوط کم، درب را آرام و مدرن نشان می‌دهد. برای ساختمان‌هایی که نمای ساده و بدون جزئیات دارند مناسب است.",
    },
}

# Base price (Toman) and unit for each product. The final price is confirmed after
# the on-site measurement; the cart and checkout use these values as the base.
_PRODUCT_PRICES = {
    "antler-waterfall": (980_000, "متر طول"),
    "antler-bush": (1_150_000, "متر طول"),
    "antler-lily": (1_250_000, "متر طول"),
    "antler-tulip": (1_050_000, "متر طول"),
    "accordion-parking": (2_900_000, "متر مربع"),
    "window-wrought": (2_400_000, "متر مربع"),
    "window-sliding": (2_100_000, "متر مربع"),
    "window-classic": (1_650_000, "متر مربع"),
    "door-cnc": (18_500_000, "عدد"),
    "door-wrought": (16_900_000, "عدد"),
    "door-plain": (13_800_000, "عدد"),
}

# After-sales services shown on every product page.
AFTER_SALES = [
    {
        "icon": "i-wrench",
        "title": "نصب و راه‌اندازی",
        "text": "تیم نصب در محل پروژه کار را تحویل می‌گیرد و تنظیم نهایی را انجام می‌دهد.",
    },
    {
        "icon": "i-shield",
        "title": "گارانتی رنگ و جوش",
        "text": "پنج سال گارانتی پوشش رنگ و سلامت جوش‌ها؛ تعمیر رایگان در دوره گارانتی.",
    },
    {
        "icon": "i-headset",
        "title": "پشتیبانی تلفنی",
        "text": "برای تنظیم، تعمیر یا سؤال فنی، کارشناس ما در ساعات کاری پاسخ می‌دهد.",
    },
    {
        "icon": "i-truck",
        "title": "ارسال به سراسر کشور",
        "text": "بسته‌بندی ایمن و ارسال با باربری به همه شهرها؛ پیگیری بار با ما.",
    },
]

PRODUCTS = []
_counts = {}
for _category, _sub, _title, _style, _image, _slug in _PRODUCT_DATA:
    _counts[_category] = _counts.get(_category, 0) + 1
    _detail = _CATEGORY_DETAIL[_category]
    _own = _PRODUCT_DETAIL[_slug]
    _price, _unit = _PRODUCT_PRICES[_slug]
    PRODUCTS.append(
        {
            "slug": _slug,
            "title": _title,
            "style": _style,
            "image": _image,
            "price": _price,
            "unit": _unit,
            "category": _category,
            "category_title": _CATEGORY_INDEX[_category]["title"],
            "category_description": _CATEGORY_INDEX[_category]["description"],
            "sub": _sub,
            "sub_title": _SUB_TITLES.get(_sub, ""),
            "icon": _CATEGORY_INDEX[_category]["icon"],
            "usage": _detail["usage"],
            "design": _own["design"],
            "usage_text": _detail["usage_text"],
            "design_text": _detail["design_text"],
            "summary": _own["summary"],
            "intro": _own["intro"],
            "features": _detail["features"],
            "description": _detail["description"],
            "specs": _detail["specs"],
            "suitable": _detail["suitable"],
        }
    )
del _counts

# Gallery: the product picture first, then other pictures of the same category.
for _product in PRODUCTS:
    _gallery = [_product["image"]]
    for _other in PRODUCTS:
        if _other["category"] == _product["category"] and _other["image"] not in _gallery:
            _gallery.append(_other["image"])
        if len(_gallery) == 4:
            break
    _product["gallery"] = _gallery
del _product, _other, _gallery

_PRODUCT_INDEX = {p["slug"]: p for p in PRODUCTS}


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


def get_product(slug):
    """One product by its slug, or None when the slug is unknown."""
    return _PRODUCT_INDEX.get((slug or "").strip().lower())


def related_products(product, limit=4):
    """Products of the same category first, then the rest of the catalog."""
    same = [
        p
        for p in PRODUCTS
        if p["category"] == product["category"] and p["slug"] != product["slug"]
    ]
    others = [
        p
        for p in PRODUCTS
        if p["category"] != product["category"] and p["slug"] != product["slug"]
    ]
    return (same + others)[:limit]
