from django.test import TestCase

from .models import Task


class TaskCrudTests(TestCase):
    def test_crud(self):
        collection = "/api/tasks/"
        self.assertEqual(self.client.get(collection).json(), [])
        data = {"title": "Сдать отчёт", "priority": 2}
        response = self.client.post(collection, data=data, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        task_id = response.json()["id"]
        url = f"{collection}{task_id}/"
        self.assertEqual(response["Location"], url)
        self.assertEqual(self.client.get(url).json(), {"id": task_id, **data})
        self.assertEqual(self.client.get(collection).json(), [{"id": task_id, **data}])

        data = {"title": "Защитить отчёт", "priority": 5}
        response = self.client.put(url, data=data, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"id": task_id, **data})
        deleted = self.client.delete(url)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(deleted.content, b"")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_method_not_allowed(self):
        response = self.client.delete("/api/tasks/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(set(response["Allow"].split(", ")), {"GET", "POST"})

    def test_invalid_update_preserves_saved_task(self):
        task = Task.objects.create(title="Ревью", priority=3)
        response = self.client.put(
            f"/api/tasks/{task.pk}/", {"priority": 4}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        task.refresh_from_db()
        self.assertEqual((task.title, task.priority), ("Ревью", 3))
