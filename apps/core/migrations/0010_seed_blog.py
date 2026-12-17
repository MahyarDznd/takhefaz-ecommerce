# Seed the blog with four starter articles, their categories, tags and FAQs.
# Images are copied from static/img/ into MEDIA_ROOT/article/photos/ so the admin can replace them.

import shutil
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import migrations
from django.utils import timezone

CATEGORIES = [
    {"name": "راهنمای انتخاب", "slug": "buying-guide"},
    {"name": "درب و درب ویلایی", "slug": "doors"},
    {"name": "نکات اجرا و نصب", "slug": "installation"},
]

TAGS = [
    {"name": "شاخ گوزنی", "slug": "antler"},
    {"name": "حفاظ روی دیوار", "slug": "wall-guard"},
    {"name": "امنیت", "slug": "security"},
    {"name": "درب آکاردئونی", "slug": "accordion-door"},
    {"name": "پارکینگ", "slug": "parking"},
    {"name": "درب ویلایی", "slug": "villa-door"},
    {"name": "CNC", "slug": "cnc"},
    {"name": "فرفورژه", "slug": "wrought-iron"},
    {"name": "حفاظ پنجره", "slug": "window-guard"},
    {"name": "اندازه‌گیری", "slug": "measurement"},
]

ARTICLES = [
    {
        "slug": "wall-guard-buying-guide",
        "title": "راهنمای انتخاب حفاظ روی دیوار؛ شاخ گوزنی یا میلگرد؟",
        "category": "buying-guide",
        "tags": ["antler", "wall-guard", "security"],
        "reading_time": "6",
        "status": "top",
        "art_type": "guide",
        "folder": "seedwall001",
        "banner_static": "img/products/antler-waterfall.webp",
        "image_static": "img/categories/wall-guard.webp",
        "view": 142,
        "days_ago": 3,
        "summary": "تفاوت طرح‌های آبشاری، بوته‌ای، لیلیوم و لاله‌ای و اینکه کدام برای دیوار حیاط شما مناسب‌تر است.",
        "short_description": "مقایسه طرح‌های رایج شاخ گوزنی و نکات انتخاب جنس، رنگ و نگهداری حفاظ روی دیوار.",
        "content": (
            "<p>انتخاب حفاظ مناسب برای بالای دیوار، هم به امنیت خانه کمک می‌کند و هم نمای ساختمان را کامل می‌کند. "
            "در این راهنما چند طرح رایج شاخ گوزنی را با هم مقایسه می‌کنیم تا راحت‌تر تصمیم بگیرید.</p>"
            "<h2>شاخ گوزنی چه فرقی با میلگرد ساده دارد؟</h2>"
            "<p>میلگرد ساده فقط یک مانع فیزیکی است؛ اما شاخ گوزنی با خم‌های حساب‌شده، هم عبور از دیوار را سخت می‌کند "
            "و هم خطوط نما را زیباتر نشان می‌دهد. اگر دیوار شما نمای آجری یا سنگی دارد، طرح‌های باز مثل بوته‌ای و "
            "آبشاری نتیجه بهتری می‌دهند.</p>"
            "<blockquote>قبل از سفارش، ارتفاع دیوار و طول کل آن را اندازه بگیرید؛ قیمت نهایی بر اساس متر طول محاسبه می‌شود.</blockquote>"
            "<h2>مقایسه طرح‌های آبشاری، بوته‌ای، لیلیوم و لاله‌ای</h2>"
            "<ul>"
            "<li><strong>آبشاری:</strong> خطوط پله‌ای و منظم؛ مناسب نمای مدرن و دیوارهای بلند.</li>"
            "<li><strong>بوته‌ای:</strong> شاخه‌های باز از یک نقطه؛ هماهنگ با نمای کلاسیک و آجری.</li>"
            "<li><strong>لیلیوم:</strong> گلبرگ‌های باز و تزئینی؛ مناسب ورودی ویلا و دیوارهایی که از نزدیک دیده می‌شوند.</li>"
            "<li><strong>لاله‌ای:</strong> فرم جمع‌وجور و آرام؛ انتخاب خوب برای باغ و ویلای کلاسیک.</li>"
            "</ul>"
            "<h2>جنس، رنگ و نگهداری</h2>"
            "<p>فولاد ST37 با رنگ کوره‌ای پودری، ترکیب رایج و بادوامی است. رنگ کوره‌ای در برابر آفتاب و باران مقاوم است "
            "و با یک دستمال نمدار تمیز می‌شود. از مواد ساینده و تینر استفاده نکنید تا پوشش سطح آسیب نبیند.</p>"
            "<p>اگر بین چند طرح شک دارید، عکسی از نمای دیوار خود برای ما بفرستید تا کارشناس ما طرح مناسب را پیشنهاد دهد.</p>"
        ),
        "faqs": [
            ("قیمت حفاظ شاخ گوزنی چطور محاسبه می‌شود؟", "بر اساس متر طول و ارتفاع دیوار؛ پس از اندازه‌گیری، قیمت دقیق اعلام می‌شود."),
            ("چه رنگی برای نمای آجری مناسب‌تر است؟", "مشکی مات با نمای آجری و سنگی هماهنگ است؛ رنگ سفید و طوسی برای نمای مدرن پیشنهاد می‌شود."),
        ],
    },
    {
        "slug": "accordion-door-vs-shutter",
        "title": "درب آکاردئونی یا کرکره؟ کدام برای پارکینگ بهتر است",
        "category": "doors",
        "tags": ["accordion-door", "parking", "security"],
        "reading_time": "5",
        "status": "trending",
        "art_type": "article",
        "folder": "seedaccord01",
        "banner_static": "img/categories/accordion-door.webp",
        "image_static": "img/categories/accordion-door.webp",
        "view": 96,
        "days_ago": 10,
        "summary": "مقایسه فضای مورد نیاز، امنیت و هزینه نگهداری دو گزینه رایج برای ورودی پارکینگ.",
        "short_description": "کدام درب برای پارکینگ باریک و کم‌عرض بهتر است؟ مقایسه آکاردئونی و کرکره از نظر فضا، امنیت و هزینه.",
        "content": (
            "<p>برای ورودی پارکینگ دو گزینه رایج وجود دارد: درب آکاردئونی تاشو و کرکره برقی. هر دو فضای کمی می‌گیرند، "
            "اما از نظر فضای بازشو، امنیت و هزینه نگهداری تفاوت دارند.</p>"
            "<h2>فضای بازشو و محل نصب</h2>"
            "<p>درب آکاردئونی به جای چرخش، لنگه‌ها را روی هم تا می‌کند و کنار می‌رود؛ به همین دلیل برای پارکینگ‌های باریک "
            "و کوچه‌های کم‌عرض مناسب‌تر است. کرکره به فضای بالای دهانه نیاز دارد و در ارتفاع کم دردسر بیشتری دارد.</p>"
            "<h2>امنیت و دوام</h2>"
            "<p>در آکاردئونی، پروفیل و ورق فولادی ضخیم‌تر به کار می‌رود و قفل مرکزی و کلون امنیت خوبی ایجاد می‌کند. "
            "کرکره سبک‌تر است و در برابر ضربه مقاومت کمتری دارد؛ برای مغازه و انبار گزینه اقتصادی‌تری است.</p>"
            "<ul>"
            "<li>ریل بالا و پایین درب آکاردئونی باید کاملاً تراز نصب شود.</li>"
            "<li>غلطک‌ها را هر چند ماه روغن‌کاری کنید.</li>"
            "<li>در صورت نیاز، موتور برقی را از ابتدا در طراحی در نظر بگیرید.</li>"
            "</ul>"
            "<h2>هزینه و نگهداری</h2>"
            "<p>هزینه درب آکاردئونی بر اساس عرض دهانه و تعداد لنگه‌ها محاسبه می‌شود. نگهداری آن ساده است: ریل را از گرد و "
            "خاک و برگ پاک کنید و سالی یک بار اتصالات را بازدید کنید. اگر پارکینگ شما دهانه‌ای باریک دارد و امنیت اولویت "
            "اول است، آکاردئونی انتخاب منطقی‌تری است.</p>"
        ),
        "faqs": [
            ("درب آکاردئونی موتور برقی دارد؟", "بله، در صورت سفارش موتور برقی اضافه می‌شود؛ بهتر است از ابتدا در طراحی در نظر گرفته شود."),
        ],
    },
    {
        "slug": "villa-door-cnc-vs-wrought",
        "title": "تفاوت درب ویلایی CNC، فرفورژه و ساده چیست؟",
        "category": "doors",
        "tags": ["villa-door", "cnc", "wrought-iron"],
        "reading_time": "7",
        "status": "best",
        "art_type": "guide",
        "folder": "seedvilla001",
        "banner_static": "img/products/door-cnc.webp",
        "image_static": "img/categories/villa-door.webp",
        "view": 81,
        "days_ago": 17,
        "summary": "سه سبک رایج درب حیاط را از نظر ظاهر، استحکام و تناسب با نمای ساختمان بررسی می‌کنیم.",
        "short_description": "CNC، فرفورژه یا ساده؟ راهنمای انتخاب درب ویلایی بر اساس نمای ساختمان و بودجه.",
        "content": (
            "<p>درب ویلایی اولین بخشی از نماست که مهمان و عابر می‌بیند. CNC، فرفورژه و ساده سه سبک اصلی درب حیاط هستند "
            "که هر کدام برای نما و سلیقه‌ای متفاوت ساخته می‌شوند.</p>"
            "<h2>درب ویلایی CNC</h2>"
            "<p>در این سبک، طرح‌های هندسی با دستگاه برش CNC روی ورق اجرا می‌شود. خطوط دقیق و تکرارشدنی است و برای ویلاها "
            "و ساختمان‌های مدرن که ورودی شاخص می‌خواهند انتخاب اول است.</p>"
            "<h2>درب ویلایی فرفورژه</h2>"
            "<p>نقش‌های دست‌ساز و برجسته فرفورژه به درب حالت کلاسیک می‌دهد. این سبک با نمای آجری و ساختمان‌های سنتی "
            "هماهنگ است و اگر با رنگ کوره‌ای مشکی مات اجرا شود، جلوه‌ای باشکوه دارد.</p>"
            "<h2>درب ویلایی ساده</h2>"
            "<p>خطوط کم و مینیمال، وزن سبک‌تر و هزینه کمتر از مزیت‌های درب ساده است. برای خانه‌هایی با نمای سفید، بتنی یا "
            "مینیمال، درب ساده انتخابی آرام و امروزی است.</p>"
            "<h2>کدام را انتخاب کنیم؟</h2>"
            "<ul>"
            "<li>نمای مدرن و ورودی بزرگ: CNC</li>"
            "<li>نمای کلاسیک و آجری: فرفورژه</li>"
            "<li>بودجه محدودتر یا نمای مینیمال: ساده</li>"
            "</ul>"
            "<p>در هر سه سبک، ضخامت ورق، کیفیت جوش و رنگ کوره‌ای تعیین‌کننده عمر درب است. پیش از سفارش، عرض و ارتفاع دهانه "
            "را با دقت اندازه‌گیری کنید.</p>"
        ),
        "faqs": [
            ("کدام درب ویلایی از همه مقاوم‌تر است؟", "مقاومت اصلی به ضخامت ورق و کیفیت جوش بستگی دارد؛ هر سه سبک با فولاد ST37 و رنگ کوره‌ای ساخته می‌شوند."),
        ],
    },
    {
        "slug": "window-guard-measurement",
        "title": "اندازه‌گیری درست حفاظ پنجره؛ چند نکته که باید بدانید",
        "category": "installation",
        "tags": ["window-guard", "measurement"],
        "reading_time": "4",
        "status": "normal",
        "art_type": "article",
        "folder": "seedwindow01",
        "banner_static": "img/products/window-wrought.webp",
        "image_static": "img/categories/window-guard.webp",
        "view": 63,
        "days_ago": 24,
        "summary": "قبل از سفارش حفاظ پنجره، این نکات اندازه‌گیری را رعایت کنید تا نصب بدون مشکل انجام شود.",
        "short_description": "راهنمای گام‌به‌گام اندازه‌گیری پنجره برای سفارش حفاظ؛ از ابزار لازم تا نکات نصب و بازشو.",
        "content": (
            "<p>اندازه‌گیری دقیق پنجره، مهم‌ترین قدم پیش از سفارش حفاظ است. اگر ابعاد اشتباه باشد، حفاظ یا به پنجره نمی‌خورد "
            "یا باز و بسته شدن آن سخت می‌شود.</p>"
            "<h2>ابزار لازم</h2>"
            "<p>یک متر نواری فلزی، دفتر و خودکار کافی است. اندازه‌ها را بر حسب سانتی‌متر و به صورت «عرض × ارتفاع» یادداشت "
            "کنید و برای هر پنجره یک شماره بگذارید.</p>"
            "<h2>اندازه‌گیری عرض و ارتفاع</h2>"
            "<ul>"
            "<li>عرض را در بالا، میانه و پایین پنجره اندازه بگیرید و کوچک‌ترین عدد را ثبت کنید.</li>"
            "<li>ارتفاع را در دو طرف پنجره اندازه بگیرید و کوچک‌ترین عدد را انتخاب کنید.</li>"
            "<li>اگر پنجره بازشو دارد، جهت باز شدن و فضای مورد نیاز آن را در نظر بگیرید.</li>"
            "</ul>"
            "<h2>نکات نصب و بازشو</h2>"
            "<p>برای خروج اضطراری یا دسترسی به شیشه، می‌توان یک لنگه را بازشو و قفل‌دار ساخت. محل پیچ‌ها روی دیوار یا "
            "چهارچوب باید سالم و بدون ترک باشد. اگر پنجره شما بزرگ است، حفاظ را به چند لنگه تقسیم کنید تا هم سبک‌تر باشد و "
            "هم نصب راحت‌تری داشته باشد.</p>"
            "<blockquote>عکس پنجره همراه با اندازه‌ها را برای ما بفرستید تا پیش از ساخت، دوباره بررسی کنیم.</blockquote>"
        ),
        "faqs": [
            ("برای پنجره‌های بزرگ چند لنگه لازم است؟", "عرض پنجره را تقسیم کنید تا عرض هر لنگه از حدود ۸۰ سانتی‌متر بیشتر نشود؛ کارشناس ما تعداد دقیق را پیشنهاد می‌دهد."),
        ],
    },
]


