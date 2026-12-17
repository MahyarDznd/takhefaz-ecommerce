import re

from django import forms
from django.conf import settings

from .models import SupportTicket
from .shop import PROVINCES, shipping_methods
from .support import category_fields, REQUEST_TYPES

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_MOBILE = re.compile(r"^09\d{9}$")
_LANDLINE = re.compile(r"^0\d{10}$")
_SAFE_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


def _clean_phone(raw: str) -> str:
    phone = re.sub(r"[\s\-()]", "", (raw or "").translate(_DIGITS))
    if phone.startswith("+98"):
        phone = "0" + phone[3:]
    elif phone.startswith("0098"):
        phone = "0" + phone[4:]
    elif phone.startswith("98") and len(phone) == 12:
        phone = "0" + phone[2:]
    return phone


class ConsultationForm(forms.Form):
    full_name = forms.CharField(max_length=120, min_length=3, strip=True,
                                error_messages={"required": "نام و نام خانوادگی را وارد کنید.",
                                                "min_length": "نام را کامل‌تر وارد کنید."})
    phone = forms.CharField(max_length=20, error_messages={"required": "شماره تماس را وارد کنید."})
    product = forms.CharField(max_length=160, strip=True, error_messages={"required": "نام محصول را وارد کنید."})
    city = forms.CharField(max_length=80, strip=True, error_messages={"required": "شهر پروژه را وارد کنید."})
    # Honeypot: real people never fill this in.
    website = forms.CharField(required=False)

    def clean_phone(self):
        phone = _clean_phone(self.cleaned_data["phone"])
        if not (_MOBILE.match(phone) or _LANDLINE.match(phone)):
            raise forms.ValidationError("شماره تماس معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).")
        return phone

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""


