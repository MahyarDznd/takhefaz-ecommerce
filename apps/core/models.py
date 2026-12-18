import secrets

from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models
from django.templatetags.static import static
from django.utils import timezone

# Default robots value of the old site (Yoast SEO) for indexable pages.
DEFAULT_META_ROBOTS = (
    "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
)


class SeoMixin:
    """Helpers shared by content models that store the old site meta fields."""

    @property
    def seo_title(self) -> str:
        return (
            self.meta_title
            or getattr(self, "title", "")
            or getattr(self, "name", "")
            or ""
        ).strip()

    @property
    def seo_description(self) -> str:
        description = (self.meta_description or "").strip()
        if description:
            return description
        # Imported old rows keep the exact old meta description (even when empty).
        if (getattr(self, "legacy_url", "") or "").strip():
            return ""
        return (
            getattr(self, "summary", "")
            or getattr(self, "description", "")
            or ""
        ).strip()

    @property
    def seo_robots(self) -> str:
        return (self.meta_robots or DEFAULT_META_ROBOTS).strip()

    @property
    def seo_canonical(self) -> str:
        canonical = (getattr(self, "canonical_url", "") or "").strip()
        if canonical:
            return canonical
        legacy = (getattr(self, "legacy_url", "") or "").strip()
        if legacy:
            return legacy
        try:
            absolute = self.get_absolute_url()
        except Exception:
            absolute = ""
        if not absolute:
            return ""
        return f"{settings.SITE_URL.rstrip('/')}{absolute}"

    @property
    def seo_og_title(self) -> str:
        return (self.og_title or self.meta_title or self.seo_title).strip()

    @property
    def seo_og_description(self) -> str:
        return (self.og_description or self.meta_description or self.seo_description).strip()

    def seo_dict(self) -> dict:
        return {
            "title": self.seo_title,
            "description": self.seo_description,
            "robots": self.seo_robots,
            "canonical": self.seo_canonical,
            "og_title": self.seo_og_title,
            "og_description": self.seo_og_description,
        }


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


class Category(SeoMixin, models.Model):
    """A product category or sub-category. Shared detail text lives here so products stay clean.

    Top-level categories have ``parent = None``. Sub-categories point to their
    parent category; products are stored on the sub-category when they have one.
    """

    parent = models.ForeignKey(
        "self", verbose_name="دسته والد", null=True, blank=True,
        on_delete=models.PROTECT, related_name="children",
        help_text="خالی بماند تا این مورد «دسته‌بندی محصول» باشد؛ برای زیردسته، دسته والد را انتخاب کنید.",
    )
    slug = models.SlugField(
        "نامک (اسلاگ)", max_length=60, unique=True, blank=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ خالی بماند تا از نام دسته ساخته شود.",
    )
    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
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
    legacy_description = models.TextField("توضیح کامل وردپرس (HTML)", blank=True)
    legacy_image_url = models.CharField("نشانی تصویر وردپرس", max_length=500, blank=True)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)
    meta_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    meta_description = models.TextField("توضیحات سئو", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=500, blank=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)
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

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title, max_length=60)
        else:
            self.slug = normalize_slug(self.slug, max_length=60) or unique_slugify(
                self, self.title, max_length=60
            )
        super().save(*args, **kwargs)


class ProductCategory(Category):
    """Admin proxy: top-level product categories only."""

    class Meta:
        proxy = True
        verbose_name = "دسته‌بندی محصول"
        verbose_name_plural = "دسته‌بندی محصولات"
        ordering = ["sort_order", "id"]


class ProductSubCategory(Category):
    """Admin proxy: product sub-categories (children of a product category)."""

    class Meta:
        proxy = True
        verbose_name = "زیر دسته محصول"
        verbose_name_plural = "زیر دسته محصولات"
        ordering = ["parent__sort_order", "sort_order", "id"]


