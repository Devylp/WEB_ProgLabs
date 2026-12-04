from unittest.mock import Mock, patch

from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.contrib.auth import get_user_model

from tasks.errors import ApiError
from tasks.repositories import TaskRepository
from tasks.services import TaskService


class ServiceTests(SimpleTestCase):
    def setUp(self):
        self.repo = Mock(spec=TaskRepository)
        self.service = TaskService(self.repo)
        self.owner = object()

    def test_boundaries_and_normalization(self):
        for title, priority in [(" x ", 1), ("я" * 120, 5)]:
            with self.subTest(priority=priority):
                result = self.service.create({"title": title, "priority": priority}, self.owner)
                self.assertIs(result, self.repo.create.return_value)
                self.repo.create.assert_called_with({"title": title.strip(), "priority": priority}, self.owner)

    def test_invalid_data_never_reaches_repository(self):
        for data in [
            {}, {"priority": 1}, {"title": "x"}, {"title": "x", "priority": 0},
            {"title": "x", "priority": 6}, {"title": "x", "priority": True},
            {"title": "x", "priority": 1.0}, {"title": "x", "priority": "1"},
            {"title": "  ", "priority": 1}, {"title": "a" * 121, "priority": 1},
            {"title": None, "priority": 1}, {"title": "x", "priority": 1, "id": 8},
        ]:
            with self.subTest(data=data), self.assertRaises(ApiError) as error:
                self.service.create(data, self.owner)
            self.assertEqual(error.exception.code, "validation_error")
        self.repo.create.assert_not_called()


class ProtocolTests(TestCase):
    def setUp(self):
        self.client = Client(raise_request_exception=False)
        self.client.force_login(get_user_model().objects.create_user("tester"))

    def test_bad_bodies(self):
        for body, mime, status, code in [
            ("{", "application/json", 400, "invalid_json"),
            ("[]", "application/json", 400, "invalid_body"),
            ("{}", "application/x-test", 415, "unsupported_media_type"),
            ("{}", "application/json", 400, "validation_error"),
        ]:
            with self.subTest(body=body, mime=mime):
                response = self.client.post("/api/tasks/", body, content_type=mime)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.json()["error"]["code"], code)

    def test_method_and_missing(self):
        response = self.client.patch("/api/tasks/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response["Allow"], "GET, POST")
        self.assertEqual(self.client.delete("/api/tasks/999/").status_code, 404)
        self.assertEqual(self.client.get("/api/unknown/").json()["error"]["code"], "not_found")

    @override_settings(DEBUG=False)
    @patch("tasks.dependencies.get_service", side_effect=RuntimeError("private diagnostic detail"))
    def test_unexpected_error_is_logged_and_hidden(self, failing_dependency):
        with self.assertLogs("django.request", level="ERROR"):
            response = self.client.get("/api/tasks/")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["error"]["code"], "internal_error")
        self.assertNotContains(response, "private diagnostic detail", status_code=500)
        failing_dependency.assert_called_once_with()
