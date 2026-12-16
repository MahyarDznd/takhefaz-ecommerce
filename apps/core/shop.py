"""Shop data shared by the cart, checkout and order pages."""

SHIPPING_METHODS = [
    {
        "value": "freight",
        "title": "ارسال با باربری به شهر شما",
        "desc": "بسته‌بندی ایمن و ارسال با باربری به شهر محل تحویل؛ هزینه در همین سفارش حساب می‌شود.",
        "cost": 450_000,
        "icon": "i-truck",
    },
    {
        "value": "pickup",
        "title": "تحویل حضوری از کارگاه",
        "desc": "هماهنگی تلفنی برای مراجعه و تحویل سفارش در کارگاه؛ بدون هزینه ارسال.",
        "cost": 0,
        "icon": "i-store",
    },
]

PROVINCES = [
    "آذربایجان شرقی",
    "آذربایجان غربی",
    "اردبیل",
    "اصفهان",
    "البرز",
    "ایلام",
    "بوشهر",
    "تهران",
    "چهارمحال و بختیاری",
    "خراسان جنوبی",
    "خراسان رضوی",
    "خراسان شمالی",
    "خوزستان",
    "زنجان",
    "سمنان",
    "سیستان و بلوچستان",
    "فارس",
    "قزوین",
    "قم",
    "کردستان",
    "کرمان",
    "کرمانشاه",
    "کهگیلویه و بویراحمد",
    "گلستان",
    "گیلان",
    "لرستان",
    "مازندران",
    "مرکزی",
    "هرمزگان",
    "همدان",
    "یزد",
]


def shipping_methods():
    return SHIPPING_METHODS


def get_shipping(value):
    """The shipping method for a stored value, or None."""
    return next((m for m in SHIPPING_METHODS if m["value"] == value), None)
