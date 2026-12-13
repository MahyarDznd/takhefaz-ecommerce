import secrets

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.utils import timezone


class ConsultationRequest(models.Model):
    """A lead submitted from the consultation form on the home page."""

    class Status(models.TextChoices):
        NEW = "new", "جدید"
        CONTACTED = "contacted", "تماس گرفته شد"
        DONE = "done", "بسته شد"

    full_name = models.CharField("نام و نام خانوادگی", max_length=120)
    phone = models.CharField("شماره تماس", max_length=15)
    product = models.CharField("نام محصول", max_length=160)
    city = models.CharField("شهر پروژه", max_length=80)
    status = models.CharField("وضعیت", max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    note = models.TextField("یادداشت داخلی", blank=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "درخواست مشاوره"
        verbose_name_plural = "درخواست‌های مشاوره"

    def __str__(self):
        return f"{self.full_name} — {self.product}"


# --- Support tickets ---------------------------------------------------------

# Codes avoid look-alike characters (0/O, 1/I) so people can read them on the phone.
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ATTACHMENT_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "pdf"]


def _new_ticket_code() -> str:
    return "TK-" + "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))


def ticket_attachment_path(instance, filename: str) -> str:
    """Random file name, so an upload never overwrites another one."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return f"support/{timezone.now():%Y/%m}/{secrets.token_hex(10)}.{ext}"


class SupportTicket(models.Model):
    """A support request. The customer follows it by code + phone, or by account."""

    class Category(models.TextChoices):
        PRE_SALE = "pre_sale", "مشاوره قبل از خرید"
        ORDER = "order", "پیگیری سفارش"
        AFTER_SALES = "after_sales", "نصب و خدمات پس از فروش"
        TECHNICAL = "technical", "پشتیبانی فنی"
        OTHER = "other", "سایر درخواست‌ها"

    class Status(models.TextChoices):
        NEW = "new", "ثبت شده"
        IN_PROGRESS = "in_progress", "در حال بررسی"
        WAITING = "waiting", "منتظر پاسخ شما"
        RESOLVED = "resolved", "پاسخ داده شد"
        CLOSED = "closed", "بسته شده"

    class ReplyWay(models.TextChoices):
        ONLINE = "online", "آنلاین در سایت"
        PHONE = "phone", "تماس تلفنی"
        SMS = "sms", "پیامک"

    class Priority(models.TextChoices):
        LOW = "low", "کم"
        NORMAL = "normal", "معمولی"
        HIGH = "high", "فوری"

    STATUS_TONES = {
        Status.NEW: "info",
        Status.IN_PROGRESS: "warn",
        Status.WAITING: "wait",
        Status.RESOLVED: "ok",
        Status.CLOSED: "muted",
    }

    code = models.CharField("کد پیگیری", max_length=12, unique=True, editable=False, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="کاربر", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="support_tickets",
    )
    category = models.CharField("موضوع درخواست", max_length=20, choices=Category.choices, db_index=True)
    full_name = models.CharField("نام و نام خانوادگی", max_length=120)
    phone = models.CharField("شماره موبایل", max_length=15, db_index=True)
    order_number = models.CharField("شماره سفارش", max_length=40, blank=True)
    product = models.CharField("محصول مرتبط", max_length=160, blank=True)
    description = models.TextField("توضیحات درخواست", max_length=2000)
    attachment = models.FileField(
        "تصویر یا فایل ضمیمه", upload_to=ticket_attachment_path, blank=True,
        validators=[FileExtensionValidator(ATTACHMENT_EXTENSIONS)],
    )
    reply_way = models.CharField(
        "روش ترجیحی پاسخگویی", max_length=10, choices=ReplyWay.choices, default=ReplyWay.ONLINE
    )
    status = models.CharField("وضعیت", max_length=12, choices=Status.choices, default=Status.NEW, db_index=True)
    priority = models.CharField("اولویت", max_length=8, choices=Priority.choices, default=Priority.NORMAL)
    chat_locked = models.BooleanField(
        "گفتگو قفل باشد", default=False,
        help_text="وقتی روشن است، مشتری نمی‌تواند در گفتگو پیام بفرستد.",
    )
    has_unread_for_staff = models.BooleanField("پیام خوانده‌نشده برای پشتیبانی", default=True)
    sms_notified_at = models.DateTimeField("زمان ارسال پیامک", null=True, blank=True, editable=False)
    staff_note = models.TextField("یادداشت داخلی", blank=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "تیکت پشتیبانی"
        verbose_name_plural = "تیکت‌های پشتیبانی"
        indexes = [
            models.Index(fields=["phone", "created_at"], name="ticket_phone_created_idx"),
            models.Index(fields=["status", "category"], name="ticket_status_cat_idx"),
        ]

    def __str__(self):
        return f"{self.code} — {self.get_category_display()}"

    def save(self, *args, **kwargs):
        if not self.code:
            code = _new_ticket_code()
            while SupportTicket.objects.filter(code=code).exists():
                code = _new_ticket_code()
            self.code = code
        super().save(*args, **kwargs)

    @property
    def status_tone(self) -> str:
        return self.STATUS_TONES.get(self.status, "info")

    @property
    def can_customer_reply(self) -> bool:
        return not self.chat_locked and self.status != self.Status.CLOSED

    @property
    def is_pre_sale(self) -> bool:
        return self.category == self.Category.PRE_SALE

    @property
    def customer_messages(self):
        return self.messages.filter(is_internal=False)

    def has_access(self, user, codes=()) -> bool:
        """Staff see every ticket. Customers see their own, or one kept in their session."""
        if user.is_authenticated and (user.is_staff or self.user_id == user.id):
            return True
        if self.code in codes:
            return True
        return bool(user.is_authenticated and self.phone == user.username)


class TicketMessage(models.Model):
    """One line in the ticket conversation. Internal notes stay staff-only."""

    class Sender(models.TextChoices):
        CUSTOMER = "customer", "مشتری"
        SUPPORT = "support", "پشتیبانی"
        SYSTEM = "system", "سیستم"

    ticket = models.ForeignKey(SupportTicket, verbose_name="تیکت", on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField("فرستنده", max_length=10, choices=Sender.choices, default=Sender.SUPPORT)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="کاربر پشتیبانی", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    body = models.TextField("متن پیام", max_length=2000)
    is_internal = models.BooleanField("یادداشت داخلی", default=False)
    created_at = models.DateTimeField("زمان ارسال", auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "پیام تیکت"
        verbose_name_plural = "پیام‌های تیکت"

    def __str__(self):
        return f"{self.ticket.code} — {self.get_sender_display()}"
