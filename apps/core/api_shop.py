"""Shop API (v1): cart, checkout, orders, payments and tickets.

The web pages keep the cart in the session. For apps every cart is a ``Cart``
row with a secret token; guests send it in ``X-Cart-Token`` (or ``cart_token``
in the body/query) and signed-in users can use their login token instead.
Checkout and payment verification call the same services as the web views, so
order totals, snapshots and payment settlement stay on the server.
"""

import secrets

from django.db.models import Count, Q
from django.templatetags.static import static
from django.urls import reverse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.authentication import IsLoggedIn
from apps.accounts.models import Address
from apps.accounts.serializers import AddressSerializer

from . import cart
from .api import CatalogPagination, error_response
from .cart import DbCartStore
from .forms import CheckoutForm
from .models import Cart, Order, Payment, SupportTicket
from .orders import create_order_from_cart, create_payment, settle_payment, start_gateway_payment
from .payments import GatewayError, gateway_for
from .products import default_size, get_product, get_size
from .serializers import absolute
from .shop import PROVINCES, get_shipping, shipping_methods
from .utils import toman_text

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def _parse_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.translate(_DIGITS).strip())
        except ValueError:
            return None
    return None


def _truthy(value):
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in ("1", "true", "yes", "on")


def _body(request):
    """Request body as a plain dict (JSON or form data)."""
    data = request.data
    if hasattr(data, "dict"):
        return data.dict()
    return dict(data) if isinstance(data, dict) else {}


# --- Cart helpers -------------------------------------------------------------


def _cart_token(request):
    token = (request.headers.get("X-Cart-Token") or "").strip()
    if not token:
        token = str(request.query_params.get("cart_token") or "").strip()
    if not token and request.method not in ("GET", "HEAD"):
        data = _body(request)
        token = str(data.get("cart_token") or "").strip()
    return token[:64]


def _resolve_cart(request, create=False):
    """The cart of the request: the user's cart, or a guest cart by token.

    A guest cart token sent by a signed-in user is merged into that user's cart.
    """
    token = _cart_token(request)
    user = request.user if request.user.is_authenticated else None
    if user is not None:
        cart_obj, _ = Cart.objects.get_or_create(user=user)
        if token:
            other = Cart.objects.filter(token=token, user__isnull=True).exclude(pk=cart_obj.pk).first()
            if other is not None:
                target, source = DbCartStore(cart_obj), DbCartStore(other)
                cart.merge_sessions(target, source)
                target.save()
                source.save()
                other.delete()
        return cart_obj
    if token:
        found = Cart.objects.filter(token=token, user__isnull=True).first()
        if found is not None or not create:
            return found
    return Cart.objects.create() if create else None


def _cart_missing():
    return error_response(
        "سبد خرید پیدا نشد. اول یک سبد بسازید (POST /api/v1/cart/) یا توکن سبد را بفرستید.",
        {"cart_token": "توکن سبد ارسال نشده یا معتبر نیست."},
    )


def _image_url(url):
    image = (url or "").strip() or static("img/og-image.jpg")
    if not image.startswith(("http://", "https://", "/")):
        image = static(image)
    return image


def _cart_payload(request, cart_obj):
    data = cart.summary(DbCartStore(cart_obj))
    items = []
    for item in data["items"]:
        items.append(
            {
                "key": item["key"],
                "slug": item["slug"],
                "title": item["title"],
                "category_title": item["category_title"],
                "style": item["style"],
                "image": _image_url(item["image"]),
                "size_slug": item["size_slug"],
                "size_title": item["size_title"],
                "unit": item["unit"],
                "unit_price": item["unit_price"],
                "qty": item["qty"],
                "note": item["note"],
                "line_total": item["line_total"],
                "line_total_fa": toman_text(item["line_total"]),
                "product_url": reverse("core:product", args=[item["slug"]]),
            }
        )
    return {
        "cart_token": cart_obj.token,
        "count": data["count"],
        "lines": data["lines"],
        "subtotal": data["subtotal"],
        "subtotal_fa": toman_text(data["subtotal"]),
        "items": items,
    }