class Product(SeoMixin, models.Model):
    """A product with a base price and optional pre-built default sizes."""

    category = models.ForeignKey(
        Category, verbose_name="دسته‌بندی", on_delete=models.PROTECT, related_name="products",
    )
    extra_categories = models.ManyToManyField(
        Category, verbose_name="دسته‌بندی‌های دیگر", related_name="extra_products", blank=True,
        help_text="اگر محصول در دیتابیس قبلی چند دسته داشته، دسته‌های دیگر اینجا انتخاب می‌شوند و در فهرست همان دسته‌ها هم دیده می‌شود.",
    )
    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    slug = models.SlugField(
        "نامک (اسلاگ)", max_length=60, unique=True, blank=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ خالی بماند تا از نام محصول ساخته شود.",
    )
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
    sub_slug = models.SlugField(
        "نامک زیردسته", max_length=60, blank=True, allow_unicode=True,
        help_text="اختیاری؛ فارسی یا انگلیسی. خالی بماند تا از عنوان زیردسته ساخته شود.",
    )
    sub_title = models.CharField("عنوان زیردسته", max_length=80, blank=True, help_text="اختیاری؛ مثلاً «آبشاری» یا «فرفورژه».")
    specs = models.JSONField("مشخصات اختصاصی محصول", default=list, blank=True, editable=False)
    legacy_status = models.CharField("وضعیت در وردپرس", max_length=20, default="publish", blank=True)
    legacy_content = models.TextField(
        "متن کامل محصول (HTML وردپرس)", blank=True,
        help_text="محتویات post_content در دیتابیس قبلی؛ در صفحه محصول نمایش داده می‌شود.",
    )
    legacy_excerpt = models.TextField("خلاصه وردپرس (post_excerpt)", blank=True)
    legacy_sku = models.CharField("کد کالا (SKU)", max_length=100, blank=True)
    legacy_regular_price = models.PositiveBigIntegerField("قیمت عادی وردپرس", null=True, blank=True)
    legacy_sale_price = models.PositiveBigIntegerField("قیمت فروش ویژه وردپرس", null=True, blank=True)
    legacy_stock_status = models.CharField("وضعیت موجودی وردپرس", max_length=20, default="instock", blank=True)
    legacy_stock_qty = models.BigIntegerField("تعداد موجودی وردپرس", null=True, blank=True)
    legacy_total_sales = models.PositiveIntegerField("تعداد فروش وردپرس", default=0)
    legacy_brand = models.CharField("برند وردپرس", max_length=160, blank=True)
    legacy_image_url = models.CharField("نشانی تصویر وردپرس", max_length=500, blank=True)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)
    meta_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    meta_description = models.TextField("توضیحات سئو", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=500, blank=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)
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

    @property
    def image_url(self) -> str:
        """Local uploaded picture first, then the picture URL from the old database."""
        if self.image:
            return self.image.url
        return (self.legacy_image_url or "").strip()

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title, max_length=60)
        else:
            self.slug = normalize_slug(self.slug, max_length=60) or unique_slugify(
                self, self.title, max_length=60
            )
        if self.sub_title:
            self.sub_slug = normalize_slug(self.sub_slug or self.sub_title, max_length=60)
        else:
            self.sub_slug = normalize_slug(self.sub_slug, max_length=60)
        super().save(*args, **kwargs)


