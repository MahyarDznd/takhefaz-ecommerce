"""Order and payment services shared by the web views and the app API.

All money and status changes stay on the server: this module creates the order
from a cart snapshot, starts a payment attempt and verifies a gateway return.
The web views and the API only pass input in and show the result.
"""

from django.db import transaction
from django.utils import timezone

from .models import Order, OrderItem, Payment
from .payments import GatewayError, gateway_for, get_gateway
from .shop import get_shipping


def create_order_from_cart(user, cart_items, subtotal, cleaned):
    """Create the order, its item snapshots and a pending payment.

    ``cleaned`` is the validated data of ``CheckoutForm``. Returns (order, payment).
    """
    method = get_shipping(cleaned.get("shipping"))
    if method is None:
        raise ValueError("unknown shipping method")
    shipping_cost = method["cost"]
    with transaction.atomic():
        order = Order.objects.create(
            user=user,
            full_name=cleaned["full_name"],
            phone=cleaned["phone"],
            province=cleaned["province"],
            city=cleaned["city"],
            address=cleaned["address"],
            postal_code=cleaned.get("postal_code") or "",
            shipping_method=method["value"],
            shipping_cost=shipping_cost,
            subtotal=subtotal,
            total_amount=subtotal + shipping_cost,
            note=cleaned.get("note") or "",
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
                for item in cart_items
            ]
        )
        gateway = get_gateway()
        payment = Payment.objects.create(
            order=order, gateway=gateway.key, amount=order.total_amount,
        )
    return order, payment


def create_payment(order):
    """Start a fresh payment attempt for an unpaid order.

    Older pending attempts of the same order are canceled first.
    """
    with transaction.atomic():
        Payment.objects.filter(order=order, status=Payment.Status.PENDING).update(
            status=Payment.Status.CANCELED, message="پرداخت جدید جایگزین شد."
        )
        gateway = get_gateway()
        return Payment.objects.create(
            order=order, gateway=gateway.key, amount=order.total_amount,
        )


def start_gateway_payment(payment, callback_url):
    """Ask the gateway for a redirect URL. Returns None for the test gateway.

    When the gateway refuses, the payment is marked failed and ``GatewayError``
    is raised with a message that is safe to show to the user.
    """
    if payment.gateway == Payment.Gateway.TEST:
        return None
    gateway = gateway_for(payment)
    try:
        return gateway.start(payment, callback_url)
    except GatewayError as exc:
        payment.status = Payment.Status.FAILED
        payment.message = str(exc)[:255]
        payment.save(update_fields=["status", "message"])
        raise


def settle_payment(payment, params, callback_url):
    """Verify a gateway callback and settle the payment and order exactly once.

    ``params`` holds the gateway return values (GET query or POST body).
    Returns one of: ``paid``, ``already_paid``, ``canceled``, ``failed``,
    ``already_failed``.
    """
    if payment.status == Payment.Status.PAID:
        return "already_paid"
    if payment.status != Payment.Status.PENDING:
        return "already_failed"
    if payment.order.status != Order.Status.PENDING_PAYMENT:
        return "already_paid" if payment.order.is_paid else "already_failed"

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
            return "already_paid" if locked.status == Payment.Status.PAID else "already_failed"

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
            return "paid"

        locked.status = Payment.Status.CANCELED if canceled else Payment.Status.FAILED
        locked.verified_at = now
        locked.save(update_fields=["status", "message", "verified_at"])
        return "canceled" if canceled else "failed"
