"""Import the old-site SEO export (JSON or CSV) into the new database."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core import legacy_seo


class Command(BaseCommand):
    help = (
        "ورود داده‌های سئوی سایت قدیم (نشانی‌ها، عنوان، توضیحات متا، کانونیکال، "
        "robots و og) از فایل JSON یا CSV به دیتابیس؛ به‌همراه محتوای صفحات ثابت. "
        "فیلدهای سئوی دسته‌بندی‌ها، محصولات، مقالات و صفحات در دیتابیس پر می‌شوند."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "file",
            nargs="?",
            default=str(Path(settings.BASE_DIR) / "data" / "old_site_seo.json"),
            help="مسیر فایل خروجی سئوی سایت قدیم (json یا csv). پیش‌فرض: data/old_site_seo.json",
        )
        parser.add_argument(
            "--pages",
            default=str(Path(settings.BASE_DIR) / "data" / "legacy_pages.json"),
            help="مسیر فایل محتوای صفحات ثابت (پیش‌فرض: data/legacy_pages.json)",
        )

    def handle(self, *args, **options):
        seo_file = Path(options["file"]).expanduser()
        if not seo_file.exists():
            raise CommandError(f"فایل داده پیدا نشد: {seo_file}")
        records = legacy_seo.load_seo_records(seo_file)

        pages_data = None
        pages_file = Path(options["pages"]).expanduser()
        if pages_file.exists():
            import json

            pages_data = json.loads(pages_file.read_text(encoding="utf-8"))

        result = legacy_seo.import_legacy_seo(records, pages_data)
        self.stdout.write(self.style.SUCCESS(
            "ورود داده‌های سئو انجام شد: "
            f"{result['records']} رکورد نشانی، "
            f"{result['products']} محصول، "
            f"{result['articles']} مقاله، "
            f"{result['categories']} دسته محصول، "
            f"{result['blog_categories']} دسته مقاله، "
            f"{result['tags']} برچسب، "
            f"{result['static_pages']} صفحه ثابت، "
            f"{result['redirects']} لینک قدیمی."
        ))
