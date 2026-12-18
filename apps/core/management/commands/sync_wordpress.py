"""Copy products, articles and terms from the old WordPress database."""

from io import StringIO

from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.core import wordpress


class Command(BaseCommand):
    help = (
        "خواندن محصولات، وارییشن‌ها، دسته‌ها، مقالات، برچسب‌ها، دیدگاه‌ها و تصاویر "
        "از جدول‌های wp_* دیتابیس قبلی و همگام‌سازی با مدل‌های سایت جدید."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="ابتدا محتوای نمونه/فعلی سایت جدید را پاک کن (برای اولین انتقال از دیتابیس قدیمی).",
        )

    def handle(self, *args, **options):
        if not wordpress.wordpress_available():
            self.stdout.write(self.style.WARNING(
                "جدول wp_posts در دیتابیس فعلی پیدا نشد؛ ابتدا DB_ENGINE=mysql و DB_NAME را تنظیم کنید."
            ))
            return
        result = wordpress.sync_from_wordpress(reset=options["reset"])
        self.stdout.write(self.style.SUCCESS(
            "همگام‌سازی انجام شد: "
            f"{result['categories']} دسته، "
            f"{result['products']} محصول، "
            f"{result['sizes']} سایز/وارییشن، "
            f"{result['images']} تصویر گالری، "
            f"{result['articles']} مقاله، "
            f"{result['comments']} دیدگاه."
        ))
        self.stdout.write(
            f"پرفروش‌های صفحه اصلی: {result['best_sellers']} محصول، "
            f"مقالات صفحه اصلی: {result['home_articles']} مقاله."
        )
        try:
            call_command("import_legacy_seo", stdout=StringIO(), verbosity=0)
            self.stdout.write("فیلدهای سئوی سایت قدیم و صفحات ثابت هم وارد شدند.")
        except Exception as exc:
            self.stdout.write(self.style.WARNING(f"ورود داده‌های سئوی سایت قدیم انجام نشد: {exc}"))
