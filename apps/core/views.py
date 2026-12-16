import os
import re

from django.conf import settings
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView
from datetime import timedelta

from . import cart
from .catalog import BLOG_POSTS, CATEGORIES, PARTNERS, PERKS, STATS, best_sellers, hero_hotspots
from .forms import CheckoutForm, ConsultationForm, SupportTicketForm, TicketReplyForm
from .models import (
    ConsultationRequest,
    Order,
    OrderItem,
    Payment,
    Project,
    SupportTicket,
    TicketMessage,
)
from .payments import GatewayError, gateway_for, get_gateway
from .products import (
    AFTER_SALES,
    DEFAULT_PAGE_SIZE,
    PRODUCT_SORTS,
    SORT_VALUES,
    category_list,
    default_size,
    get_product,
    get_size,
    normalize_query,
    product_count,
    product_options,
    related_products,
    search_products,
)
from .shop import get_shipping, shipping_methods
from .support import FAQ_GROUPS, REQUEST_TYPES, category_fields, notify_support_sms, pre_sale_message
from .utils import to_persian_digits, toman_text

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
    """Product listing: search, category/sub-category filters, sort and pages."""

    template_name = "core/products.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        params = self.request.GET
        query = normalize_query(params.get("q"))
        slug = (params.get("cat") or "").strip().lower()[:40]
        sub = (params.get("sub") or "").strip().lower()[:40]
        sort = (params.get("sort") or "default").strip().lower()
        if sort not in SORT_VALUES:
            sort = "default"

        categories = category_list()
        active = next((c for c in categories if c["slug"] == slug), None)
        if slug and active is None:
            raise Http404("category not found")
        active_sub = (
            next((s for s in active["subs"] if s["slug"] == sub), None)
            if active and sub else None
        )
        if sub and active_sub is None:
            raise Http404("sub-category not found")

        results = search_products(query=query, category_slug=slug, sub_slug=sub, sort=sort)
        paginator = Paginator(results, DEFAULT_PAGE_SIZE)
        page_obj = paginator.get_page(params.get("page"))
        ctx.update(
            {
                "categories": categories,
                "active_category": active,
                "active_sub": active_sub,
                "products": page_obj.object_list,
                "page_obj": page_obj,
                "page_range": paginator.get_elided_page_range(page_obj.number),
                "result_count": paginator.count,
                "total_count": product_count(),
                "query": query,
                "sort": sort,
                "sort_options": PRODUCT_SORTS,
                "product_options": product_options(),
                "consult_sent": params.get("consult") == "ok",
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

        sizes = product["sizes"]
        size_param = (self.request.GET.get("size") or "").strip().lower()
        custom_selected = bool(sizes and size_param == "custom")
        selected = None if custom_selected else (get_size(product, size_param) if sizes else None)
        if sizes and selected is None and not custom_selected:
            selected = default_size(product)
        selected_slug = "custom" if custom_selected else (selected["slug"] if selected else "")
        base_specs = product["specs"]
        specs = ([*selected["specs"], *base_specs] if selected else list(base_specs))
        sizes_payload = {
            "baseSpecs": base_specs,
            "sizes": [{**size, "priceFa": toman_text(size["price"])} for size in sizes],
        }
        ctx.update(
            {
                "product": product,
                "selected_size": selected,
                "selected_size_slug": selected_slug,
                "specs": specs,
                "sizes_payload": sizes_payload,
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


# --- Cart --------------------------------------------------------------------

ORDER_SESSION_KEY = "orders"


def _wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


def _safe_next(request, fallback):
    """Back to the page that posted; same-site paths only."""
    nxt = (request.POST.get("next") or "").strip()
    if nxt.startswith("/") and not nxt.startswith("//"):
        return nxt
    return fallback


def _cart_payload(session):
    data = cart.summary(session)
    return {
        "ok": True,
        "count": data["count"],
        "lines": data["lines"],
        "subtotal": data["subtotal"],
        "subtotal_fa": toman_text(data["subtotal"]),
    }


def remember_order(request, order: Order) -> None:
    """Keep the order code in the session so a guest can open it again."""
    codes = [c for c in request.session.get(ORDER_SESSION_KEY, []) if c != order.code]
    codes.insert(0, order.code)
    request.session[ORDER_SESSION_KEY] = codes[:25]


def find_order(request, code):
    code = (code or "").strip().upper()
    order = (
        Order.objects.filter(code=code)
        .select_related("user")
        .prefetch_related("items", "payments")
        .first()
    )
    if order is None:
        return None
    if not order.has_access(request.user, request.session.get(ORDER_SESSION_KEY, [])):
        return None
    return order


class CartView(TemplateView):
    template_name = "core/cart.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["cart"] = cart.summary(self.request.session)
        ctx["suggested"] = products_for()[:4]
        return ctx


class CartAddView(View):
    """Adds a product to the session cart. JSON for fetch(), redirect for forms."""

    def post(self, request):
        slug = (request.POST.get("slug") or "").strip().lower()
        product = get_product(slug)
        wants_json = _wants_json(request)
        if product is None:
            if wants_json:
                return JsonResponse({"ok": False, "error": "محصول پیدا نشد."}, status=404)
            return redirect("core:products")

        size_slug = (request.POST.get("size") or "").strip().lower()
        if size_slug == "custom":
            if wants_json:
                return JsonResponse({"ok": False, "error": "برای سایز شخصی با پشتیبان تماس بگیرید."}, status=400)
            nxt = _safe_next(request, reverse("core:product", args=[slug]))
            joiner = "&" if "?" in nxt else "?"
            return redirect(f"{nxt}{joiner}size=custom#buy")
        added = cart.add_item(
            request.session,
            slug,
            qty=request.POST.get("qty") or 1,
            note=(request.POST.get("note") or "").strip(),
            size_slug=size_slug,
        )
        chosen = (get_size(product, size_slug) or default_size(product)) if product["sizes"] else None
        if not added:
            if wants_json:
                return JsonResponse({"ok": False, "error": "محصول یا سایز پیدا نشد."}, status=404)
            return redirect("core:products")
        if wants_json:
            payload = _cart_payload(request.session)
            label = f"{product['title']} — {chosen['title']}" if chosen else product["title"]
            payload["message"] = f"«{label}» به سبد خرید اضافه شد."
            if chosen:
                payload["size"] = chosen["slug"]
            return JsonResponse(payload)

        nxt = _safe_next(request, reverse("core:product", args=[slug]))
        joiner = "&" if "?" in nxt else "?"
        size_part = f"&size={chosen['slug']}" if chosen else ""
        return redirect(f"{nxt}{joiner}cart=added{size_part}#buy")


class CartItemView(View):
    """Changes quantity, note or removes one cart line."""

    def post(self, request):
        key = (request.POST.get("key") or request.POST.get("slug") or "").strip().lower()
        action = (request.POST.get("action") or "save").strip().lower()
        wants_json = _wants_json(request)
        session = request.session

        current = next(
            (i for i in cart.summary(session)["items"] if i["key"] == key or i["slug"] == key),
            None,
        )
        if current is None:
            if wants_json:
                return JsonResponse({"ok": False, "error": "این محصول در سبد خرید نیست."}, status=404)
            return redirect("core:cart")
        line_key = current["key"]

        if action == "remove":
            cart.remove_item(session, line_key)
            result = {"key": line_key, "removed": True}
        elif action == "inc":
            result = cart.update_item(session, line_key, qty=current["qty"] + 1)
        elif action == "dec":
            result = cart.update_item(session, line_key, qty=current["qty"] - 1)
        elif action == "note":
            result = cart.update_item(session, line_key, note=request.POST.get("note") or "")
        else:  # save / set
            result = cart.update_item(
                session,
                line_key,
                qty=request.POST.get("qty") or current["qty"],
                note=request.POST.get("note") if "note" in request.POST else None,
            )

        data = cart.summary(session)
        item = next((i for i in data["items"] if i["key"] == line_key), None)
        if wants_json:
            payload = _cart_payload(session)
            payload["removed"] = bool(result and result.get("removed"))
            payload["key"] = line_key
            payload["item"] = None if item is None else {
                "key": item["key"],
                "slug": item["slug"],
                "size_title": item["size_title"],
                "qty": item["qty"],
                "note": item["note"],
                "line_total": item["line_total"],
                "line_total_fa": toman_text(item["line_total"]),
                "unit_price_fa": toman_text(item["unit_price"]),
            }
            return JsonResponse(payload)
        return redirect("core:cart")


class CartClearView(View):
    def post(self, request):
        cart.clear(request.session)
        if _wants_json(request):
            return JsonResponse(_cart_payload(request.session))
        return redirect("core:cart")


# --- Checkout and orders ------------------------------------------------------


def _shipping_ui(selected):
    """Shipping options with display costs, plus the selected one."""
    methods = []
    selected_method = None
    for method in shipping_methods():
        row = {**method, "cost_fa": toman_text(method["cost"]) if method["cost"] else "رایگان"}
        methods.append(row)
        if method["value"] == selected:
            selected_method = row
    return methods, selected_method or methods[0]


class CheckoutView(View):
    """Order form: recipient, address, shipping method, then a payment record."""

    template_name = "core/checkout.html"

    def _initial(self, request):
        phone = account_phone(request)
        if not phone:
            return {}
        profile = getattr(request.user, "profile", None)
        return {"phone": phone, "full_name": (getattr(profile, "full_name", "") or "").strip()}

    def _context(self, request, form=None, cart_data=None, selected=None):
        cart_data = cart_data or cart.summary(request.session)
        form = form or CheckoutForm(initial=self._initial(request))
        if selected is None:
            selected = form["shipping"].value() or "freight"
        methods, selected_method = _shipping_ui(selected)
        if get_shipping(selected) is None:
            selected_method = methods[0]
            selected = selected_method["value"]
        return {
            "form": form,
            "cart": cart_data,
            "shipping_methods": methods,
            "selected_shipping": selected,
            "selected_shipping_method": selected_method,
            "checkout_total": cart_data["subtotal"] + selected_method["cost"],
            "phone_prefill": account_phone(request),
        }

    def get(self, request):
        cart_data = cart.summary(request.session)
        if not cart_data["items"]:
            return redirect("core:cart")
        selected = request.GET.get("shipping") or "freight"
        if get_shipping(selected) is None:
            selected = "freight"
        return render(request, self.template_name, self._context(request, cart_data=cart_data, selected=selected))

    def post(self, request):
        cart_data = cart.summary(request.session)
        if not cart_data["items"]:
            return redirect("core:cart")

        form = CheckoutForm(request.POST)
        if "website" in form.errors:  # bot: store nothing
            return redirect("core:home")
        if not form.is_valid():
            selected = form["shipping"].value() or "freight"
            return render(
                request,
                self.template_name,
                self._context(request, form=form, cart_data=cart_data, selected=selected),
            )

        d = form.cleaned_data
        method = get_shipping(d["shipping"])
        subtotal = cart_data["subtotal"]
        shipping_cost = method["cost"]
        with transaction.atomic():
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                full_name=d["full_name"],
                phone=d["phone"],
                province=d["province"],
                city=d["city"],
                address=d["address"],
                postal_code=d["postal_code"],
                shipping_method=method["value"],
                shipping_cost=shipping_cost,
                subtotal=subtotal,
                total_amount=subtotal + shipping_cost,
                note=d["note"],
                status=Order.Status.PENDING_PAYMENT,
            )
            OrderItem.objects.bulk_create(
                [
                    OrderItem(
                        order=order,
                        product_slug=item["slug"],
                        title=item["title"],
                        category_title=item["category_title"],
                        style=item["style"],
                        size_title=item["size_title"],
                        image=item["image"],
                        unit=item["unit"],
                        unit_price=item["unit_price"],
                        qty=item["qty"],
                        note=item["note"],
                    )
                    for item in cart_data["items"]
                ]
            )
            gateway = get_gateway()
            payment = Payment.objects.create(
                order=order, gateway=gateway.key, amount=order.total_amount,
            )

        remember_order(request, order)
        cart.clear(request.session)
        return redirect("core:payment_start", code=payment.code)


class OrderDetailView(View):
    """Order receipt: status, items, totals and payment attempts."""

    template_name = "core/order_detail.html"

    def get(self, request, code):
        order = find_order(request, code)
        if order is None:
            raise Http404("order not found")
        remember_order(request, order)

        status = order.status
        steps = [
            {"title": "ثبت سفارش", "icon": "i-receipt", "done": True},
            {"title": "پرداخت", "icon": "i-credit-card",
             "done": bool(order.paid_at) and status != Order.Status.CANCELLED},
            {"title": "آماده‌سازی", "icon": "i-wrench",
             "done": status in (Order.Status.PROCESSING, Order.Status.SHIPPED, Order.Status.DELIVERED)},
            {"title": "ارسال", "icon": "i-truck",
             "done": status in (Order.Status.SHIPPED, Order.Status.DELIVERED)},
            {"title": "تحویل", "icon": "i-check-circle", "done": status == Order.Status.DELIVERED},
        ]
        if status != Order.Status.CANCELLED:
            for step in steps:
                if not step["done"]:
                    step["current"] = True
                    break

        return render(
            request,
            self.template_name,
            {
                "order": order,
                "items": order.items.all(),
                "payments": order.payments.all(),
                "steps": steps,
                "shipping": get_shipping(order.shipping_method),
                "just_paid": request.GET.get("paid") == "1",
                "pay_failed": request.GET.get("pay") == "failed",
                "pay_canceled": request.GET.get("pay") == "canceled",
            },
        )


class OrderPayView(View):
    """Starts a new payment attempt for an unpaid order."""

    def post(self, request, code):
        order = find_order(request, code)
        if order is None:
            raise Http404("order not found")
        if not order.can_pay:
            return redirect("core:order", code=order.code)

        with transaction.atomic():
            Payment.objects.filter(order=order, status=Payment.Status.PENDING).update(
                status=Payment.Status.CANCELED, message="پرداخت جدید جایگزین شد."
            )
            gateway = get_gateway()
            payment = Payment.objects.create(
                order=order, gateway=gateway.key, amount=order.total_amount,
            )
        return redirect("core:payment_start", code=payment.code)


class PaymentStartView(View):
    """Opens the payment gateway: the built-in test page or Zarinpal."""

    def get(self, request, code):
        payment = (
            Payment.objects.filter(code=(code or "").strip().upper())
            .select_related("order")
            .first()
        )
        if payment is None or not payment.order.has_access(
            request.user, request.session.get(ORDER_SESSION_KEY, [])
        ):
            raise Http404("payment not found")
        order = payment.order
        remember_order(request, order)

        if order.status != Order.Status.PENDING_PAYMENT:
            suffix = "?paid=1" if order.is_paid else ""
            return redirect(f"{reverse('core:order', args=[order.code])}{suffix}")
        if payment.status == Payment.Status.PAID:
            return redirect(f"{reverse('core:order', args=[order.code])}?paid=1")
        if payment.status != Payment.Status.PENDING:
            return redirect(f"{reverse('core:order', args=[order.code])}?pay=failed")

        gateway = gateway_for(payment)
        if payment.gateway == Payment.Gateway.TEST:
            return render(
                request,
                "core/payment_test.html",
                {"payment": payment, "order": order, "gateway_title": gateway.title},
            )

        callback_url = request.build_absolute_uri(
            reverse("core:payment_callback", args=[payment.code])
        )
        try:
            redirect_url = gateway.start(payment, callback_url)
        except GatewayError as exc:
            payment.status = Payment.Status.FAILED
            payment.message = str(exc)[:255]
            payment.save(update_fields=["status", "message"])
            return redirect(f"{reverse('core:order', args=[order.code])}?pay=failed")
        return redirect(redirect_url)


class PaymentCallbackView(View):
    """Gateway return URL: verifies the payment and settles the order once."""

    def get(self, request, code):
        return self._handle(request, code)

    def post(self, request, code):
        return self._handle(request, code)

    def _handle(self, request, code):
        payment = (
            Payment.objects.filter(code=(code or "").strip().upper())
            .select_related("order")
            .first()
        )
        if payment is None or not payment.order.has_access(
            request.user, request.session.get(ORDER_SESSION_KEY, [])
        ):
            raise Http404("payment not found")
        order = payment.order

        if payment.status == Payment.Status.PAID:
            return redirect(f"{reverse('core:order', args=[order.code])}?paid=1")
        if payment.status != Payment.Status.PENDING:
            return redirect(f"{reverse('core:order', args=[order.code])}?pay=failed")
        if order.status != Order.Status.PENDING_PAYMENT:
            return redirect("core:order", code=order.code)

        params = request.POST if request.method == "POST" else request.GET
        callback_url = request.build_absolute_uri(
            reverse("core:payment_callback", args=[payment.code])
        )
        gateway = gateway_for(payment)
        try:
            ok, reference, message = gateway.verify(payment, callback_url, params)
        except GatewayError as exc:
            ok, reference, message = False, "", str(exc)

        result = (params.get("result") or "").strip().lower()
        gateway_status = (params.get("Status") or "").strip().upper()
        canceled = (result == "cancel" or gateway_status == "NOK") and not ok
        now = timezone.now()

        with transaction.atomic():
            locked = Payment.objects.select_for_update().select_related("order").get(pk=payment.pk)
            if locked.status != Payment.Status.PENDING:
                if locked.status == Payment.Status.PAID:
                    return redirect(f"{reverse('core:order', args=[order.code])}?paid=1")
                return redirect(f"{reverse('core:order', args=[order.code])}?pay=failed")

            locked.message = (message or "")[:255]
            if ok:
                locked.status = Payment.Status.PAID
                locked.reference_id = (reference or "")[:80]
                locked.paid_at = now
                locked.verified_at = now
                locked.save(update_fields=["status", "reference_id", "paid_at", "verified_at", "message"])

                locked_order = locked.order
                if locked_order.status == Order.Status.PENDING_PAYMENT:
                    locked_order.status = Order.Status.PAID
                    locked_order.paid_at = now
                    locked_order.save(update_fields=["status", "paid_at", "updated_at"])
                Payment.objects.filter(
                    order=locked_order, status=Payment.Status.PENDING
                ).exclude(pk=locked.pk).update(
                    status=Payment.Status.CANCELED, message="پرداخت دیگری برای این سفارش انجام شد."
                )
                return redirect(f"{reverse('core:order', args=[locked_order.code])}?paid=1")

            locked.status = (
                Payment.Status.CANCELED if canceled else Payment.Status.FAILED
            )
            locked.verified_at = now
            locked.save(update_fields=["status", "message", "verified_at"])
            suffix = "?pay=canceled" if canceled else "?pay=failed"
            return redirect(f"{reverse('core:order', args=[locked.order.code])}{suffix}")


def error_404(request, exception):
    """Handler for unknown URLs. Rendered with the site context (nav, contact, brand)."""
    return render(request, "404.html", status=404)


def error_500(request):
    """Handler for unhandled server errors. Rendered with the site context."""
    return render(request, "500.html", status=500)


class RobotsTxtView(TemplateView):
    template_name = "robots.txt"
    content_type = "text/plain; charset=utf-8"
