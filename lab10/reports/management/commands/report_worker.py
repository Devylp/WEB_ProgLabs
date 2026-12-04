import logging
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections
from redis.exceptions import RedisError

from reports.jobs import QUEUE, broker, build_report
from reports.models import Report

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Обрабатывает очередь отчётов. --once обрабатывает максимум один отчёт."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, *args, **options):
        queue = broker()
        while True:
            close_old_connections()
            try:
                item = queue.blpop(QUEUE, timeout=1)
            except RedisError:
                logger.warning("Соединение с очередью недоступно")
                item = None
                time.sleep(1)
            if item:
                build_report(item[1])
            else:
                # Подбирает запись, если процесс остановился между BLPOP и фиксацией результата.
                pending = Report.objects.filter(result__isnull=True).order_by("created_at").first()
                if pending:
                    build_report(pending.pk)
            if options["once"]:
                return