class ProductSize(models.Model):
    """A pre-built default size of a product, with its own price and specs."""

    product = models.ForeignKey(Product, verbose_name="محصول", on_delete=models.CASCADE, related_name="sizes")
    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    slug = models.SlugField(
        "نامک سایز", max_length=40, blank=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ مثلاً ۲-متری یا 2m. خالی بماند تا از نام سایز ساخته شود.",
    )
    title = models.CharField("نام سایز", max_length=80, help_text="مثلاً «۲ متری» یا «تک لنگه ۱۲۰ × ۲۰۰».")
    price = models.PositiveBigIntegerField("قیمت (تومان)", default=0)
    unit = models.CharField("واحد", max_length=30, blank=True, help_text="خالی بماند تا «عدد» نمایش داده شود.")
    description = models.TextField("توضیح این سایز", blank=True, help_text="با انتخاب این سایز، این متن زیر گزینه‌ها نمایش داده می‌شود.")
    specs = models.JSONField("مشخصات این سایز", default=list, blank=True, editable=False)
    badge = models.CharField("برچسب", max_length=30, blank=True, help_text="اختیاری؛ مثلاً «پرفروش‌ترین».")
    is_default = models.BooleanField("سایز پیش‌فرض", default=False, help_text="این سایز هنگام باز شدن صفحه انتخاب می‌شود.")
    is_active = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)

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
        qs = (
            ProductSize.objects.filter(product_id=self.product_id)
            if self.product_id
            else ProductSize.objects.all()
        )
        self.slug = unique_slugify(
            self, self.slug or self.title, max_length=40, queryset=qs
        )
        super().save(*args, **kwargs)
        if self.is_default:
            ProductSize.objects.filter(product_id=self.product_id, is_default=True).exclude(pk=self.pk).update(is_default=False)


class ProductImage(models.Model):
    """Extra gallery pictures for a product detail page."""

    product = models.ForeignKey(Product, verbose_name="محصول", on_delete=models.CASCADE, related_name="images")
    legacy_id = models.BigIntegerField("شناسه پیوست وردپرس", null=True, blank=True, editable=False, db_index=True)
    image = models.ImageField(
        "تصویر", upload_to=product_image_path, blank=True,
        validators=[FileExtensionValidator(PRODUCT_IMAGE_EXTENSIONS)],
    )
    legacy_url = models.CharField("نشانی تصویر وردپرس", max_length=500, blank=True)
    alt = models.CharField("متن جایگزین تصویر", max_length=160, blank=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "تصویر گالری"
        verbose_name_plural = "تصاویر گالری"

    def __str__(self):
        return self.alt or f"تصویر {self.product.title}"

    @property
    def url(self) -> str:
        if self.image:
            return self.image.url
        return (self.legacy_url or "").strip()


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


# --- Blog ---------------------------------------------------------------------

BLOG_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def smart_truncate(text, max_len: int = 160) -> str:
    text = (text or "").strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0].strip()
    return cut or text[:max_len].strip()


def normalize_slug(value, max_length: int = 300) -> str:
    """Persian/English slug: keep Unicode letters and digits, lowercase Latin."""
    from django.utils.text import slugify

    return slugify(str(value or "").strip(), allow_unicode=True)[:max_length].strip("-")


def unique_slugify(
    instance,
    base: str,
    slug_field_name: str = "slug",
    max_length: int = 300,
    queryset=None,
) -> str:
    base_slug = normalize_slug(base, max_length=max_length)
    if not base_slug:
        base_slug = secrets.token_hex(5)
    slug = base_slug
    qs = queryset if queryset is not None else instance.__class__.objects.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    i = 2
    while qs.filter(**{slug_field_name: slug}).exists():
        suffix = f"-{i}"
        slug = f"{base_slug[: max_length - len(suffix)]}{suffix}"
        i += 1
    return slug


