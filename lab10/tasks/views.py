import json
import logging
from functools import wraps

from django.conf import settings
from django.http import FileResponse, HttpResponse, JsonResponse
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.middleware.csrf import get_token

from . import dependencies
from .errors import ApiError

logger = logging.getLogger(__name__)


def error_response(status, code, message, fields=None):
    return JsonResponse({"error": {"code": code, "message": message, "fields": fields or {}}}, status=status)


def endpoint(methods, *, public=False):
    def decorate(handler):
        @wraps(handler)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                response = error_response(405, "method_not_allowed", "Метод не поддерживается.")
                response["Allow"] = ", ".join(methods)
                return response
            try:
                if not public and not request.user.is_authenticated:
                    raise ApiError(401, "unauthorized", "Требуется вход в систему.")
                return handler(request, *args, **kwargs)
            except ApiError as exc:
                logger.warning("API %s %s %s %s", request.method, request.path, exc.status, exc.code)
                return error_response(exc.status, exc.code, str(exc), exc.fields)
        return wrapper
    return decorate


def read_object(request):
    if request.content_type != "application/json":
        raise ApiError(415, "unsupported_media_type", "Ожидается Content-Type: application/json.")
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (ValueError, RecursionError):
        raise ApiError(400, "invalid_json", "Некорректный JSON.")
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_body", "Тело запроса должно быть объектом JSON.")
    return data


def serialize(task):
    return {
        "id": task.pk, "title": task.title, "priority": task.priority,
        "owner": task.owner.username,
        "version": task.version,
    }


@endpoint(["GET"], public=True)
def index(request):
    return JsonResponse({"service": "tasks", "tasks": "/api/tasks/", "schema": "/openapi.json"})


@endpoint(["GET"], public=True)
def openapi(request):
    return FileResponse((settings.BASE_DIR / "openapi.json").open("rb"), content_type="application/json")


@endpoint(["GET", "POST"])
def collection(request):
    service = dependencies.get_service()
    if request.method == "GET":
        tasks = service.list(request.user, request.GET.get("priority"))
        return JsonResponse([serialize(task) for task in tasks], safe=False)
    task = service.create(read_object(request), request.user)
    response = JsonResponse(serialize(task), status=201)
    response["Location"] = reverse("task", args=[task.pk])
    return response


@endpoint(["GET", "PUT", "DELETE"])
def detail(request, pk):
    service = dependencies.get_service()
    if request.method == "GET":
        return JsonResponse(serialize(service.get(pk, request.user)))
    if request.method == "PUT":
        return JsonResponse(serialize(service.update(pk, read_object(request), request.user)))
    service.delete(pk, request.user)
    return HttpResponse(status=204)


def bad_request(request, exception):
    return error_response(400, "bad_request", "Некорректный запрос.")


def not_found(request, exception):
    return error_response(404, "not_found", "Ресурс не найден.")


def server_error(request):
    return error_response(500, "internal_error", "Внутренняя ошибка сервера.")


def csrf_failure(request, reason=""):
    return error_response(403, "csrf_failed", "Получите CSRF-токен и передайте его в X-CSRFToken.")


def profile_data(user):
    return {"id": user.pk, "username": user.username, "email": user.email}


@endpoint(["GET"], public=True)
def csrf_token(request):
    return JsonResponse({"csrfToken": get_token(request)})


@endpoint(["POST"], public=True)
def login_view(request):
    data = read_object(request)
    username, password = data.get("username"), data.get("password")
    if set(data) != {"username", "password"} or not isinstance(username, str) or not isinstance(password, str):
        raise ApiError(400, "validation_error", "Требуются строки username и password.")
    user = authenticate(request, username=username, password=password)
    if user is None:
        raise ApiError(401, "invalid_credentials", "Неверное имя пользователя или пароль.")
    login(request, user)
    return JsonResponse(profile_data(user))


@endpoint(["POST"])
def logout_view(request):
    logout(request)
    return HttpResponse(status=204)


@endpoint(["GET", "PUT"])
def profile(request):
    if request.method == "PUT":
        data = read_object(request)
        email = data.get("email")
        if set(data) != {"email"} or not isinstance(email, str) or len(email) > 254:
            raise ApiError(400, "validation_error", "Ожидается поле email.")
        try:
            validate_email(email)
        except ValidationError:
            raise ApiError(400, "validation_error", "Некорректный адрес email.", {"email": "Введите адрес email."})
        request.user.email = email
        request.user.save(update_fields=["email"])
    return JsonResponse(profile_data(request.user))
