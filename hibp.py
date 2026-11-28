"""Have I Been Pwned lookups (opt-in). The API key is read only from HIBP_API_KEY."""

import json
import os
import re
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode

import xon

API = "https://haveibeenpwned.com/api/v3"
USER_AGENT = "osint-self-audit-demo"
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,}$")
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,}$")
MAX_RESULTS = 50

SEARCH_TYPES = {
    "email_free": "Correo (gratis, XposedOrNot)",
    "email": "Correo (requiere HIBP_API_KEY de pago)",
    "domain": "Dominio (catálogo público, gratis)",
    "breach": "Nombre de brecha (catálogo público, gratis)",
}


class HibpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def validate_request(payload):
    if not isinstance(payload, dict):
        raise HibpError(400, "Se esperaba un objeto JSON.")
    kind, value = payload.get("type"), payload.get("value")
    if kind in ("phone", "name"):
        raise HibpError(400, "HIBP no permite buscar por teléfono ni por nombre de persona. "
                        "Usa correo (con clave de pago), dominio o nombre de brecha.")
    if kind not in SEARCH_TYPES:
        raise HibpError(400, "Tipo de búsqueda no válido.")
    if not isinstance(value, str):
        raise HibpError(400, "El valor debe ser texto.")
    value = value.strip()
    if payload.get("consent") is not True:
        raise HibpError(400, "Debes confirmar que es tu dato o que tienes consentimiento.")
    if kind in ("email", "email_free") and not (len(value) <= 254 and EMAIL_RE.match(value)):
        raise HibpError(400, "Correo no válido.")
    if kind == "domain" and not DOMAIN_RE.match(value):
        raise HibpError(400, "Dominio no válido.")
    if kind == "breach" and not 2 <= len(value) <= 60:
        raise HibpError(400, "El nombre de brecha debe tener entre 2 y 60 caracteres.")
    if any(ord(char) < 32 for char in value):
        raise HibpError(400, "No se permiten caracteres de control.")
    return kind, value


def fetch(path, api_key=None):
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if api_key:
        headers["hibp-api-key"] = api_key
    request = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return []
        if exc.code == 401:
            raise HibpError(502, "HIBP rechazó la clave API (HIBP_API_KEY no válida o sin plan activo).")
        if exc.code == 429:
            raise HibpError(429, f"Límite de HIBP alcanzado. Reintenta en {exc.headers.get('Retry-After', 'unos')} s.")
        raise HibpError(502, f"HIBP respondió con error HTTP {exc.code}.")
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise HibpError(502, "No se pudo contactar con HIBP.")


def web_links(title):
    encoded = urlencode({"q": f'"{title}" data breach'})
    return {
        "google": "https://www.google.com/search?" + encoded,
        "bing": "https://www.bing.com/search?" + encoded,
    }


def summarize(breach):
    name = str(breach.get("Name", ""))
    title = str(breach.get("Title") or name)
    return {
        "name": name,
        "title": title,
        "domain": breach.get("Domain", ""),
        "breach_date": breach.get("BreachDate", ""),
        "pwn_count": breach.get("PwnCount"),
        "data_classes": breach.get("DataClasses", []),
        "verified": bool(breach.get("IsVerified")),
        "sensitive": bool(breach.get("IsSensitive")),
        "info_url": "https://haveibeenpwned.com/PwnedWebsites#" + quote(name, safe=""),
        "info_label": "Ficha en HIBP",
        "links": web_links(title),
    }


def lookup(payload):
    kind, value = validate_request(payload)
    if kind == "email_free":
        try:
            results = xon.lookup_email(value, web_links)
        except xon.XonError as exc:
            raise HibpError(exc.status, str(exc))
        return build_result(kind, results, "XposedOrNot")
    if kind == "email":
        api_key = os.environ.get("HIBP_API_KEY", "").strip()
        if not api_key:
            raise HibpError(400, "Falta HIBP_API_KEY. La búsqueda por correo exige una clave de pago de HIBP "
                            "(https://haveibeenpwned.com/API/Key). Exporta la variable y reinicia el servidor.")
        found = fetch(f"/breachedaccount/{quote(value, safe='')}?truncateResponse=false", api_key)
    elif kind == "domain":
        found = fetch("/breaches?" + urlencode({"domain": value}))
    else:
        needle = value.lower()
        found = [item for item in fetch("/breaches") if needle in
                 f"{item.get('Name', '')} {item.get('Title', '')} {item.get('Domain', '')}".lower()]
    return build_result(kind, [summarize(item) for item in found if isinstance(item, dict)], "HIBP")


def build_result(kind, results, source):
    results.sort(key=lambda item: item["breach_date"], reverse=True)
    return {
        "mode": "hibp_lookup",
        "source": source,
        "type": kind,
        "total": len(results),
        "truncated": len(results) > MAX_RESULTS,
        "breaches": results[:MAX_RESULTS],
        "limitations": [
            "La fuente lista incidentes conocidos y categorías de datos, no el contenido filtrado.",
            "Un resultado vacío no descarta filtraciones no indexadas por HIBP.",
            "Los enlaces de Google/Bing buscan información pública sobre cada brecha, no datos filtrados.",
            "HIBP no admite búsqueda por teléfono ni por nombre de persona.",
        ],
    }
