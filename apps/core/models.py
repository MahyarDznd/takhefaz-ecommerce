import secrets

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.templatetags.static import static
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


# --- Projects ----------------------------------------------------------------

PROJECT_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def project_image_path(instance, filename: str) -> str:
    """Random file name, so an upload never overwrites another one."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "webp"
    return f"projects/{secrets.token_hex(8)}.{ext}"


class Project(models.Model):
    """An installed project. Shown on the landing carousel and the projects page."""

    title = models.CharField("عنوان پروژه", max_length=160)
    category = models.CharField(
        "دسته‌بندی", max_length=80, blank=True,
        help_text="مثلاً درب ویلایی یا حفاظ روی دیوار؛ روی کارت به صورت برچسب نمایش داده می‌شود.",
    )
    client = models.CharField("کارفرما", max_length=120, blank=True)
    location = models.CharField("موقعیت", max_length=120)
    year = models.CharField("سال ساخت", max_length=20)
    code = models.CharField(
        "شناسه پروژه", max_length=30, blank=True,
        help_text="مثلاً P-101؛ اگر خالی بماند خودکار ساخته می‌شود.",
    )
    image = models.ImageField(
        "تصویر پروژه", upload_to=project_image_path,
        validators=[FileExtensionValidator(PROJECT_IMAGE_EXTENSIONS)],
    )
    badge = models.CharField(
        "برچسب روی تصویر", max_length=40, blank=True,
        help_text="مثلاً «پروژه اجراشده» یا «پروژه شاخص»؛ خالی بگذارید تا برچسبی نمایش داده نشود.",
    )
    highlights = models.TextField(
        "ویژگی‌ها", blank=True,
        help_text="هر خط یک ویژگی؛ روی کارت با علامت تیک نمایش داده می‌شود.",
    )
    description = models.TextField(
        "توضیحات پروژه",
        help_text="متن بخش «توضیحات پروژه» در کارت پروژه.",
    )
    is_active = models.BooleanField("نمایش در سایت", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0, help_text="عدد کمتر اول نمایش داده می‌شود.")
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["sort_order", "-created_at"]
        verbose_name = "پروژه"
        verbose_name_plural = "پروژه‌ها"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.code and self.pk is None:
            super().save(*args, **kwargs)
            self.code = f"P-{100 + self.pk}"
            super().save(update_fields=["code"])
            return
        super().save(*args, **kwargs)

    @property
    def highlight_list(self):
        """The highlights as a list: one item per non-empty line."""
        return [line.strip() for line in self.highlights.splitlines() if line.strip()]


# --- Products ----------------------------------------------------------------

PRODUCT_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def product_image_path(instance, filename: str) -> str:
    """Random file name, so an upload never overwrites another one."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "webp"
    return f"products/{secrets.token_hex(8)}.{ext}"


class Category(models.Model):
    """A product category. Shared detail text lives here so products stay clean."""

    slug = models.SlugField("شناسه", max_length=60, unique=True)
    title = models.CharField("نام دسته‌بندی", max_length=80)
    short = models.CharField("نام کوتاه", max_length=60, blank=True)
    icon = models.CharField(
        "آیکون", max_length=40, default="i-layers",
        help_text="نام آیکون از قالب سایت، مثلاً i-wall، i-window یا i-door.",
    )
    image = models.CharField(
        "تصویر دسته", max_length=200, blank=True,
        help_text="مسیر تصویر در پوشه استاتیک، مثلاً img/categories/wall-guard.webp.",
    )
    caption = models.CharField("کپشن تصویر", max_length=140, blank=True)
    description = models.TextField("توضیح کوتاه", blank=True)
    usage = models.CharField("نوع کاربری", max_length=80, blank=True)
    usage_text = models.TextField("توضیح نوع کاربری", blank=True)
    design_text = models.TextField("توضیح سبک طراحی", blank=True)
    features = models.JSONField("ویژگی‌ها", default=list, blank=True, editable=False)
    description_blocks = models.JSONField("بخش‌های توضیحات", default=list, blank=True, editable=False)
    specs = models.JSONField("مشخصات مشترک", default=list, blank=True, editable=False)
    suitable = models.JSONField("مناسب برای", default=list, blank=True, editable=False)
    is_active = models.BooleanField("نمایش در سایت", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0, help_text="عدد کمتر اول نمایش داده می‌شود.")
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "دسته‌بندی محصول"
        verbose_name_plural = "دسته‌بندی محصولات"

    def __str__(self):
        return self.title


