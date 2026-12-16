from django.contrib.sitemaps.views import sitemap
from django.urls import path

from .sitemaps import StaticViewSitemap
from .views import (
    AboutView,
    ConsultationView,
    ContactView,
    HomeView,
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
    path("products/<slug:slug>/", ProductDetailView.as_view(), name="product"),
    path("projects/", ProjectsView.as_view(), name="projects"),
    path("about/", AboutView.as_view(), name="about"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("consultation/", ConsultationView.as_view(), name="consultation"),
    path("support/", SupportView.as_view(), name="support"),
    path("support/track/", TicketTrackView.as_view(), name="ticket_track"),
    path("support/ticket/<str:code>/", TicketDetailView.as_view(), name="ticket"),
    path("support/ticket/<str:code>/file/", TicketAttachmentView.as_view(), name="ticket_file"),
    path("robots.txt", RobotsTxtView.as_view(), name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": {"static": StaticViewSitemap}}, name="sitemap"),
]
