from django.db import IntegrityError, transaction

from .errors import duplicate_title, missing_task
from .models import Task


class TaskRepository:
    def queryset(self, owner):
        return Task.objects.filter(owner=owner)

    def list(self, owner):
        rows = self.queryset(owner)
        return rows.order_by("id")

    def get(self, pk, owner):
        try:
            return self.queryset(owner).get(pk=pk)
        except Task.DoesNotExist as exc:
            raise missing_task() from exc

    def create(self, values, owner):
        try:
            with transaction.atomic():
                return Task.objects.create(**values, owner=owner)
        except IntegrityError:
            if self.queryset(owner).filter(title=values["title"]).exists():
                raise duplicate_title()
            raise

    def update(self, pk, values, owner):
        rows = self.queryset(owner)
        try:
            with transaction.atomic():
                if not rows.filter(pk=pk).update(**values):
                    raise missing_task()
                return self.get(pk, owner)
        except IntegrityError:
            if rows.exclude(pk=pk).filter(title=values["title"]).exists():
                raise duplicate_title()
            raise

    def delete(self, pk, owner):
        deleted, _ = self.queryset(owner).filter(pk=pk).delete()
        if not deleted:
            raise missing_task()
