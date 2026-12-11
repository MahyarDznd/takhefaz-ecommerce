from django.contrib.sitemaps.views import sitemap
from django.urls import path

from .sitemaps import StaticViewSitemap
from .views import ConsultationView, HomeView, RobotsTxtView

app_name = "core"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("consultation/", ConsultationView.as_view(), name="consultation"),
    path("robots.txt", RobotsTxtView.as_view(), name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": {"static": StaticViewSitemap}}, name="sitemap"),
]
