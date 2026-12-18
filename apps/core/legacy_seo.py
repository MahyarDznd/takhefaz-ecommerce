"""Import the old-site SEO export and fixed page content into the database.

The old site (takhefaz.com) was exported as ``old_site_seo.json`` / ``.csv``:
one row per URL with title, meta description, canonical, robots, og:title and
og:description. The extracted fixed-page content lives in ``legacy_pages.json``.

This module is used by:
* migration ``0020_import_legacy_seo`` so every database gets the data on migrate;
* the ``import_legacy_seo`` management command to re-import a new export file;
* ``wordpress.sync_from_wordpress`` after copying rows from the old database.

All values are written into the SEO fields of Category, Product, Article,
BlogCategory and Tag, into StaticPage (fixed pages) and into LegacySeo (one
row for every old URL with the new-site redirect target).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from django.conf import settings

from .models import (
    DEFAULT_META_ROBOTS,
    STATIC_PAGE_KEYS,
    Article,
    BlogCategory,
    Category,
    LegacySeo,
    Product,
    StaticPage,
    Tag,
)

# Old fixed page path -> StaticPage key and the new path of that page.
STATIC_PAGES = {
    "home": {"paths": ["/"], "path": "/", "name": "صفحه اصلی", "redirect": "/"},
    "about": {"paths": ["/about-us/"], "path": "/about/", "name": "درباره ما", "redirect": "/about/"},
    "contact": {"paths": ["/contact-us/"], "path": "/contact/", "name": "تماس با ما", "redirect": "/contact/"},
    "privacy": {
        "paths": ["/سیاست-حفظ-حریم-خصوصی/", "/privacy-policy/"],
        "path": "/privacy-policy/",
        "name": "سیاست حفظ حریم خصوصی",
        "redirect": "/privacy-policy/",
    },
    "enamad": {"paths": ["/enamad/"], "path": "/enamad/", "name": "اینماد", "redirect": "/enamad/"},
    "portfolio": {"paths": ["/portfolio/"], "path": "/projects/", "name": "نمونه کارها", "redirect": "/projects/"},
    "shop": {"paths": ["/shop/"], "path": "/products/", "name": "فروشگاه", "redirect": "/products/"},
    "blog": {"paths": ["/blog/"], "path": "/blog/", "name": "بلاگ", "redirect": "/blog/"},
    "cart": {"paths": ["/cart/"], "path": "/cart/", "name": "سبد خرید", "redirect": "/cart/"},
    "checkout": {"paths": ["/checkout/"], "path": "/checkout/", "name": "ثبت سفارش", "redirect": "/checkout/"},
    "my-account": {"paths": ["/my-account/"], "path": "/dashboard/", "name": "حساب کاربری", "redirect": "/dashboard/"},
}

PATH_TO_STATIC_KEY = {
    path: key for key, spec in STATIC_PAGES.items() for path in spec["paths"]
}

# Old flat product categories that are merged into the new category tree.
CATEGORY_ALIASES = {
    "deer-antler-guard": "guard-on-the-wall",
    "spearhead-guard": "guard-on-the-wall",
    "wall-guard": "guard-on-the-wall",
    "window-guard": "window-protection",
}


# ---------------------------------------------------------------------------
# Reading the export files
# ---------------------------------------------------------------------------

def normalize_path(value: str) -> str:
    """Decoded path of a URL, with a leading and trailing slash."""
    raw = unquote(str(value or "").strip())
    if raw.startswith(("http://", "https://")):
        raw = urlparse(raw).path or "/"
    raw = re.sub(r"/{2,}", "/", raw)
    if not raw.startswith("/"):
        raw = "/" + raw
    if not raw.endswith("/"):
        raw += "/"
    return raw


def _split_pipe_row(line: str) -> list[str]:
    """Split one markdown table row; escaped pipes ``\\|`` stay inside the cell."""
    row = line.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    cells, buf, escaped = [], [], False
    for char in row:
        if escaped:
            buf.append(char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(char)
    cells.append("".join(buf).strip())
    return cells


def _read_csv_export(path: Path) -> list[dict]:
    """Read the old export. Supports a markdown pipe table or normal CSV."""
    text = path.read_text(encoding="utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    if lines[0].lstrip().startswith("|"):
        rows = [_split_pipe_row(line) for line in lines if not re.match(r"^\|\s*-", line.strip())]
        header = [cell.strip().lower() for cell in rows[0]]
        return [
            {header[i]: (row[i] if i < len(row) else "") for i in range(len(header))}
            for row in rows[1:]
            if any(cell.strip() for cell in row)
        ]
    reader = csv.DictReader(lines)
    return [
        {(key or "").strip().lower(): (value or "").strip() for key, value in row.items()}
        for row in reader
    ]


def load_seo_records(path: str | Path) -> list[dict]:
    file_path = Path(path)
    if file_path.suffix.lower() == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("records") or data.get("items") or []
        rows = data
        normalized = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            item = {str(k).strip().lower(): ("" if v is None else str(v).strip()) for k, v in row.items()}
            if item.get("url"):
                normalized.append(item)
        return normalized
    return [row for row in _read_csv_export(file_path) if row.get("url")]


# ---------------------------------------------------------------------------
# Writing the SEO fields
# ---------------------------------------------------------------------------

def _record_seo(record: dict, *, max_title: int = 255, max_description: int | None = None) -> dict:
    title = (record.get("title") or "").strip()[:max_title]
    description = (record.get("description") or "").strip()
    if max_description:
        description = description[:max_description]
    return {
        "meta_title": title,
        "meta_description": description,
        "canonical_url": (record.get("canonical") or "").strip()[:500],
        "meta_robots": (record.get("robots") or "").strip()[:150],
        "og_title": (record.get("og_title") or "").strip()[:255],
        "og_description": (record.get("og_description") or "").strip(),
        "legacy_url": (record.get("url") or "").strip()[:500],
    }


def _apply_seo(model_cls, pk, record: dict) -> None:
    if model_cls is Article:
        values = _record_seo(record, max_title=150, max_description=300)
    else:
        values = _record_seo(record)
    model_cls.objects.filter(pk=pk).update(**values)


def _ensure_static_pages(pages_data: dict | None = None) -> tuple[int, int]:
    """Create/update the fixed pages and copy their structured content."""
    created = 0
    updated = 0
    names = dict(STATIC_PAGE_KEYS)
    for key, spec in STATIC_PAGES.items():
        defaults = {
            "name": names.get(key) or spec["name"],
            "path": spec["path"],
            "legacy_path": spec["paths"][0],
            "is_active": True,
        }
        page, was_created = StaticPage.objects.get_or_create(key=key, defaults=defaults)
        changes = {}
        if not page.name:
            changes["name"] = defaults["name"]
        changes["path"] = spec["path"]
        changes["legacy_path"] = spec["paths"][0]
        if pages_data:
            entry = pages_data.get(key)
            if isinstance(entry, dict):
                data = entry.get("data")
                if isinstance(data, dict) and data:
                    changes["content"] = data
                name = (entry.get("name") or "").strip()
                if name and (not page.name or page.name == names.get(key)):
                    changes["name"] = name
        if changes:
            StaticPage.objects.filter(pk=page.pk).update(**changes)
            updated += 1
        if was_created:
            created += 1
    return created, updated


def _find_product(slug: str):
    return Product.objects.filter(slug=slug).first()


def _find_article(slug: str):
    return Article.objects.filter(slug=slug).first()


def _legacy_type(record: dict, path: str) -> str:
    kind = (record.get("type") or "").strip().lower()
    if kind:
        return kind
    if path.startswith("/product/"):
        return "product"
    if path.startswith("/product-category/"):
        return "product_cat"
    if path.startswith("/category/"):
        return "category"
    if path.startswith("/tag/"):
        return "post_tag"
    return ""


def _import_records(records: list[dict], static_pages: dict[str, StaticPage]) -> dict[str, int]:
    counts = {
        "records": 0,
        "products": 0,
        "articles": 0,
        "categories": 0,
        "blog_categories": 0,
        "tags": 0,
        "static_pages": 0,
        "redirects": 0,
    }
    for record in records:
        url = (record.get("url") or "").strip()
        if not url:
            continue
        path = normalize_path(url)
        kind = _legacy_type(record, path)
        redirect_to = ""
        matched_model = ""
        matched_id = None
        # Media URLs of the old site are stored; the browser can open them on the old host.
        if path.startswith("/wp-content/"):
            redirect_to = url
            counts["records"] += 1
            obj, _ = LegacySeo.objects.update_or_create(
                url=url,
                defaults={
                    "path": path,
                    "legacy_type": kind or "media",
                    "title": (record.get("title") or "").strip(),
                    "meta_description": (record.get("description") or "").strip(),
                    "canonical_url": (record.get("canonical") or "").strip()[:1000],
                    "robots": (record.get("robots") or "").strip(),
                    "og_title": (record.get("og_title") or "").strip(),
                    "og_description": (record.get("og_description") or "").strip(),
                    "status": (record.get("status") or "").strip()[:200],
                    "redirect_to": redirect_to,
                },
            )
            continue

        if path in PATH_TO_STATIC_KEY and kind in ("page", "product", "post", ""):
            key = PATH_TO_STATIC_KEY[path]
            page = static_pages.get(key)
            if page is None:
                page = StaticPage.objects.filter(key=key).first()
            if page is not None:
                values = _record_seo(record)
                StaticPage.objects.filter(pk=page.pk).update(
                    title=values["meta_title"] or page.title,
                    meta_title=values["meta_title"],
                    meta_description=values["meta_description"],
                    canonical_url=values["canonical_url"],
                    meta_robots=values["meta_robots"],
                    og_title=values["og_title"],
                    og_description=values["og_description"],
                    legacy_url=values["legacy_url"],
                    legacy_path=path[:500],
                )
                matched_model = "StaticPage"
                matched_id = page.pk
                counts["static_pages"] += 1
                redirect_to = STATIC_PAGES[key]["redirect"]

        elif kind == "product" and path.startswith("/product/"):
            slug = unquote(path.strip("/").split("/")[-1])
            product = _find_product(slug)
            if product is not None:
                _apply_seo(Product, product.pk, record)
                matched_model = "Product"
                matched_id = product.pk
                counts["products"] += 1
                redirect_to = f"/products/{product.slug}/"
            else:
                redirect_to = "/products/"

        elif kind == "product_cat" or path.startswith("/product-category/"):
            slug = unquote(path.strip("/").split("/")[-1])
            target_slug = CATEGORY_ALIASES.get(slug, slug)
            category = Category.objects.filter(slug=slug).first()
            if category is not None:
                _apply_seo(Category, category.pk, record)
                matched_model = "Category"
                matched_id = category.pk
                counts["categories"] += 1
                redirect_to = f"/products/?cat={quote(target_slug)}#products"
            else:
                alias_category = Category.objects.filter(slug=target_slug).first()
                if alias_category is not None:
                    matched_model = "Category"
                    matched_id = alias_category.pk
                if alias_category is not None:
                    redirect_to = f"/products/?cat={quote(target_slug)}#products"
                else:
                    redirect_to = "/products/"

        elif kind == "category" or path.startswith("/category/"):
            slug = unquote(path.strip("/").split("/")[-1])
            blog_category = BlogCategory.objects.filter(slug=slug).first()
            if blog_category is not None:
                _apply_seo(BlogCategory, blog_category.pk, record)
                matched_model = "BlogCategory"
                matched_id = blog_category.pk
                counts["blog_categories"] += 1
                redirect_to = f"/blog/?cat={quote(blog_category.slug)}#articles"
            else:
                redirect_to = "/blog/"

        elif kind == "post_tag" or path.startswith("/tag/"):
            slug = unquote(path.strip("/").split("/")[-1])
            tag = Tag.objects.filter(slug=slug).first()
            if tag is not None:
                _apply_seo(Tag, tag.pk, record)
                matched_model = "Tag"
                matched_id = tag.pk
                counts["tags"] += 1
                redirect_to = f"/blog/?tag={quote(tag.slug)}#articles"
            else:
                redirect_to = "/blog/"

        elif kind == "product_tag" or path.startswith("/product-tag/"):
            tag_name = (record.get("title") or "").split("|")[0].strip()
            if not tag_name:
                tag_name = unquote(path.strip("/").split("/")[-1]).replace("-", " ")
            redirect_to = f"/products/?q={quote(tag_name)}#products"

        elif kind == "post" or (not kind and path.count("/") == 2):
            slug = unquote(path.strip("/"))
            article = _find_article(slug) if slug and "/" not in slug else None
            if article is not None:
                _apply_seo(Article, article.pk, record)
                matched_model = "Article"
                matched_id = article.pk
                counts["articles"] += 1
                redirect_to = f"/blog/{quote(article.slug)}/"
            else:
                # A link-less single segment post (for example an old page slug):
                # keep the row and send it to the blog index.
                redirect_to = "/blog/"

        elif kind == "product_brand" or path.startswith("/برند/"):
            redirect_to = "/products/"

        elif kind == "cms_block_cat":
            redirect_to = "/"

        elif kind == "geo":
            redirect_to = "/"

        else:
            redirect_to = ""

        LegacySeo.objects.update_or_create(
            url=url,
            defaults={
                "path": path,
                "legacy_type": kind,
                "title": (record.get("title") or "").strip(),
                "meta_description": (record.get("description") or "").strip(),
                "canonical_url": (record.get("canonical") or "").strip()[:1000],
                "robots": (record.get("robots") or "").strip(),
                "og_title": (record.get("og_title") or "").strip(),
                "og_description": (record.get("og_description") or "").strip(),
                "status": (record.get("status") or "").strip()[:200],
                "redirect_to": redirect_to,
                "matched_model": matched_model,
                "matched_id": matched_id,
                "is_active": True,
            },
        )
        counts["records"] += 1
        if redirect_to:
            counts["redirects"] += 1
    return counts


def get_static_page(key: str):
    """Active StaticPage row for a page key, or None (never raises before migrate)."""
    try:
        return StaticPage.objects.filter(key=key, is_active=True).first()
    except Exception:
        return None


def static_page_seo(
    key: str,
    request=None,
    *,
    fallback_title: str = "",
    fallback_description: str = "",
    robots: str = "",
):
    """(page, seo_dict) for a fixed page, read from the database."""
    page = get_static_page(key)
    if page is not None:
        seo = page.seo_dict()
    else:
        seo = {
            "title": fallback_title,
            "description": fallback_description,
            "robots": robots or DEFAULT_META_ROBOTS,
            "canonical": "",
            "og_title": fallback_title,
            "og_description": fallback_description,
        }
    if not seo.get("title"):
        seo["title"] = fallback_title
    if not seo.get("robots"):
        seo["robots"] = robots or DEFAULT_META_ROBOTS
    if not seo.get("canonical") and request is not None:
        seo["canonical"] = f"{settings.SITE_URL.rstrip('/')}{request.path}"
    return page, seo


def seo_for_object(obj, *, fallback_title: str = "", fallback_description: str = "") -> dict:
    """seo_dict of a content row with safe fallbacks."""
    seo = obj.seo_dict()
    if not seo.get("title"):
        seo["title"] = fallback_title
    if not seo.get("description") and fallback_description:
        seo["description"] = fallback_description
    if not seo.get("robots"):
        seo["robots"] = DEFAULT_META_ROBOTS
    if not seo.get("og_title"):
        seo["og_title"] = seo.get("title") or fallback_title
    if not seo.get("og_description"):
        seo["og_description"] = seo.get("description") or fallback_description
    return seo


def import_legacy_seo(records=None, pages_data=None, *, data_dir=None) -> dict[str, int]:
    """Import the old-site SEO export + fixed page content into the database.

    With no arguments the bundled files under ``data/`` are read. Idempotent:
    rows are matched by URL / key and fields are updated in place.
    """
    data_path = Path(data_dir) if data_dir else Path(settings.BASE_DIR) / "data"
    if records is None:
        seo_file = data_path / "old_site_seo.json"
        if seo_file.exists():
            records = load_seo_records(seo_file)
        else:
            records = []
    if pages_data is None:
        pages_file = data_path / "legacy_pages.json"
        if pages_file.exists():
            pages_data = json.loads(pages_file.read_text(encoding="utf-8"))
        else:
            pages_data = {}

    created, updated = _ensure_static_pages(pages_data)
    static_pages = {page.key: page for page in StaticPage.objects.all()}
    counts = _import_records(records, static_pages)
    counts["static_pages_created"] = created
    counts["static_pages_updated"] = updated
    return counts
