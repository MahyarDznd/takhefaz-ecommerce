import os
import re

from django.conf import settings
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView
from datetime import timedelta

from .catalog import BLOG_POSTS, CATEGORIES, PARTNERS, PERKS, STATS, best_sellers, hero_hotspots, product_options
from .forms import ConsultationForm, SupportTicketForm, TicketReplyForm
from .models import ConsultationRequest, Project, SupportTicket, TicketMessage
from .products import (
    AFTER_SALES,
    CATEGORY_SLUGS,
    PRODUCTS,
    SUB_PARENT,
    category_list,
    get_product,
    products_for,
    related_products,
)
from .support import FAQ_GROUPS, REQUEST_TYPES, category_fields, notify_support_sms, pre_sale_message

SUPPORT_SESSION_KEY = "support_tickets"
MAX_TICKETS_PER_HOUR = 5
_MOBILE_RE = re.compile(r"^09\d{9}$")


def account_phone(request) -> str:
    """The mobile number the user signed up with (stored as the username)."""
    username = (request.user.username if request.user.is_authenticated else "") or ""
    return username if _MOBILE_RE.match(username) else ""


class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["hero_hotspots"] = hero_hotspots()
        ctx["categories"] = CATEGORIES
        ctx["best_sellers"] = best_sellers()
        ctx["projects"] = Project.objects.filter(is_active=True)
        ctx["product_options"] = product_options()
        ctx["stats"] = STATS
        ctx["perks"] = PERKS
        ctx["partners"] = PARTNERS
        ctx["blog_posts"] = BLOG_POSTS
        ctx["consult_sent"] = self.request.GET.get("consult") == "ok"
        return ctx


class ProjectsView(TemplateView):
    """Projects page: active projects from the admin, paginated."""

    template_name = "core/projects.html"
    PAGE_SIZE = 9

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = Project.objects.filter(is_active=True)
        paginator = Paginator(qs, self.PAGE_SIZE)
        page_obj = paginator.get_page(self.request.GET.get("page"))
        ctx.update(
            {
                "page_obj": page_obj,
                "projects": page_obj.object_list,
                "total_count": paginator.count,
                "location_count": qs.exclude(location="").values("location").distinct().count(),
                "year_count": qs.exclude(year="").values("year").distinct().count(),
                "product_options": product_options(),
                "consult_sent": self.request.GET.get("consult") == "ok",
            }
        )
        return ctx


class ProductsView(TemplateView):
    """Product listing. The category comes from ?cat= and must be a known slug."""

    template_name = "core/products.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        slug = (self.request.GET.get("cat") or "").strip().lower()[:40]
        sub = (self.request.GET.get("sub") or "").strip().lower()[:40]
        if slug and slug not in CATEGORY_SLUGS:
            raise Http404("category not found")
        if sub and SUB_PARENT.get(sub) != slug:
            raise Http404("sub-category not found")

        categories = category_list()
        active = next((c for c in categories if c["slug"] == slug), None)
        active_sub = next((s for s in active["subs"] if s["slug"] == sub), None) if active else None
        ctx.update(
            {
                "categories": categories,
                "active_category": active,
                "active_sub": active_sub,
                "products": products_for(slug, sub),
                "total_count": len(PRODUCTS),
                "product_options": product_options(),
                "consult_sent": self.request.GET.get("consult") == "ok",
            }
        )
        return ctx


class ProductDetailView(TemplateView):
    """One product: gallery, design and usage, after-sales, specs, related."""

    template_name = "core/product_detail.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        product = get_product(self.kwargs.get("slug"))
        if product is None:
            raise Http404("product not found")
        ctx.update(
            {
                "product": product,
                "related": related_products(product, 4),
                "perks": PERKS,
                "after_sales": AFTER_SALES,
                "product_options": product_options(),
                "consult_sent": self.request.GET.get("consult") == "ok",
            }
        )
        return ctx


class AboutView(TemplateView):
    template_name = "core/about.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["stats"] = STATS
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

    @staticmethod
    def _with_ok(url):
        """Add ?consult=ok to a path that may already carry a query string."""
        return f"{url}{'&' if '?' in url else '?'}consult=ok#consult-form"

    def post(self, request):
        form = ConsultationForm(request.POST)
        wants_json = "application/json" in request.headers.get("Accept", "")
        done_url = self._with_ok(self._next_url(request))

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


