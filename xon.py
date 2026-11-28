"""XposedOrNot lookups: free email breach check, no API key."""

import json
import urllib.error
import urllib.request
from urllib.parse import quote, urlsplit

API = "https://api.xposedornot.com/v1"
USER_AGENT = "osint-self-audit-demo"


class XonError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def fetch_email_analytics(email):
    request = urllib.request.Request(
        f"{API}/breach-analytics?email={quote(email, safe='')}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {}
        if exc.code == 429:
            raise XonError(429, "Límite gratuito de XposedOrNot alcanzado (25 consultas/hora, 100/día por IP). "
                           "Reintenta más tarde.")
        raise XonError(502, f"XposedOrNot respondió con error HTTP {exc.code}.")
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise XonError(502, "No se pudo contactar con XposedOrNot.")


def safe_url(value):
    parsed = urlsplit(value) if isinstance(value, str) else None
    return value if parsed and parsed.scheme in ("http", "https") and parsed.hostname else None


def summarize(item, web_links):
    name = str(item.get("breach", ""))
    return {
        "name": name,
        "title": name,
        "domain": item.get("domain", ""),
        "breach_date": str(item.get("xposed_date", "")),
        "pwn_count": item.get("xposed_records"),
        "data_classes": [part for part in str(item.get("xposed_data", "")).split(";") if part],
        "verified": item.get("verified") == "Yes",
        "sensitive": False,
        "info_url": safe_url(item.get("references")),
        "info_label": "Fuente de la noticia",
        "links": web_links(name),
    }


def lookup_email(email, web_links):
    data = fetch_email_analytics(email)
    details = (data.get("ExposedBreaches") or {}).get("breaches_details") or []
    return [summarize(item, web_links) for item in details if isinstance(item, dict)]
