from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import TemplateView

from .catalog import BLOG_POSTS, CATEGORIES, PARTNERS, PERKS, PROJECTS, STATS, best_sellers, hero_hotspots, product_options
from .forms import ConsultationForm
from .models import ConsultationRequest


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["hero_hotspots"] = hero_hotspots()
        ctx["categories"] = CATEGORIES
        ctx["best_sellers"] = best_sellers()
        ctx["projects"] = PROJECTS
        ctx["product_options"] = product_options()
        ctx["stats"] = STATS
        ctx["perks"] = PERKS
        ctx["partners"] = PARTNERS
        ctx["blog_posts"] = BLOG_POSTS
        ctx["consult_sent"] = self.request.GET.get("consult") == "ok"
        return ctx


class AboutView(TemplateView):
    template_name = "core/about.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["stats"] = STATS
        ctx["projects"] = PROJECTS
        return ctx


class ContactView(TemplateView):
    template_name = "core/contact.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["product_options"] = product_options()
        ctx["consult_sent"] = self.request.GET.get("consult") == "ok"
        return ctx


class ConsultationView(View):
    """Saves a consultation request. JSON for fetch(), redirect for plain form posts."""

    @staticmethod
    def _next_url(request):
        """Back to the form that was filled: same-site paths only."""
        nxt = (request.POST.get("next") or "").strip()
        if nxt.startswith("/") and not nxt.startswith("//"):
            return nxt
        return "/"

    def post(self, request):
        form = ConsultationForm(request.POST)
        wants_json = "application/json" in request.headers.get("Accept", "")
        done_url = f"{self._next_url(request)}?consult=ok#consult-form"

        if form.is_valid():
            d = form.cleaned_data
            ConsultationRequest.objects.create(
                full_name=d["full_name"], phone=d["phone"], product=d["product"], city=d["city"]
            )
            if wants_json:
                return JsonResponse({"ok": True})
            return redirect(done_url)

        if "website" in form.errors:  # bot: pretend everything went fine
            return JsonResponse({"ok": True}) if wants_json else redirect(done_url)

        errors = {k: v[0] for k, v in form.errors.items()}
        if wants_json:
            return JsonResponse({"ok": False, "errors": errors}, status=400)
        return redirect(f"{self._next_url(request)}#consult-form")


def error_404(request, exception):
    """Handler for unknown URLs. Rendered with the site context (nav, contact, brand)."""
    return render(request, "404.html", status=404)


def error_500(request):
    """Handler for unhandled server errors. Rendered with the site context."""
    return render(request, "500.html", status=500)


class RobotsTxtView(TemplateView):
    template_name = "robots.txt"
    content_type = "text/plain; charset=utf-8"
