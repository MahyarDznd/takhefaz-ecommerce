"""Blog selectors and views: article list (filters, search, pages) and detail.

Articles live in the database (`Article`, `BlogCategory`, `Tag`, `Comment`,
`ArticleFAQ`) and are managed in the Django admin. The home page and the blog
pages share the selectors here.
"""

import re
from html import unescape

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.html import strip_tags
from django.views import View
from django.views.generic import TemplateView

from . import schema as schema_data
from .forms import BlogCommentForm
from .legacy_seo import seo_for_object, static_page_seo
from .models import DEFAULT_META_ROBOTS, Article, BlogCategory, Comment, Tag

PAGE_SIZE = 9

_HEADING_RE = re.compile(r"<h2(\s[^>]*)?>(.*?)</h2>", re.IGNORECASE | re.DOTALL)
_ID_ATTR_RE = re.compile(r"""id=(["'])([^"']+)\1""", re.IGNORECASE)


def published_articles():
    """Published articles with the relations needed by cards and detail pages."""
    return (
        Article.objects.filter(is_published=True)
        .select_related("author")
        .prefetch_related("categories", "tags")
    )


def blog_categories():
    """Active categories that have at least one published article, with counts."""
    return list(
        BlogCategory.objects.filter(is_active=True)
        .annotate(
            count=Count("articles", filter=Q(articles__is_published=True), distinct=True)
        )
        .filter(count__gt=0)
        .order_by("name")
    )


def blog_tags():
    return list(
        Tag.objects.annotate(
            count=Count("articles", filter=Q(articles__is_published=True), distinct=True)
        )
        .filter(count__gt=0)
        .order_by("name")
    )


def popular_articles(limit=4, exclude=None):
    qs = published_articles().order_by("-view", "-published_at")
    if exclude:
        qs = qs.exclude(pk=exclude)
    return list(qs[:limit])


def related_articles(article, limit=3):
    """Published articles of the same categories first, then the newest others."""
    qs = published_articles().exclude(pk=article.pk).order_by("-published_at", "-created_at")
    candidates = list(qs[: max(limit * 4, 12)])
    cat_ids = {c.pk for c in article.categories.all()}

    def score(item):
        same = any(c.pk in cat_ids for c in item.categories.all())
        return 0 if same else 1

    candidates.sort(key=score)
    return candidates[:limit]


def build_toc(html):
    """Add ids to h2 headings and return (html, [{id, title}]) for the table of contents."""
    toc = []
    counter = 0

    def repl(match):
        nonlocal counter
        attrs = match.group(1) or ""
        inner = match.group(2) or ""
        id_match = _ID_ATTR_RE.search(attrs)
        if id_match:
            anchor = id_match.group(2)
        else:
            counter += 1
            anchor = f"section-{counter}"
            attrs = f'{attrs} id="{anchor}"'
        title = unescape(strip_tags(inner)).strip()
        if title:
            toc.append({"id": anchor, "title": title})
        return f"<h2{attrs}>{inner}</h2>"

    content = _HEADING_RE.sub(repl, html or "")
    return content, toc


