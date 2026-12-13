"""Support page content: request types, form hints, FAQ and the SMS hook.

Everything the page shows lives here, so the template and the form always agree.
"""

from django.conf import settings

from .models import SupportTicket

# Cards at the top of the support page. "fields" tells the smart form which extra
# fields to show for that request type (the server checks the same rule).
REQUEST_TYPES = [
    {
        "value": SupportTicket.Category.PRE_SALE,
        "title": "مشاوره خرید",
        "icon": "i-headset",
        "text": "انتخاب مدل، اندازه و برآورد هزینه پیش از سفارش.",
        "fields": ["product"],
        "note": "با انتخاب این نوع، گفتگوی آنلاین با پشتیبانی باز می‌شود و پیامک اطلاع‌رسانی برای شما ارسال می‌شود.",
    },
    {
        "value": SupportTicket.Category.ORDER,
        "title": "پیگیری سفارش",
        "icon": "i-truck",
        "text": "وضعیت ساخت، ارسال و زمان تحویل سفارش شما.",
        "fields": ["order", "product"],
        "note": "",
    },
    {
        "value": SupportTicket.Category.TECHNICAL,
        "title": "پشتیبانی فنی",
        "icon": "i-wrench",
        "text": "راهنمایی برای نصب، تنظیم و رفع مشکل فنی.",
        "fields": ["product"],
        "note": "",
    },
    {
        "value": SupportTicket.Category.AFTER_SALES,
        "title": "نصب و خدمات پس از فروش",
        "icon": "i-shield",
        "text": "هماهنگی نصب، تعمیر و گارانتی محصول.",
        "fields": ["product"],
        "note": "",
    },
    {
        "value": SupportTicket.Category.OTHER,
        "title": "سایر درخواست‌ها",
        "icon": "i-file",
        "text": "هر پرسش یا درخواست دیگری که در دسته‌های بالا نیست.",
        "fields": [],
        "note": "",
    },
]

FAQ_GROUPS = [
    {
        "title": "سفارش و پرداخت",
        "icon": "i-bag",
        "items": [
            {
                "q": "چطور سفارش ثبت کنم؟",
                "a": "محصول را انتخاب کنید و فرم مشاوره را پر کنید. کارشناس ما اندازه و طرح را نهایی می‌کند، "
                     "قیمت را تأیید می‌کند و سپس سفارش شما ثبت می‌شود.",
            },
            {
                "q": "بعد از ثبت سفارش چطور آن را پیگیری کنم؟",
                "a": "از همین صفحه، بخش پیگیری درخواست‌ها، کد پیگیری و شماره موبایل خود را وارد کنید. "
                     "وضعیت و گفتگو با پشتیبانی در همان صفحه نمایش داده می‌شود.",
            },
            {
                "q": "پرداخت چگونه انجام می‌شود؟",
                "a": "پرداخت پس از تأیید نهایی قیمت و مشخصات سفارش انجام می‌شود. برای سفارش‌های بزرگ، "
                     "پیش‌پرداخت و تسویه مرحله‌ای هم امکان‌پذیر است.",
            },
        ],
    },
    {
        "title": "نصب و تحویل",
        "icon": "i-ruler",
        "items": [
            {
                "q": "نصب محصول بر عهده شماست؟",
                "a": "بله. نصب در تهران و شهرهای اطراف توسط تیم خودمان انجام می‌شود. برای شهرهای دور، "
                     "راهنمای نصب و هماهنگی با نصاب محلی انجام می‌شود.",
            },
            {
                "q": "قبل از سفارش باید اندازه بگیرم؟",
                "a": "اندازه تقریبی کافی است. کارشناس ما قبل از ساخت، اندازه دقیق را بررسی و تأیید می‌کند "
                     "تا محصول دقیقاً مطابق محل نصب ساخته شود.",
            },
        ],
    },
    {
        "title": "ارسال",
        "icon": "i-truck",
        "items": [
            {
                "q": "به شهرهای دیگر هم ارسال می‌کنید؟",
                "a": "بله. سفارش به سراسر ایران با باربری معتبر ارسال می‌شود. بسته‌بندی ایمن است و "
                     "هزینه ارسال پیش از ثبت سفارش اعلام می‌شود.",
            },
            {
                "q": "زمان ارسال چقدر است؟",
                "a": "زمان ساخت به مدل و حجم سفارش بستگی دارد و هنگام ثبت سفارش اعلام می‌شود. "
                     "پس از آماده شدن، زمان رسیدن بار را اطلاع می‌دهیم.",
            },
        ],
    },
    {
        "title": "گارانتی و خدمات",
        "icon": "i-shield",
        "items": [
            {
                "q": "گارانتی محصولات چقدر است؟",
                "a": "گارانتی کیفیت ساخت و رنگ محصولات یک سال است. شرایط دقیق گارانتی در فاکتور "
                     "و برگه تحویل نوشته می‌شود.",
            },
            {
                "q": "اگر مشکلی پیش بیاید چه کنم؟",
                "a": "از همین صفحه تیکت «نصب و خدمات پس از فروش» ثبت کنید یا با شماره پشتیبانی تماس بگیرید. "
                     "درخواست شما با کد پیگیری ثبت می‌شود و تا حل شدن پیگیری می‌شود.",
            },
        ],
    },
    {
        "title": "قیمت",
        "icon": "i-tag",
        "items": [
            {
                "q": "قیمت‌ها ثابت است؟",
                "a": "قیمت هر محصول به اندازه، طرح و رنگ بستگی دارد. برآورد دقیق پس از بررسی درخواست "
                     "و اندازه محل نصب اعلام می‌شود.",
            },
            {
                "q": "مشاوره و برآورد هزینه پول دارد؟",
                "a": "نه. مشاوره، اندازه‌گیری راهنما و برآورد هزینه رایگان است و تعهدی برای خرید ایجاد نمی‌کند.",
            },
        ],
    },
]


def category_fields(category: str) -> list[str]:
    """Extra fields the form must show for a request type."""
    for item in REQUEST_TYPES:
        if item["value"] == category:
            return item["fields"]
    return []


def send_sms(phone: str, text: str) -> None:
    """SMS delivery hook.

    Replace the print with the SMS provider call when the gateway is ready,
    the same way as apps.accounts.utils.send_otp_sms.
    """
    print(f"[SMS] {phone} -> {text}")


def notify_support_sms(phone: str, text: str) -> None:
    if not getattr(settings, "SUPPORT_SMS_ENABLED", True):
        return
    send_sms(phone, text)


def pre_sale_message(name: str) -> str:
    return (
        f"{name} عزیز، سلام. درخواست مشاوره خرید شما ثبت شد. "
        "کارشناس ما به‌زودی برای مشاوره با شما تماس می‌گیرد."
    )
