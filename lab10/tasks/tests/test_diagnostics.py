from uuid import UUID, uuid4
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from config.trace import RequestFilter, request_id
from tasks.models import Task


class DiagnosticsTests(TestCase):
    fixtures = ["integration.json"]

    def setUp(self):
        self.client.force_login(get_user_model().objects.get(username="ira"))

    def test_change_reaches_database_and_request_log(self):
        key = str(uuid4())
        with self.assertLogs("http.requests", level="INFO") as logs:
            reply = self.client.put(
                "/api/tasks/81/", {"title": "Проверить ответ", "priority": 1, "version": 1},
                content_type="application/json", HTTP_X_REQUEST_ID=key,
            )
        self.assertEqual(reply.status_code, 200)
        self.assertEqual(Task.objects.get(pk=81).version, 2)
        self.assertEqual(reply["X-Request-ID"], key)
        self.assertIn("PUT /api/tasks/81/ 200", logs.output[0])
        self.assertEqual(request_id.get(), "-")

    def test_unknown_task_gets_valid_trace_id(self):
        reply = self.client.get("/api/tasks/999/", HTTP_X_REQUEST_ID="bad-id")
        self.assertEqual(reply.status_code, 404)
        self.assertEqual(UUID(reply["X-Request-ID"]).version, 4)

    def test_server_error_can_be_found_by_response_id(self):
        self.client.raise_request_exception = False
        with patch("tasks.views.dependencies.get_service", side_effect=RuntimeError("test failure")):
            with self.assertLogs("django.request", level="ERROR") as errors:
                reply = self.client.get("/api/tasks/")
        self.assertEqual(reply.status_code, 500)
        self.assertEqual(reply.json()["error"]["code"], "internal_error")
        self.assertEqual(errors.records[0].exc_info[0], RuntimeError)
        RequestFilter().filter(errors.records[0])
        self.assertEqual(errors.records[0].request_id, reply["X-Request-ID"])
