"""The fixed product category tree of the site and the product mapping rules.

The old WordPress database had flat categories. This module turns them into
the site's real tree (4 top-level categories and their sub-categories) and
places every product in the right sub-category. It is used by the data
migration and after every WordPress import, so both paths stay identical.
"""

# Top-level categories. ``slugs`` lists the old signs of the same category so
# an already imported database keeps its legacy_id and old descriptions.
PARENTS = [
    {
        "key": "villa",
        "slugs": ["villa-door"],
        "title": "درب ویلایی",
        "short": "درب ویلایی",
        "icon": "i-door",
        "image": "img/categories/villa-door.webp",
        "caption": "دسته‌بندی درب ویلایی",
        "description": "درب ورودی حیاط با طرح CNC، فرفورژه و مدرن.",
        "sort_order": 1,
    },
    {
        "key": "wall",
        "slugs": ["guard-on-the-wall", "wall-guard", "deer-antler-guard"],
        "title": "حفاظ روی دیوار",
        "short": "حفاظ دیوار",
        "icon": "i-wall",
        "image": "img/categories/wall-guard.webp",
        "caption": "دسته‌بندی حفاظ روی دیوار",
        "description": "شاخ گوزنی در چهار طرح برای بالای دیوار و نرده.",
        "sort_order": 2,
    },
    {
        "key": "accordion",
        "slugs": ["accordion-door"],
        "title": "درب آکاردئونی",
        "short": "درب آکاردئونی",
        "icon": "i-accordion",
        "image": "img/categories/accordion-door.webp",
        "caption": "دسته‌بندی درب آکاردئونی",
        "description": "درب کشویی تاشو برای ورودی و پارکینگ.",
        "sort_order": 3,
    },
    {
        "key": "window",
        "slugs": ["window-protection", "window-guard"],
        "title": "حفاظ جلو پنجره",
        "short": "حفاظ پنجره",
        "icon": "i-window",
        "image": "img/categories/window-guard.webp",
        "caption": "دسته‌بندی حفاظ جلو پنجره",
        "description": "حفاظ امنیتی پنجره و بالکن در چهار سبک.",
        "sort_order": 4,
    },
]

SUB_CATEGORIES = [
    # درب ویلایی
    {"parent": "villa", "slug": "door-cnc", "title": "درب CNC", "icon": "i-door-cnc", "image": "img/products/door-cnc.webp", "sort_order": 1},
    {"parent": "villa", "slug": "door-wrought", "title": "درب فرفورژه", "icon": "i-door-wrought", "image": "img/products/door-wrought.webp", "sort_order": 2},
    {"parent": "villa", "slug": "door-modern", "title": "درب مدرن", "icon": "i-door-plain", "image": "img/products/door-plain.webp", "sort_order": 3},
    # حفاظ روی دیوار
    {"parent": "wall", "slug": "antler-bush", "title": "حفاظ شاخ گوزنی بوته‌ای", "icon": "i-antler-bush", "image": "img/products/antler-bush.webp", "sort_order": 1},
    {"parent": "wall", "slug": "antler-waterfall", "title": "حفاظ شاخ گوزنی آبشاری", "icon": "i-antler-waterfall", "image": "img/products/antler-waterfall.webp", "sort_order": 2},
    {"parent": "wall", "slug": "antler-lily", "title": "حفاظ شاخ گوزنی لیلیوم", "icon": "i-antler-lily", "image": "img/products/antler-lily.webp", "sort_order": 3},
    {"parent": "wall", "slug": "antler-tulip", "title": "حفاظ شاخ گوزنی لاله‌ای", "icon": "i-antler-tulip", "image": "img/products/antler-tulip.webp", "sort_order": 4},
    # درب آکاردئونی
    {"parent": "accordion", "slug": "accordion-modern", "title": "درب آکاردئونی مدرن", "icon": "i-accordion", "image": "img/categories/accordion-door.webp", "sort_order": 1},
    {"parent": "accordion", "slug": "accordion-simple", "title": "درب آکاردئونی ساده", "icon": "i-accordion", "image": "img/categories/accordion-door.webp", "sort_order": 2},
    # حفاظ جلو پنجره
    {"parent": "window", "slug": "window-simple", "title": "حفاظ پنجره ساده", "icon": "i-window", "image": "img/categories/window-guard.webp", "sort_order": 1},
    {"parent": "window", "slug": "window-wrought", "title": "حفاظ پنجره فرفورژه", "icon": "i-window-wrought", "image": "img/products/window-wrought.webp", "sort_order": 2},
    {"parent": "window", "slug": "window-sliding", "title": "حفاظ پنجره کشویی", "icon": "i-window-sliding", "image": "img/products/window-sliding.webp", "sort_order": 3},
    {"parent": "window", "slug": "window-classic", "title": "حفاظ پنجره کلاسیک", "icon": "i-window-classic", "image": "img/products/window-classic.webp", "sort_order": 4},
]

# Old flat categories that are replaced by the tree above.
OBSOLETE_SLUGS = ["deer-antler-guard", "spearhead-guard", "wall-guard"]

WALL_ROOT_SLUGS = {"guard-on-the-wall", "wall-guard", "deer-antler-guard"}
SPEARHEAD_SLUGS = {"spearhead-guard"}


def _normalize(title: str) -> str:
    return (title or "").replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ").strip()


def _find_parent(Category, spec):
    for slug in spec["slugs"]:
        obj = Category.objects.filter(slug=slug).first()
        if obj:
            return obj
    return None


