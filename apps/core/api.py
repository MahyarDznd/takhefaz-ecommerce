"""Public catalog API (v1): categories, products, product detail, autocomplete.

All endpoints are read-only, need no login and return JSON. The same selectors
as the server-rendered pages are used, so web and app always show one catalog.
"""

from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.utils.urls import replace_query_param
from rest_framework.views import APIView

from .products import (
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
    PRODUCT_SORTS,
    SORT_VALUES,
    category_list,
    get_product,
    normalize_query,
    related_products,
    search_products,
    search_suggestions,
)
from .serializers import (
    CategorySerializer,
    CategorySuggestionSerializer,
    ProductCardSerializer,
    ProductDetailSerializer,
)


def error_response(detail, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    body = {"detail": detail}
    if errors:
        body["errors"] = errors
    return Response(body, status=status_code)


class CatalogPagination(PageNumberPagination):
    page_size = DEFAULT_PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = MAX_PAGE_SIZE

    def _page_link(self, number):
        """Relative page link (/api/v1/products/?page=2), safe behind any proxy."""
        return replace_query_param(self.request.get_full_path(), self.page_query_param, number)

    def get_next_link(self):
        if not self.page.has_next():
            return None
        return self._page_link(self.page.next_page_number())

    def get_previous_link(self):
        if not self.page.has_previous():
            return None
        return self._page_link(self.page.previous_page_number())

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "page_size": self.get_page_size(self.request),
                "total_pages": self.page.paginator.num_pages,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            }
        )


class CategoryListView(APIView):
    """GET /api/v1/categories/ - active categories with sub-categories for the menu."""

    def get(self, request):
        categories = category_list()
        return Response(
            {
                "count": len(categories),
                "results": CategorySerializer(
                    categories, many=True, context={"request": request}
                ).data,
            }
        )


class ProductListView(APIView):
    """GET /api/v1/products/ - list with search, category filter, sort and pages.

    Query params: q, cat, sub, sort, page, page_size.
    """

    def get(self, request):
        params = request.query_params
        query = normalize_query(params.get("q"))
        category_slug = (params.get("cat") or "").strip().lower()[:60]
        sub_slug = (params.get("sub") or "").strip().lower()[:60]
        sort = (params.get("sort") or "default").strip().lower()

        errors = {}
        if sort not in SORT_VALUES:
            allowed = ", ".join(item["value"] for item in PRODUCT_SORTS)
            errors["sort"] = f"مقدار مجاز نیست. مقادیر مجاز: {allowed}"
        if category_slug or sub_slug:
            categories = category_list()
            active = next((c for c in categories if c["slug"] == category_slug), None)
            if category_slug and active is None:
                errors["cat"] = "دسته‌بندی با این شناسه پیدا نشد."
            elif sub_slug and (
                not any(s["slug"] == sub_slug for s in active["subs"])
                if active
                else not any(
                    s["slug"] == sub_slug for c in categories for s in c["subs"]
                )
            ):
                errors["sub"] = "زیردسته با این شناسه پیدا نشد."
        if errors:
            return error_response("پارامترهای ورودی معتبر نیست.", errors)

        products = search_products(
            query=query, category_slug=category_slug, sub_slug=sub_slug, sort=sort
        )
        paginator = CatalogPagination()
        page = paginator.paginate_queryset(products, request, view=self)
        serializer = ProductCardSerializer(
            page, many=True, context={"request": request}
        )
        return paginator.get_paginated_response(serializer.data)


class ProductDetailView(APIView):
    """GET /api/v1/products/<slug>/ - gallery, sizes, specs and related products."""

    def get(self, request, slug):
        product = get_product(slug)
        if product is None:
            return error_response("محصول پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)
        context = {"request": request}
        data = ProductDetailSerializer(product, context=context).data
        data["related"] = ProductCardSerializer(
            related_products(product, 4), many=True, context=context
        ).data
        return Response(data)


class SearchSuggestView(APIView):
    """GET /api/v1/search/suggest/?q=... - navbar autocomplete."""

    def get(self, request):
        query = normalize_query(request.query_params.get("q"))
        if not query:
            return Response({"query": "", "products": [], "categories": []})
        result = search_suggestions(query, request.query_params.get("limit") or 6)
        context = {"request": request}
        return Response(
            {
                "query": result["query"],
                "products": ProductCardSerializer(
                    result["products"], many=True, context=context
                ).data,
                "categories": CategorySuggestionSerializer(
                    result["categories"], many=True, context=context
                ).data,
            }
        )
