from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article


class StaticViewSitemap(Sitemap):
    priority = 1.0
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        return [
            "core:products",
            "core:projects",
            "core:blog",
            "core:home",
            "core:about",
            "core:contact",
            "core:support",
        ]

    def location(self, item):
        return reverse(item)


class ArticleSitemap(Sitemap):
    """Published blog articles for /sitemap.xml."""

    priority = 0.7
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        return Article.objects.filter(is_published=True).order_by("-published_at")

    def lastmod(self, obj):
        return obj.updated_at
