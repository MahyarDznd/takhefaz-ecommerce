from django.urls import path

from .api import CategoryListView, ProductDetailView, ProductListView, SearchSuggestView

app_name = "api"

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="categories"),
    path("products/", ProductListView.as_view(), name="products"),
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product"),
    path("search/suggest/", SearchSuggestView.as_view(), name="suggest"),
]
