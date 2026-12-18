"""Make the local SQLite database ready with all old WordPress data."""

from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from apps.core import wordpress, wp_dump
from apps.core.models import Article, Category, Comment, Product, ProductImage, ProductSize


class Command(BaseCommand):
    help = (
        "برای تست لوکال بدون MySQL: جدول‌های wp_* را از فایل takhefaz_new.sql "
        "در دیتابیس SQLite می‌سازد، migrate را اجرا می‌کند و همه محصولات، "
        "سایزها، دسته‌ها، مقالات و تصاویر را وارد سایت می‌کند."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            default=str(Path(settings.BASE_DIR) / "takhefaz_new.sql"),
            help="مسیر فایل دامپ MySQL (پیش‌فرض: takhefaz_new.sql در پوشه پروژه).",
        )

    def handle(self, *args, **options):
        if connection.vendor != "sqlite":
            raise CommandError(
                "این دستور فقط برای دیتابیس SQLite لوکال است. "
                "روی MySQL/MariaDB فایل دامپ را مستقیم import کنید و سپس migrate بزنید."
            )
        dump_path = Path(options["file"]).expanduser()
        if not dump_path.exists():
            raise CommandError(f"فایل دامپ پیدا نشد: {dump_path}")
        if wp_dump.is_lfs_pointer(str(dump_path)):
            raise CommandError(
                "فایل SQL فقط یک نشانگر Git LFS است. اول در پوشه پروژه دستور "
                "«git lfs pull» را اجرا کنید تا فایل کامل دانلود شود."
            )
        db_name = str(settings.DATABASES["default"]["NAME"])
        if db_name == ":memory:" or not db_name:
            raise CommandError("دیتابیس SQLite باید روی فایل باشد، نه حافظه موقت.")

        self.stdout.write(self.style.MIGRATE_HEADING("۱) ساخت جدول‌های wp_* از فایل دامپ ..."))
        counts = wp_dump.load_dump_into_sqlite(str(dump_path), db_name, prefix="wp_")
        total_rows = sum(counts.values())
        self.stdout.write(f"   {len(counts)} جدول و {total_rows} ردیف بارگذاری شد.")

        self.stdout.write(self.style.MIGRATE_HEADING("۲) اجرای migrate ..."))
        connection.close()
        call_command("migrate", interactive=False, verbosity=0)

        self.stdout.write(self.style.MIGRATE_HEADING("۳) انتقال داده‌ها به مدل‌های سایت ..."))
        had_legacy_rows = Product.objects.filter(legacy_id__isnull=False).exists()
        wordpress.sync_from_wordpress(reset=not had_legacy_rows)
        try:
            call_command("import_legacy_seo", verbosity=0)
        except Exception as exc:  # SEO data must never block the content sync
            self.stdout.write(self.style.WARNING(f"ورود داده‌های سئوی سایت قدیم انجام نشد: {exc}"))
        self.stdout.write(self.style.SUCCESS(
            "آماده شد: "
            f"{Category.objects.count()} دسته، "
            f"{Product.objects.count()} محصول، "
            f"{ProductSize.objects.count()} سایز، "
            f"{ProductImage.objects.count()} تصویر گالری، "
            f"{Article.objects.count()} مقاله، "
            f"{Comment.objects.count()} دیدگاه."
        ))
        self.stdout.write(
            "حالا اجرا کنید: python manage.py runserver  —  "
            "پنل: /admin/  (دیتابیس قدیمی: /admin/legacy-database/)"
        )
