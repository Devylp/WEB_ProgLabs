from django.test import TestCase
from django.contrib.auth import get_user_model


class TaskApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("student")

    def setUp(self):
        self.client.force_login(self.user)

    def post(self, **data):
        return self.client.post("/api/tasks/", data, content_type="application/json")

    def test_crud(self):
        self.assertEqual(self.client.get("/api/tasks/").json(), [])
        created = self.post(title="  Отчёт  ", priority=1)
        self.assertEqual(created.status_code, 201)
        url = created["Location"]
        self.assertEqual(created.json()["title"], "Отчёт")
        self.assertEqual(self.client.get(url).json(), created.json())
        self.assertEqual(self.client.get("/api/tasks/").json(), [created.json()])
        updated = self.client.put(url, {"title": "Сдать отчёт", "priority": 5, "version": 1}, content_type="application/json")
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["priority"], 5)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_conflicting_title_does_not_change_existing_task(self):
        first = self.post(title="A", priority=3)
        second = self.post(title="B", priority=4)
        self.assertEqual(self.post(title=" A ", priority=1).status_code, 409)
        result = self.client.put(second["Location"], {"title": "A", "priority": 2, "version": 1}, content_type="application/json")
        self.assertEqual(result.status_code, 409)
        self.assertEqual(self.client.get(second["Location"]).json(), second.json())
        self.assertEqual(self.client.get(first["Location"]).json(), first.json())
