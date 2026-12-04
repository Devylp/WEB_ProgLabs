from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tasks", "0002_owner")]
    operations = [
        migrations.AddField(
            model_name="task", name="version", field=models.PositiveIntegerField(default=1),
        ),
        migrations.AddIndex(
            model_name="task",
            index=models.Index(fields=["owner", "priority", "id"], name="task_owner_priority_id"),
        ),
    ]
