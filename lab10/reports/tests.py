from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from redis.exceptions import ConnectionError

from tasks.models import Task
from .jobs import QUEUE, build_report
from .models import Report


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class ReportTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user("test-reader")
        self.other = get_user_model().objects.create_user("other-reader")
        self.client.force_login(self.owner)
        self.key = str(uuid4())

    def submit(self):
        return self.client.post("/api/reports/", HTTP_IDEMPOTENCY_KEY=self.key)

    def test_repeated_delivery_keeps_first_result(self):
        Task.objects.create(owner=self.owner, title="Первая задача", priority=3)
        Task.objects.create(owner=self.other, title="Чужая задача", priority=3)
        with patch("reports.views.broker") as broker:
            response = self.submit()
            self.assertEqual(self.submit()["Location"], response["Location"])
            self.assertEqual(response.status_code, 202)
            report_id = response.json()["id"]
            broker.return_value.rpush.assert_called_with(QUEUE, report_id)
        build_report(report_id)
        Task.objects.filter(owner=self.owner).delete()
        build_report(report_id)
        self.assertEqual(Report.objects.count(), 1)
        self.assertEqual(self.submit().status_code, 200)
        self.assertEqual(self.client.get(response["Location"]).json()["counts"]["3"], 1)

    def test_only_completed_report_enters_owner_cache(self):
        report = Report.objects.create(owner=self.owner, request_key=self.key)
        url = f"/api/reports/{report.pk}/"
        key = f"report:{self.owner.pk}:{report.pk}"
        self.assertEqual(self.client.get(url).json()["status"], "pending")
        self.assertIsNone(cache.get(key))
        build_report(report.pk)
        self.assertEqual(self.client.get(url).json()["status"], "ready")
        self.assertIsNotNone(cache.get(key))
        with patch("reports.views.Report.objects.get", side_effect=AssertionError("cache miss")):
            self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_redis_failure_leaves_durable_request(self):
        with patch("reports.views.broker", side_effect=ConnectionError()):
            reply = self.submit()
        self.assertEqual(reply.status_code, 202)
        self.assertTrue(Report.objects.filter(pk=reply.json()["id"], result__isnull=True).exists())
        build_report(reply.json()["id"])
        with patch("reports.views.cache.get", side_effect=ConnectionError()), \
                patch("reports.views.cache.set", side_effect=ConnectionError()):
            self.assertEqual(self.client.get(reply["Location"]).json()["status"], "ready")

    def test_key_and_session_required(self):
        self.assertEqual(self.client.post("/api/reports/").status_code, 400)
        self.client.logout()
        self.assertEqual(self.submit().status_code, 401)
