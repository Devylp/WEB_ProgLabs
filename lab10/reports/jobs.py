import logging

from django.conf import settings
from django.db import transaction
from django.db.models import Count
from redis import Redis

from tasks.models import Task
from .models import Report

logger = logging.getLogger(__name__)
QUEUE = "reports:pending"


def broker():
    return Redis.from_url(settings.QUEUE_URL, decode_responses=True, socket_connect_timeout=3,
                          socket_timeout=8)


@transaction.atomic
def build_report(report_id):
    report = Report.objects.filter(pk=report_id, result__isnull=True).first()
    if report is None:
        return
    counts = Task.objects.filter(owner_id=report.owner_id).order_by().values("priority").annotate(n=Count("pk"))
    totals = {str(priority): 0 for priority in range(1, 6)}
    for row in counts:
        totals[str(row["priority"])] = row["n"]
    Report.objects.filter(pk=report.pk, result__isnull=True).update(result=totals)
    logger.info("Готов отчёт %s", report.pk)
