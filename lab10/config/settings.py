import os
from pathlib import Path
from tempfile import gettempdir

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv("SECRET_KEY", "local-development-key")
DEBUG = os.getenv("DEBUG", "0").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [host.strip() for host in os.getenv(
    "ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]"
).split(",") if host.strip()]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "tasks",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DATABASE_PATH", str(BASE_DIR / "db.sqlite3")),
        "OPTIONS": {"timeout": 10, "transaction_mode": "IMMEDIATE"},
        # Separate processes get independent on-disk databases for parallel writer tests.
        "TEST": {"NAME": Path(gettempdir()) / f"weblabs-test-{os.getpid()}.sqlite3"},
    }
}
CSRF_FAILURE_VIEW = "tasks.views.csrf_failure"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

from .edge import configure_edge

configure_edge(globals())

MIDDLEWARE.insert(0, "config.trace.RequestIdMiddleware")
CORS_ALLOW_HEADERS += ["x-request-id"]
CORS_EXPOSE_HEADERS = ["X-Request-ID", "Location"]
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request": {"()": "config.trace.RequestFilter"}},
    "formatters": {"line": {"format": "{levelname} [{request_id}] {name} {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["request"], "formatter": "line"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {"django": {"handlers": ["console"], "level": "INFO", "propagate": False}},
}

INSTALLED_APPS.append("reports")
CORS_ALLOW_HEADERS += ["idempotency-key"]
QUEUE_URL = os.getenv("QUEUE_URL", "redis://127.0.0.1:6379/1")
REPORT_TTL = 300
CACHES = {"default": {
    "BACKEND": "django.core.cache.backends.redis.RedisCache",
    "LOCATION": os.getenv("CACHE_URL", "redis://127.0.0.1:6379/0"),
    "OPTIONS": {"socket_connect_timeout": 2, "socket_timeout": 2},
}}