class BlogListView(TemplateView):
    """Blog home: search, category/tag filters, featured cards and pages."""

    template_name = "core/blog.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        params = self.request.GET
        query = " ".join((params.get("q") or "").split())[:100]
        cat_slug = (params.get("cat") or "").strip()[:200]
        tag_slug = (params.get("tag") or "").strip()[:200]

        categories = blog_categories()
        active_category = None
        if cat_slug:
            active_category = BlogCategory.objects.filter(is_active=True, slug=cat_slug).first()
            if active_category is None:
                raise Http404("category not found")
        active_tag = None
        if tag_slug:
            active_tag = Tag.objects.filter(slug=tag_slug).first()
            if active_tag is None:
                raise Http404("tag not found")

        qs = published_articles()
        if active_category is not None:
            qs = qs.filter(categories=active_category)
        if active_tag is not None:
            qs = qs.filter(tags=active_tag)
        for term in query.split(" ")[:6]:
            if term:
                qs = qs.filter(
                    Q(title__icontains=term)
                    | Q(summary__icontains=term)
                    | Q(short_description__icontains=term)
                    | Q(content__icontains=term)
                )
        qs = qs.distinct().order_by("-published_at", "-created_at")

        paginator = Paginator(qs, PAGE_SIZE)
        page_obj = paginator.get_page(params.get("page"))
        ctx.update(
            {
                "articles": page_obj.object_list,
                "page_obj": page_obj,
                "page_range": paginator.get_elided_page_range(page_obj.number),
                "result_count": paginator.count,
                "total_count": published_articles().count(),
                "query": query,
                "categories": categories,
                "active_category": active_category,
                "tags": blog_tags(),
                "active_tag": active_tag,
            }
        )
        ctx["schemas"] = schema_data.blog_list_schemas(
            self.request,
            ctx["articles"],
            active_category=active_category,
            active_tag=active_tag,
            query=query,
        )
        if active_category is not None:
            seo = seo_for_object(active_category, fallback_title=f"{active_category.name} | {settings.SITE_NAME}")
            seo["title"] = seo["title"] or f"{active_category.name} | {settings.SITE_NAME}"
        elif active_tag is not None:
            seo = seo_for_object(active_tag, fallback_title=f"{active_tag.name} | {settings.SITE_NAME}")
            seo["title"] = seo["title"] or f"{active_tag.name} | {settings.SITE_NAME}"
        else:
            _, seo = static_page_seo(
                "blog", self.request, fallback_title=f"بلاگ | {settings.SITE_NAME}"
            )
        if query:
            seo = dict(seo)
            seo["title"] = f"جستجو: {query} | {settings.SITE_NAME}"
            seo["robots"] = "noindex, follow"
        if not seo.get("robots"):
            seo["robots"] = DEFAULT_META_ROBOTS
        if not seo.get("canonical"):
            seo["canonical"] = f"{settings.SITE_URL.rstrip('/')}{self.request.path}"
        ctx["seo"] = seo
        return ctx


class BlogDetailView(View):
    """One article: cover, TOC, content, tags, FAQ, comments and related posts."""

    template_name = "core/blog_detail.html"

    @staticmethod
    def _find_article(request, slug):
        slug = (slug or "").strip()
        article = (
            Article.objects.filter(slug=slug)
            .select_related("author")
            .prefetch_related("categories", "tags", "faqs")
            .first()
        )
        if article is None or (not article.is_published and not request.user.is_staff):
            raise Http404("article not found")
        return article

    @staticmethod
    def _initial_comment(request):
        if not request.user.is_authenticated:
            return {}
        profile = getattr(request.user, "profile", None)
        name = (getattr(profile, "full_name", "") or request.user.get_full_name() or "").strip()
        email = (getattr(profile, "email", "") or "").strip()
        return {"name": name, "email": email}

    def _render(self, request, article, form=None, comment_error=False):
        if article.is_published:
            Article.objects.filter(pk=article.pk).update(view=F("view") + 1)
            article.view += 1

        content_html, toc_items = build_toc(article.content)
        comments = list(article.comments.filter(active=True).order_by("created_at", "id"))
        faqs = list(article.faqs.all())
        share_url = f"{settings.SITE_URL.rstrip('/')}{article.get_absolute_url()}"
        return render(
            request,
            self.template_name,
            {
                "article": article,
                "content_html": content_html,
                "toc_items": toc_items,
                "comments": comments,
                "comment_count": len(comments),
                "comment_form": form or BlogCommentForm(initial=self._initial_comment(request)),
                "comment_sent": request.GET.get("comment") == "ok",
                "comment_error": comment_error,
                "faqs": faqs,
                "related_articles": related_articles(article, 3),
                "popular_articles": popular_articles(4, exclude=article.pk),
                "categories": blog_categories(),
                "share_url": share_url,
                "share_title": article.title,
                "seo": article.seo_dict(),
                "schemas": schema_data.blog_detail_schemas(
                    request, article, faqs, len(comments), share_url
                ),
            },
        )

    def get(self, request, slug):
        article = self._find_article(request, slug)
        return self._render(request, article)

    def post(self, request, slug):
        article = self._find_article(request, slug)
        if not article.is_published:
            raise Http404("article not found")
        form = BlogCommentForm(request.POST)
        if "website" in form.errors:  # bot: behave like a success, store nothing
            return redirect(f"{article.get_absolute_url()}?comment=spam#comments")
        if form.is_valid():
            d = form.cleaned_data
            Comment.objects.create(
                post=article, name=d["name"], email=d["email"], body=d["body"], active=False,
            )
            return redirect(f"{article.get_absolute_url()}?comment=ok#comments")
        return self._render(request, article, form=form, comment_error=True)
