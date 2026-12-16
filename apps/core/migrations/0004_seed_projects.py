import shutil
from pathlib import Path

from django.conf import settings
from django.db import migrations

# The six sample projects that used to live in catalog.PROJECTS. Images are copied
# from static/img/projects/ into MEDIA_ROOT/projects/ so the admin can replace them.
SEED_PROJECTS = [
    {
        "code": "P-101",
        "title": "درب CNC و حفاظ دیوار ویلا",
        "category": "درب ویلایی",
        "client": "آقای احمدی",
        "year": "۱۴۰۴",
        "location": "مازندران – نوشهر",
        "image": "p1.webp",
        "badge": "پروژه اجراشده",
        "highlights": "برش CNC با طرح اختصاصی\nرنگ کوره‌ای مشکی مات\nحفاظ دیوار هماهنگ با درب",
        "description": "برای ورودی این ویلا یک درب دولنگه CNC با طرح هندسی و حفاظ دیواری هماهنگ با آن طراحی و ساخته شد. کل مجموعه با رنگ کوره‌ای مشکی مات پوشش داده شد و نصب آن در یک روز کاری انجام گرفت.",
        "sort_order": 1,
    },
    {
        "code": "P-102",
        "title": "حفاظ شاخ گوزنی آبشاری",
        "category": "حفاظ روی دیوار",
        "client": "آقای رضایی",
        "year": "۱۴۰۴",
        "location": "تهران – لواسان",
        "image": "p2.webp",
        "badge": "پروژه اجراشده",
        "highlights": "مناسب بالای دیوار و نرده\nساخت بر اساس طول دیوار\nرنگ کوره‌ای مقاوم در برابر باران",
        "description": "تاج دیوار حیاط این ویلا با حفاظ شاخ گوزنی آبشاری پوشش داده شد. خطوط پله‌ای حفاظ با نمای مدرن ساختمان هماهنگ است و باز بودن طرح، دید حیاط را نمی‌گیرد.",
        "sort_order": 2,
    },
    {
        "code": "P-103",
        "title": "درب فرفورژه دو لنگه",
        "category": "درب ویلایی",
        "client": "خانم موسوی",
        "year": "۱۴۰۳",
        "location": "گیلان – رشت",
        "image": "p3.webp",
        "badge": "پروژه اجراشده",
        "highlights": "نقش‌های دست‌ساز فرفورژه\nدو لنگه با قفل و کلون\nرنگ کوره‌ای مشکی",
        "description": "درب ورودی این حیاط با نقش‌های دست‌ساز فرفورژه ساخته شد. دو لنگه درب با قفل امنیتی و کلون بسته می‌شود و رنگ کوره‌ای آن در برابر رطوبت و باران شمال مقاوم است.",
        "sort_order": 3,
    },
    {
        "code": "P-104",
        "title": "حفاظ پنجره و بالکن",
        "category": "حفاظ جلو پنجره",
        "client": "آقای کریمی",
        "year": "۱۴۰۳",
        "location": "مازندران – عباس‌آباد",
        "image": "p4.webp",
        "badge": "پروژه اجراشده",
        "highlights": "میله‌بندی محکم برای پنجره و بالکن\nاندازه‌گیری دقیق هر لنگه\nطرح باز بدون بستن دید و نور",
        "description": "حفاظ پنجره‌های طبقه همکف و بالکن این ساختمان به صورت یکپارچه و هماهنگ با نمای آن ساخته و نصب شد. برای هر پنجره ابعاد جداگانه اندازه‌گیری شد تا حفاظ دقیقاً در چهارچوب بنشیند.",
        "sort_order": 4,
    },
    {
        "code": "P-105",
        "title": "درب آکاردئونی پارکینگ",
        "category": "درب آکاردئونی",
        "client": "آقای نوری",
        "year": "۱۴۰۴",
        "location": "اصفهان – نجف‌آباد",
        "image": "p5.webp",
        "badge": "پروژه اجراشده",
        "highlights": "بازشوی تاشو با کمترین فضا\nریل و غلطک روان\nاندازه سفارشی برای دهانه پارکینگ",
        "description": "این پارکینگ فضای کمی برای باز شدن درب داشت؛ به همین دلیل درب آکاردئونی با لنگه‌های باریک برای آن انتخاب شد. لنگه‌ها روی ریل جمع می‌شوند و راه عبور خودرو و پیاده را باز می‌گذارند.",
        "sort_order": 5,
    },
    {
        "code": "P-106",
        "title": "درب ورودی ویلایی سفارشی",
        "category": "درب ویلایی",
        "client": "خانم صادقی",
        "year": "۱۴۰۴",
        "location": "البرز – کرج",
        "image": "p6.webp",
        "badge": "پروژه اجراشده",
        "highlights": "طرح اختصاصی هماهنگ با نما\nورق ضخیم با رنگ کوره‌ای\nنصب با پایه فلزی محکم",
        "description": "برای این ویلای نوساز، درب ورودی با طرحی ساده و مدرن و کاملاً سفارشی ساخته شد. رنگ درب با پنجره‌ها و نمای ساختمان هماهنگ است و کل کار از اندازه‌گیری تا نصب کمتر از دو هفته طول کشید.",
        "sort_order": 6,
    },
]


def seed_projects(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    media_projects = Path(settings.MEDIA_ROOT) / "projects"
    static_projects = Path(settings.BASE_DIR) / "static" / "img" / "projects"
    media_projects.mkdir(parents=True, exist_ok=True)

    for item in SEED_PROJECTS:
        if Project.objects.filter(code=item["code"]).exists():
            continue
        source = static_projects / item["image"]
        target = media_projects / item["image"]
        if source.exists() and not target.exists():
            shutil.copyfile(source, target)
        Project.objects.create(
            title=item["title"],
            category=item["category"],
            client=item["client"],
            location=item["location"],
            year=item["year"],
            code=item["code"],
            image=f"projects/{item['image']}",
            badge=item["badge"],
            highlights=item["highlights"],
            description=item["description"],
            sort_order=item["sort_order"],
            is_active=True,
        )


def unseed_projects(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    Project.objects.filter(code__in=[item["code"] for item in SEED_PROJECTS]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0003_project"),
    ]

    operations = [
        migrations.RunPython(seed_projects, unseed_projects),
    ]
