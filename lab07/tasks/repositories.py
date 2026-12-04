from django.db import IntegrityError, transaction
from django.db.models import F

from .errors import ApiError, duplicate_title, missing_task
from .models import Task


class TaskRepository:
    def queryset(self, owner):
        return Task.objects.filter(owner=owner).select_related("owner")

    def list(self, owner, priority=None):
        rows = self.queryset(owner)
        if priority is not None:
            rows = rows.filter(priority=priority)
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

    def update(self, pk, values, owner, version):
        rows = self.queryset(owner)
        try:
            with transaction.atomic():
                changed = rows.filter(pk=pk, version=version).update(
                    **values, version=F("version") + 1
                )
                if not changed:
                    self.get(pk, owner)
                    raise ApiError(409, "version_conflict", "Задача уже изменена. Обновите данные.")
                return self.get(pk, owner)
        except IntegrityError:
            if rows.exclude(pk=pk).filter(title=values["title"]).exists():
                raise duplicate_title()
            raise

    def delete(self, pk, owner):
        deleted, _ = self.queryset(owner).filter(pk=pk).delete()
        if not deleted:
            raise missing_task()
