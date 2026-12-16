"""
Product selectors for the listing, detail page, cart and admin.

The catalog lives in the database (`Category`, `Product`, `ProductSize`,
`ProductImage`) and is edited in the Django admin. The functions below return
plain dicts so templates and the cart stay simple. Only active categories,
products and sizes are returned to the site.
"""

from .models import Category, Product

# After-sales services shown on every product page.
AFTER_SALES = [
    {
        "icon": "i-wrench",
        "title": "نصب و راه‌اندازی",
        "text": "تیم نصب در محل پروژه کار را تحویل می‌گیرد و تنظیم نهایی را انجام می‌دهد.",
    },
    {
        "icon": "i-shield",
        "title": "گارانتی رنگ و جوش",
        "text": "پنج سال گارانتی پوشش رنگ و سلامت جوش‌ها؛ تعمیر رایگان در دوره گارانتی.",
    },
    {
        "icon": "i-headset",
        "title": "پشتیبانی تلفنی",
        "text": "برای تنظیم، تعمیر یا سؤال فنی، کارشناس ما در ساعات کاری پاسخ می‌دهد.",
    },
    {
        "icon": "i-truck",
        "title": "ارسال به سراسر کشور",
        "text": "بسته‌بندی ایمن و ارسال با باربری به همه شهرها؛ پیگیری بار با ما.",
    },
]


# --- Data helpers ------------------------------------------------------------

def _clean_specs(items) -> list[dict]:
    out = []
    for row in items or []:
        if not isinstance(row, dict):
            continue
        label = str(row.get("label") or "").strip()
        value = str(row.get("value") or "").strip()
        if label or value:
            out.append({"label": label, "value": value})
    return out


def _clean_features(items) -> list[dict]:
    out = []
    for row in items or []:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        text = str(row.get("text") or "").strip()
        if not title and not text:
            continue
        out.append(
            {
                "icon": str(row.get("icon") or "").strip() or "i-check",
                "title": title,
                "text": text,
            }
        )
    return out


def _clean_blocks(items) -> list[dict]:
    out = []
    for row in items or []:
        if not isinstance(row, dict):
            continue
        title = str(row.get("title") or "").strip()
        text = str(row.get("text") or "").strip()
        if title or text:
            out.append({"title": title, "text": text})
    return out


def _clean_list(items) -> list[str]:
    return [str(value).strip() for value in (items or []) if str(value).strip()]


def _size_dict(size) -> dict:
    return {
        "slug": size.slug,
        "title": size.title,
        "price": int(size.price or 0),
        "unit": size.unit_display,
        "description": (size.description or "").strip(),
        "specs": _clean_specs(size.specs),
        "badge": (size.badge or "").strip(),
        "is_default": bool(size.is_default),
    }


def _product_dict(product, sizes=None) -> dict:
    category = product.category
    if sizes is None:
        sizes = [_size_dict(s) for s in product.sizes.filter(is_active=True)]
    default = next((s for s in sizes if s["is_default"]), sizes[0] if sizes else None)
    for size in sizes:
        size["is_default"] = default is not None and size["slug"] == default["slug"]

    base_specs = _clean_specs(product.specs) + _clean_specs(category.specs)
    gallery = []
    if product.image:
        gallery.append(product.image.url)
    for image in product.images.all():
        url = image.image.url if image.image else ""
        if url and url not in gallery:
            gallery.append(url)

    paragraphs = [p.strip() for p in (product.description or "").splitlines() if p.strip()]
    usage = (product.usage or category.usage or "").strip()

    return {
        "id": product.pk,
        "slug": product.slug,
        "title": product.title,
        "style": product.style,
        "image": product.image.url if product.image else "",
        "price": int(product.price or 0),
        "unit": (product.unit or "عدد").strip() or "عدد",
        "category": category.slug,
        "category_title": category.title,
        "category_description": category.description,
        "sub": product.sub_slug or "",
        "sub_title": product.sub_title or "",
        "icon": category.icon or "i-layers",
        "usage": usage,
        "design": (product.design or "").strip(),
        "usage_text": category.usage_text,
        "design_text": category.design_text,
        "summary": product.summary,
        "intro": product.intro,
        "description": _clean_blocks(category.description_blocks),
        "extra_paragraphs": paragraphs,
        "features": _clean_features(category.features),
        "specs": base_specs,
        "suitable": _clean_list(category.suitable),
        "gallery": gallery,
        "sizes": sizes,
        "has_sizes": bool(sizes),
        "default_size": default,
    }


def _active_products():
    return (
        Product.objects.filter(is_active=True, category__is_active=True)
        .select_related("category")
        .prefetch_related("sizes", "images")
    )


# --- Selectors ---------------------------------------------------------------

def category_slugs() -> set[str]:
    """Slugs of active categories (whitelist for ?cat=)."""
    return set(Category.objects.filter(is_active=True).values_list("slug", flat=True))


def category_list():
    """Parent categories with their own count and their sub-categories."""
    categories = list(Category.objects.filter(is_active=True))
    products = list(_active_products())
    out = []
    for category in categories:
        items = [p for p in products if p.category_id == category.pk]
        if not items:
            continue
        subs = []
        seen = set()
        for product in items:
            slug = (product.sub_slug or "").strip().lower()
            title = (product.sub_title or "").strip()
            if not slug or slug in seen:
                continue
            seen.add(slug)
            count = sum(1 for p in items if (p.sub_slug or "").strip().lower() == slug)
            subs.append(
                {
                    "slug": slug,
                    "title": title or slug,
                    "icon": category.icon or "i-layers",
                    "count": count,
                }
            )
        out.append(
            {
                "slug": category.slug,
                "title": category.title,
                "short": category.short or category.title,
                "icon": category.icon or "i-layers",
                "image": category.image,
                "caption": category.caption,
                "description": category.description,
                "count": len(items),
                "subs": subs,
            }
        )
    return out


def products_for(category_slug="", sub_slug=""):
    """All active products, the products of one category, or of one sub-category."""
    category_slug = (category_slug or "").strip().lower()
    sub_slug = (sub_slug or "").strip().lower()
    out = []
    for product in _active_products():
        if category_slug and product.category.slug != category_slug:
            continue
        if sub_slug and (product.sub_slug or "").strip().lower() != sub_slug:
            continue
        out.append(_product_dict(product))
    return out


def product_count() -> int:
    return _active_products().count()


def get_product(slug):
    """One active product by its slug, or None when the slug is unknown."""
    slug = (slug or "").strip().lower()
    if not slug:
        return None
    product = (
        _active_products().filter(slug=slug).first()
    )
    return _product_dict(product) if product else None


def default_size(product):
    """The default size of a product dict, or None when it has no sizes."""
    sizes = product.get("sizes") or []
    if not sizes:
        return None
    return next((s for s in sizes if s.get("is_default")), sizes[0])


def get_size(product, size_slug):
    """One active size of a product dict by slug. Falls back to the default size
    when no slug is given, and returns None for an unknown slug."""
    sizes = product.get("sizes") or []
    if not sizes:
        return None
    size_slug = (size_slug or "").strip().lower()
    if not size_slug:
        return default_size(product)
    return next((s for s in sizes if s["slug"] == size_slug), None)


def related_products(product, limit=4):
    """Products of the same category first, then the rest of the catalog."""
    same, others = [], []
    for item in products_for():
        if item["slug"] == product["slug"]:
            continue
        (same if item["category"] == product["category"] else others).append(item)
    return (same + others)[:limit]
