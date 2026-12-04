from django.db import IntegrityError, transaction

from .errors import duplicate_title, missing_task
from .models import Task


class TaskRepository:
    def queryset(self):
        return Task.objects.all()

    def list(self):
        rows = self.queryset()
        return rows.order_by("id")

    def get(self, pk):
        try:
            return self.queryset().get(pk=pk)
        except Task.DoesNotExist as exc:
            raise missing_task() from exc

    def create(self, values):
        try:
            with transaction.atomic():
                return Task.objects.create(**values)
        except IntegrityError:
            if self.queryset().filter(title=values["title"]).exists():
                raise duplicate_title()
            raise

    def update(self, pk, values):
        rows = self.queryset()
        try:
            with transaction.atomic():
                if not rows.filter(pk=pk).update(**values):
                    raise missing_task()
                return self.get(pk)
        except IntegrityError:
            if rows.exclude(pk=pk).filter(title=values["title"]).exists():
                raise duplicate_title()
            raise

    def delete(self, pk):
        deleted, _ = self.queryset().filter(pk=pk).delete()
        if not deleted:
            raise missing_task()