class Product(models.Model):
    """A product with a base price and optional pre-built default sizes."""

    category = models.ForeignKey(
        Category, verbose_name="دسته‌بندی", on_delete=models.PROTECT, related_name="products",
    )
    slug = models.SlugField("شناسه محصول", max_length=60, unique=True)
    title = models.CharField("نام محصول", max_length=160)
    style = models.CharField("سبک (برای کارت‌ها)", max_length=120, blank=True)
    image = models.ImageField(
        "تصویر اصلی", upload_to=product_image_path, blank=True,
        validators=[FileExtensionValidator(PRODUCT_IMAGE_EXTENSIONS)],
    )
    price = models.PositiveBigIntegerField(
        "قیمت پایه (تومان)", default=0,
        help_text="قیمت شروع؛ اگر محصول سایز پیش‌فرض داشته باشد، قیمت همان سایز روی صفحه نمایش داده می‌شود.",
    )
    unit = models.CharField("واحد قیمت پایه", max_length=30, default="عدد", help_text="مثلاً عدد، متر طول یا متر مربع.")
    summary = models.CharField("خلاصه محصول", max_length=255, blank=True, help_text="یک جمله کوتاه که زیر عنوان محصول نمایش داده می‌شود.")
    intro = models.TextField("متن معرفی", blank=True, help_text="پاراگراف اول بخش «توضیحات محصول».")
    description = models.TextField(
        "توضیحات تکمیلی", blank=True,
        help_text="اختیاری؛ هر خط یک پاراگراف جدا در بخش توضیحات محصول.",
    )
    design = models.CharField("سبک طراحی", max_length=120, blank=True, help_text="مثلاً «مدرن — آبشاری».")
    usage = models.CharField(
        "نوع کاربری", max_length=80, blank=True,
        help_text="خالی بماند تا از دسته‌بندی خوانده شود.",
    )
    sub_slug = models.SlugField("شناسه زیردسته", max_length=60, blank=True, help_text="اختیاری؛ برای فیلتر زیردسته‌ها در صفحه محصولات.")
    sub_title = models.CharField("عنوان زیردسته", max_length=80, blank=True, help_text="اختیاری؛ مثلاً «آبشاری» یا «فرفورژه».")
    specs = models.JSONField("مشخصات اختصاصی محصول", default=list, blank=True, editable=False)
    is_active = models.BooleanField("نمایش در سایت", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0, help_text="عدد کمتر اول نمایش داده می‌شود.")
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("core:product", args=[self.slug])


class ProductSize(models.Model):
    """A pre-built default size of a product, with its own price and specs."""

    product = models.ForeignKey(Product, verbose_name="محصول", on_delete=models.CASCADE, related_name="sizes")
    slug = models.SlugField("شناسه سایز", max_length=40, help_text="حروف انگلیسی کوچک و خط تیره؛ مثلاً 2m یا 120x200.")
    title = models.CharField("نام سایز", max_length=80, help_text="مثلاً «۲ متری» یا «تک لنگه ۱۲۰ × ۲۰۰».")
    price = models.PositiveBigIntegerField("قیمت (تومان)", default=0)
    unit = models.CharField("واحد", max_length=30, blank=True, help_text="خالی بماند تا «عدد» نمایش داده شود.")
    description = models.TextField("توضیح این سایز", blank=True, help_text="با انتخاب این سایز، این متن زیر گزینه‌ها نمایش داده می‌شود.")
    specs = models.JSONField("مشخصات این سایز", default=list, blank=True, editable=False)
    badge = models.CharField("برچسب", max_length=30, blank=True, help_text="اختیاری؛ مثلاً «پرفروش‌ترین».")
    is_default = models.BooleanField("سایز پیش‌فرض", default=False, help_text="این سایز هنگام باز شدن صفحه انتخاب می‌شود.")
    is_active = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["product", "slug"], name="product_size_slug_unique"),
        ]
        verbose_name = "سایز محصول"
        verbose_name_plural = "سایزهای محصول"

    def __str__(self):
        return f"{self.product.title} — {self.title}"

    @property
    def unit_display(self) -> str:
        return (self.unit or "عدد").strip() or "عدد"

    def save(self, *args, **kwargs):
        self.slug = (self.slug or "").strip().lower()
        super().save(*args, **kwargs)
        if self.is_default:
            ProductSize.objects.filter(product_id=self.product_id, is_default=True).exclude(pk=self.pk).update(is_default=False)


