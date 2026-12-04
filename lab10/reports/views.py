import logging
from uuid import UUID

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.urls import reverse
from redis.exceptions import RedisError

from tasks.errors import ApiError
from tasks.views import endpoint
from .jobs import QUEUE, broker
from .models import Report

logger = logging.getLogger(__name__)


def document(report):
    return {"id": str(report.pk), "status": "pending" if report.result is None else "ready",
            "counts": report.result}


@endpoint(["POST"])
def submit(request):
    try:
        key = UUID(request.headers.get("Idempotency-Key", ""))
    except ValueError:
        raise ApiError(400, "invalid_key", "В заголовке Idempotency-Key нужен UUID.")
    report, _ = Report.objects.get_or_create(owner=request.user, request_key=key)
    if report.result is None:
        try:
            broker().rpush(QUEUE, str(report.pk))
        except RedisError:
            logger.warning("Очередь недоступна, отчёт %s ожидает обработки в БД", report.pk)
    response = JsonResponse(document(report), status=202 if report.result is None else 200)
    response["Location"] = reverse("report", args=[report.pk])
    return response


@endpoint(["GET"])
def detail(request, report_id):
    key = f"report:{request.user.pk}:{report_id}"
    try:
        data = cache.get(key)
    except RedisError:
        logger.warning("Не удалось прочитать отчёт из кэша")
        data = None
    if data is None:
        try:
            report = Report.objects.get(pk=report_id, owner=request.user)
        except Report.DoesNotExist:
            raise ApiError(404, "not_found", "Отчёт не найден.")
        data = document(report)
        if report.result is not None:
            try:
                cache.set(key, data, settings.REPORT_TTL)
            except RedisError:
                logger.warning("Не удалось сохранить отчёт в кэше")
    return JsonResponse(data)
