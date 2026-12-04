from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from tasks.models import Task


class SessionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("student", password="study-pass")
        cls.other = get_user_model().objects.create_user("peer")

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def token(self):
        return self.client.get("/api/csrf/").json()["csrfToken"]

    def login(self):
        return self.client.post(
            "/api/login/", {"username": "student", "password": "study-pass"},
            content_type="application/json", HTTP_X_CSRFTOKEN=self.token(),
        )

    def test_session_and_csrf(self):
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)
        self.assertEqual(self.client.post("/api/login/").status_code, 403)
        self.assertEqual(self.login().status_code, 200)
        self.assertIn("sessionid", self.client.cookies)
        self.assertEqual(self.client.post("/api/tasks/", {"title": "x", "priority": 1}, content_type="application/json").status_code, 403)
        self.assertEqual(self.client.post("/api/tasks/", {"title": "x", "priority": 1}, content_type="application/json",
                                          HTTP_X_CSRFTOKEN=self.token()).status_code, 201)
        response = self.client.put("/api/profile/", {"email": "me@example.org"},
                                   content_type="application/json", HTTP_X_CSRFTOKEN=self.token())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/profile/").json()["email"], "me@example.org")
        self.assertEqual(self.client.post("/api/logout/", HTTP_X_CSRFTOKEN=self.token()).status_code, 204)
        self.assertEqual(self.client.get("/api/tasks/").status_code, 401)

    def test_invalid_credentials(self):
        response = self.client.post("/api/login/", {"username": "student", "password": "wrong"},
                                    content_type="application/json", HTTP_X_CSRFTOKEN=self.token())
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)

    def test_ownership_applies_to_every_operation(self):
        task = Task.objects.create(owner=self.other, title="Личное", priority=2)
        self.login()
        headers = {"HTTP_X_CSRFTOKEN": self.token()}
        url = f"/api/tasks/{task.pk}/"
        self.assertEqual(self.client.get("/api/tasks/").json(), [])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.put(url, {"title": "X", "priority": 3, "version": 1},
                                         content_type="application/json", **headers).status_code, 404)
        self.assertEqual(self.client.delete(url, **headers).status_code, 404)
        self.assertEqual(self.client.post("/api/tasks/", {"title": "Личное", "priority": 2},
                                          content_type="application/json", **headers).status_code, 201)
        self.assertTrue(Task.objects.filter(pk=task.pk, owner=self.other).exists())
