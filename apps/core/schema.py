"""JSON-LD structured data for every public page.

The site follows the same layout as the landing page schema:
a WebPage object with name/url/description, plus FAQPage where the page
really shows a FAQ section. Product, article, breadcrumb and item-list
objects are added where they help search engines understand the page.

All values are built in Python and serialized by the ``json_ld`` template
tag, so quotes, newlines and Persian text can never break the JSON.
"""

from urllib.parse import quote

from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import strip_tags

DEFAULT_DESCRIPTION = (
    "تک‌حفاظ؛ طراحی، ساخت و فروش حفاظ و درب فلزی حیاط و ویلا. "
    "حفاظ روی دیوار (شاخ گوزنی)، درب آکاردئونی، حفاظ جلو پنجره و درب ویلایی "
    "با ساخت سفارشی و ارسال به سراسر کشور."
)


# --- Small helpers -----------------------------------------------------------

def _base() -> str:
    return (getattr(settings, "SITE_URL", "") or "http://127.0.0.1:8000").rstrip("/")


def _abs(url: str) -> str:
    """Absolute URL from a path, a media URL or an already absolute URL."""
    url = (url or "").strip()
    if not url:
        return f"{_base()}/"
    if url.startswith(("http://", "https://")):
        return url
    return f"{_base()}/{url.lstrip('/')}"


def _text(value, limit: int | None = None) -> str:
    text = " ".join(strip_tags(str(value or "")).split())
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _iso(value) -> str:
    if not value:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _org_id() -> str:
    return f"{_base()}/#organization"


def _website_id() -> str:
    return f"{_base()}/#website"


def _home_url() -> str:
    return _abs(reverse("core:home"))


def _products_url() -> str:
    return _abs(reverse("core:products"))


def _blog_url() -> str:
    return _abs(reverse("core:blog"))


def _logo_url() -> str:
    return _abs(static("img/logo.png"))


def _og_image_url() -> str:
    return _abs(static("img/og-image.jpg"))


# --- Core objects ------------------------------------------------------------

def organization_schema() -> dict:
    contact = getattr(settings, "CONTACT", {}) or {}
    schema = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": _org_id(),
        "name": settings.SITE_NAME,
        "alternateName": settings.SITE_NAME_EN,
        "url": f"{_base()}/",
        "logo": {"@type": "ImageObject", "url": _logo_url()},
        "image": _og_image_url(),
        "description": "طراحی، ساخت و فروش حفاظ و درب فلزی حیاط و ویلا",
    }

    points = []
    if contact.get("phone"):
        points.append({
            "@type": "ContactPoint",
            "telephone": contact["phone"],
            "contactType": "sales",
            "areaServed": "IR",
            "availableLanguage": "fa",
        })
    if contact.get("mobile"):
        points.append({
            "@type": "ContactPoint",
            "telephone": contact["mobile"],
            "contactType": "customer service",
            "areaServed": "IR",
            "availableLanguage": "fa",
        })
    if points:
        schema["contactPoint"] = points
    if contact.get("phone") or contact.get("mobile"):
        schema["telephone"] = contact.get("phone") or contact.get("mobile")
    if contact.get("address"):
        schema["address"] = {
            "@type": "PostalAddress",
            "streetAddress": contact["address"],
            "addressCountry": "IR",
        }

    same_as = []
    if contact.get("instagram"):
        same_as.append(f"https://instagram.com/{contact['instagram']}")
    if contact.get("telegram"):
        same_as.append(f"https://t.me/{contact['telegram']}")
    if contact.get("whatsapp"):
        same_as.append(f"https://wa.me/{contact['whatsapp']}")
    if same_as:
        schema["sameAs"] = same_as
    return schema


def website_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": _website_id(),
        "name": settings.SITE_NAME,
        "alternateName": settings.SITE_NAME_EN,
        "url": f"{_base()}/",
        "inLanguage": "fa-IR",
        "publisher": {"@id": _org_id()},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{_products_url()}?q={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }


