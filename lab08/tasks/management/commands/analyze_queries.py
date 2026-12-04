from time import perf_counter

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tasks.models import Task
from tasks.repositories import TaskRepository


class Command(BaseCommand):
    help = "Сравнивает загрузку владельцев и показывает план запроса по приоритету."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--priority", type=int, choices=range(1, 6), default=3)
        parser.add_argument("--limit", type=int, default=50)

    def handle(self, *args, **options):
        try:
            owner = get_user_model().objects.get(username=options["username"])
        except get_user_model().DoesNotExist:
            raise CommandError("Пользователь не найден.")
        limit = options["limit"]
        if not 1 <= limit <= 1000:
            raise CommandError("Параметр limit должен быть от 1 до 1000.")
        priority = options["priority"]
        baseline = Task.objects.filter(owner_id=owner.pk, priority=priority).order_by("id")[:limit]
        joined = TaskRepository().list(owner, priority)[:limit]
        for label, rows in [("Без JOIN", baseline), ("С JOIN", joined)]:
            start = perf_counter()
            with CaptureQueriesContext(connection) as captured:
                result = [task.owner.username for task in rows]
            elapsed = (perf_counter() - start) * 1000
            self.stdout.write(f"{label}: строк {len(result)}, запросов {len(captured)}, {elapsed:.2f} мс")
        self.stdout.write(joined.explain())
