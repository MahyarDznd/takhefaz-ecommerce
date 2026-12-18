"""Serializers for the public catalog API (v1).

The selectors in `products.py` return plain dicts; these serializers turn them
into a stable JSON shape for mobile apps and the navbar autocomplete.
"""

from urllib.parse import urlencode

from django.urls import reverse
from rest_framework import serializers


def absolute(request, url):
    """URLs stay site-relative (/media/..., /static/...) like the HTML pages,
    so they work on any host, preview domain or proxy. Clients join them with
    the API origin."""
    return (url or "").strip()


class SpecSerializer(serializers.Serializer):
    label = serializers.CharField(allow_blank=True)
    value = serializers.CharField(allow_blank=True)


class FeatureSerializer(serializers.Serializer):
    icon = serializers.CharField()
    title = serializers.CharField(allow_blank=True)
    text = serializers.CharField(allow_blank=True)


class DescriptionBlockSerializer(serializers.Serializer):
    title = serializers.CharField(allow_blank=True)
    text = serializers.CharField(allow_blank=True)


class ProductSizeSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    price = serializers.IntegerField()
    unit = serializers.CharField()
    description = serializers.CharField(allow_blank=True)
    specs = SpecSerializer(many=True)
    badge = serializers.CharField(allow_blank=True)
    is_default = serializers.BooleanField()


class SubCategorySerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    icon = serializers.CharField()
    count = serializers.IntegerField()
    url = serializers.CharField()


class CategorySerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    short = serializers.CharField(allow_blank=True)
    icon = serializers.CharField()
    image = serializers.SerializerMethodField()
    caption = serializers.CharField(allow_blank=True)
    description = serializers.CharField(allow_blank=True)
    count = serializers.IntegerField()
    url = serializers.SerializerMethodField()
    subs = serializers.SerializerMethodField()

    def get_image(self, obj):
        """Category pictures live in the static folder, e.g. img/categories/x.webp."""
        request = self.context.get("request")
        image = (obj.get("image") or "").strip()
        if image and request is not None and not image.startswith(("http://", "https://", "/")):
            from django.templatetags.static import static

            image = static(image)
        return absolute(request, image)

    def get_url(self, obj):
        return f"{reverse('core:products')}?{urlencode({'cat': obj['slug']})}"

    def get_subs(self, obj):
        base = reverse("core:products")
        rows = [
            {
                **sub,
                "url": f"{base}?{urlencode({'cat': obj['slug'], 'sub': sub['slug']})}",
            }
            for sub in obj.get("subs") or []
        ]
        return SubCategorySerializer(rows, many=True).data


class ProductCardSerializer(serializers.Serializer):
    """Short shape used in lists, suggestions and related products."""

    id = serializers.IntegerField()
    slug = serializers.CharField()
    title = serializers.CharField()
    style = serializers.CharField(allow_blank=True)
    summary = serializers.CharField(allow_blank=True)
    image = serializers.SerializerMethodField()
    price = serializers.IntegerField(source="display_price")
    unit = serializers.CharField(source="display_unit")
    category = serializers.CharField()
    category_title = serializers.CharField()
    sub = serializers.CharField(allow_blank=True)
    sub_title = serializers.CharField(allow_blank=True)
    icon = serializers.CharField()
    url = serializers.SerializerMethodField()

    def get_image(self, obj):
        return absolute(self.context.get("request"), obj.get("image"))

    def get_url(self, obj):
        return reverse("core:product", args=[obj["slug"]])


class ProductDetailSerializer(ProductCardSerializer):
    """Full product page: gallery, sizes with their prices, text, specs."""

    category_description = serializers.CharField(allow_blank=True)
    usage = serializers.CharField(allow_blank=True)
    design = serializers.CharField(allow_blank=True)
    usage_text = serializers.CharField(allow_blank=True)
    design_text = serializers.CharField(allow_blank=True)
    intro = serializers.CharField(allow_blank=True)
    description = DescriptionBlockSerializer(many=True)
    extra_paragraphs = serializers.ListField(child=serializers.CharField())
    features = FeatureSerializer(many=True)
    specs = SpecSerializer(many=True)
    suitable = serializers.ListField(child=serializers.CharField())
    gallery = serializers.SerializerMethodField()
    sizes = ProductSizeSerializer(many=True)
    has_sizes = serializers.BooleanField()
    default_size = ProductSizeSerializer(allow_null=True)

    def get_gallery(self, obj):
        request = self.context.get("request")
        return [absolute(request, url) for url in obj.get("gallery") or []]


class CategorySuggestionSerializer(serializers.Serializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    icon = serializers.CharField()
    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        return f"{reverse('core:products')}?{urlencode({'cat': obj['slug']})}"