class ProductImage(models.Model):
    """Extra gallery pictures for a product detail page."""

    product = models.ForeignKey(Product, verbose_name="محصول", on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(
        "تصویر", upload_to=product_image_path,
        validators=[FileExtensionValidator(PRODUCT_IMAGE_EXTENSIONS)],
    )
    alt = models.CharField("متن جایگزین تصویر", max_length=160, blank=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "تصویر گالری"
        verbose_name_plural = "تصاویر گالری"

    def __str__(self):
        return self.alt or f"تصویر {self.product.title}"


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


# --- Carts (API) --------------------------------------------------------------


class Cart(models.Model):
    """Server-side cart for the app API. The website keeps its cart in the session.

    Guests identify their cart with the secret ``token``; signed-in users have
    one cart (unique per user) that the token header can be merged into.
    """

    token = models.CharField("توکن سبد", max_length=64, unique=True, editable=False, db_index=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, verbose_name="کاربر", null=True, blank=True,
        on_delete=models.CASCADE, related_name="cart",
    )
    data = models.JSONField("اقلام", default=dict, blank=True)
    created_at = models.DateTimeField("زمان ساخت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        verbose_name = "سبد خرید"
        verbose_name_plural = "سبدهای خرید"

    def __str__(self):
        return self.token[:12]

    def save(self, *args, **kwargs):
        if not self.token:
            token = secrets.token_urlsafe(24)
            while Cart.objects.filter(token=token).exists():
                token = secrets.token_urlsafe(24)
            self.token = token
        super().save(*args, **kwargs)


# --- Orders and payments -----------------------------------------------------

def _new_code(prefix: str) -> str:
    return f"{prefix}-" + "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))


class Order(models.Model):
    """A placed order. Items and prices are copied from the cart at checkout."""

    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "در انتظار پرداخت"
        PAID = "paid", "پرداخت شده"
        PROCESSING = "processing", "در حال ساخت"
        SHIPPED = "shipped", "ارسال شده"
        DELIVERED = "delivered", "تحویل شده"
        CANCELLED = "cancelled", "لغو شده"

    STATUS_TONES = {
        Status.PENDING_PAYMENT: "warn",
        Status.PAID: "info",
        Status.PROCESSING: "wait",
        Status.SHIPPED: "wait",
        Status.DELIVERED: "ok",
        Status.CANCELLED: "muted",
    }

    code = models.CharField("کد سفارش", max_length=16, unique=True, editable=False, db_index=True)
    access_token = models.CharField("توکن دسترسی سفارش", max_length=64, blank=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="کاربر", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="orders",
    )
    full_name = models.CharField("نام گیرنده", max_length=120)
    phone = models.CharField("شماره موبایل", max_length=15, db_index=True)
    province = models.CharField("استان", max_length=60)
    city = models.CharField("شهر", max_length=80)
    address = models.TextField("نشانی کامل", max_length=400)
    postal_code = models.CharField("کد پستی", max_length=10, blank=True)
    shipping_method = models.CharField("روش ارسال", max_length=20)
    shipping_cost = models.PositiveBigIntegerField("هزینه ارسال", default=0)
    subtotal = models.PositiveBigIntegerField("جمع کالاها", default=0)
    total_amount = models.PositiveBigIntegerField("مبلغ قابل پرداخت", default=0)
    note = models.TextField("توضیحات سفارش", max_length=500, blank=True)
    tracking_code = models.CharField("کد رهگیری ارسال", max_length=60, blank=True)
    staff_note = models.TextField("یادداشت داخلی", blank=True)
    status = models.CharField(
        "وضعیت سفارش", max_length=20, choices=Status.choices,
        default=Status.PENDING_PAYMENT, db_index=True,
    )
    paid_at = models.DateTimeField("زمان پرداخت", null=True, blank=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"
        indexes = [models.Index(fields=["phone", "created_at"], name="order_phone_created_idx")]

    def __str__(self):
        return f"{self.code} — {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.code:
            code = _new_code("TF")
            while Order.objects.filter(code=code).exists():
                code = _new_code("TF")
            self.code = code
        if not self.access_token:
            token = secrets.token_urlsafe(24)
            while Order.objects.filter(access_token=token).exists():
                token = secrets.token_urlsafe(24)
            self.access_token = token
        super().save(*args, **kwargs)

    @property
    def status_tone(self) -> str:
        return self.STATUS_TONES.get(self.status, "info")

    @property
    def shipping_title(self) -> str:
        from .shop import get_shipping

        method = get_shipping(self.shipping_method)
        return method["title"] if method else self.shipping_method

    @property
    def item_count(self) -> int:
        return sum(item.qty for item in self.items.all())

    @property
    def can_pay(self) -> bool:
        return self.status == self.Status.PENDING_PAYMENT

    @property
    def is_paid(self) -> bool:
        return bool(self.paid_at) and self.status not in (
            self.Status.PENDING_PAYMENT, self.Status.CANCELLED,
        )

    def has_access(self, user, codes=()) -> bool:
        """Staff see every order. Customers see their own, or one kept in their session."""
        if user.is_authenticated and (user.is_staff or self.user_id == user.id):
            return True
        if self.code in codes:
            return True
        return bool(user.is_authenticated and self.phone == user.username)


class OrderItem(models.Model):
    """One cart line, copied into the order so later catalog edits never change it."""

    order = models.ForeignKey(Order, verbose_name="سفارش", on_delete=models.CASCADE, related_name="items")
    product_slug = models.CharField("شناسه محصول", max_length=60)
    title = models.CharField("نام محصول", max_length=160)
    category_title = models.CharField("دسته‌بندی", max_length=80, blank=True)
    style = models.CharField("سبک", max_length=120, blank=True)
    size_title = models.CharField("سایز", max_length=80, blank=True)
    image = models.CharField("تصویر", max_length=300, blank=True)
    unit = models.CharField("واحد", max_length=30, default="عدد")
    unit_price = models.PositiveBigIntegerField("قیمت واحد", default=0)
    qty = models.PositiveSmallIntegerField("تعداد", default=1)
    note = models.CharField("توضیحات و اندازه", max_length=200, blank=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "قلم سفارش"
        verbose_name_plural = "اقلام سفارش"

    def __str__(self):
        return f"{self.title} × {self.qty}"

    @property
    def line_total(self) -> int:
        return self.unit_price * self.qty

    @property
    def image_url(self) -> str:
        """Image URL for old rows (static path) and new rows (media URL)."""
        image = (self.image or "").strip()
        if not image:
            return static("img/og-image.jpg")
        if image.startswith(("http://", "https://", "/")):
            return image
        return static(image)


class Payment(models.Model):
    """One payment attempt for an order. An order can have several attempts."""

    class Gateway(models.TextChoices):
        TEST = "test", "درگاه آزمایشی"
        ZARINPAL = "zarinpal", "زرین‌پال"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار پرداخت"
        PAID = "paid", "پرداخت موفق"
        FAILED = "failed", "ناموفق"
        CANCELED = "canceled", "لغو شده"
        REFUNDED = "refunded", "مسترد شده"

    STATUS_TONES = {
        Status.PENDING: "warn",
        Status.PAID: "ok",
        Status.FAILED: "danger",
        Status.CANCELED: "muted",
        Status.REFUNDED: "info",
    }

    code = models.CharField("کد پرداخت", max_length=16, unique=True, editable=False, db_index=True)
    order = models.ForeignKey(Order, verbose_name="سفارش", on_delete=models.CASCADE, related_name="payments")
    gateway = models.CharField("درگاه", max_length=20, choices=Gateway.choices, default=Gateway.TEST)
    amount = models.PositiveBigIntegerField("مبلغ", default=0)
    status = models.CharField(
        "وضعیت پرداخت", max_length=12, choices=Status.choices,
        default=Status.PENDING, db_index=True,
    )
    authority = models.CharField("کد ارجاع درگاه", max_length=80, blank=True)
    reference_id = models.CharField("شماره پیگیری پرداخت", max_length=80, blank=True)
    message = models.CharField("پیام درگاه", max_length=255, blank=True)
    created_at = models.DateTimeField("زمان ایجاد", auto_now_add=True)
    paid_at = models.DateTimeField("زمان پرداخت", null=True, blank=True)
    verified_at = models.DateTimeField("زمان تایید", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"

    def __str__(self):
        return f"{self.code} — {self.get_status_display()}"

    def save(self, *args, **kwargs):
        if not self.code:
            code = _new_code("PAY")
            while Payment.objects.filter(code=code).exists():
                code = _new_code("PAY")
            self.code = code
        super().save(*args, **kwargs)

    @property
    def status_tone(self) -> str:
        return self.STATUS_TONES.get(self.status, "info")
