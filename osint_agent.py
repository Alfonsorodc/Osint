"""Build a manual public-source audit plan without contacting providers."""

from datetime import datetime, timezone
from urllib.parse import urlencode


def validate_input(payload):
    if not isinstance(payload, dict):
        raise ValueError("Se esperaba un objeto JSON.")
    name = payload.get("name", "")
    context = payload.get("context", "")
    if not all(isinstance(value, str) for value in (name, context)):
        raise ValueError("Nombre y contexto deben ser texto.")
    name, context = name.strip(), context.strip()
    if not 3 <= len(name) <= 120:
        raise ValueError("Introduce un nombre de entre 3 y 120 caracteres.")
    if len(context) > 160:
        raise ValueError("El contexto no puede superar 160 caracteres.")
    if any(ord(char) < 32 for char in name + context):
        raise ValueError("No se permiten caracteres de control.")
    if any(char in name + context for char in '"\\'):
        raise ValueError("No se permiten comillas dobles ni barras invertidas en nombre o contexto.")
    if payload.get("consent") is not True:
        raise ValueError("Debes confirmar que es una autoauditoría o que tienes consentimiento.")
    if payload.get("email"):
        raise ValueError("No envíes correos a esta demo. Compruébalos directamente en la web de HIBP.")
    return name, context


def query_plan(name, context):
    subject = f'"{name}"'
    if context:
        subject += f' "{context}"'
    return [
        ("web", subject),
        ("linkedin", f"{subject} site:linkedin.com/in/"),
        ("linkedin", f"{subject} site:linkedin.com/posts/"),
        ("documentos", f"{subject} filetype:pdf"),
        ("documentos", f"{subject} filetype:doc"),
        ("documentos", f"{subject} filetype:docx"),
        ("documentos", f"{subject} filetype:pptx"),
    ]


def investigate(payload):
    name, context = validate_input(payload)
    queries = []
    for category, query in query_plan(name, context):
        encoded = urlencode({"q": query})
        queries.append({
            "category": category, "query": query, "status": "manual_pending",
            "links": {
                "google": "https://www.google.com/search?" + encoded,
                "bing": "https://www.bing.com/search?" + encoded,
            },
        })
    return {
        "mode": "manual_dorks",
        "subject": name, "context": context,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "queries": queries,
        "breaches": {
            "status": "not_checked",
            "source": "https://haveibeenpwned.com/",
            "message": "Abre HIBP e introduce allí tu correo autorizado. "
            "Esta demo no consulta ni importa incidentes. "
            "Revisa las categorías afectadas, no el contenido filtrado.",
        },
        "limitations": [
            "Plan de búsqueda manual: no se han consultado fuentes ni recopilado resultados.",
            "Coincidencias por nombre: puede haber homónimos. Verifica identidad antes de atribuir información.",
            "El índice y la interpretación de operadores de cada buscador limitan la cobertura.",
            "LinkedIn: solo referencias públicas indexadas, sin acceso autenticado ni scraping directo.",
            "Documentos: se generan búsquedas, no se descargan ni analizan archivos.",
            "Los dorks no confirman filtraciones. HIBP describe categorías de incidentes, "
            "no los campos concretos de tu registro; un resultado negativo no descarta filtraciones.",
        ],
    }