def copy_static(static_path, folder, filename):
    source = Path(settings.BASE_DIR) / "static" / static_path
    target_dir = Path(settings.MEDIA_ROOT) / "article" / "photos" / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / filename
    if source.exists() and not target.exists():
        shutil.copyfile(source, target)
    return f"article/photos/{folder}/{filename}"


def seed_blog(apps, schema_editor):
    User = apps.get_model("auth", "User")
    BlogCategory = apps.get_model("core", "BlogCategory")
    Tag = apps.get_model("core", "Tag")
    Article = apps.get_model("core", "Article")
    ArticleFAQ = apps.get_model("core", "ArticleFAQ")

    author, _ = User.objects.get_or_create(
        username="takhefaz_editor",
        defaults={
            "password": "!seed-unusable",
            "first_name": "تیم",
            "last_name": "تحریریه تک‌حفاظ",
            "is_active": True,
            "is_staff": False,
            "is_superuser": False,
        },
    )

    categories = {}
    for row in CATEGORIES:
        category, _ = BlogCategory.objects.get_or_create(
            slug=row["slug"], defaults={"name": row["name"], "is_active": True}
        )
        categories[row["slug"]] = category

    tags = {}
    for row in TAGS:
        tag, _ = Tag.objects.get_or_create(slug=row["slug"], defaults={"name": row["name"]})
        tags[row["slug"]] = tag

    now = timezone.now()
    for row in ARTICLES:
        if Article.objects.filter(slug=row["slug"]).exists():
            continue
        folder = row["folder"]
        banner_name = "banner" + Path(row["banner_static"]).suffix
        image_name = "card" + Path(row["image_static"]).suffix
        banner = copy_static(row["banner_static"], folder, banner_name)
        image = copy_static(row["image_static"], folder, image_name)
        article = Article.objects.create(
            title=row["title"],
            slug=row["slug"],
            author=author,
            reading_time=row["reading_time"],
            summary=row["summary"],
            content=row["content"],
            short_description=row["short_description"],
            image_folder=folder,
            art_banner=banner,
            image=image,
            image_alt=row["title"],
            published_at=now - timedelta(days=row["days_ago"]),
            is_published=True,
            view=row["view"],
            status=row["status"],
            art_type=row["art_type"],
            meta_title=row["title"][:150],
            meta_description=row["summary"][:300],
        )
        article.categories.add(categories[row["category"]])
        for tag_slug in row["tags"]:
            article.tags.add(tags[tag_slug])
        for order, (question, answer) in enumerate(row.get("faqs", [])):
            ArticleFAQ.objects.create(
                article=article, question=question, answer=answer, order=order
            )


def unseed_blog(apps, schema_editor):
    Article = apps.get_model("core", "Article")
    BlogCategory = apps.get_model("core", "BlogCategory")
    Tag = apps.get_model("core", "Tag")
    User = apps.get_model("auth", "User")
    Article.objects.filter(slug__in=[row["slug"] for row in ARTICLES]).delete()
    BlogCategory.objects.filter(slug__in=[row["slug"] for row in CATEGORIES]).delete()
    Tag.objects.filter(slug__in=[row["slug"] for row in TAGS]).delete()
    User.objects.filter(username="takhefaz_editor", articles__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_tag_article_articlefaq_blogcategory_and_more"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(seed_blog, unseed_blog),
    ]
