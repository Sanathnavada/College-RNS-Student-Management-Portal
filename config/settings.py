"""Local defaults and environment-driven hosting; no database work at import."""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
VAR_DIR = BASE_DIR / "var"
ON_RENDER = os.environ.get("RENDER", "").lower() == "true"
HOSTED = ON_RENDER or os.environ.get("RNS_ENV", "").lower() == "production"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
explicit_database = os.environ.get("RNS_DEMO_DATABASE", "").strip()
SECRET_KEY = os.environ.get("RNS_SECRET_KEY") or os.environ.get("SECRET_KEY")
if HOSTED and not SECRET_KEY:
    raise ImproperlyConfigured(
        "Set SECRET_KEY or RNS_SECRET_KEY in the deployment environment before starting."
    )
SECRET_KEY = SECRET_KEY or "rnsit-local-demo-key-not-for-production"
DEBUG = not HOSTED
DEMO_MODE = not HOSTED and (not DATABASE_URL or bool(explicit_database))
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
ALLOWED_HOSTS += [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")
    if host.strip()
]
render_hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if render_hostname:
    ALLOWED_HOSTS.append(render_hostname)
CSRF_TRUSTED_ORIGINS = [f"https://{render_hostname}"] if render_hostname else []
if HOSTED:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "portal.apps.PortalConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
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
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
# Prefer the migrated default, but never abandon an existing legacy database silently.
legacy_database = BASE_DIR / "db.local.sqlite3"
default_database = VAR_DIR / "db.local.sqlite3"
if not default_database.exists() and legacy_database.exists():
    default_database = legacy_database
if explicit_database:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path(explicit_database).expanduser(),
        }
    }
elif DATABASE_URL:
    DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
    if DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql":
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = "-pooler." in DATABASES[
            "default"
        ].get("HOST", "")
    if DATABASES["default"]["ENGINE"] == "django.db.backends.mysql":
        import pymysql

        pymysql.install_as_MySQLdb()
elif HOSTED:
    raise ImproperlyConfigured(
        "Set DATABASE_URL for hosting; startup will not create a local demo database."
    )
else:
    DATABASES = {
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": default_database}
    }
AUTH_USER_MODEL = "student_management_app.CustomUser"
AUTHENTICATION_BACKENDS = ["portal.backends.EmailBackend"]
LOGIN_URL = "show_login"
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = Path(os.environ.get("RNS_STATIC_ROOT", str(VAR_DIR / "static")))
# This small application can serve its namespaced assets with Render's existing
# pip-only build command; collectstatic remains optional for compressed copies.
WHITENOISE_USE_FINDERS = True
STATICFILES_STORAGE = "whitenoise.storage.CompressedStaticFilesStorage"
MEDIA_URL = "/media/"
MEDIA_ROOT = VAR_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CIE_SCORE_MAX = 50
FINAL_SCORE_MAX = 100

# Keep server exceptions in the hosting logs when debug pages are disabled.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        }
    },
}
