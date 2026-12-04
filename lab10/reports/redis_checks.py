import os
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TransactionTestCase, override_settings
from redis import Redis

from tasks.models import Task


class RedisIntegrationTests(TransactionTestCase):
    def test_queue_worker_and_cached_response(self):
        url = os.environ.get("TEST_REDIS_URL", "redis://redis:6379/15")
        connection = Redis.from_url(url, decode_responses=True)
        namespace = f"lab-test-{uuid4()}"
        queue = namespace + ":queue"
        backend = {"BACKEND": "django.core.cache.backends.redis.RedisCache",
                   "LOCATION": url, "KEY_PREFIX": namespace}
        owner = get_user_model().objects.create_user("test-worker")
        self.client.force_login(owner)
        Task.objects.create(title="Прочитать логи", priority=2, owner=owner)
        with override_settings(CACHES={"default": backend}, QUEUE_URL=url), \
                patch("reports.views.QUEUE", queue), \
                patch("reports.management.commands.report_worker.QUEUE", queue):
            try:
                reply = self.client.post("/api/reports/", HTTP_IDEMPOTENCY_KEY=str(uuid4()))
                self.assertEqual(reply.status_code, 202)
                self.assertEqual(connection.lindex(queue, 0), reply.json()["id"])
                call_command("report_worker", once=True)
                self.assertEqual(connection.llen(queue), 0)
                result = self.client.get(reply["Location"]).json()
                self.assertEqual(result["counts"], {"1": 0, "2": 1, "3": 0, "4": 0, "5": 0})
                cache_key = f"report:{owner.pk}:{result['id']}"
                self.assertGreater(connection.ttl(cache.make_key(cache_key)), 0)
                with patch("reports.views.Report.objects.get", side_effect=AssertionError("cache miss")):
                    self.assertEqual(self.client.get(reply["Location"]).json(), result)
                cache.delete(cache_key)
            finally:
                connection.delete(queue)

