"""
Django settings for the Takhefaz project.

Single settings module on purpose: configuration stays in one place.
Environment-specific values are read from environment variables (see .env.example).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Load a local .env file when python-dotenv is installed. Variables already set
# in the server environment win over the file (override=False).
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

# --- Core -------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "dev-only-insecure-key-change-me-before-production",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

# Set this for every https origin that posts forms (production domain, tunnel, preview).
CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()
]

# Public site identity (used by templates and SEO tags)
SITE_NAME = "تک‌حفاظ"
SITE_NAME_EN = "Takhefaz"
SITE_URL = os.environ.get("SITE_URL", "http://127.0.0.1:8000")

# Store contact info shown in the consultation section (replace with real values via env).
# *_DISPLAY is what people see; *_HREF-ready values are plain digits / usernames.
CONTACT = {
    "phone": os.environ.get("CONTACT_PHONE", "09399009191"),
    "phone_display": os.environ.get("CONTACT_PHONE_DISPLAY", "09399009191"),
    "mobile": os.environ.get("CONTACT_MOBILE", "09399009191"),
    "mobile_display": os.environ.get("CONTACT_MOBILE_DISPLAY", "09399009191"),
    "whatsapp": os.environ.get("CONTACT_WHATSAPP", "989399009191"),
    "telegram": os.environ.get("CONTACT_TELEGRAM", "takhefaz"),
    "instagram": os.environ.get("CONTACT_INSTAGRAM", "takhefaz"),
    "email": os.environ.get("CONTACT_EMAIL", "info@takhefaz.com"),
    "hours": os.environ.get(
        "CONTACT_HOURS", "شنبه تا چهارشنبه: ساعت 8 الی 20، پنج‌شنبه‌ها: 8 الی 17"
    ),
    "address": os.environ.get(
        "CONTACT_ADDRESS", "سه راه آدران، شهرک صنعتی قلعه میر، خیابان رینگ کار"
    ),
    "factory_address": os.environ.get(
        "CONTACT_FACTORY_ADDRESS", "سه راه آدران، شهرک صنعتی قلعه میر، خیابان رینگ کار"
    ),
    "contact_email": os.environ.get("CONTACT_FORM_EMAIL", "adjob@takhefaz.ir"),
}

# Support tickets: attachment limit and the SMS hook (on by default, prints in the log).
SUPPORT_MAX_ATTACHMENT_MB = int(os.environ.get("SUPPORT_MAX_ATTACHMENT_MB", "5"))
SUPPORT_SMS_ENABLED = os.environ.get("SUPPORT_SMS_ENABLED", "1") == "1"

# Online payments. "test" shows the built-in test gateway; "zarinpal" calls the real API.
PAYMENT_GATEWAY = os.environ.get("PAYMENT_GATEWAY", "test").strip().lower()
ZARINPAL_MERCHANT_ID = os.environ.get("ZARINPAL_MERCHANT_ID", "")
ZARINPAL_SANDBOX = os.environ.get("ZARINPAL_SANDBOX", "0") == "1"

# URL of the catalog PDF (e.g. "/static/files/takhefaz-catalog.pdf"). Empty = the button asks for a catalog via the form.
CATALOG_URL = os.environ.get("CATALOG_URL", "")

# Trust badges: paste the HTML snippet issued by the licensing body (trusted, set by the site owner only).
LICENSES = {
    "enamad_html": os.environ.get("LICENSE_ENAMAD_HTML", ""),
    "samandehi_html": os.environ.get("LICENSE_SAMANDEHI_HTML", ""),
}

# --- Applications -----------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    # Third party (REST API in apps/core/api.py and apps/accounts/api.py)
    "rest_framework",
    "rest_framework.authtoken",
    # Local apps
    "apps.core",
    "apps.accounts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.site",
                "apps.accounts.context_processors.account",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --- Database ---------------------------------------------------------------
# Production uses the old WordPress database (MariaDB/MySQL). The wp_* tables
# live there untouched next to the new Django tables. SQLite stays the fallback
# for local work and tests.
DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite3").strip().lower()
if DB_ENGINE in ("mysql", "mariadb"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ.get("DB_NAME", "takhefaz_new"),
            "USER": os.environ.get("DB_USER", "root"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "3306"),
            "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }
else:
    _sqlite_name = os.environ.get("DB_NAME", "").strip() or "db.sqlite3"
    _sqlite_path = Path(_sqlite_name) if os.path.isabs(_sqlite_name) else BASE_DIR / _sqlite_name
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": _sqlite_path,
        }
    }

# Old WordPress tables (read/write bridge in apps/core/wordpress.py).
WORDPRESS_TABLE_PREFIX = os.environ.get("WORDPRESS_TABLE_PREFIX", "wp_")
# Base URL for pictures whose files stay on the old site under /wp-content/uploads/.
LEGACY_MEDIA_URL = os.environ.get("LEGACY_MEDIA_URL", "https://takhefaz.com").rstrip("/")

# --- Auth -------------------------------------------------------------------
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/dashboard/"

# One-time codes (SMS login / registration)
OTP_TTL_SECONDS = int(os.environ.get("OTP_TTL_SECONDS", "120"))
OTP_RESEND_SECONDS = int(os.environ.get("OTP_RESEND_SECONDS", "60"))
OTP_MAX_ATTEMPTS = int(os.environ.get("OTP_MAX_ATTEMPTS", "5"))

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Internationalization ---------------------------------------------------
LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

# --- Static & media ---------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Django REST framework --------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.FormParser",
        "rest_framework.parsers.MultiPartParser",
    ],
    # Token keys are issued by /api/v1/auth/verify/ and sent as: Authorization: Token <key>
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.ApiTokenAuthentication"],
}
