from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase, override_settings

from .models import Task


@override_settings(
    CORS_ALLOWED_ORIGINS=["https://localhost:4443"],
    CSRF_TRUSTED_ORIGINS=[],
)
class EdgeSecurityTests(TestCase):
    def test_allowed_and_unknown_origins(self):
        for origin, allowed in [
            ("https://localhost:4443", True),
            ("https://other.invalid", False),
        ]:
            with self.subTest(origin=origin):
                reply = self.client.options(
                    "/api/login/", secure=True, HTTP_ORIGIN=origin,
                    HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                    HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type,x-csrftoken",
                )
                self.assertEqual(reply.status_code, 200)
                self.assertIn("origin", reply.headers["Vary"].lower())
                if allowed:
                    self.assertEqual(reply.headers["Access-Control-Allow-Origin"], origin)
                    self.assertEqual(reply.headers["Access-Control-Allow-Credentials"], "true")
                else:
                    self.assertNotIn("Access-Control-Allow-Origin", reply.headers)

    def test_cors_permission_does_not_grant_csrf_trust(self):
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/csrf/", secure=True).json()["csrfToken"]
        reply = client.post(
            "/api/login/", {"username": "demo", "password": "test"},
            content_type="application/json", secure=True, HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="https://localhost:4443",
        )
        self.assertEqual(reply.status_code, 403)
        self.assertEqual(reply.json()["error"]["code"], "csrf_failed")
        self.assertEqual(reply.headers["Access-Control-Allow-Origin"], "https://localhost:4443")

    def test_title_bound_as_query_parameter_and_visible_to_owner(self):
        owner = get_user_model().objects.create_user("owner")
        other = get_user_model().objects.create_user("reader")
        self.client.force_login(owner)
        title = "Заметка о Д'Артаньяне"
        queries = []

        def capture(execute, sql, params, many, context):
            if sql.lstrip().upper().startswith("INSERT"):
                queries.append((sql, params))
            return execute(sql, params, many, context)

        with connection.execute_wrapper(capture):
            reply = self.client.post(
                "/api/tasks/", {"title": title, "priority": 2},
                content_type="application/json", secure=True,
            )
        self.assertEqual(reply.status_code, 201)
        self.assertTrue(any(title in params and title not in sql for sql, params in queries))
        pk = reply.json()["id"]
        self.assertEqual(Task.objects.get(pk=pk).title, title)
        self.client.force_login(other)
        self.assertEqual(self.client.get("/api/tasks/", secure=True).json(), [])
        self.assertEqual(self.client.get(f"/api/tasks/{pk}/", secure=True).status_code, 404)
