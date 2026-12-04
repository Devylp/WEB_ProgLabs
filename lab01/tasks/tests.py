from django.test import SimpleTestCase


class ServerTests(SimpleTestCase):
    def test_get_returns_json(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"service": "Task API", "method": "GET", "path": "/"})

    def test_head_has_no_body(self):
        self.assertEqual(self.client.head("/").content, b"")

    def test_post_is_not_supported(self):
        response = self.client.post("/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(set(response["Allow"].split(", ")), {"GET", "HEAD"})

    def test_unknown_route_returns_404(self):
        self.assertEqual(self.client.get("/missing/").status_code, 404)
