import re

from django import forms

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_MOBILE = re.compile(r"^09\d{9}$")
_LANDLINE = re.compile(r"^0\d{10}$")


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
        raw = self.cleaned_data["phone"].translate(_DIGITS)
        phone = re.sub(r"[\s\-()]", "", raw)
        if phone.startswith("+98"):
            phone = "0" + phone[3:]
        elif phone.startswith("0098"):
            phone = "0" + phone[4:]
        elif phone.startswith("98") and len(phone) == 12:
            phone = "0" + phone[2:]
        if not (_MOBILE.match(phone) or _LANDLINE.match(phone)):
            raise forms.ValidationError("شماره تماس معتبر نیست (مثال: ۰۹۱۲۱۲۳۴۵۶۷).")
        return phone

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("spam")
        return ""