def article_directory_path(instance, filename: str) -> str:
    """Random file name inside the article's folder, so uploads never collide."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "webp"
    folder = instance.image_folder or secrets.token_hex(6)
    return f"article/photos/{folder}/{secrets.token_hex(6)}.{ext}"


class _ImageURL:
    """Small stand-in for image specs: templates and SEO tags only read ``.url``."""

    def __init__(self, url: str = ""):
        self.url = url


class BlogCategory(SeoMixin, models.Model):
    """Category of blog articles (product categories live in ``Category``)."""

    parent = models.ForeignKey(
        "self", verbose_name="دسته والد", null=True, blank=True,
        on_delete=models.CASCADE, related_name="children",
    )
    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    name = models.CharField("نام دسته", max_length=200)
    slug = models.SlugField(
        "نامک (اسلاگ)", max_length=200, unique=True, blank=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ خالی بماند تا از نام دسته ساخته شود.",
    )
    legacy_description = models.TextField("توضیح وردپرس", blank=True)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)
    meta_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    meta_description = models.TextField("توضیحات سئو", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=500, blank=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)
    is_active = models.BooleanField("فعال", default=True, db_index=True)

    class Meta:
        ordering = ("name",)
        verbose_name = "دسته‌بندی مقاله"
        verbose_name_plural = "دسته‌بندی مقالات"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=200)
        else:
            self.slug = normalize_slug(self.slug, max_length=200) or unique_slugify(
                self, self.name, max_length=200
            )
        super().save(*args, **kwargs)


class Tag(SeoMixin, models.Model):
    """Keyword tag of a blog article."""

    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    name = models.CharField("نام برچسب", max_length=50, unique=True)
    slug = models.SlugField(
        "نامک (اسلاگ)", max_length=50, unique=True, blank=True, null=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ خالی بماند تا از نام برچسب ساخته شود.",
    )
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)
    meta_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    meta_description = models.TextField("توضیحات سئو", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=500, blank=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)

    class Meta:
        verbose_name = "برچسب مقاله"
        verbose_name_plural = "برچسب‌های مقاله"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=50)
        else:
            self.slug = normalize_slug(self.slug, max_length=50) or unique_slugify(
                self, self.name, max_length=50
            )
        super().save(*args, **kwargs)


class Article(SeoMixin, models.Model):
    """A blog article with cover images, categories, tags, FAQs and comments."""

    class Status(models.TextChoices):
        NORMAL = "normal", "معمولی"
        TRENDING = "trending", "پرطرفدار"
        TOP = "top", "مقاله ویژه"
        BEST = "best", "انتخاب برتر"

    class ArtType(models.TextChoices):
        GUIDE = "guide", "راهنمای خرید"
        ARTICLE = "article", "مقاله و بلاگ"

    STATUS_TONES = {
        Status.NORMAL: "normal",
        Status.TRENDING: "trending",
        Status.TOP: "top",
        Status.BEST: "best",
    }

    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    title = models.CharField("عنوان مقاله", max_length=300)
    slug = models.SlugField(
        "نامک (اسلاگ)", max_length=300, unique=True, blank=True, allow_unicode=True,
        help_text="فارسی یا انگلیسی؛ خالی بماند تا از روی عنوان ساخته شود.",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="نویسنده", on_delete=models.CASCADE, related_name="articles",
    )
    categories = models.ManyToManyField(BlogCategory, verbose_name="دسته‌بندی‌ها", related_name="articles")
    tags = models.ManyToManyField(Tag, verbose_name="برچسب‌ها", blank=True, related_name="articles")

    reading_time = models.CharField(
        "زمان مطالعه (دقیقه)", max_length=30, default="5", blank=True, null=True,
        help_text="عدد دقیقه؛ مثلاً ۵ یا ۷.",
    )
    summary = models.TextField("خلاصه (برای سئو و کارت‌ها)", max_length=900)
    content = models.TextField("متن مقاله", help_text="متن کامل مقاله؛ می‌توانید HTML هم بنویسید.")
    short_description = models.TextField("توضیح کوتاه", max_length=500, blank=True, default="")

    image_folder = models.CharField("پوشه تصاویر", max_length=24, blank=True, editable=False, db_index=True)
    art_banner = models.ImageField(
        "تصویر کاور (بنر)", upload_to=article_directory_path, blank=True, null=True,
        validators=[FileExtensionValidator(BLOG_IMAGE_EXTENSIONS)],
    )
    image = models.ImageField(
        "تصویر کارت", upload_to=article_directory_path, blank=True, null=True,
        validators=[FileExtensionValidator(BLOG_IMAGE_EXTENSIONS)],
    )
    image_alt = models.CharField("متن جایگزین تصویر", max_length=250, blank=True, default="")
    legacy_status = models.CharField("وضعیت در وردپرس", max_length=20, default="publish", blank=True)
    legacy_image_url = models.CharField("نشانی تصویر وردپرس", max_length=500, blank=True)
    legacy_excerpt = models.TextField("خلاصه وردپرس (post_excerpt)", blank=True)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)

    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)
    published_at = models.DateTimeField("زمان انتشار", null=True, blank=True, db_index=True)
    is_published = models.BooleanField("منتشر شده", default=False, db_index=True)
    view = models.PositiveIntegerField("تعداد بازدید", default=0, db_index=True)

    status = models.CharField(
        "وضعیت نمایش", max_length=10, choices=Status.choices, default=Status.NORMAL, db_index=True,
    )
    art_type = models.CharField(
        "نوع مقاله", max_length=10, choices=ArtType.choices, default=ArtType.GUIDE, db_index=True,
    )

    meta_title = models.CharField("عنوان سئو", max_length=150, blank=True)
    meta_description = models.CharField("توضیحات سئو", max_length=300, blank=True)
    meta_keywords = models.CharField("کلمات کلیدی سئو", max_length=300, blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", blank=True, null=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        verbose_name = "مقاله"
        verbose_name_plural = "مقالات"
        indexes = [
            models.Index(fields=["is_published", "-published_at"], name="article_pub_date_idx"),
            models.Index(fields=["status", "art_type"], name="article_status_type_idx"),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("core:blog_detail", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        if not self.image_folder:
            self.image_folder = secrets.token_hex(6)
        if not self.slug:
            self.slug = unique_slugify(self, self.title, max_length=300)
        else:
            self.slug = normalize_slug(self.slug, max_length=300) or unique_slugify(
                self, self.title, max_length=300
            )
        if not self.meta_title:
            self.meta_title = (self.title or "")[:150]
        if not self.meta_description:
            base = self.summary or self.short_description or ""
            self.meta_description = smart_truncate(base, 160)[:300]
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        if self.image and not (self.image_alt or "").strip():
            self.image_alt = (self.title or "")[:250]
        super().save(*args, **kwargs)

    @property
    def status_tone(self) -> str:
        return self.STATUS_TONES.get(self.status, "normal")

    @property
    def status_label(self) -> str:
        return self.get_status_display() if self.status != self.Status.NORMAL else ""

    @property
    def effective_date(self):
        return self.published_at or self.created_at

    @property
    def author_display(self) -> str:
        if self.author_id is None:
            return "تیم تحریریه"
        name = (self.author.get_full_name() or "").strip()
        return name or self.author.username

    @property
    def author_initial(self) -> str:
        name = self.author_display.strip()
        return name[0] if name else "ت"

    @property
    def primary_category(self):
        categories = list(self.categories.all())
        return categories[0] if categories else None

    @property
    def card_image_url(self) -> str:
        if self.art_banner:
            return self.art_banner.url
        if self.image:
            return self.image.url
        if self.legacy_image_url:
            return self.legacy_image_url
        return static("img/og-image.jpg")

    @property
    def banner_image_url(self) -> str:
        if self.art_banner:
            return self.art_banner.url
        if self.image:
            return self.image.url
        if self.legacy_image_url:
            return self.legacy_image_url
        return static("img/og-image.jpg")

    @property
    def art_banner_1170x562(self):
        if self.art_banner:
            return _ImageURL(self.art_banner.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def image_1080x1000(self):
        if self.image:
            return _ImageURL(self.image.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def image_1110x660(self):
        if self.image:
            return _ImageURL(self.image.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def image_370x220(self):
        if self.image:
            return _ImageURL(self.image.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def image_80x80(self):
        if self.image:
            return _ImageURL(self.image.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def image_70x48(self):
        if self.image:
            return _ImageURL(self.image.url)
        return _ImageURL(self.legacy_image_url) if self.legacy_image_url else None

    @property
    def active_comments_count(self) -> int:
        return self.comments.filter(active=True).count()

    def increase_view(self):
        Article.objects.filter(pk=self.pk).update(view=models.F("view") + 1)


class Comment(models.Model):
    """A reader comment. New comments wait for approval in the admin."""

    post = models.ForeignKey(Article, verbose_name="مقاله", on_delete=models.CASCADE, related_name="comments")
    legacy_id = models.BigIntegerField("شناسه وردپرس", null=True, blank=True, editable=False, db_index=True)
    name = models.CharField("نام", max_length=150)
    email = models.EmailField("ایمیل")
    body = models.TextField("متن دیدگاه", max_length=2000)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    active = models.BooleanField("تایید شده", default=False, db_index=True)
    legacy_meta = models.JSONField("فیلدهای اضافی وردپرس", default=dict, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "دیدگاه"
        verbose_name_plural = "دیدگاه‌ها"
        indexes = [models.Index(fields=["post", "active", "-created_at"], name="comment_post_active_idx")]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.lower().strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} — {self.post}"


class ArticleFAQ(models.Model):
    article = models.ForeignKey(Article, verbose_name="مقاله", related_name="faqs", on_delete=models.CASCADE)
    question = models.CharField("پرسش", max_length=300)
    answer = models.TextField("پاسخ")
    order = models.PositiveIntegerField("ترتیب", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "پرسش متداول"
        verbose_name_plural = "پرسش‌های متداول"

    def __str__(self):
        return self.question


# --- Home page management -----------------------------------------------------

COMPANY_LOGO_EXTENSIONS = ["jpg", "jpeg", "png", "webp"]


def company_logo_path(instance, filename: str) -> str:
    """Random file name, so an upload never overwrites another one."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "webp"
    return f"companies/{secrets.token_hex(8)}.{ext}"


