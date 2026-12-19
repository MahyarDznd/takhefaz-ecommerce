"""Create 5 demo projects so the projects page and the landing carousel are not empty.

    python manage.py seed_demo_projects          # create (safe to run twice)
    python manage.py seed_demo_projects --clear  # delete the demo projects again

Demo projects use the codes D-201 … D-205, so they never touch real projects and
can be removed with --clear (or by hand from the admin panel).
"""

import shutil
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.management.base import BaseCommand

from apps.core.models import HomePageSettings, Project

DEMO_PROJECTS = [
    {
        "code": "D-201",
        "title": "درب CNC و حفاظ دیوار ویلا",
        "category": "درب ویلایی",
        "client": "آقای احمدی",
        "year": "۱۴۰۴",
        "location": "مازندران – نوشهر",
        "image": "p1.webp",
        "highlights": "برش CNC با طرح اختصاصی\nرنگ کوره‌ای مشکی مات\nحفاظ دیوار هماهنگ با درب",
        "description": "برای ورودی این ویلا یک درب دولنگه CNC با طرح هندسی و حفاظ دیواری هماهنگ با آن طراحی و ساخته شد. کل مجموعه با رنگ کوره‌ای مشکی مات پوشش داده شد و نصب آن در یک روز کاری انجام گرفت.",
    },
    {
        "code": "D-202",
        "title": "حفاظ شاخ گوزنی آبشاری",
        "category": "حفاظ روی دیوار",
        "client": "آقای رضایی",
        "year": "۱۴۰۴",
        "location": "تهران – لواسان",
        "image": "p2.webp",
        "highlights": "مناسب بالای دیوار و نرده\nساخت بر اساس طول دیوار\nرنگ کوره‌ای مقاوم در برابر باران",
        "description": "تاج دیوار حیاط این ویلا با حفاظ شاخ گوزنی آبشاری پوشش داده شد. خطوط پله‌ای حفاظ با نمای مدرن ساختمان هماهنگ است و باز بودن طرح، دید حیاط را نمی‌گیرد.",
    },
    {
        "code": "D-203",
        "title": "درب فرفورژه دو لنگه",
        "category": "درب ویلایی",
        "client": "خانم موسوی",
        "year": "۱۴۰۳",
        "location": "گیلان – رشت",
        "image": "p3.webp",
        "highlights": "نقش‌های دست‌ساز فرفورژه\nدو لنگه با قفل و کلون\nرنگ کوره‌ای مشکی",
        "description": "درب ورودی این حیاط با نقش‌های دست‌ساز فرفورژه ساخته شد. دو لنگه درب با قفل امنیتی و کلون بسته می‌شود و رنگ کوره‌ای آن در برابر رطوبت و باران مقاوم است.",
    },
    {
        "code": "D-204",
        "title": "حفاظ پنجره و بالکن",
        "category": "حفاظ جلو پنجره",
        "client": "آقای کریمی",
        "year": "۱۴۰۳",
        "location": "مازندران – عباس‌آباد",
        "image": "p4.webp",
        "highlights": "میله‌بندی محکم برای پنجره و بالکن\nاندازه‌گیری دقیق هر لنگه\nطرح باز بدون بستن دید و نور",
        "description": "حفاظ پنجره‌های طبقه همکف و بالکن این ساختمان به صورت یکپارچه و هماهنگ با نمای آن ساخته و نصب شد. برای هر پنجره ابعاد جداگانه اندازه‌گیری شد تا حفاظ دقیقاً در چهارچوب بنشیند.",
    },
    {
        "code": "D-205",
        "title": "درب آکاردئونی پارکینگ",
        "category": "درب آکاردئونی",
        "client": "آقای نوری",
        "year": "۱۴۰۴",
        "location": "اصفهان – نجف‌آباد",
        "image": "p5.webp",
        "highlights": "کشویی تاشو، مناسب پارکینگ\nریل مقاوم و روان\nنصب بدون خرابی دیوار",
        "description": "ورودی پارکینگ این ساختمان با درب آکاردئونی کشویی تجهیز شد. درب هنگام باز شدن کاملاً جمع می‌شود و فضای ورود و خروج خودرو را آزاد می‌گذارد.",
    },
]


def _copy_image(name):
    """Copy static/img/projects/<name> into MEDIA_ROOT/projects/ and return the media path."""
    found = finders.find(f"img/projects/{name}")
    source = Path(found) if found else Path(settings.BASE_DIR) / "static" / "img" / "projects" / name
    target_dir = Path(settings.MEDIA_ROOT) / "projects"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"demo-{name}"
    if source.exists() and not target.exists():
        shutil.copyfile(source, target)
    return f"projects/demo-{name}"


class Command(BaseCommand):
    help = "Create 5 demo projects (codes D-201 … D-205), or remove them with --clear."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="delete the demo projects")

    def handle(self, *args, **options):
        codes = [item["code"] for item in DEMO_PROJECTS]

        if options["clear"]:
            deleted, _ = Project.objects.filter(code__in=codes).delete()
            self.stdout.write(self.style.SUCCESS(f"{deleted} demo project(s) deleted."))
            return

        created = []
        for order, item in enumerate(DEMO_PROJECTS, start=1):
            project, was_created = Project.objects.get_or_create(
                code=item["code"],
                defaults={
                    "title": item["title"],
                    "category": item["category"],
                    "client": item["client"],
                    "location": item["location"],
                    "year": item["year"],
                    "image": _copy_image(item["image"]),
                    "badge": "پروژه اجراشده",
                    "highlights": item["highlights"],
                    "description": item["description"],
                    "sort_order": 100 + order,
                    "is_active": True,
                },
            )
            if was_created:
                created.append(project)

        # The landing carousel shows only the projects picked in «مدیریت صفحه اصلی».
        home = HomePageSettings.objects.order_by("pk").first()
        if home is not None:
            home.projects.add(*Project.objects.filter(code__in=codes))

        self.stdout.write(self.style.SUCCESS(
            f"{len(created)} demo project(s) created; {len(DEMO_PROJECTS) - len(created)} already existed."
        ))