def webpage_schema(
    name: str,
    description: str,
    url: str,
    *,
    page_type: str = "WebPage",
    image: str = "",
    date_published="",
    date_modified="",
    breadcrumb: dict | None = None,
    main_entity: dict | None = None,
    about: dict | None = None,
) -> dict:
    schema = {
        "@context": "https://schema.org",
        "@type": page_type,
        "@id": f"{url}#webpage",
        "name": _text(name),
        "url": url,
        "description": _text(description),
        "inLanguage": "fa-IR",
        "isPartOf": {"@id": _website_id()},
        "about": about or {"@id": _org_id()},
    }
    if image:
        schema["primaryImageOfPage"] = {"@type": "ImageObject", "url": _abs(image)}
    if date_published:
        schema["datePublished"] = _iso(date_published)
    if date_modified:
        schema["dateModified"] = _iso(date_modified)
    if breadcrumb:
        schema["breadcrumb"] = breadcrumb
    if main_entity:
        schema["mainEntity"] = main_entity
    return schema


def breadcrumb_schema(items, page_url: str | None = None) -> dict:
    elements = []
    for position, (name, url) in enumerate(items, start=1):
        elements.append({
            "@type": "ListItem",
            "position": position,
            "name": _text(name),
            "item": _abs(url),
        })
    schema = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": elements,
    }
    if page_url:
        schema["@id"] = f"{page_url}#breadcrumb"
    return schema


def faq_schema(faqs, page_url: str | None = None) -> dict | None:
    questions = []
    for item in faqs or []:
        if isinstance(item, dict):
            question = item.get("question") or item.get("q") or ""
            answer = item.get("answer") or item.get("a") or ""
        else:
            question = getattr(item, "question", "")
            answer = getattr(item, "answer", "")
        question = _text(question)
        answer = _text(answer)
        if not question or not answer:
            continue
        questions.append({
            "@type": "Question",
            "name": question,
            "acceptedAnswer": {"@type": "Answer", "text": answer},
        })
    if not questions:
        return None
    schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": questions,
    }
    if page_url:
        schema["@id"] = f"{page_url}#faq"
    return schema


def item_list_schema(name: str, url: str, items) -> dict:
    elements = []
    for position, item in enumerate(items or [], start=1):
        entry = {
            "@type": "ListItem",
            "position": position,
            "name": _text(item.get("name")),
            "url": _abs(item.get("url")),
        }
        if item.get("image"):
            entry["image"] = _abs(item["image"])
        if item.get("description"):
            entry["description"] = _text(item["description"], 300)
        elements.append(entry)
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": _text(name),
        "url": url,
        "numberOfItems": len(elements),
        "itemListElement": elements,
    }


# --- Product -----------------------------------------------------------------

def _offer(price_toman, url: str, name: str = "") -> dict | None:
    try:
        price = int(price_toman or 0)
    except (TypeError, ValueError):
        price = 0
    if price <= 0:
        return None
    offer = {
        "@type": "Offer",
        "price": str(price * 10),  # prices are stored in Toman; schema.org uses IRR
        "priceCurrency": "IRR",
        "availability": "https://schema.org/InStock",
        "itemCondition": "https://schema.org/NewCondition",
        "url": url,
        "seller": {"@id": _org_id()},
    }
    if name:
        offer["name"] = _text(name)
    return offer


def product_schema(product: dict, url: str) -> dict:
    gallery = [_abs(image) for image in (product.get("gallery") or []) if image]
    if not gallery and product.get("image"):
        gallery = [_abs(product["image"])]
    if not gallery:
        gallery = [_og_image_url()]

    description = _text(product.get("summary") or product.get("intro") or product.get("title"))
    intro = _text(product.get("intro"))
    if intro and intro != description:
        description = _text(f"{description} {intro}", 500)

    schema = {
        "@context": "https://schema.org",
        "@type": "Product",
        "@id": f"{url}#product",
        "name": _text(product.get("title")),
        "description": description,
        "sku": product.get("slug") or str(product.get("id") or ""),
        "category": _text(product.get("category_title")),
        "brand": {"@type": "Brand", "name": settings.SITE_NAME},
        "manufacturer": {"@id": _org_id()},
        "image": gallery,
        "url": url,
    }

    properties = []
    for row in product.get("specs") or []:
        label = _text(row.get("label"))
        value = _text(row.get("value"))
        if label and value:
            properties.append({"@type": "PropertyValue", "name": label, "value": value})
    if product.get("design"):
        properties.append({"@type": "PropertyValue", "name": "سبک طراحی", "value": _text(product["design"])})
    if product.get("usage"):
        properties.append({"@type": "PropertyValue", "name": "نوع کاربری", "value": _text(product["usage"])})
    if properties:
        schema["additionalProperty"] = properties

    offers = []
    sizes = product.get("sizes") or []
    if sizes:
        for size in sizes:
            offer = _offer(
                size.get("price") or product.get("price"),
                f"{url}?size={quote(size.get('slug', ''))}",
                size.get("title") or "",
            )
            if offer:
                offers.append(offer)
    else:
        offer = _offer(product.get("price"), url)
        if offer:
            offers.append(offer)
    if offers:
        schema["offers"] = offers
    return schema


