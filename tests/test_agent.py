import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from osint_agent import investigate, validate_input


class AgentTests(unittest.TestCase):
    def test_requires_consent_and_valid_input(self):
        for payload in ([], {"name": 42}, {"name": "Persona Demo"},
                        {"name": 'Nombre " query', "consent": True},
                        {"name": "Nombre\nDemo", "consent": True},
                        {"name": "Persona Demo", "context": "x" * 161, "consent": True}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate_input(payload)
        self.assertEqual(validate_input({
            "name": " Persona Demo ", "context": " Empresa ", "consent": True,
        }), ("Persona Demo", "Empresa"))

    @patch("urllib.request.urlopen", side_effect=AssertionError("No network expected"))
    @patch.dict("os.environ", {"BRAVE_SEARCH_API_KEY": "unused", "HIBP_API_KEY": "unused"})
    def test_dorks_work_without_network_and_preserve_encoded_query(self, open_url):
        report = investigate({"name": "Persona García & Demo", "context": "I+D", "consent": True})
        self.assertEqual(report["mode"], "manual_dorks")
        self.assertNotIn("checked_at", report)
        self.assertNotIn("evidence", report)
        self.assertEqual(report["breaches"]["status"], "not_checked")
        self.assertNotIn("incidents", report["breaches"])
        self.assertNotIn("unused", json.dumps(report))
        queries = report["queries"]
        self.assertTrue(any("site:linkedin.com/in/" in item["query"] for item in queries))
        self.assertTrue(any("site:linkedin.com/posts/" in item["query"] for item in queries))
        for extension in ("pdf", "doc", "docx", "pptx"):
            self.assertTrue(any(f"filetype:{extension}" in item["query"] for item in queries))
        for item in queries:
            self.assertEqual(item["status"], "manual_pending")
            self.assertIn('"Persona García & Demo" "I+D"', item["query"])
            for engine, url in item["links"].items():
                parsed = urlsplit(url)
                self.assertEqual(parsed.scheme, "https")
                self.assertEqual(parsed.hostname, {"google": "www.google.com", "bing": "www.bing.com"}[engine])
                self.assertEqual(parse_qs(parsed.query)["q"], [item["query"]])
        open_url.assert_not_called()

    def test_email_rejected_instead_of_silently_ignored(self):
        with self.assertRaisesRegex(ValueError, "directamente"):
            investigate({"name": "Persona Demo", "consent": True, "email": "self@example.org"})


if __name__ == "__main__":
    unittest.main()