# --- Support -----------------------------------------------------------------


def remember_ticket(request, ticket: SupportTicket) -> None:
    """Keep the ticket code in the session so a guest can open it again."""
    codes = [c for c in request.session.get(SUPPORT_SESSION_KEY, []) if c != ticket.code]
    codes.insert(0, ticket.code)
    request.session[SUPPORT_SESSION_KEY] = codes[:25]


def find_ticket(request, code: str):
    """Ticket by code, only if this visitor may see it. None otherwise."""
    code = (code or "").strip().upper()
    if code.startswith("TK") and not code.startswith("TK-"):
        code = "TK-" + code[2:]
    ticket = SupportTicket.objects.filter(code=code).select_related("user").first()
    if ticket is None:
        return None
    if not ticket.has_access(request.user, request.session.get(SUPPORT_SESSION_KEY, [])):
        return None
    return ticket


class SupportView(View):
    """Support home: request types, smart form, tracking list, FAQ."""

    template_name = "core/support.html"

    def _my_tickets(self, request):
        from django.db.models import Q

        query = Q()
        if request.user.is_authenticated:
            query |= Q(user=request.user) | Q(phone=request.user.username)
        codes = request.session.get(SUPPORT_SESSION_KEY, [])
        if codes:
            query |= Q(code__in=codes)
        if not query:
            return SupportTicket.objects.none()
        return SupportTicket.objects.filter(query).distinct()[:12]

    def _initial(self, request):
        """Fill the ticket form with the account details of a signed-in user."""
        phone = account_phone(request)
        if not phone:
            return {}
        profile = getattr(request.user, "profile", None)
        return {"phone": phone, "full_name": (getattr(profile, "full_name", "") or "").strip()}

    def _context(self, request, form=None):
        phone = account_phone(request)
        return {
            "request_types": REQUEST_TYPES,
            "faq_groups": FAQ_GROUPS,
            "product_options": product_options(),
            "form": form or SupportTicketForm(initial=self._initial(request)),
            "phone_locked": bool(phone),
            "my_tickets": self._my_tickets(request),
            "track_error": request.GET.get("track") == "error",
            "access_error": request.GET.get("ticket") == "notfound",
            "category_fields_map": {c["value"]: c["fields"] for c in REQUEST_TYPES},
            "categories": SupportTicket.Category.choices,
            "max_mb": getattr(settings, "SUPPORT_MAX_ATTACHMENT_MB", 5),
        }

    def get(self, request):
        return render(request, self.template_name, self._context(request))

    def post(self, request):
        data = request.POST
        phone = account_phone(request)
        if phone:  # a ticket from an account always carries the registered number
            data = request.POST.copy()
            data["phone"] = phone
        form = SupportTicketForm(data, request.FILES)
        wants_json = "application/json" in request.headers.get("Accept", "")

        if "website" in form.errors:  # bot: behave like a success, store nothing
            if wants_json:
                return JsonResponse({"ok": True, "url": reverse("core:support")})
            return redirect("core:support")

        if form.is_valid():
            phone = form.cleaned_data["phone"]
            since = timezone.now() - timedelta(hours=1)
            if SupportTicket.objects.filter(phone=phone, created_at__gte=since).count() >= MAX_TICKETS_PER_HOUR:
                form.add_error(
                    None,
                    "از این شماره در یک ساعت گذشته چند درخواست ثبت شده است. "
                    "لطفاً کمی بعد دوباره تلاش کنید یا با ما تماس بگیرید.",
                )
            else:
                ticket = form.save(commit=False)
                ticket.user = request.user if request.user.is_authenticated else None
                ticket.chat_locked = ticket.category == SupportTicket.Category.PRE_SALE
                ticket.save()

                if ticket.chat_locked:
                    text = pre_sale_message(ticket.full_name)
                    TicketMessage.objects.create(
                        ticket=ticket, sender=TicketMessage.Sender.SUPPORT, body=text
                    )
                    notify_support_sms(ticket.phone, text)
                    ticket.sms_notified_at = timezone.now()
                    ticket.save(update_fields=["sms_notified_at", "updated_at"])

                remember_ticket(request, ticket)
                url = reverse("core:ticket", args=[ticket.code])
                if wants_json:
                    return JsonResponse({"ok": True, "code": ticket.code, "url": url})
                return redirect(url)

        if wants_json:
            errors = {
                (k if k != "__all__" else "form"): v[0] for k, v in form.errors.items()
            }
            return JsonResponse({"ok": False, "errors": errors}, status=400)
        return render(request, self.template_name, self._context(request, form))