# --- Article -----------------------------------------------------------------

def article_schema(article, url: str, comments_count: int = 0) -> dict:
    author_name = _text(article.author_display)
    author = (
        {"@type": "Organization", "name": author_name}
        if author_name.startswith("تیم تحریریه")
        else {"@type": "Person", "name": author_name}
    )
    schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "@id": f"{url}#article",
        "headline": _text(article.title),
        "description": _text(article.meta_description or article.summary),
        "image": [_abs(article.banner_image_url)],
        "datePublished": _iso(article.published_at or article.created_at),
        "dateModified": _iso(article.updated_at),
        "inLanguage": "fa-IR",
        "author": author,
        "publisher": {
            "@type": "Organization",
            "@id": _org_id(),
            "name": settings.SITE_NAME,
            "logo": {"@type": "ImageObject", "url": _logo_url()},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "isPartOf": {
            "@type": "Blog",
            "@id": f"{_blog_url()}#blog",
            "name": f"مجله {settings.SITE_NAME}",
            "url": _blog_url(),
        },
    }
    category = article.primary_category
    if category:
        schema["articleSection"] = _text(category.name)
    tags = [_text(tag.name) for tag in article.tags.all() if _text(tag.name)]
    if tags:
        schema["keywords"] = ", ".join(tags)
    if comments_count:
        schema["commentCount"] = comments_count
    return schema


# --- Page-level builders -----------------------------------------------------

def fallback_webpage_schema(request) -> dict:
    path = getattr(request, "path", "/") or "/"
    return webpage_schema(
        f"{settings.SITE_NAME} | طراحی، ساخت و فروش حفاظ و درب فلزی حیاط و ویلا",
        DEFAULT_DESCRIPTION,
        _abs(path),
    )


def home_page_schemas(best_sellers=None, projects=None, articles=None) -> list[dict]:
    url = _home_url()
    schemas = [
        webpage_schema(
            f"{settings.SITE_NAME} | طراحی، ساخت و فروش حفاظ و درب فلزی حیاط و ویلا",
            DEFAULT_DESCRIPTION,
            url,
            image=static("img/hero-villa.webp"),
        ),
        website_schema(),
    ]
    if best_sellers:
        schemas.append(item_list_schema(
            "پرفروش‌ترین محصولات",
            f"{url}#bestsellers",
            [
                {
                    "name": product["title"],
                    "url": _abs(reverse("core:product", args=[product["slug"]])),
                    "image": product.get("image"),
                    "description": product.get("summary") or product.get("style"),
                }
                for product in best_sellers
            ],
        ))
    if projects:
        schemas.append(item_list_schema(
            "نمونه پروژه‌های نصب‌شده",
            f"{url}#projects",
            [
                {
                    "name": project.title,
                    "url": f"{_abs(reverse('core:projects'))}#projects",
                    "image": project.image.url if project.image else "",
                    "description": project.description,
                }
                for project in projects
            ],
        ))
    if articles:
        schemas.append(item_list_schema(
            "مقالات و راهنمای خرید",
            f"{url}#blog",
            [
                {
                    "name": article.title,
                    "url": _abs(article.get_absolute_url()),
                    "image": article.card_image_url,
                    "description": article.summary,
                }
                for article in articles
            ],
        ))
    return schemas


