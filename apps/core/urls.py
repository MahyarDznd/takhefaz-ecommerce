from django.contrib.sitemaps.views import sitemap
from django.urls import path, re_path

from .blog import BlogDetailView, BlogListView
from .sitemaps import ArticleSitemap, ProductSitemap, StaticViewSitemap
from .views import (
    AboutView,
    legacy_category_redirect,
    legacy_post_redirect,
    legacy_product_redirect,
    CartAddView,
    CartClearView,
    CartItemView,
    CartView,
    CheckoutView,
    ConsultationView,
    ContactView,
    HomeView,
    OrderDetailView,
    OrderPayView,
    PaymentCallbackView,
    PaymentStartView,
    ProductDetailView,
    ProductsView,
    ProjectsView,
    RobotsTxtView,
    SupportView,
    TicketAttachmentView,
    TicketDetailView,
    TicketTrackView,
)

app_name = "core"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("products/", ProductsView.as_view(), name="products"),
    path("products/<str:slug>/", ProductDetailView.as_view(), name="product"),
    path("projects/", ProjectsView.as_view(), name="projects"),
    path("blog/", BlogListView.as_view(), name="blog"),
    path("blog/<str:slug>/", BlogDetailView.as_view(), name="blog_detail"),
    path("about/", AboutView.as_view(), name="about"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("consultation/", ConsultationView.as_view(), name="consultation"),
    path("cart/", CartView.as_view(), name="cart"),
    path("cart/add/", CartAddView.as_view(), name="cart_add"),
    path("cart/item/", CartItemView.as_view(), name="cart_item"),
    path("cart/clear/", CartClearView.as_view(), name="cart_clear"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("orders/<str:code>/", OrderDetailView.as_view(), name="order"),
    path("orders/<str:code>/pay/", OrderPayView.as_view(), name="order_pay"),
    path("payment/<str:code>/", PaymentStartView.as_view(), name="payment_start"),
    path("payment/<str:code>/callback/", PaymentCallbackView.as_view(), name="payment_callback"),
    path("support/", SupportView.as_view(), name="support"),
    path("support/track/", TicketTrackView.as_view(), name="ticket_track"),
    path("support/ticket/<str:code>/", TicketDetailView.as_view(), name="ticket"),
    path("support/ticket/<str:code>/file/", TicketAttachmentView.as_view(), name="ticket_file"),
    path("product/<str:slug>/", legacy_product_redirect, name="legacy_product"),
    path("product-category/<str:slug>/", legacy_category_redirect, name="legacy_category"),
    path("robots.txt", RobotsTxtView.as_view(), name="robots"),
    path(
        "sitemap.xml",
        sitemap,
        {
            "sitemaps": {
                "static": StaticViewSitemap,
                "products": ProductSitemap,
                "articles": ArticleSitemap,
            },
            "template_name": "sitemaps/sitemap.xml",
        },
        name="sitemap",
    ),
    re_path(r"^(?P<slug>[^/]+)/$", legacy_post_redirect, name="legacy_post"),
]