class CartView(APIView):
    """GET / POST / DELETE /api/v1/cart/"""

    def get(self, request):
        cart_obj = _resolve_cart(request, create=request.user.is_authenticated)
        if cart_obj is None:
            return _cart_missing()
        return Response(_cart_payload(request, cart_obj))

    def post(self, request):
        existing = _resolve_cart(request, create=False)
        created = existing is None
        cart_obj = _resolve_cart(request, create=True) if created else existing
        return Response(
            _cart_payload(request, cart_obj),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request):
        cart_obj = _resolve_cart(request)
        if cart_obj is None:
            return _cart_missing()
        store = DbCartStore(cart_obj)
        cart.clear(store)
        store.save()
        return Response(_cart_payload(request, cart_obj))


class CartItemsView(APIView):
    """POST /api/v1/cart/items/ - add a product (and size) to the cart."""

    def post(self, request):
        cart_obj = _resolve_cart(request)
        if cart_obj is None:
            return _cart_missing()
        data = _body(request)
        slug = str(data.get("slug") or "").strip().lower()
        product = get_product(slug)
        if product is None:
            return error_response("محصول پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)

        size_slug = str(data.get("size") or "").strip().lower()
        if size_slug == "custom":
            return error_response(
                "برای سایز شخصی با پشتیبان تماس بگیرید.",
                {"size": "سایز شخصی را نمی‌توان به سبد اضافه کرد."},
            )

        store = DbCartStore(cart_obj)
        added = cart.add_item(
            store,
            slug,
            qty=data.get("qty") or 1,
            note=str(data.get("note") or "").strip(),
            size_slug=size_slug,
        )
        if not added:
            return error_response(
                "محصول یا سایز پیدا نشد.",
                {"size": "سایز انتخاب‌شده برای این محصول معتبر نیست."},
                status_code=status.HTTP_404_NOT_FOUND,
            )
        store.save()

        chosen = (get_size(product, size_slug) or default_size(product)) if product["sizes"] else None
        key = cart.line_key(product["slug"], chosen["slug"] if chosen else "")
        payload = _cart_payload(request, cart_obj)
        payload["item_key"] = key
        label = f"{product['title']} — {chosen['title']}" if chosen else product["title"]
        payload["message"] = f"«{label}» به سبد خرید اضافه شد."
        return Response(payload, status=status.HTTP_201_CREATED)


class CartItemDetailView(APIView):
    """PATCH / DELETE /api/v1/cart/items/<key>/ - change qty or note, or remove."""

    @staticmethod
    def _line(cart_obj, key):
        store = DbCartStore(cart_obj)
        data = cart.summary(store)
        current = next(
            (i for i in data["items"] if i["key"] == key or i["slug"] == key),
            None,
        )
        return store, current

    def patch(self, request, key):
        cart_obj = _resolve_cart(request)
        if cart_obj is None:
            return _cart_missing()
        store, current = self._line(cart_obj, key)
        if current is None:
            return error_response(
                "این محصول در سبد خرید نیست.", status_code=status.HTTP_404_NOT_FOUND
            )
        data = _body(request)
        if "qty" not in data and "note" not in data:
            return error_response(
                "مقدار جدید را بفرستید.",
                {"qty": "یکی از فیلدهای qty یا note را ارسال کنید."},
            )

        qty = None
        if "qty" in data:
            qty = _parse_int(data.get("qty"))
            if qty is None:
                return error_response("تعداد معتبر نیست.", {"qty": "تعداد باید عدد باشد."})
            if qty < 0:
                return error_response("تعداد معتبر نیست.", {"qty": "تعداد نمی‌تواند منفی باشد."})
            if qty > cart.MAX_QTY:
                return error_response(
                    "تعداد بیش از حد مجاز است.",
                    {"qty": f"حداکثر تعداد هر قلم {cart.MAX_QTY} عدد است."},
                )
        note = str(data.get("note") or "").strip() if "note" in data else None

        cart.update_item(store, current["key"], qty=qty, note=note)
        store.save()
        return Response(_cart_payload(request, cart_obj))

    def delete(self, request, key):
        cart_obj = _resolve_cart(request)
        if cart_obj is None:
            return _cart_missing()
        store, current = self._line(cart_obj, key)
        if current is None:
            return error_response(
                "این محصول در سبد خرید نیست.", status_code=status.HTTP_404_NOT_FOUND
            )
        cart.remove_item(store, current["key"])
        store.save()
        return Response(_cart_payload(request, cart_obj))


# --- Checkout -----------------------------------------------------------------


def _shipping_rows():
    rows = []
    for method in shipping_methods():
        cost = int(method["cost"])
        rows.append({**method, "cost": cost, "cost_fa": toman_text(cost) if cost else "رایگان"})
    return rows


class CheckoutView(APIView):
    """GET / POST /api/v1/checkout/ - shipping quote and order placement."""

    def get(self, request):
        cart_obj = _resolve_cart(request, create=request.user.is_authenticated)
        if cart_obj is None:
            return _cart_missing()
        payload = _cart_payload(request, cart_obj)
        if payload["lines"] == 0:
            return error_response("سبد خرید خالی است.")

        selected = (request.query_params.get("shipping") or "freight").strip().lower()
        methods = _shipping_rows()
        method = next((m for m in methods if m["value"] == selected), None)
        if method is None:
            return error_response(
                "روش ارسال معتبر نیست.", {"shipping": "یکی از روش‌های ارسال را انتخاب کنید."}
            )
        total = payload["subtotal"] + method["cost"]
        addresses = []
        if request.user.is_authenticated:
            rows = Address.objects.filter(user=request.user)
            addresses = AddressSerializer(rows, many=True).data
        return Response(
            {
                "cart": payload,
                "shipping_methods": methods,
                "selected_shipping": method["value"],
                "provinces": PROVINCES,
                "totals": {
                    "subtotal": payload["subtotal"],
                    "shipping_cost": method["cost"],
                    "shipping_cost_fa": method["cost_fa"],
                    "total": total,
                    "total_fa": toman_text(total),
                },
                "addresses": addresses,
            }
        )

    def post(self, request):
        cart_obj = _resolve_cart(request, create=request.user.is_authenticated)
        if cart_obj is None:
            return _cart_missing()
        store = DbCartStore(cart_obj)
        cart_data = cart.summary(store)
        if not cart_data["items"]:
            return error_response("سبد خرید خالی است.")

        data = _body(request)
        user = request.user if request.user.is_authenticated else None
        address = None
        address_id = data.get("address_id")
        if address_id not in (None, ""):
            if user is None:
                return error_response(
                    "برای استفاده از آدرس ذخیره‌شده باید وارد حساب کاربری شوید.",
                    {"address_id": "ابتدا وارد حساب کاربری شوید."},
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )
            pk = _parse_int(address_id)
            address = Address.objects.filter(pk=pk, user=user).first() if pk else None
            if address is None:
                return error_response(
                    "آدرس انتخاب‌شده پیدا نشد.",
                    {"address_id": "آدرس ذخیره‌شده با این شناسه پیدا نشد."},
                )
            base = {
                "full_name": address.full_name,
                "phone": address.phone,
                "province": address.province,
                "city": address.city,
                "address": address.address,
                "postal_code": address.postal_code,
            }
            for field, value in data.items():
                if field in ("address_id", "save_address") or value in (None, ""):
                    continue
                base[field] = value
            data = base

        form = CheckoutForm(data)
        if "website" in form.errors:  # bot: store nothing
            return error_response("درخواست نامعتبر است.")
        if not form.is_valid():
            errors = {
                ("form" if key == "__all__" else key): str(messages[0])
                for key, messages in form.errors.items()
            }
            return error_response("اطلاعات وارد شده معتبر نیست.", errors)

        cleaned = form.cleaned_data
        save_address = _truthy(data.get("save_address")) and user is not None and address is None
        order, payment = create_order_from_cart(
            user, cart_data["items"], cart_data["subtotal"], cleaned
        )
        if save_address:
            Address.objects.create(
                user=user,
                title=str(data.get("address_title") or "").strip()[:40],
                full_name=cleaned["full_name"],
                phone=cleaned["phone"],
                province=cleaned["province"],
                city=cleaned["city"],
                address=cleaned["address"],
                postal_code=cleaned["postal_code"],
            )
        cart.clear(store)
        store.save()

        return Response(
            {
                "ok": True,
                "order": _order_detail(order, request),
                "payment": _payment_payload(payment, request),
                "access_token": order.access_token if user is None else None,
            },
            status=status.HTTP_201_CREATED,
        )


# --- Orders and payments ------------------------------------------------------


def _order_token(request):
    token = (request.headers.get("X-Order-Token") or "").strip()
    if not token:
        token = str(request.query_params.get("order_token") or "").strip()
    if not token and request.method not in ("GET", "HEAD"):
        token = str(_body(request).get("order_token") or "").strip()
    return token[:80]


def _order_access(request, order):
    user = request.user
    if user.is_authenticated and (
        user.is_staff or order.user_id == user.id or order.phone == user.username
    ):
        return True
    token = _order_token(request)
    return bool(
        token and order.access_token and secrets.compare_digest(token, order.access_token)
    )


def _order_from_request(request, code):
    code = (code or "").strip().upper()
    order = (
        Order.objects.filter(code=code)
        .select_related("user")
        .prefetch_related("items", "payments")
        .first()
    )
    if order is None or not _order_access(request, order):
        return None
    return order


def _order_card(order, request):
    items = list(order.items.all())
    first = items[0] if items else None
    image = first.image_url if first else static("img/og-image.jpg")
    return {
        "code": order.code,
        "status": order.status,
        "status_title": order.get_status_display(),
        "status_tone": order.status_tone,
        "payment_status": "paid" if order.is_paid else ("pending" if order.can_pay else order.status),
        "can_pay": order.can_pay,
        "is_paid": order.is_paid,
        "item_count": sum(item.qty for item in items),
        "items_count": len(items),
        "first_item_title": first.title if first else "",
        "first_item_image": absolute(request, _image_url(image)),
        "subtotal": order.subtotal,
        "shipping_cost": order.shipping_cost,
        "total_amount": order.total_amount,
        "total_amount_fa": toman_text(order.total_amount),
        "created_at": order.created_at,
        "paid_at": order.paid_at,
        "detail_url": reverse("api:order", args=[order.code]),
    }


def _order_detail(order, request):
    items = []
    for item in order.items.all():
        items.append(
            {
                "product_slug": item.product_slug,
                "title": item.title,
                "category_title": item.category_title,
                "style": item.style,
                "size_title": item.size_title,
                "image": absolute(request, _image_url(item.image_url)),
                "unit": item.unit,
                "unit_price": item.unit_price,
                "qty": item.qty,
                "note": item.note,
                "line_total": item.unit_price * item.qty,
                "line_total_fa": toman_text(item.unit_price * item.qty),
                "product_url": reverse("core:product", args=[item.product_slug]),
            }
        )
    payments = [
        {
            "code": payment.code,
            "gateway": payment.gateway,
            "gateway_title": gateway_for(payment).title,
            "amount": payment.amount,
            "status": payment.status,
            "status_title": payment.get_status_display(),
            "reference_id": payment.reference_id,
            "message": payment.message,
            "created_at": payment.created_at,
            "paid_at": payment.paid_at,
        }
        for payment in order.payments.all()
    ]
    shipping = get_shipping(order.shipping_method)
    return {
        "code": order.code,
        "status": order.status,
        "status_title": order.get_status_display(),
        "status_tone": order.status_tone,
        "can_pay": order.can_pay,
        "is_paid": order.is_paid,
        "full_name": order.full_name,
        "phone": order.phone,
        "province": order.province,
        "city": order.city,
        "address": order.address,
        "postal_code": order.postal_code,
        "shipping_method": order.shipping_method,
        "shipping_title": shipping["title"] if shipping else order.shipping_method,
        "shipping_cost": order.shipping_cost,
        "subtotal": order.subtotal,
        "total_amount": order.total_amount,
        "total_amount_fa": toman_text(order.total_amount),
        "note": order.note,
        "tracking_code": order.tracking_code,
        "item_count": sum(item["qty"] for item in items),
        "created_at": order.created_at,
        "paid_at": order.paid_at,
        "updated_at": order.updated_at,
        "items": items,
        "payments": payments,
        "pay_url": reverse("api:order_pay", args=[order.code]) if order.can_pay else None,
    }


def _payment_payload(payment, request):
    return {
        "code": payment.code,
        "order_code": payment.order.code,
        "gateway": payment.gateway,
        "gateway_title": gateway_for(payment).title,
        "amount": payment.amount,
        "status": payment.status,
        "status_title": payment.get_status_display(),
        "authority": payment.authority,
        "reference_id": payment.reference_id,
        "message": payment.message,
        "created_at": payment.created_at,
        "paid_at": payment.paid_at,
        "start_url": reverse("api:payment_start", args=[payment.code]),
        "callback_url": reverse("api:payment_callback", args=[payment.code]),
        "status_url": reverse("api:payment", args=[payment.code]),
    }


class OrderListView(APIView):
    """GET /api/v1/orders/ - orders of the signed-in account."""

    permission_classes = [IsLoggedIn]

    def get(self, request):
        user = request.user
        queryset = (
            Order.objects.filter(Q(user=user) | Q(phone=user.username))
            .distinct()
            .prefetch_related("items")
            .order_by("-created_at")
        )
        paginator = CatalogPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        rows = [_order_card(order, request) for order in page]
        return paginator.get_paginated_response(rows)


class OrderDetailView(APIView):
    """GET /api/v1/orders/<code>/ - order receipt.

    Allowed for the owner (login token), staff, or a guest with the order
    ``access_token`` from checkout in ``X-Order-Token`` (or ``order_token``).
    """

    def get(self, request, code):
        order = _order_from_request(request, code)
        if order is None:
            return error_response("سفارش پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)
        return Response(_order_detail(order, request))


class OrderPayView(APIView):
    """POST /api/v1/orders/<code>/pay/ - make a new payment attempt for an order."""

    def post(self, request, code):
        order = _order_from_request(request, code)
        if order is None:
            return error_response("سفارش پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)
        if not order.can_pay:
            return error_response(
                "این سفارش قابل پرداخت نیست.",
                {"status": "وضعیت سفارش در انتظار پرداخت نیست."},
            )
        payment = create_payment(order)
        return Response(
            {"ok": True, "payment": _payment_payload(payment, request)},
            status=status.HTTP_201_CREATED,
        )


def _payment_from_request(request, code):
    payment = (
        Payment.objects.filter(code=(code or "").strip().upper())
        .select_related("order")
        .first()
    )
    if payment is None or not _order_access(request, payment.order):
        return None
    return payment


class PaymentDetailView(APIView):
    """GET /api/v1/payments/<code>/ - status of one payment attempt."""

    def get(self, request, code):
        payment = _payment_from_request(request, code)
        if payment is None:
            return error_response("پرداخت پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)
        return Response(_payment_payload(payment, request))


class PaymentStartView(APIView):
    """POST /api/v1/payments/<code>/start/ - open the gateway for a payment.

    The server calls the gateway and returns ``payment_url``. For Zarinpal this
    is the StartPay address; for the built-in test gateway it is the site's
    test payment page.
    """

    def post(self, request, code):
        payment = _payment_from_request(request, code)
        if payment is None:
            return error_response("پرداخت پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)
        order = payment.order
        if order.status != Order.Status.PENDING_PAYMENT:
            return error_response(
                "این سفارش در انتظار پرداخت نیست.",
                {"status": order.get_status_display()},
            )
        if payment.status == Payment.Status.PAID:
            return error_response("این پرداخت قبلاً انجام شده است.", status_code=status.HTTP_409_CONFLICT)
        if payment.status != Payment.Status.PENDING:
            return error_response(
                "این پرداخت معتبر نیست. یک پرداخت جدید بسازید.",
                {"status": payment.get_status_display()},
            )

        callback_url = request.build_absolute_uri(reverse("api:payment_callback", args=[payment.code]))
        try:
            redirect_url = start_gateway_payment(payment, callback_url)
        except GatewayError as exc:
            return error_response(str(exc), status_code=status.HTTP_502_BAD_GATEWAY)
        payment.refresh_from_db()

        payload = _payment_payload(payment, request)
        payload["ok"] = True
        payload["test"] = payment.gateway == Payment.Gateway.TEST
        payload["payment_url"] = (
            redirect_url if redirect_url else reverse("core:payment_start", args=[payment.code])
        )
        return Response(payload)


class PaymentCallbackView(APIView):
    """GET / POST /api/v1/payments/<code>/callback/ - gateway return URL.

    Verifies the payment on the server (``settle_payment``) and returns JSON.
    The gateway redirects the buyer here without login headers, so this endpoint
    is open; it only verifies the stored payment with the stored gateway data
    and returns the payment/order status.
    """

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
        if payment is None:
            return error_response("پرداخت پیدا نشد.", status_code=status.HTTP_404_NOT_FOUND)

        if request.method == "GET":
            params = request.query_params
        else:
            data = request.data
            has_data = hasattr(data, "get") and len(data) > 0
            params = data if has_data else request.query_params

        callback_url = request.build_absolute_uri(reverse("api:payment_callback", args=[payment.code]))
        outcome = settle_payment(payment, params, callback_url)

        payment.refresh_from_db()
        order = (
            Order.objects.filter(pk=payment.order_id)
            .prefetch_related("items", "payments")
            .first()
        )
        return Response(
            {
                "ok": outcome in ("paid", "already_paid"),
                "result": outcome,
                "payment": _payment_payload(payment, request),
                "order": {
                    "code": order.code,
                    "status": order.status,
                    "status_title": order.get_status_display(),
                    "status_tone": order.status_tone,
                    "is_paid": order.is_paid,
                    "can_pay": order.can_pay,
                    "total_amount": order.total_amount,
                    "total_amount_fa": toman_text(order.total_amount),
                    "paid_at": order.paid_at,
                },
            }
        )


# --- Support tickets ----------------------------------------------------------


class TicketListView(APIView):
    """GET /api/v1/tickets/ - support tickets of the signed-in account."""

    permission_classes = [IsLoggedIn]

    def get(self, request):
        user = request.user
        queryset = (
            SupportTicket.objects.filter(Q(user=user) | Q(phone=user.username))
            .distinct()
            .annotate(_msg_count=Count("messages", filter=Q(messages__is_internal=False)))
            .order_by("-created_at")
        )
        paginator = CatalogPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        rows = [
            {
                "code": ticket.code,
                "category": ticket.category,
                "category_title": ticket.get_category_display(),
                "status": ticket.status,
                "status_title": ticket.get_status_display(),
                "status_tone": ticket.status_tone,
                "priority": ticket.priority,
                "priority_title": ticket.get_priority_display(),
                "full_name": ticket.full_name,
                "phone": ticket.phone,
                "order_number": ticket.order_number,
                "product": ticket.product,
                "description": ticket.description,
                "reply_way": ticket.reply_way,
                "reply_way_title": ticket.get_reply_way_display(),
                "has_attachment": bool(ticket.attachment),
                "can_reply": ticket.can_customer_reply,
                "messages_count": ticket._msg_count,
                "created_at": ticket.created_at,
                "updated_at": ticket.updated_at,
            }
            for ticket in page
        ]
        return paginator.get_paginated_response(rows)
