import json
import logging
from functools import wraps

from django.conf import settings
from django.http import FileResponse, HttpResponse, JsonResponse
from django.urls import reverse

from . import dependencies
from .errors import ApiError

logger = logging.getLogger(__name__)


def error_response(status, code, message, fields=None):
    return JsonResponse({"error": {"code": code, "message": message, "fields": fields or {}}}, status=status)


def endpoint(methods):
    def decorate(handler):
        @wraps(handler)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                response = error_response(405, "method_not_allowed", "Метод не поддерживается.")
                response["Allow"] = ", ".join(methods)
                return response
            try:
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
    }


@endpoint(["GET"])
def index(request):
    return JsonResponse({"service": "tasks", "tasks": "/api/tasks/", "schema": "/openapi.json"})


@endpoint(["GET"])
def openapi(request):
    return FileResponse((settings.BASE_DIR / "openapi.json").open("rb"), content_type="application/json")


@endpoint(["GET", "POST"])
def collection(request):
    service = dependencies.get_service()
    if request.method == "GET":
        tasks = service.list()
        return JsonResponse([serialize(task) for task in tasks], safe=False)
    task = service.create(read_object(request))
    response = JsonResponse(serialize(task), status=201)
    response["Location"] = reverse("task", args=[task.pk])
    return response


@endpoint(["GET", "PUT", "DELETE"])
def detail(request, pk):
    service = dependencies.get_service()
    if request.method == "GET":
        return JsonResponse(serialize(service.get(pk)))
    if request.method == "PUT":
        return JsonResponse(serialize(service.update(pk, read_object(request))))
    service.delete(pk)
    return HttpResponse(status=204)


def bad_request(request, exception):
    return error_response(400, "bad_request", "Некорректный запрос.")


def not_found(request, exception):
    return error_response(404, "not_found", "Ресурс не найден.")


def server_error(request):
    return error_response(500, "internal_error", "Внутренняя ошибка сервера.")
