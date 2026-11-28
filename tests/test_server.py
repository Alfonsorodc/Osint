import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from server import Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(*self.server.server_address, timeout=5)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_serves_ui_and_assets(self):
        for path in ("/", "/app.js", "/styles.css"):
            status, headers, body = self.request("GET", path)
            self.assertEqual(status, 200)
            self.assertTrue(body)
            self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])

    def test_host_origin_and_path_restrictions(self):
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/", headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/../.env")[0], 404)

    @patch.dict("os.environ", {"CODESPACES": "true", "CODESPACE_NAME": "my-cs",
                               "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN": "app.github.dev"})
    def test_codespaces_forwarded_host_allowed_only_for_own_codespace(self):
        port = self.server.server_address[1]
        own = f"my-cs-{port}.app.github.dev"
        self.assertEqual(self.request("GET", "/", headers={"Host": own})[0], 200)
        self.assertEqual(self.request("GET", "/", headers={"Host": own, "Origin": f"https://{own}"})[0], 200)
        self.assertEqual(self.request("GET", "/", headers={"Host": own, "Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.request("GET", "/", headers={"Host": f"other-cs-{port}.app.github.dev"})[0], 403)

    @patch.dict("os.environ", {}, clear=True)
    def test_forwarded_host_rejected_outside_codespaces(self):
        port = self.server.server_address[1]
        self.assertEqual(self.request("GET", "/", headers={"Host": f"my-cs-{port}.app.github.dev"})[0], 403)

    @patch.dict("os.environ", {}, clear=True)
    def test_real_route_returns_manual_plan_without_keys(self):
        status, _, body = self.request("POST", "/api/investigate",
            json.dumps({"name": "Persona Demo", "consent": True}),
            {"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        report = json.loads(body)
        self.assertEqual(report["queries"][0]["status"], "manual_pending")
        self.assertEqual(report["breaches"]["status"], "not_checked")
        self.assertIn("google", report["queries"][0]["links"])
        self.assertIn("bing", report["queries"][0]["links"])

    def test_invalid_body_and_consent(self):
        for body in ("not-json", "[]", '{"name":"Persona Demo"}'):
            self.assertEqual(self.request("POST", "/api/investigate", body,
                {"Content-Type": "application/json"})[0], 400)
        self.assertEqual(self.request("POST", "/api/investigate", "{}")[0], 415)
        self.assertEqual(self.request("POST", "/api/investigate", "x" * 8193,
            {"Content-Type": "application/json"})[0], 413)

    @patch("urllib.request.urlopen", side_effect=AssertionError("No network expected"))
    @patch.dict("os.environ", {"BRAVE_SEARCH_API_KEY": "test", "HIBP_API_KEY": "test"}, clear=True)
    def test_manual_plan_never_uses_provider_keys(self, open_url):
        status, _, body = self.request("POST", "/api/investigate", json.dumps({
            "name": "Persona Demo", "consent": True,
        }), {"Content-Type": "application/json"})
        report = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(all(query["status"] == "manual_pending" for query in report["queries"]))
        self.assertNotIn("evidence", report)
        self.assertNotIn("checked_at", report)
        self.assertEqual(report["breaches"]["status"], "not_checked")
        open_url.assert_not_called()


if __name__ == "__main__":
    unittest.main()
