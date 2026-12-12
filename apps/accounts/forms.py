from django import forms

from .utils import is_mobile, normalize_phone

_PHONE_WIDGET = forms.TextInput(
    attrs={
        "placeholder": "0912 123 4567",
        "inputmode": "tel",
        "autocomplete": "tel",
        "maxlength": "16",
        "data-phone": "",
    }
)

PHONE_ERROR = "شماره موبایل معتبر نیست. مثال: ۰۹۱۲۱۲۳۴۵۶۷"


def _clean_phone(value: str) -> str:
    phone = normalize_phone(value)
    if not is_mobile(phone):
        raise forms.ValidationError(PHONE_ERROR)
    return phone


class LoginForm(forms.Form):
    phone = forms.CharField(widget=_PHONE_WIDGET, error_messages={"required": "شماره موبایل را وارد کنید."})
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"placeholder": "رمز عبور", "autocomplete": "current-password"}),
        error_messages={"required": "رمز عبور را وارد کنید."},
    )

    def clean_phone(self):
        return _clean_phone(self.cleaned_data["phone"])


class LoginOTPForm(forms.Form):
    phone = forms.CharField(widget=_PHONE_WIDGET, error_messages={"required": "شماره موبایل را وارد کنید."})

    def clean_phone(self):
        return _clean_phone(self.cleaned_data["phone"])


class RegisterForm(forms.Form):
    phone = forms.CharField(widget=_PHONE_WIDGET, error_messages={"required": "شماره موبایل را وارد کنید."})
    password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(
            attrs={"placeholder": "حداقل ۸ کاراکتر", "autocomplete": "new-password"}
        ),
        error_messages={
            "required": "رمز عبور را وارد کنید.",
            "min_length": "رمز عبور باید حداقل ۸ کاراکتر باشد.",
        },
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": "تکرار رمز عبور", "autocomplete": "new-password"}
        ),
        error_messages={"required": "تکرار رمز عبور را وارد کنید."},
    )
    terms = forms.BooleanField(
        required=True,
        error_messages={"required": "برای ثبت‌نام باید قوانین را بپذیرید."},
    )

    def clean_phone(self):
        return _clean_phone(self.cleaned_data["phone"])

    def clean(self):
        cleaned = super().clean()
        password, password2 = cleaned.get("password"), cleaned.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "رمز عبور و تکرار آن یکسان نیست.")
        return cleaned


class ProfileForm(forms.Form):
    full_name = forms.CharField(
        max_length=120,
        label="نام و نام خانوادگی",
        widget=forms.TextInput(
            attrs={"placeholder": "نام و نام خانوادگی شما", "autocomplete": "name"}
        ),
        error_messages={"required": "نام خود را وارد کنید."},
    )
    email = forms.EmailField(
        required=False,
        label="ایمیل",
        widget=forms.EmailInput(
            attrs={"placeholder": "you@example.com", "autocomplete": "email", "dir": "ltr"}
        ),
        error_messages={"invalid": "ایمیل معتبر نیست."},
    )

    def clean_full_name(self):
        name = (self.cleaned_data["full_name"] or "").strip()
        if len(name) < 3:
            raise forms.ValidationError("نام باید حداقل ۳ کاراکتر باشد.")
        return name


class VerifyForm(forms.Form):
    code = forms.CharField(
        min_length=6,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                "placeholder": "------",
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
                "dir": "ltr",
                "class": "otp-input",
                "maxlength": "6",
            }
        ),
        error_messages={
            "required": "کد تایید را وارد کنید.",
            "min_length": "کد باید ۶ رقم باشد.",
            "max_length": "کد باید ۶ رقم باشد.",
        },
    )

    def clean_code(self):
        code = self.cleaned_data["code"].translate(
            str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
        )
        code = code.replace(" ", "")
        if not (code.isdigit() and len(code) == 6):
            raise forms.ValidationError("کد باید ۶ رقم باشد.")
        return code
