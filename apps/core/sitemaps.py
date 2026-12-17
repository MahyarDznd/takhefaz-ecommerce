"""XML sitemaps served at /sitemap.xml.

Static pages carry their own priority and change frequency (the same layout as
the original site's sitemap). Products and published articles come from the
database; their pictures are added with the Google image sitemap tags by the
`templates/sitemaps/sitemap.xml` template.
"""

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Article, Product


def _absolute_url(url: str) -> str:
    """Turn a media path into an absolute URL for the <image:loc> tag."""
    url = (url or "").strip()
    if not url:
        return ""
    if url.startswith(("http://", "https://")):
        return url
    return f"{settings.SITE_URL.rstrip('/')}/{url.lstrip('/')}"


class BaseSitemap(Sitemap):
    """Shared sitemap base: HTTPS URLs and image entries on every item."""

    protocol = "https"

    def image_urls(self, obj):
        return []

    def _urls(self, page, protocol, domain):
        urls = super()._urls(page, protocol, domain)
        for entry in urls:
            images = self._get("image_urls", entry["item"], []) or []
            entry["images"] = [image for image in images if image.get("loc")]
        return urls


# ---------------------------
# Static pages of the site
# ---------------------------
class StaticViewSitemap(BaseSitemap):
    changefreq = "weekly"

    def items(self):
        return [
            # Core / very important
            ("core:home", 1.00, "daily"),

            # Shop / main landing pages
            ("core:products", 0.90, "daily"),
            ("core:projects", 0.80, "weekly"),

            # Content
            ("core:blog", 0.78, "daily"),

            # Business / trust
            ("core:contact", 0.65, "monthly"),
            ("core:about", 0.60, "monthly"),
            ("core:support", 0.55, "monthly"),
        ]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]

    def changefreq(self, item):
        return item[2]


# ---------------------------
# Products
# ---------------------------
class ProductSitemap(BaseSitemap):
    changefreq = "weekly"
    priority = 0.80

    def items(self):
        return (
            Product.objects.filter(is_active=True, category__is_active=True)
            .select_related("category")
            .prefetch_related("images")
            .order_by("-updated_at", "sort_order", "id")
        )

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return obj.get_absolute_url()

    # -----------------------
    # Image SEO (main picture + gallery)
    # -----------------------
    def image_urls(self, obj):
        caption = (obj.summary or obj.style or obj.category.title or obj.title).strip()
        images = []
        seen = set()
        if obj.image:
            loc = _absolute_url(obj.image.url)
            if loc:
                images.append({"loc": loc, "title": obj.title, "caption": caption})
                seen.add(loc)
        for picture in obj.images.all():
            if not picture.image or len(images) >= 6:
                continue
            loc = _absolute_url(picture.image.url)
            if not loc or loc in seen:
                continue
            seen.add(loc)
            images.append({
                "loc": loc,
                "title": (picture.alt or obj.title).strip(),
                "caption": caption,
            })
        return images


# ---------------------------
# Articles
# ---------------------------
class ArticleSitemap(BaseSitemap):
    changefreq = "daily"
    priority = 0.85

    def items(self):
        return Article.objects.filter(is_published=True).order_by("-published_at", "-created_at")

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return obj.get_absolute_url()

    # -----------------------
    # Image SEO (very important)
    # -----------------------
    def image_urls(self, obj):
        image = obj.art_banner_1170x562 or obj.image_1080x1000
        if not image or not getattr(image, "url", ""):
            return []
        return [{
            "loc": _absolute_url(image.url),
            "title": obj.title,
            "caption": (obj.image_alt or obj.title).strip(),
        }]
