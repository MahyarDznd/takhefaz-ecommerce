from django.urls import path

from .api import CategoryListView, ProductDetailView, ProductListView, SearchSuggestView
from .api_shop import (
    CartItemDetailView,
    CartItemsView,
    CartView,
    CheckoutView,
    OrderDetailView,
    OrderListView,
    OrderPayView,
    PaymentCallbackView,
    PaymentDetailView,
    PaymentStartView,
    TicketListView,
)

app_name = "api"

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="categories"),
    path("products/", ProductListView.as_view(), name="products"),
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product"),
    path("search/suggest/", SearchSuggestView.as_view(), name="suggest"),
    path("cart/", CartView.as_view(), name="cart"),
    path("cart/items/", CartItemsView.as_view(), name="cart_items"),
    path("cart/items/<str:key>/", CartItemDetailView.as_view(), name="cart_item"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("orders/", OrderListView.as_view(), name="orders"),
    path("orders/<str:code>/", OrderDetailView.as_view(), name="order"),
    path("orders/<str:code>/pay/", OrderPayView.as_view(), name="order_pay"),
    path("payments/<str:code>/", PaymentDetailView.as_view(), name="payment"),
    path("payments/<str:code>/start/", PaymentStartView.as_view(), name="payment_start"),
    path("payments/<str:code>/callback/", PaymentCallbackView.as_view(), name="payment_callback"),
    path("tickets/", TicketListView.as_view(), name="tickets"),
]