class HomePageSettings(models.Model):
    """Landing page selections. A single row, edited in «مدیریت صفحه اصلی»."""

    best_sellers = models.ManyToManyField(
        Product, verbose_name="پرفروش‌ترین محصولات", blank=True, related_name="homepage_best_seller",
        help_text="محصولاتی که در بخش «پرفروش‌ترین محصولات» صفحه اصلی نمایش داده می‌شوند. "
                  "ترتیب نمایش بر اساس «ترتیب نمایش» هر محصول است.",
    )
    projects = models.ManyToManyField(
        Project, verbose_name="نمونه پروژه‌های نصب‌شده", blank=True, related_name="homepage_projects",
        help_text="پروژه‌هایی که در کاروسل صفحه اصلی نمایش داده می‌شوند. "
                  "همه پروژه‌های فعال هنوز در صفحه «پروژه‌ها» دیده می‌شوند.",
    )
    articles = models.ManyToManyField(
        Article, verbose_name="مقالات و راهنمای خرید", blank=True, related_name="homepage_articles",
        help_text="مقالاتی که در بخش «مقالات و راهنمای خرید» صفحه اصلی نمایش داده می‌شوند. "
                  "فقط مقاله‌های منتشرشده نمایش داده می‌شوند.",
    )
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        verbose_name = "مدیریت صفحه اصلی"
        verbose_name_plural = "مدیریت صفحه اصلی"

    def __str__(self):
        return "مدیریت صفحه اصلی"

    def save(self, *args, **kwargs):
        self.pk = 1  # singleton
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ClientCompany(models.Model):
    """A company or client shown in the partners marquee on the landing page."""

    homepage = models.ForeignKey(
        HomePageSettings, verbose_name="مدیریت صفحه اصلی", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="companies", editable=False,
    )
    name = models.CharField("نام شرکت", max_length=160)
    logo = models.ImageField(
        "لوگوی شرکت", upload_to=company_logo_path, blank=True,
        validators=[FileExtensionValidator(COMPANY_LOGO_EXTENSIONS)],
        help_text="تصویر لوگو با پس‌زمینه شفاف یا روشن (PNG یا WebP) بهترین نتیجه را می‌دهد. "
                  "اگر تصویری آپلود نشود، حرف اول نام شرکت نمایش داده می‌شود.",
    )
    is_active = models.BooleanField("نمایش در صفحه اصلی", default=True, db_index=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0, help_text="عدد کمتر اول نمایش داده می‌شود.")
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "شرکت / مشتری"
        verbose_name_plural = "شرکت‌ها و مشتریان"

    def __str__(self):
        return self.name


