import uuid

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.core.files.storage import default_storage
from django.db import connection
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from PIL import Image, UnidentifiedImageError

from .models import (
    Article,
    ArticleFAQ,
    BlogCategory,
    Cart,
    Category,
    ClientCompany,
    Comment,
    ConsultationRequest,
    HomePageSettings,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductCategory,
    ProductImage,
    ProductSize,
    ProductSubCategory,
    LegacySeo,
    Project,
    StaticPage,
    SupportTicket,
    Tag,
    TicketMessage,
    normalize_slug,
)
from . import wordpress as wp_bridge
from .utils import toman_text

# The custom admin home page adds the «مدیریت صفحه اصلی» hub above the app list.
admin.site.index_template = "admin/home_index.html"


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "category", "location", "year", "code", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active", "category", "created_at")
    search_fields = ("title", "category", "client", "location", "year", "code", "description")
    list_per_page = 30
    save_on_top = True
    readonly_fields = ("image_preview", "created_at", "updated_at")
    fieldsets = (
        ("اطلاعات پروژه", {
            "fields": ("title", "category", "code", "client", "location", "year"),
            "description": "اطلاعات پایه پروژه. شناسه را خالی بگذارید تا خودکار ساخته شود.",
        }),
        ("تصویر و برچسب", {
            "fields": ("image", "image_preview", "badge"),
            "description": "تصویر افقی با نسبت حدود ۱۶ به ۱۰ بهترین نتیجه را می‌دهد. "
                           "برچسب روی گوشه تصویر نمایش داده می‌شود.",
        }),
        ("متن کارت", {
            "fields": ("highlights", "description"),
            "description": "ویژگی‌ها به صورت فهرست تیک‌دار و توضیحات پروژه در کادر مخصوص زیر آن نمایش داده می‌شود.",
        }),
        ("نمایش", {
            "fields": ("is_active", "sort_order"),
            "description": "پروژه‌های غیرفعال در صفحه پروژه‌ها و صفحه اصلی نمایش داده نمی‌شوند.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    @admin.display(description="تصویر")
    def thumb(self, obj):
        if not obj.image:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:76px;height:48px;object-fit:cover;border-radius:8px">',
            obj.image.url,
        )

    @admin.display(description="پیش‌نمایش تصویر")
    def image_preview(self, obj):
        if not obj.image:
            return "بعد از ذخیره نمایش داده می‌شود."
        return format_html(
            '<img src="{}" alt="" style="max-width:360px;height:auto;border-radius:14px;'
            'box-shadow:0 10px 24px rgba(0,0,0,.12)">',
            obj.image.url,
        )


@admin.register(ConsultationRequest)
class ConsultationRequestAdmin(admin.ModelAdmin):
    """Requests submitted from the landing consultation form."""

    list_display = ("full_name", "phone_link", "product", "city", "status_chip", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("full_name", "phone", "product", "city", "note")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_per_page = 30
    save_on_top = True
    actions = ["mark_contacted", "mark_done"]
    fieldsets = (
        ("اطلاعات درخواست", {
            "fields": ("full_name", "phone", "product", "city"),
            "description": "این اطلاعات از فرم «ثبت درخواست مشاوره» صفحه اصلی ثبت شده است.",
        }),
        ("پیگیری", {
            "fields": ("status", "note"),
            "description": "وضعیت پیگیری را مشخص کنید و یادداشت داخلی را فقط برای همکاران بنویسید.",
        }),
        ("زمان ثبت", {
            "fields": ("created_at",),
        }),
    )

    @admin.display(description="شماره تماس", ordering="phone")
    def phone_link(self, obj):
        return format_html('<a href="tel:{}" dir="ltr">{}</a>', obj.phone, obj.phone)

    @admin.display(description="وضعیت", ordering="status")
    def status_chip(self, obj):
        colors = {
            ConsultationRequest.Status.NEW: "#b07400",
            ConsultationRequest.Status.CONTACTED: "#1f4fd1",
            ConsultationRequest.Status.DONE: "#14683a",
        }
        color = colors.get(obj.status, "#333")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            'background:{};color:#fff;font-size:12px">{}</span>',
            color, obj.get_status_display(),
        )

    def _set_status(self, request, queryset, status):
        count = queryset.update(status=status)
        self.message_user(request, f"وضعیت {count} درخواست مشاوره تغییر کرد.", messages.SUCCESS)

    @admin.action(description="تغییر وضعیت به «تماس گرفته شد»")
    def mark_contacted(self, request, queryset):
        self._set_status(request, queryset, ConsultationRequest.Status.CONTACTED)

    @admin.action(description="تغییر وضعیت به «بسته شد»")
    def mark_done(self, request, queryset):
        self._set_status(request, queryset, ConsultationRequest.Status.DONE)


# --- Home page management -----------------------------------------------------


class ClientCompanyInline(admin.TabularInline):
    model = ClientCompany
    extra = 0
    fields = ("logo_thumb", "name", "logo", "is_active", "sort_order")
    readonly_fields = ("logo_thumb",)
    ordering = ("sort_order", "id")
    verbose_name = "شرکت / مشتری"
    verbose_name_plural = "شرکت‌ها و مشتریان (در بخش «برخی از شرکت‌ها و مشتریان» صفحه اصلی نمایش داده می‌شوند)"

    @admin.display(description="پیش‌نمایش")
    def logo_thumb(self, obj):
        if not obj.logo:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:76px;height:44px;object-fit:contain;'
            'border-radius:8px;background:#f4f5fb;border:1px solid #e3e4ef">',
            obj.logo.url,
        )


@admin.register(HomePageSettings)
class HomePageSettingsAdmin(admin.ModelAdmin):
    """Singleton hub: pick landing products, projects, articles and companies."""

    change_form_template = "admin/core/homepagesettings/change_form.html"
    fieldsets = (
        ("پرفروش‌ترین محصولات", {
            "fields": ("best_sellers",),
            "description": "محصولاتی را که می‌خواهید در بخش «پرفروش‌ترین محصولات» صفحه اصلی دیده شوند "
                           "از کادر سمت راست به سمت چپ منتقل کنید (یا روی آن‌ها دوبار کلیک کنید). "
                           "ترتیب نمایش بر اساس «ترتیب نمایش» هر محصول در بخش محصولات است.",
        }),
        ("نمونه پروژه‌های نصب‌شده", {
            "fields": ("projects",),
            "description": "پروژه‌هایی که در کاروسل «نمونه پروژه‌های نصب‌شده» صفحه اصلی نمایش داده می‌شوند. "
                           "همه پروژه‌های فعال هنوز در صفحه «پروژه‌ها» دیده می‌شوند.",
        }),
        ("مقالات و راهنمای خرید", {
            "fields": ("articles",),
            "description": "مقالاتی که در بخش «مقالات و راهنمای خرید» صفحه اصلی نمایش داده می‌شوند. "
                           "فقط مقاله‌های منتشرشده نمایش داده می‌شوند؛ ترتیب بر اساس تاریخ انتشار است.",
        }),
        ("زمان آخرین تغییر", {
            "fields": ("updated_at",),
            "classes": ("collapse",),
        }),
    )
    filter_horizontal = ("best_sellers", "projects", "articles")
    inlines = [ClientCompanyInline]
    readonly_fields = ("updated_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        settings = HomePageSettings.load()
        return redirect(reverse("admin:core_homepagesettings_change", args=[settings.pk]))


@admin.register(ClientCompany)
class ClientCompanyAdmin(admin.ModelAdmin):
    """Companies and clients shown in the landing partners marquee."""

    list_display = ("thumb", "name", "is_active", "sort_order", "updated_at")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("name",)
    list_per_page = 30
    save_on_top = True
    exclude = ("homepage",)
    readonly_fields = ("logo_preview", "created_at", "updated_at")
    fieldsets = (
        ("مشخصات شرکت", {
            "fields": ("name", "is_active", "sort_order"),
            "description": "نام شرکت روی کارت نمایش داده می‌شود. با غیرفعال کردن «نمایش در صفحه اصلی»، شرکت از صفحه اصلی حذف می‌شود.",
        }),
        ("لوگوی شرکت", {
            "fields": ("logo", "logo_preview"),
            "description": "تصویر لوگو با پس‌زمینه شفاف یا روشن (PNG یا WebP) بهترین نتیجه را می‌دهد. "
                           "اگر تصویری آپلود نشود، حرف اول نام شرکت نمایش داده می‌شود.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    @admin.display(description="لوگو")
    def thumb(self, obj):
        if not obj.logo:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:76px;height:44px;object-fit:contain;'
            'border-radius:8px;background:#f4f5fb;border:1px solid #e3e4ef">',
            obj.logo.url,
        )

    @admin.display(description="پیش‌نمایش لوگو")
    def logo_preview(self, obj):
        if not obj.logo:
            return "بعد از ذخیره نمایش داده می‌شود."
        return format_html(
            '<img src="{}" alt="" style="max-width:240px;height:auto;max-height:160px;object-fit:contain;'
            'padding:10px;border-radius:12px;background:#f4f5fb;border:1px solid #e3e4ef">',
            obj.logo.url,
        )


class TicketMessageInline(admin.TabularInline):
    model = TicketMessage
    extra = 1
    fields = ("sender", "author", "body", "is_internal", "created_at")
    readonly_fields = ("created_at",)
    autocomplete_fields = ()
    verbose_name = "پیام گفتگو"
    verbose_name_plural = "گفتگوی تیکت (پاسخ‌ها را اینجا بنویسید)"

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        formset.request_user = request.user
        return formset


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        "code", "category_chip", "full_name", "phone", "order_number",
        "status_chip", "priority", "message_count", "unread_badge", "created_at",
    )
    list_filter = ("category", "status", "priority", "created_at")
    search_fields = ("code", "full_name", "phone", "order_number", "product", "description")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_select_related = ("user",)
    list_per_page = 30
    readonly_fields = ("code", "sms_notified_at", "has_unread_for_staff", "created_at", "updated_at")
    inlines = [TicketMessageInline]
    actions = ["mark_in_progress", "mark_waiting", "mark_resolved", "mark_closed"]

    fieldsets = (
        ("درخواست", {
            "fields": ("code", "category", "product", "order_number"),
            "description": "موضوع درخواست و مشخصات محصول. کد پیگیری خودکار ساخته می‌شود.",
        }),
        ("مشتری", {
            "fields": ("full_name", "phone", "user"),
        }),
        ("متن و پیوست", {
            "fields": ("description", "attachment"),
        }),
        ("وضعیت و پیگیری", {
            "fields": ("status", "priority", "chat_locked", "sms_notified_at", "has_unread_for_staff"),
            "description": "گفتگو را از بخش پایین همین صفحه پاسخ دهید. "
                           "اگر «گفتگو قفل باشد» روشن باشد، مشتری نمی‌تواند پیام بفرستد.",
        }),
        ("یادداشت داخلی", {
            "fields": ("staff_note",),
            "classes": ("collapse",),
            "description": "این یادداشت فقط برای تیم پشتیبانی است و به مشتری نشان داده نمی‌شود.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_msg_count=Count("messages"))

    @admin.display(description="تعداد پیام", ordering="_msg_count")
    def message_count(self, obj):
        return obj._msg_count

    @admin.display(description="موضوع")
    def category_chip(self, obj):
        return format_html('<b>{}</b>', obj.get_category_display())

    @admin.display(description="وضعیت", ordering="status")
    def status_chip(self, obj):
        colors = {
            SupportTicket.Status.NEW: "#1f4fd1",
            SupportTicket.Status.IN_PROGRESS: "#b07400",
            SupportTicket.Status.WAITING: "#8a3ffc",
            SupportTicket.Status.RESOLVED: "#14683a",
            SupportTicket.Status.CLOSED: "#666",
        }
        color = colors.get(obj.status, "#333")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            'background:{};color:#fff;font-size:12px">{}</span>',
            color, obj.get_status_display(),
        )

    @admin.display(description="جدید", ordering="has_unread_for_staff")
    def unread_badge(self, obj):
        if obj.has_unread_for_staff:
            return mark_safe('<span style="color:#c62828;font-weight:700">●</span>')
        return "—"

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not obj.chat_locked and obj.category == SupportTicket.Category.PRE_SALE:
            obj.chat_locked = True
            obj.save(update_fields=["chat_locked"])

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, TicketMessage):
                # Staff write as support; the customer side is never the default.
                if obj.sender == TicketMessage.Sender.CUSTOMER:
                    obj.sender = TicketMessage.Sender.SUPPORT
                if not obj.author_id:
                    obj.author = request.user
            obj.save()
        formset.save_m2m()

        ticket = form.instance
        if any(isinstance(obj, TicketMessage) for obj in instances):
            ticket.has_unread_for_staff = False
            if ticket.status == SupportTicket.Status.NEW:
                ticket.status = SupportTicket.Status.IN_PROGRESS
            ticket.save(update_fields=["has_unread_for_staff", "status", "updated_at"])

    @admin.action(description="تغییر وضعیت به «در حال بررسی»")
    def mark_in_progress(self, request, queryset):
        self._set_status(request, queryset, SupportTicket.Status.IN_PROGRESS)

    @admin.action(description="تغییر وضعیت به «منتظر پاسخ مشتری»")
    def mark_waiting(self, request, queryset):
        self._set_status(request, queryset, SupportTicket.Status.WAITING)

    @admin.action(description="تغییر وضعیت به «پاسخ داده شد»")
    def mark_resolved(self, request, queryset):
        self._set_status(request, queryset, SupportTicket.Status.RESOLVED)

    @admin.action(description="بستن تیکت‌های انتخاب‌شده")
    def mark_closed(self, request, queryset):
        self._set_status(request, queryset, SupportTicket.Status.CLOSED)

    def _set_status(self, request, queryset, status):
        count = queryset.update(status=status, updated_at=timezone.now())
        self.message_user(request, f"وضعیت {count} تیکت تغییر کرد.", messages.SUCCESS)


# --- Orders and payments ------------------------------------------------------


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    fields = ("title", "category_title", "style", "size_title", "unit", "unit_price", "qty", "note", "line_total")
    readonly_fields = fields
    verbose_name = "قلم سفارش"
    verbose_name_plural = "اقلام سفارش (از سبد خرید ثبت شده)"

    def has_add_permission(self, request, obj=None):
        return False


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    ordering = ("-created_at",)
    fields = ("code", "gateway", "amount", "status", "reference_id", "authority", "message", "created_at", "paid_at")
    readonly_fields = fields
    verbose_name = "پرداخت"
    verbose_name_plural = "پرداخت‌های این سفارش"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "code", "full_name", "phone", "city", "total_display",
        "status_chip", "paid_chip", "created_at",
    )
    list_filter = ("status", "shipping_method", "created_at")
    search_fields = ("code", "full_name", "phone", "province", "city", "address", "tracking_code")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_select_related = ("user",)
    list_per_page = 30
    save_on_top = True
    readonly_fields = (
        "code", "user", "subtotal", "shipping_cost", "total_amount",
        "paid_at", "created_at", "updated_at",
    )
    inlines = [OrderItemInline, PaymentInline]
    actions = ["mark_processing", "mark_shipped", "mark_delivered", "mark_cancelled"]
    fieldsets = (
        ("سفارش", {
            "fields": ("code", "user", "status", "paid_at"),
            "description": "کد سفارش خودکار ساخته می‌شود. وضعیت را بعد از پرداخت، ساخت و ارسال به‌روز کنید.",
        }),
        ("گیرنده و نشانی", {
            "fields": ("full_name", "phone", "province", "city", "address", "postal_code"),
        }),
        ("ارسال", {
            "fields": ("shipping_method", "tracking_code", "shipping_cost"),
            "description": "کد رهگیری باربری را بعد از ارسال اینجا بنویسید تا در صفحه سفارش مشتری دیده شود.",
        }),
        ("مبالغ", {
            "fields": ("subtotal", "total_amount"),
            "description": "مبالغ از سبد خرید و روش ارسال محاسبه شده‌اند.",
        }),
        ("توضیحات", {
            "fields": ("note", "staff_note"),
            "description": "«توضیحات سفارش» را مشتری نوشته است؛ «یادداشت داخلی» فقط برای تیم دیده می‌شود.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    @admin.display(description="مبلغ کل", ordering="total_amount")
    def total_display(self, obj):
        return toman_text(obj.total_amount)

    @admin.display(description="وضعیت", ordering="status")
    def status_chip(self, obj):
        colors = {
            Order.Status.PENDING_PAYMENT: "#b07400",
            Order.Status.PAID: "#1f4fd1",
            Order.Status.PROCESSING: "#6a55f5",
            Order.Status.SHIPPED: "#0e7490",
            Order.Status.DELIVERED: "#14683a",
            Order.Status.CANCELLED: "#666",
        }
        color = colors.get(obj.status, "#333")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            'background:{};color:#fff;font-size:12px">{}</span>',
            color, obj.get_status_display(),
        )

    @admin.display(description="پرداخت", ordering="paid_at")
    def paid_chip(self, obj):
        if obj.paid_at:
            return mark_safe('<span style="color:#14683a;font-weight:700">پرداخت شده</span>')
        return "—"

    @admin.action(description="تغییر وضعیت به «در حال ساخت»")
    def mark_processing(self, request, queryset):
        self._set_status(request, queryset, Order.Status.PROCESSING)

    @admin.action(description="تغییر وضعیت به «ارسال شده»")
    def mark_shipped(self, request, queryset):
        self._set_status(request, queryset, Order.Status.SHIPPED)

    @admin.action(description="تغییر وضعیت به «تحویل شده»")
    def mark_delivered(self, request, queryset):
        self._set_status(request, queryset, Order.Status.DELIVERED)

    @admin.action(description="لغو سفارش‌های انتخاب‌شده")
    def mark_cancelled(self, request, queryset):
        count = queryset.update(status=Order.Status.CANCELLED, updated_at=timezone.now())
        self.message_user(request, f"{count} سفارش لغو شد.", messages.SUCCESS)

    def _set_status(self, request, queryset, status):
        count = queryset.update(status=status, updated_at=timezone.now())
        self.message_user(request, f"وضعیت {count} سفارش تغییر کرد.", messages.SUCCESS)


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    """Carts of the app API. Read-only here; they change from the app only."""

    list_display = ("token_short", "user", "lines_count", "updated_at", "created_at")
    search_fields = ("token", "user__username")
    list_select_related = ("user",)
    readonly_fields = ("token", "user", "data", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False

    @admin.display(description="توکن")
    def token_short(self, obj):
        return obj.token[:12]

    @admin.display(description="تعداد اقلام")
    def lines_count(self, obj):
        data = obj.data if isinstance(obj.data, dict) else {}
        lines = data.get("cart") if isinstance(data.get("cart"), dict) else {}
        return len(lines)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "code", "order_link", "gateway", "amount_display", "status_chip",
        "reference_id", "created_at", "paid_at",
    )
    list_filter = ("status", "gateway", "created_at")
    search_fields = ("code", "order__code", "order__phone", "reference_id", "authority")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_select_related = ("order",)
    list_per_page = 30
    readonly_fields = (
        "code", "order", "gateway", "amount", "status", "authority",
        "reference_id", "message", "created_at", "paid_at", "verified_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description="سفارش", ordering="order__code")
    def order_link(self, obj):
        url = reverse("admin:core_order_change", args=[obj.order_id])
        return format_html('<a href="{}">{}</a>', url, obj.order.code)

    @admin.display(description="مبلغ", ordering="amount")
    def amount_display(self, obj):
        return toman_text(obj.amount)

    @admin.display(description="وضعیت", ordering="status")
    def status_chip(self, obj):
        colors = {
            Payment.Status.PENDING: "#b07400",
            Payment.Status.PAID: "#14683a",
            Payment.Status.FAILED: "#b02234",
            Payment.Status.CANCELED: "#666",
            Payment.Status.REFUNDED: "#1f4fd1",
        }
        color = colors.get(obj.status, "#333")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            'background:{};color:#fff;font-size:12px">{}</span>',
            color, obj.get_status_display(),
        )


# --- Products -----------------------------------------------------------------


def _lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def parse_specs(text):
    """"label | value" lines -> list of {label, value}."""
    rows = []
    for line in _lines(text):
        label, value = (line.split("|", 1) + [""])[:2] if "|" in line else (line, "")
        label, value = label.strip(), value.strip()
        if label or value:
            rows.append({"label": label, "value": value})
    return rows


def format_specs(items):
    return "\n".join(
        f"{row.get('label', '')} | {row.get('value', '')}"
        for row in (items or [])
        if isinstance(row, dict) and (row.get("label") or row.get("value"))
    )


def parse_features(text):
    """"icon | title | text" lines -> list of {icon, title, text}."""
    rows = []
    for line in _lines(text):
        parts = [part.strip() for part in line.split("|")]
        if len(parts) >= 3:
            icon, title, body = parts[0], parts[1], " | ".join(parts[2:])
        elif len(parts) == 2:
            icon, title, body = "", parts[0], parts[1]
        else:
            icon, title, body = "", parts[0], ""
        if not (title or body):
            continue
        rows.append({"icon": icon or "i-check", "title": title, "text": body})
    return rows


def format_features(items):
    return "\n".join(
        f"{row.get('icon', 'i-check')} | {row.get('title', '')} | {row.get('text', '')}"
        for row in (items or [])
        if isinstance(row, dict)
    )


def parse_blocks(text):
    """"title | text" lines -> list of {title, text}."""
    rows = []
    for line in _lines(text):
        if "|" in line:
            title, body = line.split("|", 1)
        else:
            title, body = "", line
        title, body = title.strip(), body.strip()
        if title or body:
            rows.append({"title": title, "text": body})
    return rows


def format_blocks(items):
    return "\n".join(
        f"{row.get('title', '')} | {row.get('text', '')}"
        for row in (items or [])
        if isinstance(row, dict)
    )


_SPECS_HELP = (
    "هر خط یک مورد به شکل «عنوان | مقدار»؛ مثلاً:\n"
    "جنس | فولاد ST37\nپوشش | رنگ کوره‌ای"
)


class CategoryAdminForm(forms.ModelForm):
    features_text = forms.CharField(
        label="ویژگی‌های کلیدی", required=False,
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text="هر خط یک ویژگی به شکل «آیکون | عنوان | توضیح»؛ مثلاً:\n"
                  "i-shield | امنیت واقعی | میله فولادی ST37 که بالا رفتن از دیوار را سخت می‌کند.\n"
                  "آیکون اختیاری است؛ اگر خالی بماند i-check استفاده می‌شود.",
    )
    blocks_text = forms.CharField(
        label="بخش‌های توضیحات محصول", required=False,
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text="هر خط یک بخش به شکل «عنوان | متن»؛ مثلاً:\nاین حفاظ چه می‌کند؟ | شاخ گوزنی روی تاج دیوار نصب می‌شود ...",
    )
    specs_text = forms.CharField(
        label="مشخصات مشترک دسته‌بندی", required=False,
        widget=forms.Textarea(attrs={"rows": 6}),
        help_text="این مقادیر در جدول مشخصات همه محصولات این دسته نمایش داده می‌شوند.\n" + _SPECS_HELP,
    )
    suitable_text = forms.CharField(
        label="مناسب برای", required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="هر خط یک مورد؛ مثلاً «بالای دیوار حیاط».",
    )

    class Meta:
        model = Category
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = self.instance
        if instance and instance.pk:
            self.fields["features_text"].initial = format_features(instance.features)
            self.fields["blocks_text"].initial = format_blocks(instance.description_blocks)
            self.fields["specs_text"].initial = format_specs(instance.specs)
            self.fields["suitable_text"].initial = "\n".join(instance.suitable or [])

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.features = parse_features(self.cleaned_data.get("features_text"))
        obj.description_blocks = parse_blocks(self.cleaned_data.get("blocks_text"))
        obj.specs = parse_specs(self.cleaned_data.get("specs_text"))
        obj.suitable = _lines(self.cleaned_data.get("suitable_text"))
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class ProductCategoryAdminForm(CategoryAdminForm):
    class Meta(CategoryAdminForm.Meta):
        model = ProductCategory


class ProductSubCategoryAdminForm(CategoryAdminForm):
    class Meta(CategoryAdminForm.Meta):
        model = ProductSubCategory

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parent"].required = True
        self.fields["parent"].queryset = Category.objects.filter(parent__isnull=True).order_by("sort_order", "id")
        self.fields["parent"].label = "دسته والد"
        self.fields["parent"].help_text = "زیر دسته زیر کدام دسته محصولات نمایش داده شود؟"


class ProductSubCategoryInline(admin.TabularInline):
    model = ProductSubCategory
    fk_name = "parent"
    extra = 0
    fields = ("title", "slug", "is_active", "sort_order")
    prepopulated_fields = {"slug": ("title",)}
    verbose_name = "زیر دسته"
    verbose_name_plural = "زیر دسته‌های این دسته (در منو زیر همین دسته نمایش داده می‌شوند)"
    ordering = ("sort_order", "id")


class CategoryAdmin(admin.ModelAdmin):
    """Shared admin code for product categories and sub-categories."""

    list_per_page = 30
    save_on_top = True
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("legacy_id", "thumb_preview", "created_at", "updated_at")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _products_count=Count("products", filter=Q(products__is_active=True), distinct=True)
        )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if wp_bridge.wordpress_available():
            try:
                wp_bridge.push_category(obj)
            except Exception as exc:  # keep the site usable if wp_* is read-only
                messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    @admin.display(description="تعداد محصول", ordering="_products_count")
    def products_count(self, obj):
        return obj._products_count

    @admin.display(description="تصویر")
    def thumb(self, obj):
        if obj.legacy_image_url:
            src = obj.legacy_image_url
        elif obj.image:
            src = static(obj.image)
        else:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:64px;height:42px;object-fit:cover;border-radius:8px">',
            src,
        )

    @admin.display(description="پیش‌نمایش تصویر")
    def thumb_preview(self, obj):
        if obj.legacy_image_url:
            src = obj.legacy_image_url
        elif obj.image:
            src = static(obj.image)
        else:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="max-width:280px;height:auto;border-radius:12px;'
            'box-shadow:0 8px 20px rgba(0,0,0,.12)">',
            src,
        )


@admin.register(ProductCategory)
class ProductCategoryAdmin(CategoryAdmin):
    """Admin section «دسته‌بندی محصولات»: top-level categories only."""

    form = ProductCategoryAdminForm
    list_display = ("thumb", "title", "slug", "subs_count", "products_count", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("title", "slug", "description")
    exclude = ("parent",)
    inlines = [ProductSubCategoryInline]
    fieldsets = (
        ("اطلاعات دسته‌بندی", {
            "fields": ("title", "slug", "short", "icon", "is_active", "sort_order"),
            "description": "نامک (اسلاگ) می‌تواند فارسی یا انگلیسی باشد؛ خالی بماند تا از نام دسته ساخته شود. "
                           "آیکون از آیکون‌های سایت انتخاب می‌شود؛ مثلاً i-wall، i-window، i-door یا i-accordion.",
        }),
        ("تصویر و متن کارت", {
            "fields": ("image", "thumb_preview", "caption", "description"),
            "description": "تصویر دسته در صفحه اصلی و منو استفاده می‌شود و مسیر آن نسبت به پوشه static است؛ مثلاً img/categories/wall-guard.webp.",
        }),
        ("جزئیات صفحه محصول", {
            "fields": ("usage", "usage_text", "design_text"),
            "description": "این متن‌ها در بخش «سبک طراحی و نوع کاربری» همه محصولات این دسته نمایش داده می‌شوند.",
        }),
        ("ویژگی‌ها و توضیحات", {
            "fields": ("features_text", "blocks_text"),
            "description": "هر خط یک مورد؛ خطوط را می‌توانید جابه‌جا کنید تا ترتیب نمایش عوض شود.",
        }),
        ("مشخصات و کاربرد", {
            "fields": ("specs_text", "suitable_text"),
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": ("meta_title", "meta_description", "canonical_url", "meta_robots", "og_title", "og_description", "legacy_url"),
            "classes": ("collapse",),
            "description": "عنوان، توضیحات متا، کانونیکال، robots و og از سایت قدیم (takhefaz.com) وارد شده‌اند و در صفحه دسته نمایش داده می‌شوند.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": ("legacy_id", "legacy_image_url", "legacy_description"),
            "classes": ("collapse",),
            "description": "فیلدهای همگام‌شده از جدول‌های وردپرس؛ تغییرات در wp_terms و wp_term_taxonomy هم ذخیره می‌شود.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).filter(parent__isnull=True).annotate(
            _child_products_count=Count(
                "children__products", filter=Q(children__products__is_active=True), distinct=True
            ),
            _subs_count=Count("children", distinct=True),
        )

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if not wp_bridge.wordpress_available():
            return
        try:
            for child in form.instance.children.all():
                wp_bridge.push_category(child)
        except Exception as exc:
            messages.warning(request, f"ذخیره زیر دسته‌ها در دیتابیس وردپرس انجام نشد: {exc}")

    @admin.display(description="تعداد زیر دسته", ordering="_subs_count")
    def subs_count(self, obj):
        return obj._subs_count

    @admin.display(description="تعداد محصول", ordering="_products_count")
    def products_count(self, obj):
        return obj._products_count + obj._child_products_count


@admin.register(ProductSubCategory)
class ProductSubCategoryAdmin(CategoryAdmin):
    """Admin section «زیر دسته محصولات»: sub-categories with their parent."""

    form = ProductSubCategoryAdminForm
    list_display = ("thumb", "title", "slug", "parent_link", "products_count", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active", "parent")
    search_fields = ("title", "slug", "description", "parent__title")
    list_select_related = ("parent",)
    fieldsets = (
        ("اطلاعات زیر دسته", {
            "fields": ("parent", "title", "slug", "short", "icon", "is_active", "sort_order"),
            "description": "زیر دسته زیر دسته والد نمایش داده می‌شود و در منوی سایت و فیلتر صفحه محصولات می‌آید.",
        }),
        ("تصویر و متن کارت", {
            "fields": ("image", "thumb_preview", "caption", "description"),
            "description": "تصویر زیر دسته در منو و فیلترها استفاده می‌شود؛ مسیر نسبت به پوشه static است.",
        }),
        ("جزئیات صفحه محصول", {
            "fields": ("usage", "usage_text", "design_text"),
            "description": "اگر خالی بماند، متن‌ها و مشخصات دسته والد در صفحه محصول نمایش داده می‌شود.",
        }),
        ("ویژگی‌ها و توضیحات", {
            "fields": ("features_text", "blocks_text"),
        }),
        ("مشخصات و کاربرد", {
            "fields": ("specs_text", "suitable_text"),
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": ("meta_title", "meta_description", "canonical_url", "meta_robots", "og_title", "og_description", "legacy_url"),
            "classes": ("collapse",),
            "description": "عنوان، توضیحات متا، کانونیکال، robots و og از سایت قدیم (takhefaz.com) وارد شده‌اند و در صفحه دسته نمایش داده می‌شوند.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": ("legacy_id", "legacy_image_url", "legacy_description"),
            "classes": ("collapse",),
            "description": "فیلدهای همگام‌شده از جدول‌های وردپرس؛ تغییرات در wp_terms و wp_term_taxonomy هم ذخیره می‌شود.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).filter(parent__isnull=False)

    @admin.display(description="دسته والد", ordering="parent__title")
    def parent_link(self, obj):
        if not obj.parent_id:
            return "—"
        url = reverse("admin:core_productcategory_change", args=[obj.parent_id])
        return format_html('<a href="{}">{}</a>', url, obj.parent.title)


class ProductAdminForm(forms.ModelForm):
    specs_text = forms.CharField(
        label="مشخصات اختصاصی محصول", required=False,
        widget=forms.Textarea(attrs={"rows": 5}),
        help_text="این مقادیر فقط برای همین محصول و در ابتدای جدول مشخصات نمایش داده می‌شوند. "
                  "مشخصات سایزها را در بخش «سایزهای محصول» وارد کنید.\n" + _SPECS_HELP,
    )
    category = forms.ModelChoiceField(
        label="دسته‌بندی محصول",
        queryset=Category.objects.none(),
        help_text="دسته اصلی محصول (یکی از دسته‌بندی‌های محصولات).",
    )
    sub_category = forms.ModelChoiceField(
        label="زیر دسته محصول",
        queryset=Category.objects.none(),
        required=False,
        help_text="اگر محصول زیر دسته دارد، اینجا انتخاب کنید؛ وگرنه مستقیم زیر دسته اصلی می‌ماند.",
    )

    class Meta:
        model = Product
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(parent__isnull=True).order_by("sort_order", "id")
        self.fields["sub_category"].queryset = Category.objects.filter(parent__isnull=False).select_related("parent").order_by("parent__sort_order", "sort_order", "id")
        self.fields["sub_category"].label_from_instance = lambda obj: f"{obj.parent.title} — {obj.title}"
        self.fields["extra_categories"].queryset = Category.objects.filter(parent__isnull=False).select_related("parent").order_by("parent__sort_order", "sort_order", "id")
        if self.instance and self.instance.pk:
            self.fields["specs_text"].initial = format_specs(self.instance.specs)
            leaf = self.instance.category
            parent = leaf.parent or leaf
            self.fields["category"].initial = parent.pk
            if leaf.parent_id:
                self.fields["sub_category"].initial = leaf.pk

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        sub_category = cleaned.get("sub_category")
        if sub_category and category and sub_category.parent_id != category.pk:
            self.add_error("sub_category", "این زیر دسته متعلق به دسته انتخاب‌شده نیست.")
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.specs = parse_specs(self.cleaned_data.get("specs_text"))
        # The model stores the leaf category: sub-category when chosen, else the top category.
        obj.category = self.cleaned_data.get("sub_category") or self.cleaned_data.get("category")
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class ProductSizeInlineForm(forms.ModelForm):
    specs_text = forms.CharField(
        label="مشخصات این سایز", required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text="با انتخاب این سایز، این مقادیر در جدول مشخصات نمایش داده می‌شوند.\n" + _SPECS_HELP,
    )

    class Meta:
        model = ProductSize
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["specs_text"].initial = format_specs(self.instance.specs)

    def clean_slug(self):
        return normalize_slug(self.cleaned_data.get("slug") or "", max_length=40)

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.specs = parse_specs(self.cleaned_data.get("specs_text"))
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class ProductSizeInline(admin.StackedInline):
    model = ProductSize
    form = ProductSizeInlineForm
    extra = 0
    fields = (
        ("title", "slug"),
        ("price", "unit"),
        ("badge", "is_default", "is_active", "sort_order"),
        "description",
        "specs_text",
    )
    verbose_name = "سایز پیش‌فرض"
    verbose_name_plural = "سایزهای پیش‌فرض محصول (روی صفحه محصول قابل انتخاب هستند)"

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("sort_order", "id")


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0
    fields = ("image", "preview", "alt", "sort_order")
    readonly_fields = ("preview",)
    verbose_name = "تصویر گالری"
    verbose_name_plural = "تصاویر گالری (بعد از تصویر اصلی نمایش داده می‌شوند)"

    @admin.display(description="پیش‌نمایش")
    def preview(self, obj):
        src = obj.image.url if obj.image else (obj.legacy_url or "")
        if not src:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:72px;height:52px;object-fit:cover;border-radius:8px">',
            src,
        )


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = (
        "thumb", "title", "category_link", "style", "base_price",
        "sizes_count", "is_active", "sort_order",
    )
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active", "category__parent", "category")
    search_fields = ("title", "slug", "style", "summary")
    list_per_page = 20
    save_on_top = True
    view_on_site = True
    list_select_related = ("category", "category__parent")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("legacy_id", "image_preview", "sizes_preview", "created_at", "updated_at")
    inlines = [ProductSizeInline, ProductImageInline]
    filter_horizontal = ("extra_categories",)
    actions = ["make_active", "make_inactive"]
    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": ("title", "slug", "category", "sub_category", "extra_categories", "style", "is_active", "sort_order"),
            "description": "نامک محصول در نشانی صفحه استفاده می‌شود و باید یکتا باشد؛ فارسی یا انگلیسی. "
                           "خالی بماند تا از نام محصول ساخته شود. دسته‌بندی و زیر دسته از بخش‌های «دسته‌بندی محصولات» و «زیر دسته محصولات» مدیریت می‌شوند.",
        }),
        ("تصویر اصلی", {
            "fields": ("image", "image_preview"),
            "description": "تصویر مربع با کیفیت بالا بهترین نتیجه را می‌دهد. تصاویر بیشتر را از بخش گالری پایین اضافه کنید.",
        }),
        ("قیمت پایه", {
            "fields": (("price", "unit"),),
            "description": "قیمت پایه زمانی نمایش داده می‌شود که محصول سایز پیش‌فرض نداشته باشد. "
                           "قیمت هر سایز را در بخش «سایزهای پیش‌فرض محصول» وارد کنید.",
        }),
        ("معرفی محصول", {
            "fields": ("summary", "intro", "description", "design", "usage"),
            "description": "اگر «نوع کاربری» خالی بماند، از دسته‌بندی خوانده می‌شود. در «توضیحات تکمیلی» هر خط یک پاراگراف است.",
        }),
        ("مشخصات اختصاصی", {
            "fields": ("specs_text",),
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": ("meta_title", "meta_description", "canonical_url", "meta_robots", "og_title", "og_description", "legacy_url"),
            "classes": ("collapse",),
            "description": "عنوان، توضیحات متا، کانونیکال، robots و og از سایت قدیم (takhefaz.com) وارد شده‌اند و در صفحه محصول نمایش داده می‌شوند.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": (
                "legacy_id", ("legacy_sku", "legacy_brand"),
                ("legacy_regular_price", "legacy_sale_price"),
                ("legacy_stock_status", "legacy_stock_qty", "legacy_total_sales"),
                "legacy_image_url", "legacy_content", "legacy_excerpt",
            ),
            "classes": ("collapse",),
            "description": "فیلدهای همگام‌شده با wp_posts و wp_postmeta؛ متن کامل محصول را می‌توانید اینجا هم ویرایش کنید. "
                           "قیمت، کد کالا، موجودی و تصویر اصلی هنگام ذخیره به همان فیلدهای وردپرس نوشته می‌شوند.",
        }),
        ("خلاصه و زمان‌ها", {
            "fields": ("sizes_preview", "created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_sizes_count=Count("sizes", distinct=True))

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if not wp_bridge.wordpress_available():
            return
        product = form.instance
        try:
            post_id = wp_bridge.push_product(product)
            if post_id:
                for size in product.sizes.all():
                    wp_bridge.push_size(size)
                for image in product.images.all():
                    wp_bridge.push_image(image)
                ids = set(product.images.values_list("legacy_id", flat=True))
                gallery_ids = [str(i) for i in ids if i]
                if gallery_ids:
                    wp_bridge._set_meta(post_id, "_product_image_gallery", ",".join(gallery_ids))
                messages.success(request, f"محصول در دیتابیس وردپرس هم ذخیره شد (شناسه {post_id}).")
        except Exception as exc:
            messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    @admin.display(description="تصویر")
    def thumb(self, obj):
        src = obj.image.url if obj.image else (obj.legacy_image_url or "")
        if not src:
            return "—"
        return format_html(
            '<img src="{}" alt="" style="width:58px;height:58px;object-fit:cover;border-radius:10px">',
            src,
        )

    @admin.display(description="دسته‌بندی", ordering="category__title")
    def category_link(self, obj):
        leaf = obj.category
        if leaf.parent_id:
            url = reverse("admin:core_productsubcategory_change", args=[leaf.pk])
            parent_url = reverse("admin:core_productcategory_change", args=[leaf.parent_id])
            return format_html(
                '<a href="{}">{}</a> / <a href="{}">{}</a>',
                parent_url, leaf.parent.title, url, leaf.title,
            )
        url = reverse("admin:core_productcategory_change", args=[leaf.pk])
        return format_html('<a href="{}">{}</a>', url, leaf.title)

    @admin.display(description="قیمت پایه", ordering="price")
    def base_price(self, obj):
        return f"{toman_text(obj.price) if obj.price else 'استعلام تلفنی'} / {obj.unit}"

    @admin.display(description="تعداد سایز", ordering="_sizes_count")
    def sizes_count(self, obj):
        return obj._sizes_count

    @admin.display(description="پیش‌نمایش تصویر")
    def image_preview(self, obj):
        src = obj.image.url if obj.image else (obj.legacy_image_url or "")
        if not src:
            return "بعد از ذخیره نمایش داده می‌شود."
        return format_html(
            '<img src="{}" alt="" style="max-width:320px;height:auto;border-radius:14px;'
            'box-shadow:0 10px 24px rgba(0,0,0,.12)">',
            src,
        )

    @admin.display(description="سایزهای ثبت‌شده")
    def sizes_preview(self, obj):
        rows = list(obj.sizes.all())
        if not rows:
            return "هنوز سایزی ثبت نشده است."
        parts = []
        for size in rows:
            flags = []
            if size.is_default:
                flags.append("پیش‌فرض")
            if not size.is_active:
                flags.append("غیرفعال")
            suffix = f" ({'، '.join(flags)})" if flags else ""
            parts.append(
                format_html(
                    "<div style='margin:4px 0'>{} — <b>{}</b> <small style='color:#666'>{}</small></div>",
                    size.title, toman_text(size.price), suffix,
                )
            )
        return mark_safe("".join(str(part) for part in parts))

    @admin.action(description="فعال کردن محصولات انتخاب‌شده")
    def make_active(self, request, queryset):
        count = self._set_active(queryset, True)
        self.message_user(request, f"{count} محصول فعال شد.", messages.SUCCESS)

    @admin.action(description="غیرفعال کردن محصولات انتخاب‌شده")
    def make_inactive(self, request, queryset):
        count = self._set_active(queryset, False)
        self.message_user(request, f"{count} محصول غیرفعال شد.", messages.SUCCESS)

    def _set_active(self, queryset, active):
        ids = list(queryset.values_list("pk", flat=True))
        count = queryset.update(is_active=active, updated_at=timezone.now())
        if wp_bridge.wordpress_available():
            for product in Product.objects.filter(pk__in=ids):
                try:
                    wp_bridge.push_product(product)
                except Exception:
                    pass
        return count


# --- Blog ---------------------------------------------------------------------


class RichTextWidget(forms.Textarea):
    """Textarea that the admin blog editor script turns into a rich text box."""

    def __init__(self, attrs=None):
        base = {
            "class": "blog-rich-text vLargeTextField",
            "rows": 24,
            "data-rich-editor": "1",
            "dir": "rtl",
        }
        if attrs:
            base.update(attrs)
        super().__init__(base)


class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = "__all__"
        widgets = {"content": RichTextWidget()}

    class Media:
        css = {"all": ["admin/css/blog-editor.css"]}
        js = ["admin/js/blog-editor.js"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["content"].widget.attrs["data-upload-url"] = reverse(
            "admin:core_article_editor_upload"
        )


@admin.register(BlogCategory)
class BlogCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "parent", "is_active", "articles_count")
    list_editable = ("is_active",)
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    save_on_top = True
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("legacy_id",)
    exclude = ("legacy_meta",)
    fieldsets = (
        ("دسته‌بندی مقاله", {
            "fields": ("name", "slug", "parent", "is_active"),
            "description": "نام دسته و نامک آن در نشانی صفحه مقالات استفاده می‌شود.",
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": ("meta_title", "meta_description", "canonical_url", "meta_robots", "og_title", "og_description", "legacy_url"),
            "classes": ("collapse",),
            "description": "متاهای سایت قدیم برای صفحه این دسته؛ هنگام فیلتر مقالات با ?cat=slug نمایش داده می‌شوند.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": ("legacy_id", "legacy_description"),
            "classes": ("collapse",),
            "description": "توضیح دسته در جدول wp_term_taxonomy نگه داشته می‌شود.",
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if wp_bridge.wordpress_available():
            try:
                wp_bridge.push_blog_term(obj, "category")
            except Exception as exc:
                messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_articles_count=Count("articles", distinct=True))

    @admin.display(description="تعداد مقاله", ordering="_articles_count")
    def articles_count(self, obj):
        return obj._articles_count


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "articles_count")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("legacy_id",)
    exclude = ("legacy_meta",)
    fieldsets = (
        ("برچسب", {
            "fields": ("name", "slug"),
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": ("meta_title", "meta_description", "canonical_url", "meta_robots", "og_title", "og_description", "legacy_url"),
            "classes": ("collapse",),
            "description": "متاهای سایت قدیم برای صفحه این برچسب؛ هنگام فیلتر مقالات با ?tag=slug نمایش داده می‌شوند.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": ("legacy_id",),
            "classes": ("collapse",),
        }),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if wp_bridge.wordpress_available():
            try:
                wp_bridge.push_blog_term(obj, "post_tag")
            except Exception as exc:
                messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_articles_count=Count("articles", distinct=True))

    @admin.display(description="تعداد مقاله", ordering="_articles_count")
    def articles_count(self, obj):
        return obj._articles_count


class ArticleFAQInline(admin.StackedInline):
    model = ArticleFAQ
    extra = 0
    fields = ("question", "answer", "order")
    verbose_name = "پرسش متداول"
    verbose_name_plural = "پرسش‌های متداول (در صفحه مقاله و اسکیمای سئو نمایش داده می‌شوند)"


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    form = ArticleAdminForm
    list_display = (
        "thumb", "title", "author_name", "status_chip", "art_type",
        "is_published", "published_at", "view",
    )
    list_editable = ("is_published",)
    list_filter = ("is_published", "status", "art_type", "categories")
    search_fields = ("title", "slug", "summary", "content", "author__username")
    date_hierarchy = "published_at"
    ordering = ("-published_at", "-created_at")
    list_per_page = 20
    save_on_top = True
    list_select_related = ("author",)
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("legacy_id", "legacy_status", "legacy_image_url", "banner_preview", "image_preview", "view", "created_at", "updated_at")
    inlines = [ArticleFAQInline]
    filter_horizontal = ("categories", "tags")
    actions = ["make_published", "make_unpublished"]
    fieldsets = (
        ("اطلاعات اصلی", {
            "fields": (
                "title", "slug", "author",
                ("art_type", "status"),
                ("reading_time", "is_published", "published_at"),
            ),
            "description": "نامک (اسلاگ) می‌تواند فارسی یا انگلیسی باشد؛ خالی بماند تا خودکار از روی عنوان ساخته شود. "
                           "با فعال کردن «منتشر شده» مقاله در سایت نمایش داده می‌شود.",
        }),
        ("دسته‌بندی و برچسب", {
            "fields": ("categories", "tags"),
        }),
        ("خلاصه و متن", {
            "fields": ("summary", "short_description", "content"),
            "description": "خلاصه در کارت مقاله و تگ توضیحات سئو استفاده می‌شود. "
                           "برای ساخت خودکار فهرست مطالب، تیترهای اصلی متن را با H2 بنویسید.",
        }),
        ("تصاویر", {
            "fields": ("art_banner", "banner_preview", "image", "image_preview", "image_alt"),
            "description": "تصویر کاور در بالای صفحه مقاله و تصویر کارت در فهرست مقالات و صفحه اصلی نمایش داده می‌شود.",
        }),
        ("سئو", {
            "fields": (
                "meta_title", "meta_description", "meta_keywords", "canonical_url",
                "meta_robots", "og_title", "og_description", "legacy_url",
            ),
            "classes": ("collapse",),
            "description": "عنوان، توضیحات، کانونیکال و og از سایت قدیم وارد شده‌اند؛ اگر خالی بمانند، عنوان و خلاصه مقاله استفاده می‌شود.",
        }),
        ("دیتابیس قدیمی (وردپرس)", {
            "fields": ("legacy_id", "legacy_status", "legacy_image_url", "legacy_excerpt"),
            "classes": ("collapse",),
            "description": "اطلاعات همگام‌شده از wp_posts و wp_postmeta؛ هنگام ذخیره، مقاله در همان ردیف وردپرس هم به‌روز می‌شود.",
        }),
        ("آمار و زمان‌ها", {
            "fields": ("view", "created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        if not wp_bridge.wordpress_available():
            return
        try:
            post_id = wp_bridge.push_article(form.instance)
            if post_id:
                messages.success(request, f"مقاله در دیتابیس وردپرس هم ذخیره شد (شناسه {post_id}).")
        except Exception as exc:
            messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    def get_urls(self):
        custom = [
            path(
                "editor-upload/",
                self.admin_site.admin_view(self.editor_upload),
                name="core_article_editor_upload",
            ),
        ]
        return custom + super().get_urls()

    def get_changeform_initial_data(self, request):
        data = super().get_changeform_initial_data(request)
        data.setdefault("author", request.user.pk)
        data.setdefault("reading_time", "5")
        return data

    def editor_upload(self, request):
        """Uploads one picture from the content editor and returns its URL."""
        if request.method != "POST":
            return JsonResponse({"ok": False, "error": "درخواست نامعتبر است."}, status=405)
        file = request.FILES.get("image")
        if not file:
            return JsonResponse({"ok": False, "error": "تصویری انتخاب نشده است."}, status=400)
        if file.size > 5 * 1024 * 1024:
            return JsonResponse({"ok": False, "error": "حجم تصویر بیشتر از ۵ مگابایت است."}, status=400)
        ext = file.name.rsplit(".", 1)[-1].lower() if "." in file.name else ""
        if ext not in ("jpg", "jpeg", "png", "webp"):
            return JsonResponse({"ok": False, "error": "فقط تصویر JPG، PNG یا WebP مجاز است."}, status=400)
        try:
            image = Image.open(file)
            image.verify()
            file.seek(0)
        except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
            return JsonResponse({"ok": False, "error": "فایل تصویر معتبر نیست."}, status=400)
        name = default_storage.save(f"blog/content/{uuid.uuid4().hex[:12]}.{ext}", file)
        return JsonResponse({"ok": True, "url": default_storage.url(name)})

    @admin.display(description="تصویر")
    def thumb(self, obj):
        return format_html(
            '<img src="{}" alt="" style="width:78px;height:48px;object-fit:cover;border-radius:8px">',
            obj.card_image_url,
        )

    @admin.display(description="نویسنده", ordering="author__username")
    def author_name(self, obj):
        return obj.author_display

    @admin.display(description="وضعیت نمایش", ordering="status")
    def status_chip(self, obj):
        colors = {
            Article.Status.NORMAL: "#6b7280",
            Article.Status.TRENDING: "#323695",
            Article.Status.TOP: "#b07400",
            Article.Status.BEST: "#14683a",
        }
        color = colors.get(obj.status, "#333")
        return format_html(
            '<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
            'background:{};color:#fff;font-size:12px">{}</span>',
            color, obj.get_status_display(),
        )

    @admin.display(description="پیش‌نمایش کاور")
    def banner_preview(self, obj):
        src = obj.legacy_image_url if obj.legacy_image_url else (obj.art_banner.url if obj.art_banner else "")
        if not src:
            return "بعد از ذخیره نمایش داده می‌شود."
        return format_html(
            '<img src="{}" alt="" style="max-width:360px;height:auto;border-radius:14px;'
            'box-shadow:0 10px 24px rgba(0,0,0,.12)">',
            src,
        )

    @admin.display(description="پیش‌نمایش تصویر کارت")
    def image_preview(self, obj):
        src = obj.legacy_image_url if obj.legacy_image_url else (obj.image.url if obj.image else "")
        if not src:
            return "بعد از ذخیره نمایش داده می‌شود."
        return format_html(
            '<img src="{}" alt="" style="max-width:300px;height:auto;border-radius:14px;'
            'box-shadow:0 10px 24px rgba(0,0,0,.12)">',
            src,
        )

    def _push_articles(self, ids):
        if not wp_bridge.wordpress_available():
            return
        for article in Article.objects.filter(pk__in=ids):
            try:
                wp_bridge.push_article(article)
            except Exception:
                pass

    @admin.action(description="انتشار مقالات انتخاب‌شده")
    def make_published(self, request, queryset):
        now = timezone.now()
        ids = list(queryset.values_list("pk", flat=True))
        for article in queryset:
            fields = {"is_published": True}
            if not article.published_at:
                fields["published_at"] = now
            Article.objects.filter(pk=article.pk).update(**fields)
        self._push_articles(ids)
        self.message_user(request, f"{len(ids)} مقاله منتشر شد.", messages.SUCCESS)

    @admin.action(description="پیش‌نویس کردن مقالات انتخاب‌شده")
    def make_unpublished(self, request, queryset):
        ids = list(queryset.values_list("pk", flat=True))
        count = queryset.update(is_published=False, updated_at=timezone.now())
        self._push_articles(ids)
        self.message_user(request, f"{count} مقاله از انتشار خارج شد.", messages.SUCCESS)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "post_link", "short_body", "active", "created_at")
    list_editable = ("active",)
    list_filter = ("active", "created_at")
    search_fields = ("name", "email", "body", "post__title")
    date_hierarchy = "created_at"
    list_select_related = ("post",)
    list_per_page = 30
    readonly_fields = ("legacy_id",)
    exclude = ("legacy_meta",)
    fields = ("post", "name", "email", "body", "active", "legacy_id", "created_at")
    actions = ["approve", "reject"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if wp_bridge.wordpress_available():
            try:
                wp_bridge.push_comment(obj)
            except Exception as exc:
                messages.warning(request, f"ذخیره در دیتابیس وردپرس انجام نشد: {exc}")

    @admin.display(description="مقاله", ordering="post__title")
    def post_link(self, obj):
        url = reverse("admin:core_article_change", args=[obj.post_id])
        return format_html('<a href="{}">{}</a>', url, obj.post.title)

    @admin.display(description="متن دیدگاه")
    def short_body(self, obj):
        text = obj.body or ""
        return text if len(text) <= 70 else text[:70] + "…"

    def _push_comments(self, ids):
        if not wp_bridge.wordpress_available():
            return
        for comment in Comment.objects.filter(pk__in=ids).select_related("post"):
            try:
                wp_bridge.push_comment(comment)
            except Exception:
                pass

    @admin.action(description="تایید دیدگاه‌های انتخاب‌شده")
    def approve(self, request, queryset):
        ids = list(queryset.values_list("pk", flat=True))
        count = queryset.update(active=True)
        self._push_comments(ids)
        self.message_user(request, f"{count} دیدگاه تایید شد.", messages.SUCCESS)

    @admin.action(description="لغو تایید دیدگاه‌های انتخاب‌شده")
    def reject(self, request, queryset):
        ids = list(queryset.values_list("pk", flat=True))
        count = queryset.update(active=False)
        self._push_comments(ids)
        self.message_user(request, f"{count} دیدگاه از نمایش خارج شد.", messages.SUCCESS)


# Read-only browser for every table of the old WordPress database, available
# inside the admin at /admin/legacy-database/.
from . import admin_views  # noqa: E402

_original_admin_get_urls = admin.site.get_urls


def _legacy_admin_get_urls():
    custom = [
        path(
            "legacy-database/",
            admin.site.admin_view(admin_views.legacy_database),
            name="legacy_database",
        ),
    ]
    return custom + _original_admin_get_urls()


admin.site.get_urls = _legacy_admin_get_urls


# --- Old site SEO rows and fixed pages ---------------------------------------

@admin.register(StaticPage)
class StaticPageAdmin(admin.ModelAdmin):
    """Fixed pages of the old site: SEO meta and the structured page content."""

    list_display = ("key", "name", "path", "legacy_path", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("key", "name", "title", "path", "legacy_path")
    readonly_fields = ("key", "created_at", "updated_at")
    save_on_top = True
    fieldsets = (
        ("صفحه", {
            "fields": ("key", "name", "path", "legacy_path", "is_active"),
            "description": "کلید صفحه ثابت است و برای پیدا کردن صفحه در سایت استفاده می‌شود. "
                           "«نشانی در سایت جدید» مسیر همین صفحه در سایت است.",
        }),
        ("سئو (اطلاعات سایت قدیم)", {
            "fields": (
                "title", "meta_title", "meta_description", "canonical_url",
                "meta_robots", "og_title", "og_description", "legacy_url",
            ),
            "description": "عنوان، توضیحات متا، کانونیکال، robots و og دقیقاً همان سایت قدیم (takhefaz.com) هستند.",
        }),
        ("محتوای صفحه", {
            "fields": ("content",),
            "description": "متن‌ها، بخش‌ها، تصاویر، لینک‌ها و اطلاعات تماس صفحه به صورت JSON ساختاریافته؛ "
                           "قالب‌های سایت همین داده را از دیتابیس نمایش می‌دهند.",
        }),
        ("زمان‌ها", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
        }),
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LegacySeo)
class LegacySeoAdmin(admin.ModelAdmin):
    """Read-only table of every URL of the old site with its meta and redirect."""

    list_display = ("path", "legacy_type", "matched_model", "redirect_to", "is_active")
    list_filter = ("legacy_type", "matched_model", "is_active")
    search_fields = ("url", "path", "title", "meta_description", "canonical_url")
    list_per_page = 50
    readonly_fields = (
        "url", "path", "legacy_type", "title", "meta_description", "canonical_url",
        "robots", "og_title", "og_description", "status", "redirect_to",
        "matched_model", "matched_id", "is_active", "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