class SupportTicketForm(forms.ModelForm):
    """Smart support form. Required fields depend on the chosen request type."""

    website = forms.CharField(required=False)  # honeypot

    class Meta:
        model = SupportTicket
        fields = ["category", "full_name", "phone", "order_number", "product", "description", "attachment"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 5, "maxlength": 2000}),
        }
        error_messages = {
            "category": {"required": "نوع درخواست را انتخاب کنید."},
            "full_name": {"required": "نام و نام خانوادگی را وارد کنید."},
            "phone": {"required": "شماره موبایل را وارد کنید."},
            "description": {"required": "توضیحات درخواست را بنویسید."},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [(c["value"], c["title"]) for c in REQUEST_TYPES]
        self.fields["full_name"].widget.attrs.update({"minlength": 3, "autocomplete": "name", "maxlength": 120})
        self.fields["phone"].widget.attrs.update({"inputmode": "tel", "autocomplete": "tel", "maxlength": 20})
        self.fields["order_number"].widget.attrs.update({"maxlength": 40, "autocomplete": "off"})
        self.fields["product"].widget.attrs.update({"maxlength": 160, "autocomplete": "off"})
        self.fields["attachment"].widget.attrs.update({"accept": ".jpg,.jpeg,.png,.webp,.pdf"})

    def clean_phone(self):
        phone = _clean_phone(self.cleaned_data["phone"])
        if not _MOBILE.match(phone):
            raise forms.ValidationError("شماره موبایل معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).")
        return phone

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""

    def clean_order_number(self):
        return (self.cleaned_data.get("order_number") or "").strip()

    def clean_product(self):
        return (self.cleaned_data.get("product") or "").strip()

    def clean_attachment(self):
        file = self.cleaned_data.get("attachment")
        if not file:
            return file
        limit = int(getattr(settings, "SUPPORT_MAX_ATTACHMENT_MB", 5)) * 1024 * 1024
        if file.size > limit:
            raise forms.ValidationError(
                f"حجم فایل باید کمتر از {getattr(settings, 'SUPPORT_MAX_ATTACHMENT_MB', 5)} مگابایت باشد."
            )
        content_type = (getattr(file, "content_type", "") or "").lower()
        if content_type and content_type not in _SAFE_TYPES:
            raise forms.ValidationError("فقط تصویر (JPG، PNG، WebP) یا فایل PDF قابل ارسال است.")
        return file

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        if not category:
            return cleaned
        fields = category_fields(category)
        if "order" in fields and not cleaned.get("order_number"):
            self.add_error("order_number", "برای پیگیری سفارش، شماره سفارش را وارد کنید.")
        if "product" in fields and not cleaned.get("product"):
            self.add_error("product", "محصول مرتبط را انتخاب کنید.")
        return cleaned


class TicketReplyForm(forms.Form):
    body = forms.CharField(
        max_length=2000, strip=True,
        error_messages={"required": "متن پیام را بنویسید."},
    )


class BlogCommentForm(forms.Form):
    """Reader comment on an article. Comments are saved inactive until approved."""

    name = forms.CharField(
        max_length=150, min_length=2, strip=True,
        error_messages={"required": "نام خود را وارد کنید.", "min_length": "نام را کامل‌تر وارد کنید."},
    )
    email = forms.EmailField(
        max_length=254,
        error_messages={"required": "ایمیل را وارد کنید.", "invalid": "ایمیل معتبر نیست."},
    )
    body = forms.CharField(
        max_length=2000, min_length=5, strip=True,
        widget=forms.Textarea(attrs={"rows": 5, "maxlength": 2000, "placeholder": "دیدگاه خود را بنویسید…"}),
        error_messages={
            "required": "متن دیدگاه را بنویسید.",
            "min_length": "دیدگاه را کامل‌تر بنویسید.",
            "max_length": "دیدگاه حداکثر ۲۰۰۰ کاراکتر است.",
        },
    )
    website = forms.CharField(required=False)  # honeypot

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""


class CheckoutForm(forms.Form):
    """Recipient, address and shipping for a new order."""

    full_name = forms.CharField(
        max_length=120, min_length=3, strip=True,
        error_messages={"required": "نام و نام خانوادگی گیرنده را وارد کنید.",
                        "min_length": "نام گیرنده را کامل‌تر وارد کنید."},
    )
    phone = forms.CharField(
        max_length=20,
        error_messages={"required": "شماره موبایل گیرنده را وارد کنید."},
    )
    province = forms.ChoiceField(
        choices=[("", "استان را انتخاب کنید")] + [(p, p) for p in PROVINCES],
        error_messages={"required": "استان را انتخاب کنید.", "invalid_choice": "استان را از فهرست انتخاب کنید."},
    )
    city = forms.CharField(
        max_length=80, strip=True,
        error_messages={"required": "نام شهر را وارد کنید."},
    )
    address = forms.CharField(
        max_length=400, min_length=10, strip=True,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"required": "نشانی کامل را بنویسید.",
                        "min_length": "نشانی را کامل‌تر وارد کنید."},
    )
    postal_code = forms.CharField(max_length=12, required=False)
    shipping = forms.ChoiceField(
        error_messages={"required": "روش ارسال را انتخاب کنید.",
                        "invalid_choice": "روش ارسال را از گزینه‌ها انتخاب کنید."},
    )
    note = forms.CharField(
        max_length=500, required=False, strip=True,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    website = forms.CharField(required=False)  # honeypot

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        methods = shipping_methods()
        self.fields["shipping"].choices = [(m["value"], m["title"]) for m in methods]
        self.fields["shipping"].initial = methods[0]["value"]

    def clean_phone(self):
        phone = _clean_phone(self.cleaned_data["phone"])
        if not _MOBILE.match(phone):
            raise forms.ValidationError("شماره موبایل معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).")
        return phone

    def clean_postal_code(self):
        code = (self.cleaned_data.get("postal_code") or "").translate(_DIGITS)
        code = re.sub(r"[\s\-]", "", code)
        if code and not re.fullmatch(r"\d{10}", code):
            raise forms.ValidationError("کد پستی باید ۱۰ رقم باشد.")
        return code

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""
