from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from .settings import *


SECRET_KEY = env("SECRET_KEY", default="")
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be set for production.")

DEBUG = False


def is_loopback_host(hostname):
    if hostname.lower() == "localhost":
        return True
    try:
        return ip_address(hostname).is_loopback
    except ValueError:
        return False


PUBLIC_APP_URL = env("PUBLIC_APP_URL", default="")
if not PUBLIC_APP_URL:
    railway_domain = env("RAILWAY_PUBLIC_DOMAIN", default="")
    if railway_domain:
        PUBLIC_APP_URL = f"https://{railway_domain}"

public_url = urlsplit(PUBLIC_APP_URL)
if (
    public_url.scheme != "https"
    or not public_url.hostname
    or public_url.path not in {"", "/"}
    or public_url.username
    or public_url.password
    or public_url.query
    or public_url.fragment
    or is_loopback_host(public_url.hostname)
):
    raise ImproperlyConfigured("PUBLIC_APP_URL must be an HTTPS origin without a path.")

EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=10)
RESEND_API_KEY = env("RESEND_API_KEY", default="")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="JoduSkills <no-reply@joduskills.com>")
PASSWORD_RESET_TIMEOUT = env.int("PASSWORD_RESET_TIMEOUT", default=3600)

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[public_url.hostname])
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or any(is_loopback_host(host) for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set explicit production ALLOWED_HOSTS; wildcards are not allowed.")


def require_https_origins(name, default):
    origins = env.list(name, default=default)
    if not origins:
        raise ImproperlyConfigured(f"{name} must contain at least one HTTPS origin.")
    for origin in origins:
        parsed = urlsplit(origin)
        hostname = parsed.hostname or ""
        if (
            parsed.scheme != "https"
            or not hostname
            or is_loopback_host(hostname)
            or parsed.path not in {"", "/"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise ImproperlyConfigured(f"{name} may contain HTTPS origins only.")
    return origins


CORS_ALLOWED_ORIGINS = require_https_origins("CORS_ALLOWED_ORIGINS", [PUBLIC_APP_URL])
CSRF_TRUSTED_ORIGINS = require_https_origins(
    "CSRF_TRUSTED_ORIGINS",
    CORS_ALLOWED_ORIGINS,
)
CORS_ALLOW_CREDENTIALS = True

database = {
    "NAME": env("MYSQLDATABASE", default=env("DB_NAME", default="")),
    "USER": env("MYSQLUSER", default=env("DB_USER", default="")),
    "PASSWORD": env("MYSQLPASSWORD", default=env("DB_PASSWORD", default="")),
    "HOST": env("MYSQLHOST", default=env("DB_HOST", default="")),
    "PORT": env("MYSQLPORT", default=env("DB_PORT", default="3306")),
}
if any(not value for value in database.values()):
    raise ImproperlyConfigured(
        "Configure MYSQLDATABASE, MYSQLUSER, MYSQLPASSWORD, and MYSQLHOST for production."
    )

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        **database,
        "CONN_MAX_AGE": env.int("DB_CONN_MAX_AGE", default=60),
        "OPTIONS": {
            "charset": "utf8mb4",
            "connect_timeout": 10,
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

MEDIA_ROOT = Path(env("MEDIA_ROOT", default=str(BASE_DIR / "media")))
MEDIA_VOLUME_MOUNT_PATH = env("MEDIA_VOLUME_MOUNT_PATH", default="")
DATABASE_BACKUP_LAST_SUCCESS_AT = env("DATABASE_BACKUP_LAST_SUCCESS_AT", default="")
DATABASE_RESTORE_LAST_TESTED_AT = env("DATABASE_RESTORE_LAST_TESTED_AT", default="")
DATABASE_BACKUP_MAX_AGE_DAYS = env.int("DATABASE_BACKUP_MAX_AGE_DAYS", default=30)
DATABASE_RESTORE_TEST_MAX_AGE_DAYS = env.int(
    "DATABASE_RESTORE_TEST_MAX_AGE_DAYS",
    default=180,
)
if not MEDIA_ROOT.is_absolute():
    raise ImproperlyConfigured("MEDIA_ROOT must be an absolute path on persistent storage.")
MEDIA_URL = "/media/"

STATIC_URL = "/"
STATIC_ROOT = BASE_DIR / "staticfiles"
FRONTEND_BUILD_DIR = BASE_DIR / "frontend-build"
STATICFILES_DIRS = [FRONTEND_BUILD_DIR] if FRONTEND_BUILD_DIR.is_dir() else []
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/?$"]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
SECURE_HSTS_SECONDS = 31_536_000
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

ENABLE_LIVE_PAYMENTS = env.bool("ENABLE_LIVE_PAYMENTS", default=False)
ENABLE_PAID_INTERNSHIP_ENROLLMENT = env.bool(
    "ENABLE_PAID_INTERNSHIP_ENROLLMENT",
    default=False,
)
ENABLE_CERTIFICATE_ISSUANCE = env.bool("ENABLE_CERTIFICATE_ISSUANCE", default=False)
RAZORPAY_TEST_MODE = env.bool("RAZORPAY_TEST_MODE", default=False)
RAZORPAY_TEST_KEY_ID = env("RAZORPAY_TEST_KEY_ID", default="")
RAZORPAY_TEST_KEY_SECRET = env("RAZORPAY_TEST_KEY_SECRET", default="")
RAZORPAY_TEST_WEBHOOK_SECRET = env("RAZORPAY_TEST_WEBHOOK_SECRET", default="")
ENABLE_PUBLIC_REGISTRATION = env.bool("ENABLE_PUBLIC_REGISTRATION", default=False)
REQUIRE_EXPLICIT_SEED_OWNER = True

LOG_LEVEL = env("LOG_LEVEL", default="INFO").upper()
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "console": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "console",
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
}
