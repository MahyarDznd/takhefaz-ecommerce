# Seed the landing page management with the selections the site used before:
# the six best sellers, all active projects, the four newest articles and the
# eight sample company names. The admin can change all of them later.

from django.db import migrations

BEST_SELLER_SLUGS = [
    "door-cnc",
    "antler-waterfall",
    "accordion-parking",
    "window-wrought",
    "door-wrought",
    "window-sliding",
]

COMPANY_NAMES = [
    "گروه ساختمانی آرین",
    "آتلیه معماری نقش",
    "شرکت عمران سازه",
    "برج‌سازان شمال",
    "طراحی داخلی پارس",
    "مجتمع مسکونی الوند",
    "گروه معماری رها",
    "شرکت کاوش ساخت",
]


def seed_homepage(apps, schema_editor):
    HomePageSettings = apps.get_model("core", "HomePageSettings")
    ClientCompany = apps.get_model("core", "ClientCompany")
    Product = apps.get_model("core", "Product")
    Project = apps.get_model("core", "Project")
    Article = apps.get_model("core", "Article")

    settings, _ = HomePageSettings.objects.get_or_create(pk=1)

    order = {slug: index for index, slug in enumerate(BEST_SELLER_SLUGS)}
    products = list(Product.objects.filter(slug__in=BEST_SELLER_SLUGS, is_active=True))
    products.sort(key=lambda product: order.get(product.slug, len(order)))
    if not products:
        products = list(Product.objects.filter(is_active=True).order_by("sort_order", "id")[:6])
    settings.best_sellers.set(products)

    projects = list(Project.objects.filter(is_active=True).order_by("sort_order", "-created_at"))
    settings.projects.set(projects)

    articles = list(
        Article.objects.filter(is_published=True).order_by("-published_at", "-created_at")[:4]
    )
    settings.articles.set(articles)

    for index, name in enumerate(COMPANY_NAMES, start=1):
        ClientCompany.objects.get_or_create(
            name=name,
            defaults={"sort_order": index, "is_active": True, "homepage": settings},
        )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0011_homepage_management"),
    ]

    operations = [
        migrations.RunPython(seed_homepage, migrations.RunPython.noop),
    ]