# --- Old site SEO data and static pages --------------------------------------

STATIC_PAGE_KEYS = (
    ("home", "صفحه اصلی"),
    ("about", "درباره ما"),
    ("contact", "تماس با ما"),
    ("privacy", "سیاست حفظ حریم خصوصی"),
    ("enamad", "اینماد"),
    ("portfolio", "نمونه کارها"),
    ("shop", "فروشگاه"),
    ("blog", "بلاگ"),
    ("cart", "سبد خرید"),
    ("checkout", "ثبت سفارش"),
    ("my-account", "حساب کاربری"),
)


class StaticPage(SeoMixin, models.Model):
    """A fixed page of the old site: SEO meta and structured content kept in the DB.

    The templates keep the new design and read the headings, texts, contact
    details and meta tags of the old site from this row.
    """

    key = models.SlugField("کلید صفحه", max_length=60, unique=True)
    name = models.CharField("نام صفحه", max_length=120)
    path = models.CharField("نشانی در سایت جدید", max_length=300, blank=True)
    legacy_path = models.CharField("نشانی در سایت قدیم", max_length=500, blank=True)
    title = models.CharField("عنوان صفحه", max_length=255, blank=True)
    meta_title = models.CharField("عنوان سئو", max_length=255, blank=True)
    meta_description = models.TextField("توضیحات سئو", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=500, blank=True)
    meta_robots = models.CharField("دستور ربات‌ها (robots)", max_length=150, blank=True)
    og_title = models.CharField("og:title", max_length=255, blank=True)
    og_description = models.TextField("og:description", blank=True)
    legacy_url = models.CharField("نشانی کامل در سایت قدیم", max_length=500, blank=True)
    content = models.JSONField("محتوا و بخش‌های صفحه", default=dict, blank=True)
    is_active = models.BooleanField("فعال", default=True, db_index=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "صفحه ثابت"
        verbose_name_plural = "صفحات ثابت (درباره ما، تماس با ما و ...)"

    def __str__(self):
        return self.name

    @property
    def seo_description(self) -> str:
        return (self.meta_description or "").strip()

    @property
    def seo_title(self) -> str:
        return (self.meta_title or self.title or self.name or "").strip()


class LegacySeo(models.Model):
    """One row of the old-site SEO export (url, title, description, robots ...).

    Every URL of the old site is stored here. ``redirect_to`` is the matching
    path on the new site, so old links keep working.
    """

    url = models.URLField("نشانی کامل", max_length=1000, unique=True)
    path = models.CharField("مسیر", max_length=700, db_index=True)
    legacy_type = models.CharField("نوع در سایت قدیم", max_length=40, blank=True, db_index=True)
    title = models.TextField("عنوان", blank=True)
    meta_description = models.TextField("توضیحات", blank=True)
    canonical_url = models.URLField("نشانی کانونیکال", max_length=1000, blank=True)
    robots = models.CharField("robots", max_length=200, blank=True)
    og_title = models.TextField("og:title", blank=True)
    og_description = models.TextField("og:description", blank=True)
    status = models.CharField("وضعیت استخراج", max_length=200, blank=True)
    redirect_to = models.CharField("هدایت به", max_length=1000, blank=True)
    matched_model = models.CharField("مدل مقصد", max_length=40, blank=True)
    matched_id = models.BigIntegerField("شناسه مقصد", null=True, blank=True)
    is_active = models.BooleanField("فعال", default=True, db_index=True)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "رکورد سئوی سایت قدیم"
        verbose_name_plural = "رکوردهای سئوی سایت قدیم (نشانی‌ها و متاها)"
        indexes = [
            models.Index(fields=["path", "is_active"], name="legacyseo_path_idx"),
        ]

    def __str__(self):
        return self.path or self.url