class TicketTrackView(View):
    """Look up a ticket with the code and the phone number used on it."""

    def post(self, request):
        code = (request.POST.get("code") or "").strip().upper()
        from .forms import _clean_phone

        phone = _clean_phone(request.POST.get("phone") or "")
        ticket = SupportTicket.objects.filter(code=code, phone=phone).first()
        if ticket is None:
            return redirect(f"{reverse('core:support')}?track=error#track")
        remember_ticket(request, ticket)
        return redirect(reverse("core:ticket", args=[ticket.code]))


class TicketDetailView(View):
    """Ticket page: summary, conversation and (when open) a reply box."""

    template_name = "core/ticket_detail.html"

    def _render(self, request, ticket, reply_form=None):
        qs = ticket.messages.all()
        if not request.user.is_staff:
            qs = qs.filter(is_internal=False)
        steps = [
            ("ثبت درخواست", True),
            ("در حال بررسی", ticket.status != SupportTicket.Status.NEW),
            ("پاسخ پشتیبانی", ticket.status in (
                SupportTicket.Status.WAITING,
                SupportTicket.Status.RESOLVED,
                SupportTicket.Status.CLOSED,
            )),
            ("بسته شده", ticket.status == SupportTicket.Status.CLOSED),
        ]
        return render(
            request,
            self.template_name,
            {
                "ticket": ticket,
                "steps": steps,
                "messages": qs,
                "reply_form": reply_form or TicketReplyForm(),
                "reply_allowed": ticket.can_customer_reply,
                "request_types": REQUEST_TYPES,
                "category_fields": category_fields(ticket.category),
            },
        )

    def get(self, request, code):
        ticket = find_ticket(request, code)
        if ticket is None:
            return redirect(f"{reverse('core:support')}?ticket=notfound#track")
        return self._render(request, ticket)

    def post(self, request, code):
        ticket = find_ticket(request, code)
        if ticket is None:
            return redirect(f"{reverse('core:support')}?ticket=notfound#track")
        if not ticket.can_customer_reply:
            return redirect(f"{reverse('core:ticket', args=[ticket.code])}#chat")

        form = TicketReplyForm(request.POST)
        if not form.is_valid():
            return self._render(request, ticket, reply_form=form)

        TicketMessage.objects.create(
            ticket=ticket,
            sender=TicketMessage.Sender.CUSTOMER,
            author=request.user if request.user.is_authenticated else None,
            body=form.cleaned_data["body"],
        )
        ticket.has_unread_for_staff = True
        if ticket.status in (SupportTicket.Status.WAITING, SupportTicket.Status.RESOLVED):
            ticket.status = SupportTicket.Status.IN_PROGRESS
        ticket.save(update_fields=["has_unread_for_staff", "status", "updated_at"])
        return redirect(f"{reverse('core:ticket', args=[ticket.code])}#chat")


class TicketAttachmentView(View):
    """Downloads an attachment only for people who may see the ticket."""

    def get(self, request, code):
        ticket = find_ticket(request, code)
        if ticket is None or not ticket.attachment:
            raise Http404("attachment not found")
        try:
            handle = ticket.attachment.open("rb")
        except FileNotFoundError:
            raise Http404("attachment not found")
        response = FileResponse(
            handle,
            as_attachment=True,
            filename=f"{ticket.code}-{os.path.basename(ticket.attachment.name)}",
        )
        response["X-Content-Type-Options"] = "nosniff"
        return response


def error_404(request, exception):
    """Handler for unknown URLs. Rendered with the site context (nav, contact, brand)."""
    return render(request, "404.html", status=404)


def error_500(request):
    """Handler for unhandled server errors. Rendered with the site context."""
    return render(request, "500.html", status=500)


class RobotsTxtView(TemplateView):
    template_name = "robots.txt"
    content_type = "text/plain; charset=utf-8"
