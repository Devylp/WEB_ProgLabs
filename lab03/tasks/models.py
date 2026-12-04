from django.db import models


class Task(models.Model):
    title = models.CharField(max_length=120, unique=True)
    priority = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(priority__gte=1, priority__lte=5),
                name="task_priority_in_range",
            ),
        ]
