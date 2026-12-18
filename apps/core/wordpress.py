"""Bridge between the new Django site and the old WordPress/WooCommerce database.

The old database is the main database of this project when ``DB_ENGINE=mysql``.
Django creates its own tables next to the ``wp_*`` tables and never changes the
old schema. This module has two jobs:

* ``sync_from_wordpress`` copies every product, variation, category, article,
  comment, user and image reference from the ``wp_*`` tables into the models
  used by the new site.
* ``push_*`` writes changes made in the new Django admin back to the same
  ``wp_posts`` / ``wp_postmeta`` / ``wp_terms`` rows, so a product added in the
  new panel is filled into the old database with the old field names.

The raw SQL uses only portable ``%s`` placeholders and Django's quoted table
names, so it works on MariaDB/MySQL (production) and SQLite (tests).
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.utils import timezone
from django.utils.html import strip_tags

from .catalog import category_visual, static_sub_visuals
from .models import (
    Article,
    BlogCategory,
    Category,
    ClientCompany,
    Comment,
    HomePageSettings,
    Product,
    ProductImage,
    ProductSize,
    Project,
    Tag,
    normalize_slug,
    smart_truncate,
)

# Keys that hold page-builder blobs and are not useful as product fields.
_COMPACT_SKIP_PREFIXES = ("_elementor",)
_COMPACT_SKIP_KEYS = {"_edit_lock", "_edit_last", "_wp_old_slug"}


# ---------------------------------------------------------------------------
# Raw database helpers
# ---------------------------------------------------------------------------

def wp_table(name: str) -> str:
    return f"{getattr(settings, 'WORDPRESS_TABLE_PREFIX', 'wp_')}{name}"


def _q(name: str) -> str:
    return connection.ops.quote_name(name)


def _fetchall(sql: str, params=None) -> list[dict[str, Any]]:
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        columns = [col[0] for col in cursor.description] if cursor.description else []
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _fetchone(sql: str, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        columns = [col[0] for col in cursor.description] if cursor.description else []
        row = cursor.fetchone()
        return dict(zip(columns, row)) if row else None


def _execute(sql: str, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        return cursor


def legacy_table_names() -> list[str]:
    prefix = getattr(settings, "WORDPRESS_TABLE_PREFIX", "wp_")
    try:
        names = connection.introspection.table_names()
    except Exception:
        return []
    return sorted(name for name in names if name.startswith(prefix))


def wordpress_available() -> bool:
    """True when the connected database really contains the old wp_posts table."""
    return wp_table("posts") in legacy_table_names()


def _wp_insert(table_name: str, data: dict[str, Any]) -> int:
    columns = list(data.keys())
    sql = (
        f"INSERT INTO {_q(wp_table(table_name))} "
        f"({', '.join(_q(c) for c in columns)}) "
        f"VALUES ({', '.join(['%s'] * len(columns))})"
    )
    with connection.cursor() as cursor:
        cursor.execute(sql, [data[c] for c in columns])
        return int(cursor.lastrowid or 0)


def _wp_update(table_name: str, data: dict[str, Any], where: dict[str, Any]) -> int:
    if not data or not where:
        return 0
    set_sql = ", ".join(f"{_q(c)} = %s" for c in data)
    where_sql = " AND ".join(f"{_q(c)} = %s" for c in where)
    sql = f"UPDATE {_q(wp_table(table_name))} SET {set_sql} WHERE {where_sql}"
    params = [*data.values(), *where.values()]
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def _wp_post_exists(post_id: int) -> bool:
    row = _fetchone(
        f"SELECT ID FROM {_q(wp_table('posts'))} WHERE ID = %s",
        [post_id],
    )
    return bool(row)


def _set_meta(post_id: int, key: str, value) -> None:
    if value is None:
        clean = None
    elif isinstance(value, str):
        clean = value
    else:
        clean = str(value)
    existing = _fetchone(
        f"SELECT meta_id FROM {_q(wp_table('postmeta'))} "
        "WHERE post_id = %s AND meta_key = %s ORDER BY meta_id DESC LIMIT 1",
        [post_id, key],
    )
    if existing:
        # The legacy dump has duplicate meta rows for some keys (for example
        # _price on variable products). Update all of them so WordPress always
        # reads the value saved in the new panel.
        _wp_update("postmeta", {"meta_value": clean}, {"post_id": post_id, "meta_key": key})
    else:
        _wp_insert("postmeta", {"post_id": post_id, "meta_key": key, "meta_value": clean})


def _set_term_meta(term_id: int, key: str, value) -> None:
    clean = "" if value is None else str(value)
    existing = _fetchone(
        f"SELECT meta_id FROM {_q(wp_table('termmeta'))} "
        "WHERE term_id = %s AND meta_key = %s ORDER BY meta_id DESC LIMIT 1",
        [term_id, key],
    )
    if existing:
        _wp_update("termmeta", {"meta_value": clean}, {"term_id": term_id, "meta_key": key})
    else:
        _wp_insert("termmeta", {"term_id": term_id, "meta_key": key, "meta_value": clean})


def _wp_datetime(value, gmt: bool = False) -> str:
    if value is None:
        value = timezone.now()
    if timezone.is_naive(value):
        value = timezone.make_aware(value, timezone.get_current_timezone())
    if gmt:
        value = value.astimezone(dt_timezone.utc)
    else:
        value = timezone.localtime(value)
    return value.strftime("%Y-%m-%d %H:%M:%S")


def _parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        text = str(value).strip()
        if not text or text.startswith("0000"):
            return None
        try:
            dt = datetime.fromisoformat(text)
        except ValueError:
            return None
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def _to_int(value, default=0) -> int:
    if value is None or value == "":
        return default
    try:
        return int(Decimal(str(value).replace(",", "")))
    except (InvalidOperation, ValueError, TypeError):
        return default


def _plain(value) -> str:
    text = strip_tags(str(value or ""))
    return " ".join(text.replace("\xa0", " ").split())


def _compact_value(value, limit: int = 1200):
    if value is None:
        return None
    text = str(value)
    if len(text) > limit:
        return text[:limit] + "…"
    return text


def _compact_meta(meta: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for key, value in meta.items():
        if key in _COMPACT_SKIP_KEYS or any(key.startswith(p) for p in _COMPACT_SKIP_PREFIXES):
            continue
        out[key] = _compact_value(value)
    return out


def _clean_slug(value, fallback: str, max_length: int = 60) -> str:
    raw = unquote(str(value or "")).strip()
    slug = normalize_slug(raw, max_length=max_length)
    if not slug:
        slug = normalize_slug(fallback, max_length=max_length)
    return slug or secrets.token_hex(4)


def _unique_slug(model_cls, base: str, max_length: int = 60, exclude_pk=None, extra_filter=None) -> str:
    slug = normalize_slug(unquote(str(base or "")), max_length=max_length) or secrets.token_hex(4)
    qs = model_cls.objects.all()
    if extra_filter:
        qs = qs.filter(**extra_filter)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    if not qs.filter(slug=slug).exists():
        return slug
    base_slug = slug
    index = 2
    while True:
        suffix = f"-{index}"
        candidate = f"{base_slug[: max_length - len(suffix)]}{suffix}"
        if not qs.filter(slug=candidate).exists():
            return candidate
        index += 1


def _attachment_url(attachment: dict[str, Any] | None) -> str:
    if not attachment:
        return ""
    guid = str(attachment.get("guid") or "").strip()
    if not guid:
        attached = str(attachment.get("attached_file") or "").strip()
        if attached:
            guid = f"/wp-content/uploads/{attached}"
    if not guid:
        return ""
    base = str(getattr(settings, "LEGACY_MEDIA_URL", "") or "").rstrip("/")
    if not base:
        return guid
    path = urlsplit(guid).path
    if not path:
        return guid
    return f"{base}{quote(unquote(path), safe='/')}"


def _user_for_wp(wp_users: list[dict[str, Any]], fallback_author=None):
    User = get_user_model()
    mapping: dict[int, Any] = {}
    for row in wp_users:
        username = (row.get("user_login") or f"wp_{row.get('ID')}").strip()[:150]
        email = (row.get("user_email") or "").strip()
        display = (row.get("display_name") or username).strip()
        user = User.objects.filter(username=username).first()
        if user is None and email:
            user = User.objects.filter(email__iexact=email).first()
        if user is None:
            user = User(username=username, email=email)
            user.set_unusable_password()
            user.is_active = True
            user.save()
        update_fields = []
        if display and not user.first_name:
            user.first_name = display[:150]
            update_fields.append("first_name")
        if email and not user.email:
            user.email = email
            update_fields.append("email")
        if update_fields:
            user.save(update_fields=update_fields)
        mapping[int(row["ID"])] = user
    if not mapping:
        user = fallback_author
        if user is None:
            user = User.objects.filter(is_superuser=True).first() or User.objects.first()
        if user is None:
            user = User(username="editor", first_name="تیم تحریریه")
            user.set_unusable_password()
            user.save()
        mapping[0] = user
    return mapping


# ---------------------------------------------------------------------------
# Read WordPress data
# ---------------------------------------------------------------------------

def _load_legacy_data():
    posts = _fetchall(
        f"SELECT * FROM {_q(wp_table('posts'))} "
        "WHERE post_type IN ('product','product_variation','post','page','attachment')"
    )
    postmeta_rows = _fetchall(
        f"SELECT pm.meta_id, pm.post_id, pm.meta_key, pm.meta_value "
        f"FROM {_q(wp_table('postmeta'))} pm "
        f"JOIN {_q(wp_table('posts'))} p ON p.ID = pm.post_id "
        "WHERE p.post_type IN ('product','product_variation','post') "
        "AND pm.meta_key NOT LIKE %s ORDER BY pm.meta_id",
        ["_elementor_%"],
    )
    meta: dict[int, dict[str, Any]] = {}
    for row in postmeta_rows:
        pid = int(row["post_id"])
        key = row["meta_key"] or ""
        meta.setdefault(pid, {})[key] = row["meta_value"]

    terms = {int(r["term_id"]): r for r in _fetchall(
        f"SELECT * FROM {_q(wp_table('terms'))}"
    )}
    taxonomies = _fetchall(f"SELECT * FROM {_q(wp_table('term_taxonomy'))}")
    termmeta: dict[int, dict[str, Any]] = {}
    for row in _fetchall(f"SELECT * FROM {_q(wp_table('termmeta'))} ORDER BY meta_id"):
        termmeta.setdefault(int(row["term_id"]), {})[row["meta_key"] or ""] = row["meta_value"]
    relationships: dict[int, list[int]] = {}
    for row in _fetchall(f"SELECT * FROM {_q(wp_table('term_relationships'))}"):
        relationships.setdefault(int(row["object_id"]), []).append(int(row["term_taxonomy_id"]))

    attr_taxonomies = {}
    for row in _fetchall(f"SELECT * FROM {_q(wp_table('woocommerce_attribute_taxonomies'))}"):
        attr_taxonomies[f"pa_{row['attribute_name']}"] = row

    users = []
    try:
        users = _fetchall(f"SELECT * FROM {_q(wp_table('users'))}")
    except Exception:
        users = []

    comments = []
    try:
        comments = _fetchall(f"SELECT * FROM {_q(wp_table('comments'))} ORDER BY comment_ID")
    except Exception:
        comments = []

    attachments = {
        int(r["ID"]): r for r in posts if r.get("post_type") == "attachment"
    }
    # Optional attachment path/alt meta, read separately to keep the main query light.
    for row in _fetchall(
        f"SELECT meta_id, post_id, meta_key, meta_value FROM {_q(wp_table('postmeta'))} "
        "WHERE meta_key IN ('_wp_attached_file', '_wp_attachment_image_alt') ORDER BY meta_id"
    ):
        pid = int(row["post_id"])
        if pid in attachments:
            attachments[pid][row["meta_key"]] = row["meta_value"]

    return {
        "posts": posts,
        "meta": meta,
        "terms": terms,
        "taxonomies": taxonomies,
        "termmeta": termmeta,
        "relationships": relationships,
        "attr_taxonomies": attr_taxonomies,
        "users": users,
        "comments": comments,
        "attachments": attachments,
    }


def _term_taxonomy_lookup(data):
    """Maps term_taxonomy_id -> {taxonomy_row, term_name, term_slug}."""
    terms = data["terms"]
    out = {}
    for row in data["taxonomies"]:
        term = terms.get(int(row["term_id"]), {})
        out[int(row["term_taxonomy_id"])] = {
            "taxonomy": row["taxonomy"],
            "term_id": int(row["term_id"]),
            "name": term.get("name") or "",
            "slug": term.get("slug") or "",
            "description": row.get("description") or "",
            "parent": int(row.get("parent") or 0),
            "count": int(row.get("count") or 0),
            "term_taxonomy_id": int(row["term_taxonomy_id"]),
        }
    return out


# ---------------------------------------------------------------------------
# Import into the new Django models
# ---------------------------------------------------------------------------

def _clear_content():
    HomePageSettings.objects.all().delete()
    ProductImage.objects.all().delete()
    ProductSize.objects.all().delete()
    Product.objects.all().delete()
    Category.objects.all().delete()
    Comment.objects.all().delete()
    Article.objects.all().delete()
    BlogCategory.objects.all().delete()
    Tag.objects.all().delete()
    ClientCompany.objects.all().delete()
    Project.objects.all().delete()


def _import_categories(data):
    terms = data["terms"]
    termmeta = data["termmeta"]
    visual_defaults = static_sub_visuals()
    tt_lookup = _term_taxonomy_lookup(data)
    attachments = data["attachments"]

    product_cat_rows = [row for row in tt_lookup.values() if row["taxonomy"] == "product_cat"]
    product_cat_rows.sort(key=lambda r: (_to_int(termmeta.get(r["term_id"], {}).get("order"), 0), r["term_id"]))

    categories_by_legacy: dict[int, Category] = {}
    created = 0
    for index, row in enumerate(product_cat_rows):
        term_id = row["term_id"]
        title = (row["name"] or "").strip()[:80]
        if not title:
            title = f"دسته {term_id}"
        raw_slug = _clean_slug(row["slug"], title, max_length=60)
        visual = category_visual(raw_slug, title)
        raw_desc = row.get("description") or ""
        short_desc = _plain(raw_desc)[:400]
        short_title = title.split("؛")[0].split("|")[0].strip() or title
        meta = termmeta.get(term_id, {})
        thumb_id = _to_int(meta.get("thumbnail_id"), 0)
        legacy_image = _attachment_url(attachments.get(thumb_id)) if thumb_id else ""

        obj = Category.objects.filter(legacy_id=term_id).first()
        if obj is None:
            obj = Category(legacy_id=term_id)
            created += 1
        obj.slug = _unique_slug(Category, raw_slug, max_length=60, exclude_pk=obj.pk)
        obj.title = title
        obj.short = short_title[:60]
        obj.icon = visual["icon"]
        obj.image = visual["image"]
        obj.caption = visual["caption"][:140]
        obj.description = short_desc
        obj.legacy_description = raw_desc
        obj.legacy_image_url = legacy_image
        obj.legacy_meta = {
            "term_id": term_id,
            "term_taxonomy_id": row["term_taxonomy_id"],
            "parent": row["parent"],
            "count": row["count"],
            "termmeta": {k: _compact_value(v) for k, v in meta.items()},
        }
        obj.is_active = True
        obj.sort_order = _to_int(meta.get("order"), index)
        obj.save()
        categories_by_legacy[term_id] = obj

    # Any product_cat parent (all current rows are flat, kept for other dumps).
    for row in product_cat_rows:
        parent_id = row["parent"]
        if parent_id and parent_id in categories_by_legacy and row["term_id"] in categories_by_legacy:
            # Category model has no parent field; keep the relation in legacy_meta.
            obj = categories_by_legacy[row["term_id"]]
            meta = dict(obj.legacy_meta or {})
            meta["parent_slug"] = categories_by_legacy[parent_id].slug
            obj.legacy_meta = meta
            obj.save(update_fields=["legacy_meta"])

    # Fallback category for products without a product_cat term.
    fallback, _ = Category.objects.get_or_create(
        slug="uncategorized",
        defaults={
            "title": "دسته‌بندی نشده",
            "short": "دسته‌بندی نشده",
            "icon": "i-layers",
            "image": "img/categories/wall-guard.webp",
            "caption": "دسته‌بندی محصولات",
            "description": "محصولات بدون دسته‌بندی در دیتابیس قبلی",
            "is_active": True,
            "sort_order": 999,
        },
    )
    return categories_by_legacy, fallback, created


def _product_attribute_specs(post_id, data, tt_lookup):
    specs = []
    seen = set()
    rels = data["relationships"].get(post_id, [])
    attrs = data["attr_taxonomies"]
    grouped: dict[str, list[str]] = {}
    for tt_id in rels:
        tt = tt_lookup.get(tt_id)
        if not tt or not tt["taxonomy"].startswith("pa_"):
            continue
        taxonomy = tt["taxonomy"]
        value = (tt["name"] or "").strip()
        if not value:
            continue
        grouped.setdefault(taxonomy, [])
        if value not in grouped[taxonomy]:
            grouped[taxonomy].append(value)
    for taxonomy, values in grouped.items():
        attr = attrs.get(taxonomy, {})
        label = (attr.get("attribute_label") or taxonomy.replace("pa_", "").replace("_", " ")).strip()
        key = (label, "، ".join(values))
        if key in seen:
            continue
        seen.add(key)
        specs.append({"label": label, "value": "، ".join(values)})
    return specs


def _import_products(data, categories_by_legacy, fallback_category, tt_lookup):
    posts = data["posts"]
    meta = data["meta"]
    attachments = data["attachments"]
    terms = data["terms"]
    relationships = data["relationships"]
    termmeta = data["termmeta"]
    tt_lookup = tt_lookup

    products = [row for row in posts if row.get("post_type") == "product"]
    variations = [row for row in posts if row.get("post_type") == "product_variation"]
    variations_by_parent: dict[int, list[dict[str, Any]]] = {}
    for row in variations:
        variations_by_parent.setdefault(int(row.get("post_parent") or 0), []).append(row)

    # term lookup by (taxonomy, slug) for variation attributes (stored URL encoded).
    attr_terms: dict[tuple[str, str], dict[str, Any]] = {}
    for row in data["taxonomies"]:
        term = terms.get(int(row["term_id"]), {})
        slug_raw = str(term.get("slug") or "")
        attr_terms[(row["taxonomy"], slug_raw)] = {
            "name": term.get("name") or unquote(slug_raw),
            "slug": slug_raw,
        }
        attr_terms[(row["taxonomy"], unquote(slug_raw))] = attr_terms[(row["taxonomy"], slug_raw)]

    categories_cache = list(Category.objects.all())
    imported = 0
    sizes_created = 0
    images_created = 0
    for post in products:
        pid = int(post["ID"])
        pm = meta.get(pid, {})
        status = (post.get("post_status") or "publish").strip()
        cat_ids = []
        product_tags = []
        brand = ""
        for tt_id in relationships.get(pid, []):
            tt = tt_lookup.get(tt_id)
            if not tt:
                continue
            if tt["taxonomy"] == "product_cat":
                cat_ids.append(tt["term_id"])
            elif tt["taxonomy"] == "product_tag":
                product_tags.append(tt["name"])
            elif tt["taxonomy"] == "product_brand":
                brand = tt["name"] or brand
        all_cats = []
        for cat_term_id in cat_ids:
            cat_obj = categories_by_legacy.get(cat_term_id)
            if cat_obj and cat_obj not in all_cats:
                all_cats.append(cat_obj)
        category = all_cats[0] if all_cats else fallback_category

        title = (post.get("post_title") or "").strip()[:160] or f"محصول {pid}"
        raw_slug = _clean_slug(post.get("post_name"), title, max_length=60)

        price = _to_int(pm.get("_price"), 0)
        regular = _to_int(pm.get("_regular_price"), 0) or None
        sale = _to_int(pm.get("_sale_price"), 0) or None
        sku = str(pm.get("_sku") or "").strip()[:100]
        excerpt_raw = post.get("post_excerpt") or ""
        content_raw = post.get("post_content") or ""
        excerpt_plain = _plain(excerpt_raw)
        content_plain = _plain(content_raw)
        summary = (excerpt_plain or str(pm.get("_yoast_wpseo_metadesc") or "") or content_plain)[:255]
        intro = content_plain[:600]
        # Keep the plain paragraphs after the first one for API/schema consumers.
        paragraphs = [p.strip() for p in _plain(content_raw).split("  ") if p.strip()]
        if not paragraphs:
            paragraphs = [p.strip() for p in content_plain.split("\n") if p.strip()]
        description = "\n".join(paragraphs[1:]) if len(paragraphs) > 1 else ""
        style = (product_tags[0] if product_tags else brand or "").strip()[:120]
        thumb_id = _to_int(pm.get("_thumbnail_id"), 0)
        image_url = _attachment_url(attachments.get(thumb_id)) if thumb_id else ""
        specs = _product_attribute_specs(pid, data, tt_lookup)
        post_type_meta = pm.get("_product_type")
        legacy_attrs = {k: v for k, v in _compact_meta(pm).items()}
        legacy_attrs.update({
            "product_cats": [tt_lookup[t]["name"] for t in relationships.get(pid, []) if t in tt_lookup and tt_lookup[t]["taxonomy"] == "product_cat"],
            "product_tags": product_tags,
            "brand": brand,
            "variation_ids": [int(v["ID"]) for v in variations_by_parent.get(pid, [])],
        })

        obj = Product.objects.filter(legacy_id=pid).first()
        if obj is None:
            obj = Product(legacy_id=pid)
        obj.category = category
        obj.slug = _unique_slug(Product, raw_slug, max_length=60, exclude_pk=obj.pk)
        obj.title = title
        obj.style = style
        obj.price = price
        obj.unit = "عدد"
        obj.summary = summary
        obj.intro = intro
        obj.description = description
        obj.design = style
        obj.usage = ""
        obj.sub_slug = ""
        obj.sub_title = ""
        obj.specs = specs
        obj.legacy_status = status
        obj.legacy_content = content_raw
        obj.legacy_excerpt = excerpt_raw
        obj.legacy_sku = sku
        obj.legacy_regular_price = regular
        obj.legacy_sale_price = sale
        obj.legacy_stock_status = str(pm.get("_stock_status") or "instock")[:20]
        stock = pm.get("_stock")
        obj.legacy_stock_qty = _to_int(stock) if stock not in (None, "") else None
        obj.legacy_total_sales = _to_int(pm.get("total_sales"), 0)
        obj.legacy_brand = brand[:160]
        obj.legacy_image_url = image_url
        obj.legacy_meta = legacy_attrs
        obj.is_active = status == "publish"
        obj.sort_order = int(post.get("menu_order") or 0)
        obj.save()
        obj.extra_categories.set([c for c in all_cats if c.pk != category.pk])
        imported += 1

        created_dt = _parse_datetime(post.get("post_date"))
        updated_dt = _parse_datetime(post.get("post_modified")) or created_dt
        update_kwargs = {}
        if created_dt:
            update_kwargs["created_at"] = created_dt
        if updated_dt:
            update_kwargs["updated_at"] = updated_dt
        if update_kwargs:
            Product.objects.filter(pk=obj.pk).update(**update_kwargs)

        # Variations -> ProductSize rows (the new site calls them sizes).
        var_rows = sorted(
            variations_by_parent.get(pid, []),
            key=lambda v: (int(v.get("menu_order") or 0), int(v.get("ID") or 0)),
        )
        size_objs = []
        for v_index, var in enumerate(var_rows):
            vid = int(var["ID"])
            vm = meta.get(vid, {})
            attr_values = []
            for key, value in vm.items():
                if not key.startswith("attribute_"):
                    continue
                taxonomy = key[len("attribute_"):]
                if taxonomy not in ("pa_height",):
                    taxonomy = "pa_height"
                raw_value = str(value or "").strip()
                term_info = attr_terms.get((taxonomy, raw_value)) or attr_terms.get((taxonomy, unquote(raw_value)))
                label = data["attr_taxonomies"].get(taxonomy, {}).get("attribute_label") or "سایز"
                value_label = (term_info or {}).get("name") or unquote(raw_value).replace("-", " ").strip()
                if value_label:
                    attr_values.append((label, value_label, raw_value))
            if attr_values:
                size_title = " / ".join(v[1] for v in attr_values)[:80]
                size_slug_source = attr_values[0][2] or attr_values[0][1]
            else:
                suffix = title + " - "
                size_title = (var.get("post_title") or "").replace(suffix, "").strip()[:80] or f"سایز {v_index + 1}"
                size_slug_source = var.get("post_name") or size_title
            vprice = _to_int(vm.get("_price"), 0) or _to_int(vm.get("_regular_price"), 0) or price
            vsize = ProductSize.objects.filter(legacy_id=vid).first()
            if vsize is None:
                vsize = ProductSize(legacy_id=vid, product=obj)
            else:
                vsize.product = obj
            vsize.slug = _unique_slug(
                ProductSize, _clean_slug(size_slug_source, size_title, max_length=40),
                max_length=40, exclude_pk=vsize.pk, extra_filter={"product": obj},
            )
            vsize.title = size_title
            vsize.price = vprice
            vsize.unit = "عدد"
            vsize.description = ""
            vsize.specs = [{"label": label, "value": val} for label, val, _ in attr_values]
            vsize.badge = ""
            vsize.is_active = str(var.get("post_status") or "publish") == "publish"
            vsize.sort_order = int(var.get("menu_order") or v_index)
            vsize.legacy_meta = _compact_meta(vm)
            vsize.save()
            size_objs.append(vsize)
            sizes_created += 1

        if size_objs:
            default = min(
                [s for s in size_objs if s.is_active and s.price > 0] or size_objs,
                key=lambda s: (s.price if s.price > 0 else 10**18, s.sort_order, s.pk),
            )
            ProductSize.objects.filter(product=obj).exclude(pk=default.pk).update(is_default=False)
            ProductSize.objects.filter(pk=default.pk).update(is_default=True)
            if obj.price == 0:
                Product.objects.filter(pk=obj.pk).update(price=default.price)
                obj.price = default.price

        # Main image is stored as a remote URL in legacy_image_url, gallery in ProductImage rows.
        gallery_raw = str(pm.get("_product_image_gallery") or "").strip()
        gallery_ids = []
        if gallery_raw:
            for token in gallery_raw.split(","):
                token = token.strip()
                if token.isdigit():
                    gallery_ids.append(int(token))
        for g_index, att_id in enumerate(gallery_ids):
            att = attachments.get(att_id)
            url = _attachment_url(att)
            if not url:
                continue
            gi = ProductImage.objects.filter(product=obj, legacy_id=att_id).first()
            if gi is None:
                gi = ProductImage(product=obj, legacy_id=att_id)
            gi.legacy_url = url
            gi.alt = (att.get("_wp_attachment_image_alt") or att.get("post_title") or title)[:160] if att else title
            gi.sort_order = g_index
            gi.save()
            images_created += 1

    if fallback_category.legacy_id is None and not Product.objects.filter(category=fallback_category).exists():
        fallback_category.delete()

    return imported, sizes_created, images_created


def _import_terms_for_blog(data, tt_lookup):
    terms = data["terms"]
    termmeta = data["termmeta"]
    by_term: dict[int, BlogCategory] = {}
    for row in tt_lookup.values():
        if row["taxonomy"] != "category":
            continue
        tid = row["term_id"]
        name = (row["name"] or "").strip()[:200] or f"دسته {tid}"
        obj = BlogCategory.objects.filter(legacy_id=tid).first()
        if obj is None:
            obj = BlogCategory(legacy_id=tid)
        obj.name = name
        obj.slug = _unique_slug(BlogCategory, _clean_slug(row["slug"], name, max_length=200), max_length=200, exclude_pk=obj.pk)
        obj.legacy_description = row.get("description") or ""
        obj.legacy_meta = {
            "term_taxonomy_id": row["term_taxonomy_id"],
            "count": row["count"],
            "termmeta": {k: _compact_value(v) for k, v in termmeta.get(tid, {}).items()},
        }
        obj.is_active = True
        obj.save()
        by_term[tid] = obj

    tags_by_term: dict[int, Tag] = {}
    for row in tt_lookup.values():
        if row["taxonomy"] != "post_tag":
            continue
        tid = row["term_id"]
        name = (row["name"] or "").strip()[:50] or f"برچسب {tid}"
        obj = Tag.objects.filter(legacy_id=tid).first()
        if obj is None:
            obj = Tag(legacy_id=tid)
        existing_name = Tag.objects.filter(name=name).exclude(pk=obj.pk).first()
        if existing_name:
            obj.name = f"{name[:44]} {tid}"[:50]
        else:
            obj.name = name
        obj.slug = _unique_slug(Tag, _clean_slug(row["slug"], name, max_length=50), max_length=50, exclude_pk=obj.pk)
        obj.legacy_meta = {
            "term_taxonomy_id": row["term_taxonomy_id"],
            "count": row["count"],
        }
        obj.save()
        tags_by_term[tid] = obj
    return by_term, tags_by_term


def _import_articles(data, tt_lookup, wp_users):
    posts = data["posts"]
    meta = data["meta"]
    attachments = data["attachments"]
    relationships = data["relationships"]
    termmeta = data["termmeta"]
    author_map = _user_for_wp(wp_users)
    fallback_author = next(iter(author_map.values()))
    blog_cats, tags = _import_terms_for_blog(data, tt_lookup)

    articles_by_legacy: dict[int, Article] = {}
    imported = 0
    for post in posts:
        if post.get("post_type") != "post":
            continue
        status = (post.get("post_status") or "publish").strip()
        if status in ("auto-draft", "trash", "inherit"):
            continue
        pid = int(post["ID"])
        pm = meta.get(pid, {})
        title = (post.get("post_title") or "").strip()[:300] or f"مقاله {pid}"
        raw_slug = _clean_slug(post.get("post_name"), title, max_length=300)
        content = post.get("post_content") or ""
        excerpt_raw = post.get("post_excerpt") or ""
        excerpt_plain = _plain(excerpt_raw)
        content_plain = _plain(content)
        meta_desc = str(pm.get("_yoast_wpseo_metadesc") or pm.get("rank_math_description") or "").strip()
        summary = (excerpt_plain or meta_desc or content_plain[:180])[:900]
        short_description = excerpt_plain[:500]
        meta_title = str(pm.get("_yoast_wpseo_title") or pm.get("rank_math_title") or "").strip()[:150]
        meta_description = (meta_desc or summary)[:300]
        meta_keywords = str(
            pm.get("_yoast_wpseo_focuskw") or pm.get("rank_math_focus_keyword") or ""
        ).strip()[:300]
        reading_raw = pm.get("_yoast_wpseo_estimated-reading-time-minutes")
        try:
            reading_time = str(max(1, int(float(reading_raw)))) if reading_raw else str(max(1, len(content_plain.split()) // 200))
        except (TypeError, ValueError):
            reading_time = str(max(1, len(content_plain.split()) // 200))
        thumb_id = _to_int(pm.get("_thumbnail_id"), 0)
        image_url = _attachment_url(attachments.get(thumb_id)) if thumb_id else ""
        att = attachments.get(thumb_id) if thumb_id else None
        image_alt = (att.get("_wp_attachment_image_alt") or att.get("post_title") or title)[:250] if att else title[:250]
        view = _to_int(pm.get("ekit_post_views_count") or pm.get("post_views_count"), 0)
        author = author_map.get(int(post.get("post_author") or 0)) or fallback_author

        cat_term_ids = []
        tag_term_ids = []
        for tt_id in relationships.get(pid, []):
            tt = tt_lookup.get(tt_id)
            if not tt:
                continue
            if tt["taxonomy"] == "category":
                cat_term_ids.append(tt["term_id"])
            elif tt["taxonomy"] == "post_tag":
                tag_term_ids.append(tt["term_id"])

        obj = Article.objects.filter(legacy_id=pid).first()
        if obj is None:
            obj = Article(legacy_id=pid)
        obj.title = title
        obj.slug = _unique_slug(Article, raw_slug, max_length=300, exclude_pk=obj.pk)
        obj.author = author
        obj.reading_time = reading_time
        obj.summary = summary
        obj.content = content
        obj.short_description = short_description
        obj.image_alt = image_alt
        obj.legacy_status = status
        obj.legacy_image_url = image_url
        obj.legacy_excerpt = excerpt_raw
        obj.legacy_meta = _compact_meta(pm)
        obj.is_published = status == "publish"
        obj.view = max(0, view)
        obj.status = Article.Status.NORMAL
        obj.art_type = Article.ArtType.ARTICLE
        obj.meta_title = meta_title or title[:150]
        obj.meta_description = meta_description
        obj.meta_keywords = meta_keywords
        obj.published_at = _parse_datetime(post.get("post_date")) if obj.is_published else None
        obj.save()
        obj.categories.set([blog_cats[tid] for tid in cat_term_ids if tid in blog_cats])
        obj.tags.set([tags[tid] for tid in tag_term_ids if tid in tags])
        created_dt = _parse_datetime(post.get("post_date"))
        updated_dt = _parse_datetime(post.get("post_modified")) or created_dt
        updates = {}
        if created_dt:
            updates["created_at"] = created_dt
        if updated_dt:
            updates["updated_at"] = updated_dt
        if updates:
            Article.objects.filter(pk=obj.pk).update(**updates)
        articles_by_legacy[pid] = obj
        imported += 1
    return articles_by_legacy, imported


def _import_comments(data, articles_by_legacy):
    imported = 0
    for row in data["comments"]:
        post_id = int(row.get("comment_post_ID") or 0)
        article = articles_by_legacy.get(post_id)
        if article is None:
            continue
        approved = str(row.get("comment_approved") or "0")
        ctype = str(row.get("comment_type") or "comment")
        if approved in ("spam", "trash") or ctype in ("trackback", "pingback"):
            continue
        cid = int(row["comment_ID"])
        obj = Comment.objects.filter(legacy_id=cid).first()
        if obj is None:
            obj = Comment(legacy_id=cid)
        obj.post = article
        obj.name = (row.get("comment_author") or "کاربر")[:150]
        email = (row.get("comment_author_email") or "").strip()
        obj.email = email or "user@example.com"
        obj.body = (row.get("comment_content") or "")[:2000]
        obj.active = approved == "1"
        obj.legacy_meta = {
            "approved": approved,
            "type": ctype,
            "url": row.get("comment_author_url") or "",
            "ip": row.get("comment_author_IP") or "",
            "user_id": row.get("user_id") or 0,
            "parent": row.get("comment_parent") or 0,
        }
        obj.save()
        created_dt = _parse_datetime(row.get("comment_date"))
        if created_dt:
            Comment.objects.filter(pk=obj.pk).update(created_at=created_dt)
        imported += 1
    return imported


def _setup_homepage():
    settings_row, _ = HomePageSettings.objects.get_or_create(pk=1)
    products = list(
        Product.objects.filter(is_active=True)
        .order_by("-legacy_total_sales", "sort_order", "id")
    )
    with_image_and_price = [p for p in products if p.image_url and p.price > 0]
    best = (with_image_and_price or products)[:6]
    settings_row.best_sellers.set(best)
    articles = list(
        Article.objects.filter(is_published=True)
        .order_by("-published_at", "-created_at", "-id")[:4]
    )
    settings_row.articles.set(articles)
    settings_row.projects.clear()
    return len(best), len(articles)


def sync_from_wordpress(reset: bool = False) -> dict[str, int]:
    """Copy the old WordPress data into the new Django tables.

    Idempotent: rows are matched by ``legacy_id``. With ``reset=True`` the
    starter demo content of the new site is removed first (used on the first
    migration on the old database).
    """
    if not wordpress_available():
        return {"available": 0, "categories": 0, "products": 0, "sizes": 0, "articles": 0, "comments": 0}
    data = _load_legacy_data()
    if reset:
        _clear_content()
    tt_lookup = _term_taxonomy_lookup(data)
    categories_by_legacy, fallback_category, cat_count = _import_categories(data)
    product_count, size_count, image_count = _import_products(
        data, categories_by_legacy, fallback_category, tt_lookup
    )
    from .category_hierarchy import apply_category_hierarchy

    apply_category_hierarchy(Category, Product)
    articles_by_legacy, article_count = _import_articles(data, tt_lookup, data["users"])
    comment_count = _import_comments(data, articles_by_legacy)
    best_count, home_article_count = _setup_homepage()
    return {
        "available": 1,
        "categories": cat_count,
        "products": product_count,
        "sizes": size_count,
        "images": image_count,
        "articles": article_count,
        "comments": comment_count,
        "best_sellers": best_count,
        "home_articles": home_article_count,
    }


# ---------------------------------------------------------------------------
# Write back from Django admin to the old tables
# ---------------------------------------------------------------------------

def _default_wp_author_id() -> int:
    row = _fetchone(f"SELECT ID FROM {_q(wp_table('users'))} ORDER BY ID LIMIT 1")
    return int(row["ID"]) if row else 1


def _wp_post_name_unique(post_type: str, base_slug: str, exclude_id: int | None = None) -> str:
    slug = _clean_slug(base_slug, base_slug, max_length=200) or secrets.token_hex(4)
    index = 2
    while True:
        sql = (
            f"SELECT ID FROM {_q(wp_table('posts'))} "
            "WHERE post_type = %s AND post_name = %s"
        )
        params = [post_type, slug]
        if exclude_id:
            sql += " AND ID <> %s"
            params.append(exclude_id)
        if not _fetchone(sql, params):
            return slug
        suffix = f"-{index}"
        slug = f"{slug[:200 - len(suffix)]}{suffix}"
        index += 1


def _ensure_wp_attachment(image_field, alt: str, parent_id: int, title: str) -> int | None:
    """Create a WordPress attachment row for an uploaded Django image."""
    if not image_field:
        return None
    name = getattr(image_field, "name", "") or ""
    if not name:
        return None
    try:
        url = image_field.url
    except ValueError:
        return None
    if not url.startswith(("http://", "https://")):
        url = f"{settings.SITE_URL.rstrip('/')}/{url.lstrip('/')}"
    mime = "image/webp"
    lower = name.lower()
    if lower.endswith((".jpg", ".jpeg")):
        mime = "image/jpeg"
    elif lower.endswith(".png"):
        mime = "image/png"
    existing = _fetchone(
        f"SELECT ID FROM {_q(wp_table('posts'))} "
        "WHERE post_type = 'attachment' AND guid = %s LIMIT 1",
        [url],
    )
    if existing:
        att_id = int(existing["ID"])
        _wp_update(
            "posts",
            {"post_title": (alt or title)[:255], "post_mime_type": mime, "post_parent": parent_id},
            {"ID": att_id},
        )
    else:
        att_id = _wp_insert("posts", {
            "post_author": _default_wp_author_id(),
            "post_date": _wp_datetime(None),
            "post_date_gmt": _wp_datetime(None, gmt=True),
            "post_content": "",
            "post_title": (alt or title)[:255],
            "post_excerpt": "",
            "post_status": "inherit",
            "comment_status": "closed",
            "ping_status": "closed",
            "post_password": "",
            "post_name": _clean_slug(name, title, max_length=200),
            "to_ping": "",
            "pinged": "",
            "post_modified": _wp_datetime(None),
            "post_modified_gmt": _wp_datetime(None, gmt=True),
            "post_content_filtered": "",
            "post_parent": parent_id,
            "guid": url,
            "menu_order": 0,
            "post_type": "attachment",
            "post_mime_type": mime,
            "comment_count": 0,
        })
    _set_meta(att_id, "_wp_attached_file", name)
    if alt:
        _set_meta(att_id, "_wp_attachment_image_alt", alt[:255])
    return att_id


def _product_content(product: Product) -> str:
    if (product.legacy_content or "").strip():
        return product.legacy_content
    parts = []
    if (product.intro or "").strip():
        parts.append(product.intro.strip())
    for line in (product.description or "").splitlines():
        line = line.strip()
        if line:
            parts.append(line)
    return "\n\n".join(parts)


def _product_excerpt(product: Product) -> str:
    if (product.legacy_excerpt or "").strip():
        return product.legacy_excerpt
    return product.summary or ""


def _push_product_terms(product: Product) -> None:
    if not product.legacy_id or not product.category_id:
        return
    categories = [product.category, *product.extra_categories.all()]
    term_tax_ids = []
    for category in categories:
        if not category.legacy_id:
            push_category(category)
        term_tax = _fetchone(
            f"SELECT term_taxonomy_id FROM {_q(wp_table('term_taxonomy'))} "
            "WHERE term_id = %s AND taxonomy = 'product_cat' LIMIT 1",
            [category.legacy_id],
        )
        if term_tax and int(term_tax["term_taxonomy_id"]) not in term_tax_ids:
            term_tax_ids.append(int(term_tax["term_taxonomy_id"]))
    if not term_tax_ids:
        return
    # Remove old product_cat relationships of this product only.
    with connection.cursor() as cursor:
        cursor.execute(
            f"SELECT tt.term_taxonomy_id FROM {_q(wp_table('term_relationships'))} tr "
            f"JOIN {_q(wp_table('term_taxonomy'))} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id "
            "WHERE tr.object_id = %s AND tt.taxonomy = 'product_cat'",
            [product.legacy_id],
        )
        old_ids = [row[0] for row in cursor.fetchall()]
    for old_tt in old_ids:
        _execute(
            f"DELETE FROM {_q(wp_table('term_relationships'))} "
            "WHERE object_id = %s AND term_taxonomy_id = %s",
            [product.legacy_id, old_tt],
        )
    for tt_id in term_tax_ids:
        exists = _fetchone(
            f"SELECT 1 AS ok FROM {_q(wp_table('term_relationships'))} "
            "WHERE object_id = %s AND term_taxonomy_id = %s",
            [product.legacy_id, tt_id],
        )
        if not exists:
            _wp_insert("term_relationships", {
                "object_id": product.legacy_id,
                "term_taxonomy_id": tt_id,
                "term_order": 0,
            })


def push_product(product: Product) -> int:
    """Insert or update the wp_posts row and its main meta for one product."""
    if not wordpress_available():
        return 0
    post_type = "product"
    post_id = int(product.legacy_id) if product.legacy_id else None
    if post_id and not _wp_post_exists(post_id):
        post_id = None
    status = product.legacy_status or ("publish" if product.is_active else "draft")
    if product.is_active and status not in ("publish", "private"):
        status = "publish"
    if not product.is_active and status == "publish":
        status = "draft"
    post_name = _wp_post_name_unique(post_type, product.slug, exclude_id=post_id)
    now_local = _wp_datetime(None)
    now_gmt = _wp_datetime(None, gmt=True)
    slug_url = f"{settings.SITE_URL.rstrip('/')}{product.get_absolute_url()}"
    data = {
        "post_content": _product_content(product),
        "post_title": product.title[:255],
        "post_excerpt": _product_excerpt(product),
        "post_status": status[:20],
        "comment_status": "closed",
        "post_name": post_name,
        "post_modified": now_local,
        "post_modified_gmt": now_gmt,
        "menu_order": int(product.sort_order or 0),
        "post_type": post_type,
        "guid": slug_url,
    }
    if post_id:
        _wp_update("posts", data, {"ID": post_id})
    else:
        data.update({
            "post_author": _default_wp_author_id(),
            "post_date": now_local,
            "post_date_gmt": now_gmt,
            "ping_status": "closed",
            "post_password": "",
            "to_ping": "",
            "pinged": "",
            "post_content_filtered": "",
            "post_parent": 0,
            "comment_count": 0,
            "post_mime_type": "",
        })
        post_id = _wp_insert("posts", data)
        Product.objects.filter(pk=product.pk).update(legacy_id=post_id)
        product.legacy_id = post_id

    _set_meta(post_id, "_price", str(product.price if product.price else "0"))
    _set_meta(post_id, "_regular_price", str(product.legacy_regular_price if product.legacy_regular_price is not None else product.price))
    _set_meta(post_id, "_sale_price", str(product.legacy_sale_price) if product.legacy_sale_price else "")
    _set_meta(post_id, "_sku", product.legacy_sku or "")
    _set_meta(post_id, "_stock_status", product.legacy_stock_status or "instock")
    _set_meta(post_id, "_stock", product.legacy_stock_qty if product.legacy_stock_qty is not None else "")
    _set_meta(post_id, "_manage_stock", "yes" if product.legacy_stock_qty is not None else "no")
    _set_meta(post_id, "total_sales", str(product.legacy_total_sales or 0))
    _set_meta(post_id, "_product_version", "11.2.3")
    _set_meta(post_id, "_tax_status", "taxable")
    _set_meta(post_id, "_virtual", "no")
    _set_meta(post_id, "_downloadable", "no")

    # Thumbnail: only replace when a new local image exists or when imported URL exists.
    if product.image:
        att_id = _ensure_wp_attachment(product.image, product.title, post_id, product.title)
        if att_id:
            _set_meta(post_id, "_thumbnail_id", str(att_id))
    elif product.legacy_image_url and not product.legacy_meta.get("_thumbnail_id"):
        # Keep a useful URL marker for new remote images.
        _set_meta(post_id, "_legacy_image_url", product.legacy_image_url)

    # Gallery meta from ProductImage rows.
    gallery_ids = []
    for image in product.images.all():
        if image.legacy_id:
            gallery_ids.append(str(image.legacy_id))
        elif image.image:
            att_id = _ensure_wp_attachment(image.image, image.alt or product.title, post_id, product.title)
            if att_id:
                ProductImage.objects.filter(pk=image.pk).update(legacy_id=att_id)
                gallery_ids.append(str(att_id))
    _set_meta(post_id, "_product_image_gallery", ",".join(gallery_ids))

    _push_product_terms(product)
    return post_id


def push_category(category: Category) -> int:
    """Insert or update a product_cat term (wp_terms + wp_term_taxonomy)."""
    if not wordpress_available():
        return 0
    slug = _clean_slug(category.slug or category.title, category.title, max_length=200)
    term_id = int(category.legacy_id) if category.legacy_id else None
    parent_term_id = 0
    if category.parent_id:
        parent = category.parent
        if not parent.legacy_id:
            push_category(parent)
        parent_term_id = int(parent.legacy_id or 0)
    existing = None
    if term_id:
        existing = _fetchone(
            f"SELECT term_id FROM {_q(wp_table('terms'))} WHERE term_id = %s",
            [term_id],
        )
    if existing:
        _wp_update("terms", {"name": category.title[:200], "slug": slug}, {"term_id": term_id})
        _wp_update(
            "term_taxonomy",
            {
                "description": category.legacy_description or category.description or "",
                "parent": parent_term_id,
            },
            {"term_id": term_id, "taxonomy": "product_cat"},
        )
    else:
        term_id = _wp_insert("terms", {"name": category.title[:200], "slug": slug, "term_group": 0})
        _wp_insert("term_taxonomy", {
            "term_id": term_id,
            "taxonomy": "product_cat",
            "description": category.legacy_description or category.description or "",
            "parent": parent_term_id,
            "count": 0,
        })
        Category.objects.filter(pk=category.pk).update(legacy_id=term_id)
        category.legacy_id = term_id
    _set_term_meta(term_id, "order", str(category.sort_order or 0))
    return term_id


def push_size(size: ProductSize) -> int:
    """Insert or update the WooCommerce variation row for one product size."""
    if not wordpress_available() or not size.product_id:
        return 0
    product = size.product
    if not product.legacy_id:
        push_product(product)
    post_type = "product_variation"
    var_id = int(size.legacy_id) if size.legacy_id else None
    if var_id and not _wp_post_exists(var_id):
        var_id = None
    post_name = _wp_post_name_unique(post_type, size.slug or size.title, exclude_id=var_id)
    now_local = _wp_datetime(None)
    now_gmt = _wp_datetime(None, gmt=True)
    title = f"{product.title} - {size.title}"[:255]
    data = {
        "post_content": size.description or "",
        "post_title": title,
        "post_excerpt": "",
        "post_status": "publish" if size.is_active else "private",
        "comment_status": "closed",
        "post_name": post_name,
        "post_modified": now_local,
        "post_modified_gmt": now_gmt,
        "post_parent": int(product.legacy_id or 0),
        "menu_order": int(size.sort_order or 0),
        "post_type": post_type,
    }
    if var_id:
        _wp_update("posts", data, {"ID": var_id})
    else:
        data.update({
            "post_author": _default_wp_author_id(),
            "post_date": now_local,
            "post_date_gmt": now_gmt,
            "ping_status": "closed",
            "post_password": "",
            "to_ping": "",
            "pinged": "",
            "post_content_filtered": "",
            "guid": f"{settings.SITE_URL.rstrip('/')}{product.get_absolute_url()}",
            "comment_count": 0,
            "post_mime_type": "",
        })
        var_id = _wp_insert("posts", data)
        ProductSize.objects.filter(pk=size.pk).update(legacy_id=var_id)
        size.legacy_id = var_id
    _set_meta(var_id, "_price", str(size.price if size.price else "0"))
    _set_meta(var_id, "_regular_price", str(size.price if size.price else "0"))
    _set_meta(var_id, "_sale_price", "")
    _set_meta(var_id, "_stock_status", "instock")
    _set_meta(var_id, "_virtual", "no")
    _set_meta(var_id, "_downloadable", "no")
    _set_meta(var_id, "_manage_stock", "no")
    _set_meta(var_id, "_stock", "")
    # A simple height attribute keeps the variation readable in the old panel.
    _set_meta(var_id, "attribute_pa_height", quote(size.slug or size.title))
    return var_id


def push_image(image: ProductImage) -> int | None:
    if not wordpress_available() or not image.product_id:
        return image.legacy_id
    product = image.product
    if not product.legacy_id:
        push_product(product)
    if image.image:
        att_id = _ensure_wp_attachment(image.image, image.alt or product.title, int(product.legacy_id or 0), product.title)
        if att_id:
            ProductImage.objects.filter(pk=image.pk).update(legacy_id=att_id)
            image.legacy_id = att_id
            return att_id
    return image.legacy_id


def _push_article_terms(article: Article) -> None:
    if not article.legacy_id:
        return
    post_id = int(article.legacy_id)

    def replace(taxonomy: str, term_ids: list[int]):
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT tt.term_taxonomy_id FROM {_q(wp_table('term_relationships'))} tr "
                f"JOIN {_q(wp_table('term_taxonomy'))} tt ON tt.term_taxonomy_id = tr.term_taxonomy_id "
                "WHERE tr.object_id = %s AND tt.taxonomy = %s",
                [post_id, taxonomy],
            )
            old_ids = [row[0] for row in cursor.fetchall()]
        for old_tt in old_ids:
            _execute(
                f"DELETE FROM {_q(wp_table('term_relationships'))} "
                "WHERE object_id = %s AND term_taxonomy_id = %s",
                [post_id, old_tt],
            )
        for term_id in term_ids:
            row = _fetchone(
                f"SELECT term_taxonomy_id FROM {_q(wp_table('term_taxonomy'))} "
                "WHERE term_id = %s AND taxonomy = %s LIMIT 1",
                [term_id, taxonomy],
            )
            if not row:
                continue
            tt_id = int(row["term_taxonomy_id"])
            exists = _fetchone(
                f"SELECT 1 AS ok FROM {_q(wp_table('term_relationships'))} "
                "WHERE object_id = %s AND term_taxonomy_id = %s",
                [post_id, tt_id],
            )
            if not exists:
                _wp_insert("term_relationships", {
                    "object_id": post_id, "term_taxonomy_id": tt_id, "term_order": 0,
                })

    cat_ids = []
    for category in article.categories.all():
        if not category.legacy_id:
            push_blog_term(category, "category")
        if category.legacy_id:
            cat_ids.append(int(category.legacy_id))
    tag_ids = []
    for tag in article.tags.all():
        if not tag.legacy_id:
            push_blog_term(tag, "post_tag")
        if tag.legacy_id:
            tag_ids.append(int(tag.legacy_id))
    replace("category", cat_ids)
    replace("post_tag", tag_ids)


def _wp_author_for_user(user) -> int:
    if user is not None:
        row = _fetchone(
            f"SELECT ID FROM {_q(wp_table('users'))} WHERE user_login = %s LIMIT 1",
            [user.username],
        )
        if row:
            return int(row["ID"])
    return _default_wp_author_id()


def push_article(article: Article) -> int:
    if not wordpress_available():
        return 0
    post_type = "post"
    post_id = int(article.legacy_id) if article.legacy_id else None
    if post_id and not _wp_post_exists(post_id):
        post_id = None
    status = article.legacy_status or ("publish" if article.is_published else "draft")
    if article.is_published and status not in ("publish", "private"):
        status = "publish"
    if not article.is_published and status == "publish":
        status = "draft"
    post_name = _wp_post_name_unique(post_type, article.slug, exclude_id=post_id)
    now_local = _wp_datetime(None)
    now_gmt = _wp_datetime(None, gmt=True)
    published = article.published_at or article.created_at
    post_date = _wp_datetime(published)
    post_date_gmt = _wp_datetime(published, gmt=True)
    data = {
        "post_content": article.content or "",
        "post_title": article.title[:255],
        "post_excerpt": article.short_description or article.summary or "",
        "post_status": status[:20],
        "comment_status": "open",
        "post_name": post_name,
        "post_modified": now_local,
        "post_modified_gmt": now_gmt,
        "post_type": post_type,
        "guid": f"{settings.SITE_URL.rstrip('/')}{article.get_absolute_url()}",
    }
    if post_id:
        _wp_update("posts", data, {"ID": post_id})
    else:
        data.update({
            "post_author": _wp_author_for_user(article.author),
            "post_date": post_date,
            "post_date_gmt": post_date_gmt,
            "ping_status": "closed",
            "post_password": "",
            "to_ping": "",
            "pinged": "",
            "post_content_filtered": "",
            "post_parent": 0,
            "menu_order": 0,
            "post_mime_type": "",
            "comment_count": 0,
        })
        post_id = _wp_insert("posts", data)
        Article.objects.filter(pk=article.pk).update(legacy_id=post_id)
        article.legacy_id = post_id

    _set_meta(post_id, "_yoast_wpseo_title", article.meta_title or article.title)
    _set_meta(post_id, "_yoast_wpseo_metadesc", article.meta_description or article.summary or "")
    _set_meta(post_id, "_yoast_wpseo_focuskw", article.meta_keywords or "")
    _set_meta(post_id, "_yoast_wpseo_estimated-reading-time-minutes", article.reading_time or "5")
    _set_meta(post_id, "ekit_post_views_count", str(article.view or 0))
    image = article.art_banner or article.image
    if image:
        att_id = _ensure_wp_attachment(image, article.image_alt or article.title, post_id, article.title)
        if att_id:
            _set_meta(post_id, "_thumbnail_id", str(att_id))
    if article.legacy_image_url and not article.legacy_meta.get("_thumbnail_id"):
        _set_meta(post_id, "_legacy_image_url", article.legacy_image_url)

    _push_article_terms(article)
    return post_id


def push_blog_term(obj, taxonomy: str) -> int:
    """Insert/update a blog category or tag term."""
    if not wordpress_available():
        return 0
    term_id = int(obj.legacy_id) if obj.legacy_id else None
    slug = _clean_slug(obj.slug or obj.name, obj.name, max_length=200)
    existing = _fetchone(
        f"SELECT term_id FROM {_q(wp_table('terms'))} WHERE term_id = %s",
        [term_id],
    ) if term_id else None
    name = obj.name[:200]
    if existing:
        _wp_update("terms", {"name": name, "slug": slug}, {"term_id": term_id})
    else:
        term_id = _wp_insert("terms", {"name": name, "slug": slug, "term_group": 0})
        description = getattr(obj, "legacy_description", "") or ""
        _wp_insert("term_taxonomy", {
            "term_id": term_id,
            "taxonomy": taxonomy,
            "description": description,
            "parent": 0,
            "count": 0,
        })
        type(obj).objects.filter(pk=obj.pk).update(legacy_id=term_id)
        obj.legacy_id = term_id
    return term_id


def push_comment(comment: Comment) -> int:
    if not wordpress_available() or not comment.post_id or not comment.post.legacy_id:
        return 0
    post_id = int(comment.post.legacy_id)
    comment_id = int(comment.legacy_id) if comment.legacy_id else None
    if comment_id and not _fetchone(
        f"SELECT comment_ID FROM {_q(wp_table('comments'))} WHERE comment_ID = %s",
        [comment_id],
    ):
        comment_id = None
    data = {
        "comment_post_ID": post_id,
        "comment_author": (comment.name or "کاربر")[:255],
        "comment_author_email": comment.email or "",
        "comment_content": (comment.body or "")[:2000],
        "comment_approved": "1" if comment.active else "0",
        "comment_type": "comment",
    }
    if comment_id:
        _wp_update("comments", data, {"comment_ID": comment_id})
    else:
        now = comment.created_at or timezone.now()
        data.update({
            "comment_author_url": "",
            "comment_author_IP": "",
            "comment_date": _wp_datetime(now),
            "comment_date_gmt": _wp_datetime(now, gmt=True),
            "comment_karma": 0,
            "comment_agent": "",
            "comment_parent": 0,
            "user_id": 0,
        })
        comment_id = _wp_insert("comments", data)
        Comment.objects.filter(pk=comment.pk).update(legacy_id=comment_id)
        comment.legacy_id = comment_id
    return comment_id
