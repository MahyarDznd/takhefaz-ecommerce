"""
Product selectors for the listing, detail page, cart and admin.

The catalog lives in the database (`Category`, `Product`, `ProductSize`,
`ProductImage`) and is edited in the Django admin. The functions below return
plain dicts so templates and the cart stay simple. Only active categories,
products and sizes are returned to the site.
"""

from django.db.models import OuterRef, Prefetch, Q, Subquery, Value
from django.db.models.functions import Coalesce, NullIf

from .catalog import static_sub_visuals
from .models import Category, Product, ProductSize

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
    leaf = product.category
    category = leaf.parent or leaf  # top-level category for pages and menus
    sub_slug = leaf.slug if leaf.parent_id else ""
    sub_title = leaf.title if leaf.parent_id else ""
    if sizes is None:
        sizes = [_size_dict(s) for s in product.sizes.all()]
    default = next((s for s in sizes if s["is_default"]), sizes[0] if sizes else None)
    for size in sizes:
        size["is_default"] = default is not None and size["slug"] == default["slug"]

    base_specs = _clean_specs(product.specs) + _clean_specs(category.specs)
    gallery = []
    main_image = product.image_url if hasattr(product, "image_url") else (product.image.url if product.image else "")
    if main_image:
        gallery.append(main_image)
    for image in product.images.all():
        url = image.url if hasattr(image, "url") else (image.image.url if image.image else "")
        if url and url not in gallery:
            gallery.append(url)

    paragraphs = [p.strip() for p in (product.description or "").splitlines() if p.strip()]
    usage = (product.usage or category.usage or "").strip()
    display_price = int((default["price"] if default else 0) or product.price or 0)
    content_html = (getattr(product, "legacy_content", "") or "").strip()
    summary = (product.summary or "").strip()
    if not summary:
        from django.utils.html import strip_tags

        summary = " ".join(strip_tags(getattr(product, "legacy_excerpt", "") or "").split())[:255]

    return {
        "id": product.pk,
        "slug": product.slug,
        "title": product.title,
        "style": product.style,
        "image": main_image,
        "price": int(product.price or 0),
        "unit": (product.unit or "عدد").strip() or "عدد",
        "display_price": display_price,
        "can_buy": display_price > 0,
        "display_unit": (default["unit"] if default else "") or ((product.unit or "عدد").strip() or "عدد"),
        "category": category.slug,
        "extra_categories": [c.slug for c in product.extra_categories.all()],
        "category_title": category.title,
        "category_description": category.description,
        "sub": sub_slug,
        "sub_title": sub_title,
        "icon": category.icon or "i-layers",
        "usage": usage,
        "design": (product.design or "").strip(),
        "usage_text": category.usage_text,
        "design_text": category.design_text,
        "summary": summary,
        "intro": product.intro,
        "content_html": content_html,
        "description": _clean_blocks(category.description_blocks),
        "extra_paragraphs": paragraphs,
        "features": _clean_features(category.features),
        "specs": base_specs,
        "suitable": _clean_list(category.suitable),
        "gallery": gallery,
        "sizes": sizes,
        "has_sizes": bool(sizes),
        "default_size": default,
        "updated_at": product.updated_at.isoformat() if product.updated_at else "",
        "seo": product.seo_dict(),
    }


def _active_products():
    return (
        Product.objects.filter(is_active=True, category__is_active=True)
        .select_related("category", "category__parent")
        .prefetch_related(
            Prefetch("sizes", queryset=ProductSize.objects.filter(is_active=True)),
            "images",
            "extra_categories__parent",
        )
    )


# --- Selectors ---------------------------------------------------------------

def category_slugs() -> set[str]:
    """Slugs of active categories (whitelist for ?cat=)."""
    return set(Category.objects.filter(is_active=True).values_list("slug", flat=True))


def category_list():
    """Top-level categories with their counts and database sub-categories."""
    categories = list(Category.objects.filter(is_active=True, parent__isnull=True))
    children = list(
        Category.objects.filter(is_active=True, parent__isnull=False)
        .order_by("sort_order", "id")
    )
    children_by_parent = {}
    for child in children:
        children_by_parent.setdefault(child.parent_id, []).append(child)
    products = list(_active_products())
    sub_visuals = static_sub_visuals()

    def product_category_ids(product):
        ids = {product.category_id}
        if product.category.parent_id:
            ids.add(product.category.parent_id)
        for extra in product.extra_categories.all():
            ids.add(extra.pk)
            if extra.parent_id:
                ids.add(extra.parent_id)
        return ids

    product_ids = {product.pk: product_category_ids(product) for product in products}
    out = []
    for category in categories:
        category_children = children_by_parent.get(category.pk, [])
        branch_ids = {category.pk, *(c.pk for c in category_children)}
        items = [p for p in products if product_ids[p.pk] & branch_ids]
        if not items:
            continue
        subs = []
        for child in category_children:
            visual = sub_visuals.get(child.slug, {})
            subs.append(
                {
                    "slug": child.slug,
                    "title": child.title,
                    "icon": child.icon or visual.get("icon") or category.icon or "i-layers",
                    "image": (
                        child.legacy_image_url
                        or child.image
                        or visual.get("image")
                        or category.legacy_image_url
                        or category.image
                    ),
                    "count": sum(1 for p in products if child.pk in product_ids[p.pk]),
                }
            )
        out.append(
            {
                "slug": category.slug,
                "title": category.title,
                "short": category.short or category.title,
                "icon": category.icon or "i-layers",
                "image": category.legacy_image_url or category.image,
                "caption": category.caption,
                "description": category.description,
                "count": len(items),
                "subs": subs,
            }
        )
    return out


