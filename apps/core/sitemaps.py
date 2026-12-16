from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class StaticViewSitemap(Sitemap):
    priority = 1.0
    changefreq = "weekly"
    protocol = "https"

    def items(self):
        return ["core:products", "core:projects", "core:home", "core:about", "core:contact", "core:support"]

    def location(self, item):
        return reverse(item)
