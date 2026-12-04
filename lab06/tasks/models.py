from django.conf import settings
from django.db import models


class Task(models.Model):
    title = models.CharField(max_length=120)
    priority = models.PositiveSmallIntegerField()
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(priority__gte=1, priority__lte=5),
                name="task_priority_in_range",
            ),
            models.UniqueConstraint(fields=["owner", "title"], name="task_owner_title"),
        ]
