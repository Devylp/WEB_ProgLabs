"""CORS, static assets and HTTPS settings shared by the lab 8 entry points."""

import os
from pathlib import Path


def origins(variable):
    return [value.strip() for value in os.getenv(variable, "").split(",") if value.strip()]


def configure_edge(settings):
    apps = list(settings["INSTALLED_APPS"])
    if "django.contrib.staticfiles" not in apps:
        apps.append("django.contrib.staticfiles")
    settings["INSTALLED_APPS"] = [*apps, "corsheaders"]
    settings["MIDDLEWARE"] = [
        "corsheaders.middleware.CorsMiddleware",
        *settings["MIDDLEWARE"],
    ]
    settings["CORS_ALLOWED_ORIGINS"] = origins("CORS_ALLOWED_ORIGINS")
    settings["CORS_ALLOW_CREDENTIALS"] = True
    settings["CORS_URLS_REGEX"] = r"^/api/"
    settings["CORS_ALLOW_METHODS"] = ["GET", "HEAD", "OPTIONS", "POST", "PUT", "DELETE"]
    settings["CORS_ALLOW_HEADERS"] = ["accept", "content-type", "x-csrftoken"]
    settings["CSRF_TRUSTED_ORIGINS"] = origins("CSRF_TRUSTED_ORIGINS")
    settings["STATIC_URL"] = "/static/"
    settings["STATIC_ROOT"] = Path(os.getenv("STATIC_ROOT", settings["BASE_DIR"] / "staticfiles"))

    if os.getenv("BEHIND_HTTPS_PROXY") == "1":
        settings["SECURE_PROXY_SSL_HEADER"] = ("HTTP_X_FORWARDED_PROTO", "https")
        settings["SECURE_SSL_REDIRECT"] = True
        settings["SESSION_COOKIE_SECURE"] = True
        settings["CSRF_COOKIE_SECURE"] = True
        settings["SESSION_COOKIE_HTTPONLY"] = True
        settings["SESSION_COOKIE_SAMESITE"] = "Lax"
        settings["CSRF_COOKIE_SAMESITE"] = "Lax"
        if not os.getenv("SECRET_KEY") and os.getenv("SECRET_KEY_FILE"):
            settings["SECRET_KEY"] = Path(os.environ["SECRET_KEY_FILE"]).read_text().strip()