def products_page_schemas(request, products, active_category=None, active_sub=None, query="") -> list[dict]:
    url = _abs(request.path)
    if query:
        name = f"نتایج جستجو برای «{query}» | {settings.SITE_NAME}"
        description = f"نتایج جستجوی محصولات {settings.SITE_NAME} برای عبارت «{query}»."
        page_type = "SearchResultsPage"
    elif active_sub:
        name = f"{active_sub['title']} | {settings.SITE_NAME}"
        description = (
            f"محصولات {active_sub['title']} در {settings.SITE_NAME}؛ "
            "حفاظ و درب فلزی با ساخت سفارشی، تصویر، سبک طراحی و مشاوره رایگان."
        )
        page_type = "CollectionPage"
    elif active_category:
        name = f"{active_category['title']} | {settings.SITE_NAME}"
        description = active_category.get("description") or (
            f"محصولات {active_category['title']} در {settings.SITE_NAME}."
        )
        page_type = "CollectionPage"
    else:
        name = f"محصولات | {settings.SITE_NAME}"
        description = (
            f"فهرست محصولات {settings.SITE_NAME}؛ حفاظ روی دیوار، درب آکاردئونی، "
            "حفاظ جلو پنجره و درب ویلایی با تصویر، سبک طراحی و مشاوره رایگان قبل از خرید."
        )
        page_type = "CollectionPage"

    schemas = [
        webpage_schema(
            name,
            description,
            url,
            page_type=page_type,
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
        )
    ]

    crumbs = [("خانه", _home_url()), ("محصولات", _products_url())]
    if active_category:
        crumbs.append((
            active_category["title"],
            f"{_products_url()}?cat={quote(active_category['slug'])}#products",
        ))
    if active_sub and active_category:
        crumbs.append((
            active_sub["title"],
            f"{_products_url()}?cat={quote(active_category['slug'])}&sub={quote(active_sub['slug'])}#products",
        ))
    schemas.append(breadcrumb_schema(crumbs, url))

    if products:
        schemas.append(item_list_schema(
            name,
            url,
            [
                {
                    "name": product["title"],
                    "url": _abs(reverse("core:product", args=[product["slug"]])),
                    "image": product.get("image"),
                    "description": product.get("summary") or product.get("style"),
                }
                for product in products
            ],
        ))
    return schemas


