import json

from django.http import HttpResponse, JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_safe

from .models import Task


@require_safe
def home(request):
    return JsonResponse({"service": "Task API", "method": request.method, "path": request.path})


def serialize(task):
    return {"id": task.pk, "title": task.title, "priority": task.priority}


def read_task(request):
    if request.content_type != "application/json":
        return None, JsonResponse({"error": "Укажите Content-Type: application/json."}, status=415)
    try:
        body = json.loads(request.body.decode("utf-8"))
    except (ValueError, RecursionError):
        body = None
    if not isinstance(body, dict) or set(body) != {"title", "priority"}:
        return None, JsonResponse({"error": "Ожидается объект с полями title и priority."}, status=400)
    title, priority = body["title"], body["priority"]
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 120:
        return None, JsonResponse({"error": "Длина названия должна быть от 1 до 120 символов."}, status=400)
    if any(0xD800 <= ord(char) <= 0xDFFF for char in title):
        return None, JsonResponse({"error": "Название содержит недопустимый символ Unicode."}, status=400)
    if type(priority) is not int or not 1 <= priority <= 5:
        return None, JsonResponse({"error": "Приоритет должен быть целым числом от 1 до 5."}, status=400)
    return {"title": title.strip(), "priority": priority}, None


@require_http_methods(["GET", "POST"])
def collection(request):
    if request.method == "GET":
        return JsonResponse(list(Task.objects.order_by("pk").values("id", "title", "priority")), safe=False)
    data, error = read_task(request)
    if error is not None:
        return error
    task = Task.objects.create(**data)
    response = JsonResponse(serialize(task), status=201)
    response["Location"] = reverse("task-detail", args=[task.pk])
    return response


@require_http_methods(["GET", "PUT", "DELETE"])
def item(request, task_id):
    task = Task.objects.filter(pk=task_id).first()
    if task is None:
        return JsonResponse({"error": "Задача не найдена."}, status=404)
    if request.method == "DELETE":
        task.delete()
        return HttpResponse(status=204)
    if request.method == "PUT":
        data, error = read_task(request)
        if error is not None:
            return error
        task.title, task.priority = data["title"], data["priority"]
        task.save(update_fields=["title", "priority"])
    return JsonResponse(serialize(task))
