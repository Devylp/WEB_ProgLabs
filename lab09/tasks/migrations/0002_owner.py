from django.conf import settings
from django.db import migrations, models


def preserve_existing_tasks(apps, schema_editor):
    Task = apps.get_model("tasks", "Task")
    User = apps.get_model("auth", "User")
    alias = schema_editor.connection.alias
    tasks = Task.objects.using(alias).filter(owner__isnull=True)
    if tasks.exists():
        username = "archived-tasks"
        while User.objects.using(alias).filter(username=username).exists():
            username += "_"
        owner = User.objects.using(alias).create(username=username, password="!", is_active=False)
        tasks.update(owner_id=owner.pk)


class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(
            model_name="task", name="owner",
            field=models.ForeignKey(null=True, on_delete=models.CASCADE, to=settings.AUTH_USER_MODEL),
        ),
        migrations.RunPython(preserve_existing_tasks, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="task", name="owner",
            field=models.ForeignKey(on_delete=models.CASCADE, to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name="task", name="title", field=models.CharField(max_length=120),
        ),
        migrations.AddConstraint(
            model_name="task",
            constraint=models.UniqueConstraint(fields=["owner", "title"], name="task_owner_title"),
        ),
    ]