# --- Listing: search, filter, sort ------------------------------------------

# Page size shared by the products page and the API.
DEFAULT_PAGE_SIZE = 9
MAX_PAGE_SIZE = 48

# Sort choices for the products page and the API (?sort=...).
PRODUCT_SORTS = [
    {"value": "default", "label": "پیشنهاد ما"},
    {"value": "newest", "label": "جدیدترین"},
    {"value": "cheapest", "label": "ارزان‌ترین"},
    {"value": "expensive", "label": "گران‌ترین"},
    {"value": "name", "label": "به ترتیب نام"},
]
SORT_VALUES = {item["value"] for item in PRODUCT_SORTS}

_SORT_ORDER = {
    "default": ("sort_order", "id"),
    "newest": ("-created_at", "-id"),
    "cheapest": ("sort_price", "sort_order", "id"),
    "expensive": ("-sort_price", "sort_order", "id"),
    "name": ("title", "id"),
}


def normalize_query(query) -> str:
    """Trim and collapse spaces in a search term."""
    return " ".join(str(query or "").split())[:100]


def _search_filter(queryset, query):
    """Every word of the query must match one of the product text fields.
    Arabic yeh/kaf are treated like their Persian forms."""
    for term in normalize_query(query).split(" ")[:6]:
        variants = {term, term.replace("ي", "ی").replace("ك", "ک")}
        match = Q()
        for word in variants:
            match |= (
                Q(title__icontains=word)
                | Q(style__icontains=word)
                | Q(summary__icontains=word)
                | Q(intro__icontains=word)
                | Q(legacy_content__icontains=word)
                | Q(legacy_sku__icontains=word)
                | Q(sub_title__icontains=word)
                | Q(category__title__icontains=word)
                | Q(category__parent__title__icontains=word)
                | Q(category__description__icontains=word)
            )
        queryset = queryset.filter(match)
    return queryset


def search_products(query="", category_slug="", sub_slug="", sort="default"):
    """Active products for the listing: search, category filters and sort."""
    category_slug = (category_slug or "").strip().lower()
    sub_slug = (sub_slug or "").strip().lower()
    sort = (sort or "").strip().lower()
    if sort not in SORT_VALUES:
        sort = "default"

    qs = _active_products()
    if category_slug:
        # Top-level category also matches all products in its sub-categories.
        qs = qs.filter(
            Q(category__slug=category_slug)
            | Q(category__parent__slug=category_slug)
            | Q(extra_categories__slug=category_slug)
            | Q(extra_categories__parent__slug=category_slug)
        ).distinct()
    if sub_slug:
        qs = qs.filter(
            Q(category__slug=sub_slug) | Q(extra_categories__slug=sub_slug)
        ).distinct()
    if sort in ("cheapest", "expensive"):
        # Sort by the price the card shows: the default size, else the base price.
        size_price = Subquery(
            ProductSize.objects.filter(product=OuterRef("pk"), is_active=True)
            .order_by("-is_default", "sort_order", "id")
            .values("price")[:1]
        )
        qs = qs.annotate(
            sort_price=Coalesce(NullIf(size_price, Value(0)), "price", Value(0))
        )
    qs = _search_filter(qs, query)
    return [_product_dict(product) for product in qs.order_by(*_SORT_ORDER[sort])]


def products_for(category_slug="", sub_slug=""):
    """All active products, the products of one category, or of one sub-category."""
    return search_products(category_slug=category_slug, sub_slug=sub_slug)


def selected_products(product_ids):
    """Active products for the given ids, in the order of the ids."""
    ids = [int(pk) for pk in product_ids or [] if str(pk).isdigit()]
    if not ids:
        return []
    products = {product.pk: product for product in _active_products().filter(pk__in=ids)}
    return [_product_dict(products[pk]) for pk in ids if pk in products]


def product_options():
    """Flat list of names from the live catalog (used by the consultation form)."""
    names = []
    for category in category_list():
        for title in [category["title"], *(sub["title"] for sub in category["subs"])]:
            if title and title not in names:
                names.append(title)
    for title in _active_products().values_list("title", flat=True):
        if title not in names:
            names.append(title)
    return names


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


def search_suggestions(query, limit=6):
    """Quick search for the navbar autocomplete: products and matching categories."""
    query = normalize_query(query)
    if not query:
        return {"query": "", "products": [], "categories": []}
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 6
    limit = max(1, min(limit, 10))

    products = search_products(query=query)[:limit]

    terms = {query.lower(), query.lower().replace("ي", "ی").replace("ك", "ک")}
    categories = []
    for category in category_list():
        haystack = " ".join(
            [category["title"], category["short"], category["description"],
             *(sub["title"] for sub in category["subs"])]
        ).lower()
        if any(term in haystack for term in terms):
            categories.append(category)
    return {"query": query, "products": products, "categories": categories[:4]}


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
    product_cats = {product["category"], *(product.get("extra_categories") or [])}
    for item in products_for():
        if item["slug"] == product["slug"]:
            continue
        item_cats = {item["category"], *(item.get("extra_categories") or [])}
        (same if item_cats & product_cats else others).append(item)
    return (same + others)[:limit]
