from django.contrib import admin, messages
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import (
    ConsultationRequest,
    Order,
    OrderItem,
    Payment,
    Project,
    SupportTicket,
    TicketMessage,
)
from .utils import toman_text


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
    list_display = ("full_name", "phone", "product", "city", "status", "created_at")
    list_filter = ("status", "created_at")
    list_editable = ("status",)
    search_fields = ("full_name", "phone", "product", "city")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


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
    fields = ("title", "category_title", "style", "unit", "unit_price", "qty", "note", "line_total")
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
