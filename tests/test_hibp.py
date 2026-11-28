import io
import json
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

from hibp import HibpError, lookup

BREACH = {"Name": "Adobe", "Title": "Adobe", "Domain": "adobe.com", "BreachDate": "2013-10-04",
          "PwnCount": 152445165, "DataClasses": ["Email addresses", "Passwords"], "IsVerified": True}


def fake_response(data):
    response = MagicMock()
    response.__enter__.return_value = io.BytesIO(json.dumps(data).encode())
    return response


class HibpTests(unittest.TestCase):
    def payload(self, **overrides):
        return {"type": "email", "value": "me@example.org", "consent": True, **overrides}

    def test_rejects_unsupported_and_invalid_input(self):
        for payload in (self.payload(type="phone"), self.payload(type="name"), self.payload(consent=False),
                        self.payload(value="not-an-email"), self.payload(type="domain", value="x"),
                        self.payload(type="breach", value="a"), []):
            with self.subTest(payload=payload), self.assertRaises(HibpError) as ctx:
                lookup(payload)
            self.assertEqual(ctx.exception.status, 400)

    @patch("urllib.request.urlopen", side_effect=AssertionError("No network expected"))
    @patch.dict("os.environ", {}, clear=True)
    def test_email_requires_key_before_any_request(self, _):
        with self.assertRaisesRegex(HibpError, "HIBP_API_KEY"):
            lookup(self.payload())

    @patch.dict("os.environ", {"HIBP_API_KEY": "secret-key"}, clear=True)
    def test_email_lookup_sends_key_and_builds_search_links(self):
        with patch("urllib.request.urlopen", return_value=fake_response([BREACH])) as opened:
            result = lookup(self.payload())
        request = opened.call_args[0][0]
        self.assertIn("/breachedaccount/me%40example.org", request.full_url)
        self.assertEqual(request.get_header("Hibp-api-key"), "secret-key")
        self.assertNotIn("secret-key", json.dumps(result))
        item = result["breaches"][0]
        self.assertEqual(item["data_classes"], ["Email addresses", "Passwords"])
        self.assertIn("data+breach", item["links"]["google"])

    @patch.dict("os.environ", {}, clear=True)
    def test_domain_and_breach_catalog_need_no_key(self):
        with patch("urllib.request.urlopen", return_value=fake_response([BREACH])) as opened:
            self.assertEqual(lookup(self.payload(type="domain", value="adobe.com"))["total"], 1)
            self.assertIsNone(opened.call_args[0][0].get_header("Hibp-api-key"))
        with patch("urllib.request.urlopen", return_value=fake_response([BREACH, {"Name": "Other"}])):
            self.assertEqual(lookup(self.payload(type="breach", value="ADOBE"))["total"], 1)

    @patch.dict("os.environ", {"HIBP_API_KEY": "k"}, clear=True)
    def test_http_errors_are_mapped(self):
        def error(code):
            return urllib.error.HTTPError("u", code, "m", {"Retry-After": "7"}, None)
        with patch("urllib.request.urlopen", side_effect=error(404)):
            self.assertEqual(lookup(self.payload())["total"], 0)
        for code, expected in ((401, 502), (429, 429), (500, 502)):
            with patch("urllib.request.urlopen", side_effect=error(code)), self.assertRaises(HibpError) as ctx:
                lookup(self.payload())
            self.assertEqual(ctx.exception.status, expected)

    @patch.dict("os.environ", {}, clear=True)
    def test_free_email_lookup_uses_xposedornot_without_key(self):
        data = {"ExposedBreaches": {"breaches_details": [
            {"breach": "Neogen", "domain": "neogen.com", "xposed_date": "2026", "xposed_records": 5,
             "xposed_data": "Email addresses;Names", "references": "javascript:alert(1)", "verified": "Yes"},
            {"breach": "Old", "xposed_date": "2015", "references": "https://example.org/news"}]}}
        with patch("urllib.request.urlopen", return_value=fake_response(data)) as opened:
            result = lookup(self.payload(type="email_free"))
        request = opened.call_args[0][0]
        self.assertIn("api.xposedornot.com/v1/breach-analytics?email=me%40example.org", request.full_url)
        self.assertIsNone(request.get_header("Hibp-api-key"))
        self.assertEqual([b["name"] for b in result["breaches"]], ["Neogen", "Old"])
        self.assertEqual(result["source"], "XposedOrNot")
        self.assertIsNone(result["breaches"][0]["info_url"])
        self.assertEqual(result["breaches"][1]["info_url"], "https://example.org/news")
        self.assertEqual(result["breaches"][0]["data_classes"], ["Email addresses", "Names"])

    def test_free_email_errors_and_not_found(self):
        def error(code):
            return urllib.error.HTTPError("u", code, "m", {}, None)
        with patch("urllib.request.urlopen", side_effect=error(404)):
            self.assertEqual(lookup(self.payload(type="email_free"))["total"], 0)
        with patch("urllib.request.urlopen", side_effect=error(429)), self.assertRaises(HibpError) as ctx:
            lookup(self.payload(type="email_free"))
        self.assertEqual(ctx.exception.status, 429)


if __name__ == "__main__":
    unittest.main()
