from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TestCase, TransactionTestCase

from tasks.dependencies import get_service
from tasks.errors import ApiError
from tasks.models import Task
from tasks.repositories import TaskRepository
from tasks.views import serialize


class ConcurrentWritesTests(TransactionTestCase):
    def test_only_one_writer_can_commit_the_same_version(self):
        owner = get_user_model().objects.create_user("editor")
        task = Task.objects.create(owner=owner, title="Первая версия", priority=3)
        ready = Barrier(2)

        def write(title):
            close_old_connections()
            try:
                user = get_user_model().objects.get(pk=owner.pk)
                observed = Task.objects.get(pk=task.pk).version
                ready.wait(timeout=10)
                get_service().update(task.pk, {"title": title, "priority": 2, "version": observed}, user)
                return 200, title
            except ApiError as exc:
                return exc.status, title
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = sorted(pool.map(write, ["Изменение A", "Изменение B"]))
        self.assertEqual([status for status, _ in outcomes], [200, 409])
        task.refresh_from_db()
        self.assertEqual(task.title, outcomes[0][1])
        self.assertEqual(task.version, 2)


class QueryTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("analyst")
        self.tasks = Task.objects.bulk_create([
            Task(owner=self.owner, title=f"Задача {i}", priority=1 + i % 2) for i in range(8)
        ])
        self.client.force_login(self.owner)

    def test_owner_names_require_one_query_for_any_list_size(self):
        with self.assertNumQueries(1):
            rows = [serialize(item) for item in TaskRepository().list(self.owner, 1)]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["owner"] == "analyst" for row in rows))

    def test_version_conflict_in_api(self):
        url = f"/api/tasks/{self.tasks[0].pk}/"
        payload = {"title": "Первое изменение", "priority": 5, "version": 1}
        self.assertEqual(self.client.put(url, payload, content_type="application/json").json()["version"], 2)
        payload["title"] = "Устаревшее изменение"
        result = self.client.put(url, payload, content_type="application/json")
        self.assertEqual((result.status_code, result.json()["error"]["code"]), (409, "version_conflict"))
        self.assertEqual(self.client.get(url).json()["title"], "Первое изменение")

    def test_filter(self):
        response = self.client.get("/api/tasks/?priority=2")
        self.assertEqual(len(response.json()), 4)
        self.assertTrue(all(item["priority"] == 2 for item in response.json()))
        self.assertEqual(self.client.get("/api/tasks/?priority=9").status_code, 400)
