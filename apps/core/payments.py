"""Payment gateways.

The site ships with a built-in test gateway, so the whole order flow works
locally without an account. To take real payments, set PAYMENT_GATEWAY=zarinpal
and ZARINPAL_MERCHANT_ID in the environment; the Zarinpal gateway calls the
official REST API (request, StartPay redirect, verify).
"""

import json
import secrets
import urllib.error
import urllib.request

from django.conf import settings


class GatewayError(Exception):
    """The gateway could not be reached or refused the request."""


class TestGateway:
    key = "test"
    title = "درگاه پرداخت آزمایشی"

    def start(self, payment, callback_url):
        """No external redirect: the site shows its own test payment page."""
        return None

    def verify(self, payment, callback_url, params):
        result = (params.get("result") or "").strip().lower()
        if result == "success":
            reference = "REF-" + secrets.token_hex(4).upper()
            return True, reference, "پرداخت آزمایشی با موفقیت انجام شد."
        if result == "cancel":
            return False, "", "پرداخت توسط شما لغو شد."
        return False, "", "پرداخت ناموفق بود."


class ZarinpalGateway:
    key = "zarinpal"
    title = "درگاه پرداخت زرین‌پال"

    def _base(self):
        if getattr(settings, "ZARINPAL_SANDBOX", False):
            return "https://sandbox.zarinpal.com"
        return "https://payment.zarinpal.com"

    def _merchant(self):
        merchant = (getattr(settings, "ZARINPAL_MERCHANT_ID", "") or "").strip()
        if not merchant:
            raise GatewayError("شناسه پذیرنده زرین‌پال تنظیم نشده است.")
        return merchant

    def _post(self, url, payload):
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise GatewayError("ارتباط با درگاه پرداخت برقرار نشد. دوباره تلاش کنید.") from exc

    def start(self, payment, callback_url):
        payload = {
            "merchant_id": self._merchant(),
            "amount": payment.amount,
            "currency": "IRT",
            "description": f"سفارش {payment.order.code} — {settings.SITE_NAME}",
            "callback_url": callback_url,
            "metadata": {"mobile": payment.order.phone},
        }
        body = self._post(f"{self._base()}/pg/v4/payment/request.json", payload)
        data = body.get("data") or {}
        if data.get("code") != 100 or not data.get("authority"):
            raise GatewayError("درگاه پرداخت درخواست را نپذیرفت. دوباره تلاش کنید.")
        payment.authority = data["authority"][:80]
        payment.save(update_fields=["authority"])
        return f"{self._base()}/pg/StartPay/{payment.authority}"

    def verify(self, payment, callback_url, params):
        status = (params.get("Status") or "").strip().upper()
        authority = (params.get("Authority") or payment.authority or "").strip()
        if status == "NOK":
            return False, "", "پرداخت توسط شما لغو شد."
        if status != "OK" or not authority:
            return False, "", "پرداخت ناموفق بود."
        payload = {
            "merchant_id": self._merchant(),
            "amount": payment.amount,
            "authority": authority,
        }
        try:
            body = self._post(f"{self._base()}/pg/v4/payment/verify.json", payload)
        except GatewayError as exc:
            return False, "", str(exc)
        data = body.get("data") or {}
        if data.get("code") in (100, 101):
            reference = str(data.get("ref_id") or authority)
            return True, reference, "پرداخت با موفقیت تایید شد."
        return False, "", "تایید پرداخت انجام نشد."


GATEWAYS = {
    "test": TestGateway,
    "zarinpal": ZarinpalGateway,
}


def get_gateway():
    """The gateway picked in settings, for new payments."""
    key = (getattr(settings, "PAYMENT_GATEWAY", "test") or "test").strip().lower()
    return GATEWAYS.get(key, TestGateway)()


def gateway_for(payment):
    """The gateway a payment was created with."""
    return GATEWAYS.get(payment.gateway, TestGateway)()
