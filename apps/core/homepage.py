"""Landing page selectors.

The admin picks what appears in each landing section on the «مدیریت صفحه اصلی»
page (`HomePageSettings` + `ClientCompany`). Only active products/projects,
published articles and active companies are returned to the site.
"""

from .models import ClientCompany, HomePageSettings, Project
from .products import selected_products


def landing_settings():
    """The singleton settings row, or None when it has not been created yet."""
    return HomePageSettings.objects.order_by("pk").first()


def landing_best_sellers(settings=None):
    """Selected best-selling products, in each product's display order."""
    settings = settings if settings is not None else landing_settings()
    if settings is None:
        return []
    ids = list(settings.best_sellers.order_by("sort_order", "id").values_list("pk", flat=True))
    return selected_products(ids)


def landing_projects(settings=None):
    """Selected active projects for the landing carousel."""
    settings = settings if settings is not None else landing_settings()
    if settings is None:
        return list(Project.objects.filter(is_active=True))
    return list(
        settings.projects.filter(is_active=True).order_by("sort_order", "-created_at")
    )


def landing_articles(settings=None):
    """Selected published articles for the landing blog section."""
    settings = settings if settings is not None else landing_settings()
    if settings is None:
        return []
    return list(
        settings.articles.filter(is_published=True)
        .select_related("author")
        .prefetch_related("categories", "tags")
        .order_by("-published_at", "-created_at")
    )


def landing_companies():
    """Active companies and clients for the landing marquee."""
    return list(ClientCompany.objects.filter(is_active=True))
