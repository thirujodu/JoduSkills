import os

os.environ.setdefault("DEBUG", "True")
os.environ.setdefault("SECRET_KEY", "isolated-cms-browser-test-only")

from .settings import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ["CMS_QA_SQLITE_PATH"],
    }
}
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
CORS_ALLOWED_ORIGINS = ["http://127.0.0.1:5174", "http://localhost:5174"]
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
MEDIA_ROOT = os.environ["CMS_QA_MEDIA_ROOT"]