def apply_category_hierarchy(Category, Product):
    """Make the category tree and put every product in its sub-category.

    Safe to run many times: categories are matched by slug and products are
    matched by their current category and title (the same rules for imported
    and demo data).
    """
    # 1) Top-level categories.
    parents = {}
    for spec in PARENTS:
        obj = _find_parent(Category, spec)
        if obj is None:
            obj = Category(slug=spec["slugs"][0])
        obj.title = spec["title"]
        obj.short = spec["short"]
        obj.icon = spec["icon"]
        obj.image = spec["image"]
        obj.caption = spec["caption"]
        if not (obj.description or "").strip():
            obj.description = spec["description"]
        obj.sort_order = spec["sort_order"]
        obj.parent = None
        obj.is_active = True
        obj.save()
        parents[spec["key"]] = obj

    # 2) Sub-categories.
    subs = {}
    for index, spec in enumerate(SUB_CATEGORIES):
        parent = parents[spec["parent"]]
        obj = Category.objects.filter(slug=spec["slug"]).first()
        if obj is None:
            obj = Category(slug=spec["slug"])
        obj.title = spec["title"]
        obj.short = spec["title"]
        obj.icon = spec["icon"]
        obj.image = spec["image"]
        obj.caption = f"زیر دسته {spec['title']}"
        if not (obj.description or "").strip():
            obj.description = ""
        obj.sort_order = spec["sort_order"]
        obj.parent = parent
        obj.is_active = True
        obj.save()
        subs[spec["slug"]] = obj

    # 3) Hidden bucket for non-catalog products such as wallet top-ups.
    uncategorized = Category.objects.filter(slug="uncategorized").first()
    if uncategorized is None:
        uncategorized = Category(slug="uncategorized")
    uncategorized.title = "دسته‌بندی نشده"
    uncategorized.short = "دسته‌بندی نشده"
    uncategorized.icon = "i-layers"
    uncategorized.image = "img/categories/wall-guard.webp"
    uncategorized.caption = "دسته‌بندی محصولات"
    uncategorized.description = "محصولات بدون دسته‌بندی در دیتابیس قبلی"
    uncategorized.sort_order = 999
    uncategorized.parent = None
    uncategorized.is_active = False
    uncategorized.save()

    # 4) Product -> sub-category mapping.
    def pick_leaf(root_slug: str, title: str):
        root_slug = (root_slug or "").lower()
        title = _normalize(title)
        if "شارژ کیف پول" in title:
            return uncategorized
        if root_slug == "accordion-door":
            if "تسمه" in title:
                return subs["accordion-simple"]
            return subs["accordion-modern"]
        if root_slug == "villa-door":
            if "cnc" in title.lower():
                return subs["door-cnc"]
            if "فرفورژه" in title or "فرفوژه" in title:
                return subs["door-wrought"]
            if "ساده" in title or "مدرن" in title:
                return subs["door-modern"]
            return subs["door-modern"]
        if root_slug in ("window-protection", "window-guard"):
            if "فرفورژه" in title or "فرفوژه" in title:
                return subs["window-wrought"]
            if "کشویی" in title:
                return subs["window-sliding"]
            if "کلاسیک" in title:
                return subs["window-classic"]
            if "ساده" in title:
                return subs["window-simple"]
            return parents["window"]  # e.g. CNC models without a matching sub-category
        if root_slug in WALL_ROOT_SLUGS or root_slug in SPEARHEAD_SLUGS:
            if "آبشاری" in title:
                return subs["antler-waterfall"]
            if "لیلیوم" in title:
                return subs["antler-lily"]
            if "لاله" in title:
                return subs["antler-tulip"]
            if "سرنیزه" in title or root_slug in SPEARHEAD_SLUGS:
                return parents["wall"]  # spearhead models stay directly under the wall category
            if "بوته" in title or "شاخ گوزنی" in title:
                return subs["antler-bush"]
            return parents["wall"]
        # Unknown old category: keep the product in its own category if it is
        # part of the new tree, otherwise in the hidden bucket.
        current = Category.objects.filter(slug=root_slug).first()
        if current and (current.pk in {p.pk for p in parents.values()} or current.slug in subs):
            return current
        return uncategorized

    moved = 0
    for product in Product.objects.select_related("category", "category__parent").all():
        current = product.category
        root = current.parent or current if current else None
        root_slug = root.slug if root else ""
        leaf = pick_leaf(root_slug, product.title)
        update_fields = []
        if product.category_id != leaf.pk:
            product.category = leaf
            update_fields.append("category")
            moved += 1
        if (product.sub_slug or "").strip():
            product.sub_slug = ""
            update_fields.append("sub_slug")
        if (product.sub_title or "").strip():
            product.sub_title = ""
            update_fields.append("sub_title")
        if update_fields:
            product.save(update_fields=update_fields)
        # Old extra categories pointed at removed flat categories.
        if product.extra_categories.exists():
            product.extra_categories.clear()

    # 5) Remove old flat categories that are no longer used.
    keep_ids = {uncategorized.pk}
    keep_ids.update(p.pk for p in parents.values())
    keep_ids.update(s.pk for s in subs.values())
    Category.objects.exclude(pk__in=keep_ids).delete()

    return {
        "parents": len(parents),
        "subs": len(subs),
        "products": Product.objects.count(),
        "moved": moved,
    }
