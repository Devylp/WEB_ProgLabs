import json
import logging
from functools import wraps

from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_safe

from .models import Task

logger = logging.getLogger(__name__)


@require_safe
def home(request):
    return JsonResponse({"service": "Task API", "method": request.method, "path": request.path})


class ApiError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.fields = fields or {}


def error_response(request, error):
    logger.warning("%s %s status=%d code=%s", request.method, request.path, error.status, error.code)
    return JsonResponse(
        {"error": {"code": error.code, "message": str(error), "fields": error.fields}},
        status=error.status,
    )


def endpoint(*methods):
    def decorate(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.method not in methods:
                error = ApiError(405, "method_not_allowed", "Метод не поддерживается.")
                response = error_response(request, error)
                response["Allow"] = ", ".join(methods)
                return response
            try:
                return view(request, *args, **kwargs)
            except ApiError as error:
                return error_response(request, error)
        return wrapper
    return decorate


def bad_request(request, exception):
    return error_response(request, ApiError(400, "bad_request", "Некорректный запрос."))


def not_found(request, exception):
    return error_response(request, ApiError(404, "not_found", "Маршрут не найден."))


def server_error(request):
    logger.exception("%s %s status=500", request.method, request.path)
    return JsonResponse(
        {"error": {"code": "internal_error", "message": "Внутренняя ошибка сервера.", "fields": {}}},
        status=500,
    )


def serialize(task):
    return {"id": task.pk, "title": task.title, "priority": task.priority}


def read_task(request):
    if request.content_type != "application/json":
        raise ApiError(415, "unsupported_media_type", "Укажите Content-Type: application/json.")
    try:
        body = json.loads(request.body.decode("utf-8"))
    except (ValueError, RecursionError):
        raise ApiError(400, "invalid_json", "Тело запроса должно содержать JSON в UTF-8.")
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_body", "Требуется объект JSON.")

    errors = {}
    if body.keys() - {"title", "priority"}:
        errors["body"] = "Разрешены только поля title и priority."
    title = body.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
        errors["title"] = "Введите строку длиной от 1 до 120 символов."
    elif any(0xD800 <= ord(char) <= 0xDFFF for char in title):
        errors["title"] = "Название содержит недопустимый символ Unicode."
    priority = body.get("priority")
    if type(priority) is not int or not 1 <= priority <= 5:
        errors["priority"] = "Введите целое число от 1 до 5."
    if errors:
        raise ApiError(400, "validation_error", "Проверьте поля задачи.", errors)
    return {"title": title.strip(), "priority": priority}


def save_task(task, data):
    task.title, task.priority = data["title"], data["priority"]
    try:
        with transaction.atomic():
            task.save()
    except IntegrityError:
        if Task.objects.filter(title=data["title"]).exclude(pk=task.pk).exists():
            raise ApiError(409, "duplicate_title", "Задача с таким названием уже существует.")
        raise


@endpoint("GET", "POST")
def collection(request):
    if request.method == "GET":
        return JsonResponse(list(Task.objects.order_by("pk").values("id", "title", "priority")), safe=False)
    task = Task()
    save_task(task, read_task(request))
    response = JsonResponse(serialize(task), status=201)
    response["Location"] = reverse("task-detail", args=[task.pk])
    return response


@endpoint("GET", "PUT", "DELETE")
def item(request, task_id):
    task = Task.objects.filter(pk=task_id).first()
    if task is None:
        raise ApiError(404, "not_found", "Задача не найдена.")
    if request.method == "DELETE":
        task.delete()
        return HttpResponse(status=204)
    if request.method == "PUT":
        save_task(task, read_task(request))
    return JsonResponse(serialize(task))
