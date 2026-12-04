from unittest.mock import patch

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


class ValidationTests(TestCase):
    def send(self, **data):
        return self.client.post("/api/tasks/", data, content_type="application/json")

    def test_field_errors_and_boundaries(self):
        for title, priority, field in [
            (" ", 1, "title"), ("a" * 121, 5, "title"), (7, 2, "title"),
            ("x", 0, "priority"), ("x", 6, "priority"), ("x", True, "priority"),
            ("x", "2", "priority"), ("x", 1.5, "priority"),
        ]:
            with self.subTest(title=title, priority=priority):
                response = self.send(title=title, priority=priority)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["error"]["fields"])
        self.assertEqual(self.send(title="x", priority=1).status_code, 201)
        self.assertEqual(self.send(title="я" * 120, priority=5).status_code, 201)

    def test_invalid_format(self):
        for body, mime, status, code in [
            ("{", "application/json", 400, "invalid_json"),
            ("[]", "application/json", 400, "invalid_body"),
            ("{}", "text/plain", 415, "unsupported_media_type"),
        ]:
            with self.subTest(body=body, mime=mime):
                response = self.client.post("/api/tasks/", data=body, content_type=mime)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["error"]["code"], code)
        extra = self.send(title="x", priority=1, unexpected=123)
        self.assertIn("body", extra.json()["error"]["fields"])

    def test_duplicate_title_on_create_and_update(self):
        first = self.send(title="  Отчёт ", priority=3)
        self.assertEqual(first.json()["title"], "Отчёт")
        with self.assertLogs("tasks", level="WARNING") as logs:
            duplicate = self.send(title="Отчёт", priority=1)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["error"]["code"], "duplicate_title")
        self.assertIn("code=duplicate_title", logs.output[0])
        second = self.send(title="Экзамен", priority=5)
        url = second["Location"]
        duplicate = self.client.put(url, {"title": "Отчёт", "priority": 4}, content_type="application/json")
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(self.client.get(url).json()["title"], "Экзамен")
        valid = self.client.put(url, {"title": "Экзамен", "priority": 1}, content_type="application/json")
        self.assertEqual(valid.status_code, 200)

    def test_unknown_route(self):
        response = self.client.get("/missing/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "not_found")

    def test_unexpected_error_is_logged_and_hidden_from_client(self):
        self.client.raise_request_exception = False
        with patch("tasks.views.Task.objects.order_by", side_effect=RuntimeError("test-only failure")):
            with self.assertLogs("tasks", level="ERROR") as logs:
                response = self.client.get("/api/tasks/")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"]["code"], "internal_error")
        self.assertNotContains(response, "test-only failure", status_code=500)
        self.assertIn("test-only failure", "\n".join(logs.output))
