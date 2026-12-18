from django import template

from .. import wordpress as wp_bridge
from ..models import Article, ClientCompany, ConsultationRequest, HomePageSettings, Project

register = template.Library()


@register.simple_tag
def home_admin_stats():
    """Counts shown in the «مدیریت صفحه اصلی» hub of the admin."""
    settings = HomePageSettings.objects.order_by("pk").first()
    return {
        "best_sellers": settings.best_sellers.count() if settings else 0,
        "landing_projects": settings.projects.count() if settings else 0,
        "landing_articles": settings.articles.count() if settings else 0,
        "projects_total": Project.objects.filter(is_active=True).count(),
        "articles_total": Article.objects.filter(is_published=True).count(),
        "companies": ClientCompany.objects.filter(is_active=True).count(),
        "companies_total": ClientCompany.objects.count(),
        "consult_all": ConsultationRequest.objects.count(),
        "consult_new": ConsultationRequest.objects.filter(status=ConsultationRequest.Status.NEW).count(),
        "legacy_available": wp_bridge.wordpress_available(),
        "legacy_tables": len(wp_bridge.legacy_table_names()),
    }