def projects_page_schemas(request, projects) -> list[dict]:
    url = _abs(request.path)
    schemas = [
        webpage_schema(
            f"پروژه‌های اجراشده | {settings.SITE_NAME}",
            f"نمونه پروژه‌های اجراشده {settings.SITE_NAME}؛ درب ویلایی، درب آکاردئونی، "
            "حفاظ روی دیوار و حفاظ پنجره با توضیحات کامل هر پروژه، کارفرما، موقعیت و سال ساخت.",
            url,
            page_type="CollectionPage",
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema([("خانه", _home_url()), ("پروژه‌ها", url)], url),
    ]
    if projects:
        schemas.append(item_list_schema(
            "پروژه‌های اجراشده",
            f"{url}#projects",
            [
                {
                    "name": project.title,
                    "url": f"{url}#projects",
                    "image": project.image.url if project.image else "",
                    "description": project.description,
                }
                for project in projects
            ],
        ))
    return schemas


def blog_list_schemas(request, articles, active_category=None, active_tag=None, query="") -> list[dict]:
    url = _abs(request.path)
    if query:
        name = f"نتایج جستجو برای «{query}» | مجله {settings.SITE_NAME}"
        page_type = "SearchResultsPage"
    elif active_category:
        name = f"{active_category.name} | مجله {settings.SITE_NAME}"
        page_type = "CollectionPage"
    elif active_tag:
        name = f"برچسب «{active_tag.name}» | مجله {settings.SITE_NAME}"
        page_type = "CollectionPage"
    else:
        name = f"مقالات و راهنمای خرید حفاظ و درب فلزی | {settings.SITE_NAME}"
        page_type = "CollectionPage"

    description = (
        f"مجله {settings.SITE_NAME}؛ راهنمای انتخاب و خرید حفاظ شاخ گوزنی، درب آکاردئونی، "
        "حفاظ پنجره و درب ویلایی، نکات اندازه‌گیری و نصب و مقایسه طرح‌ها."
    )
    schemas = [
        webpage_schema(
            name,
            description,
            url,
            page_type=page_type,
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
        )
    ]

    crumbs = [("خانه", _home_url()), ("مقالات", _blog_url())]
    if active_category:
        crumbs.append((
            active_category.name,
            f"{_blog_url()}?cat={quote(active_category.slug)}#articles",
        ))
    if active_tag:
        crumbs.append((
            active_tag.name,
            f"{_blog_url()}?tag={quote(active_tag.slug)}#articles",
        ))
    schemas.append(breadcrumb_schema(crumbs, url))

    if articles:
        schemas.append(item_list_schema(
            "مقالات",
            url,
            [
                {
                    "name": article.title,
                    "url": _abs(article.get_absolute_url()),
                    "image": article.card_image_url,
                    "description": article.summary,
                }
                for article in articles
            ],
        ))
    return schemas


def blog_detail_schemas(request, article, faqs, comments_count, share_url) -> list[dict]:
    url = article.canonical_url or share_url or _abs(article.get_absolute_url())
    name = article.meta_title or article.title
    description = article.meta_description or article.summary
    schemas = [
        webpage_schema(
            name,
            description,
            url,
            image=article.banner_image_url,
            date_published=article.published_at or article.created_at,
            date_modified=article.updated_at,
            breadcrumb={"@id": f"{url}#breadcrumb"},
            main_entity={"@id": f"{url}#article"},
        ),
        article_schema(article, url, comments_count=comments_count),
    ]

    crumbs = [("خانه", _home_url()), ("مقالات", _blog_url())]
    category = article.primary_category
    if category:
        crumbs.append((
            category.name,
            f"{_blog_url()}?cat={quote(category.slug)}#articles",
        ))
    crumbs.append((article.title, url))
    schemas.append(breadcrumb_schema(crumbs, url))

    faq = faq_schema(faqs, url)
    if faq:
        schemas.append(faq)
    return schemas


def product_detail_schemas(request, product) -> list[dict]:
    url = _abs(reverse("core:product", args=[product["slug"]]))
    name = f"{product['title']} | {settings.SITE_NAME}"
    description = product.get("summary") or product.get("intro") or product["title"]
    schemas = [
        webpage_schema(
            name,
            description,
            url,
            image=product.get("image") or static("img/og-image.jpg"),
            date_modified=product.get("updated_at") or "",
            breadcrumb={"@id": f"{url}#breadcrumb"},
            main_entity={"@id": f"{url}#product"},
        ),
        product_schema(product, url),
    ]

    crumbs = [("خانه", _home_url()), ("محصولات", _products_url())]
    if product.get("category"):
        crumbs.append((
            product["category_title"],
            f"{_products_url()}?cat={quote(product['category'])}#products",
        ))
    if (
        product.get("sub")
        and product.get("category")
        and product.get("sub_title") != product.get("title")
    ):
        crumbs.append((
            product["sub_title"],
            f"{_products_url()}?cat={quote(product['category'])}&sub={quote(product['sub'])}#products",
        ))
    crumbs.append((product["title"], url))
    schemas.append(breadcrumb_schema(crumbs, url))
    return schemas


def support_page_schemas(request, faq_groups) -> list[dict]:
    url = _abs(request.path)
    schemas = [
        webpage_schema(
            f"پشتیبانی و تیکت | {settings.SITE_NAME}",
            f"پشتیبانی {settings.SITE_NAME}؛ ثبت تیکت برای مشاوره خرید، پیگیری سفارش، "
            "پشتیبانی فنی و خدمات پس از فروش، پیگیری وضعیت درخواست و پاسخ سوالات متداول.",
            url,
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema([("خانه", _home_url()), ("پشتیبانی", url)], url),
    ]
    faqs = [
        {"question": item["q"], "answer": item["a"]}
        for group in faq_groups or []
        for item in group.get("items", [])
    ]
    faq = faq_schema(faqs, url)
    if faq:
        schemas.append(faq)
    return schemas


def contact_page_schemas(request) -> list[dict]:
    url = _abs(request.path)
    return [
        webpage_schema(
            f"تماس با ما | {settings.SITE_NAME}",
            f"شماره تماس، واتس‌اپ و تلگرام {settings.SITE_NAME}؛ آدرس دفتر فروش، "
            "فرم مشاوره رایگان و پشتیبانی سفارش حفاظ و درب فلزی.",
            url,
            page_type="ContactPage",
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
            main_entity={"@id": _org_id()},
        ),
        breadcrumb_schema([("خانه", _home_url()), ("تماس با ما", url)], url),
    ]


def about_page_schemas(request) -> list[dict]:
    url = _abs(request.path)
    return [
        webpage_schema(
            f"درباره ما | {settings.SITE_NAME}",
            f"داستان {settings.SITE_NAME}؛ طراحی، ساخت و نصب حفاظ و درب فلزی سفارشی "
            "با تیم اجرایی مجرب و ارسال به سراسر ایران.",
            url,
            page_type="AboutPage",
            image=static("img/og-image.jpg"),
            breadcrumb={"@id": f"{url}#breadcrumb"},
            main_entity={"@id": _org_id()},
        ),
        breadcrumb_schema([("خانه", _home_url()), ("درباره ما", url)], url),
    ]


def cart_page_schemas(request) -> list[dict]:
    url = _abs(request.path)
    return [
        webpage_schema(
            f"سبد خرید | {settings.SITE_NAME}",
            f"سبد خرید شما در {settings.SITE_NAME}؛ بررسی اقلام، تعداد و اندازه و ادامه ثبت سفارش.",
            url,
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema(
            [("خانه", _home_url()), ("محصولات", _products_url()), ("سبد خرید", url)],
            url,
        ),
    ]


def checkout_page_schemas(request) -> list[dict]:
    url = _abs(request.path)
    return [
        webpage_schema(
            f"ثبت سفارش | {settings.SITE_NAME}",
            f"ثبت سفارش و اطلاعات ارسال در {settings.SITE_NAME}.",
            url,
            page_type="CheckoutPage",
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema(
            [
                ("خانه", _home_url()),
                ("سبد خرید", _abs(reverse("core:cart"))),
                ("ثبت سفارش", url),
            ],
            url,
        ),
    ]


def order_page_schemas(request, order) -> list[dict]:
    url = _abs(reverse("core:order", args=[order.code]))
    return [
        webpage_schema(
            f"سفارش {order.code} | {settings.SITE_NAME}",
            f"رسید و وضعیت سفارش {order.code} در {settings.SITE_NAME}.",
            url,
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema(
            [
                ("خانه", _home_url()),
                ("سبد خرید", _abs(reverse("core:cart"))),
                (f"سفارش {order.code}", url),
            ],
            url,
        ),
    ]


def ticket_page_schemas(request, ticket) -> list[dict]:
    url = _abs(reverse("core:ticket", args=[ticket.code]))
    return [
        webpage_schema(
            f"درخواست {ticket.code} | پشتیبانی {settings.SITE_NAME}",
            f"پیگیری درخواست پشتیبانی {ticket.code} در {settings.SITE_NAME}.",
            url,
            breadcrumb={"@id": f"{url}#breadcrumb"},
        ),
        breadcrumb_schema(
            [
                ("خانه", _home_url()),
                ("پشتیبانی", _abs(reverse("core:support"))),
                (ticket.code, url),
            ],
            url,
        ),
    ]


def payment_page_schemas(request, order, payment) -> list[dict]:
    url = _abs(reverse("core:payment_start", args=[payment.code]))
    return [
        webpage_schema(
            f"پرداخت سفارش {order.code} | {settings.SITE_NAME}",
            f"پرداخت امن سفارش {order.code} در {settings.SITE_NAME}.",
            url,
        )
    ]


def error_page_schemas(request, title: str, description: str) -> list[dict]:
    return [webpage_schema(f"{title} | {settings.SITE_NAME}", description, _abs(request.path))]


def account_page_schemas(request, name: str, description: str, page_type: str = "WebPage") -> list[dict]:
    return [webpage_schema(f"{name} | {settings.SITE_NAME}", description, _abs(request.path), page_type=page_type)]
