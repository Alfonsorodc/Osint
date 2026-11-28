"""Local-only HTTP interface. No report or email is persisted."""

import argparse
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore

from hibp import HibpError, lookup
from osint_agent import investigate

STATIC = Path(__file__).parent / "static"
SCAN_SLOT = BoundedSemaphore(1)
ROUTES = {"/api/investigate": investigate, "/api/breaches": lookup}


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, data):
        self.send_bytes(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def allowed_hosts(self):
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}": "http", f"localhost:{port}": "http"}
        codespace = os.environ.get("CODESPACE_NAME")
        domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN")
        if os.environ.get("CODESPACES") == "true" and codespace and domain:
            hosts[f"{codespace}-{port}.{domain}"] = "https"
        return hosts

    def valid_host(self):
        hosts = self.allowed_hosts()
        if self.headers.get("Host") not in hosts:
            self.send_json(403, {"error": "Host no permitido: usa localhost o la URL reenviada de tu propio Codespace."})
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in {f"{scheme}://{host}" for host, scheme in hosts.items()}:
            self.send_json(403, {"error": "Origen no permitido."})
            return False
        return True

    def do_GET(self):
        if not self.valid_host():
            return
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
        }
        if self.path not in files:
            self.send_json(404, {"error": "Ruta no encontrada."})
            return
        filename, content_type = files[self.path]
        self.send_bytes(200, (STATIC / filename).read_bytes(), content_type)

    def do_POST(self):
        if not self.valid_host():
            return
        if self.path not in ROUTES:
            self.send_json(404, {"error": "Ruta no encontrada."})
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self.send_json(415, {"error": "Usa Content-Type: application/json."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Content-Length no válido."})
            return
        if not 0 < length <= 8192:
            self.send_json(413, {"error": "El cuerpo debe tener entre 1 y 8192 bytes."})
            return
        if not SCAN_SLOT.acquire(blocking=False):
            self.send_json(429, {"error": "Ya hay una auditoría en curso. Espera a que termine."})
            return
        try:
            self.connection.settimeout(10)
            try:
                payload = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeError):
                self.send_json(400, {"error": "JSON no válido."})
                return
            except TimeoutError:
                self.send_json(408, {"error": "Tiempo de recepción agotado."})
                return
            try:
                result = ROUTES[self.path](payload)
            except ValueError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except HibpError as exc:
                self.send_json(exc.status, {"error": str(exc)})
                return
            except Exception:
                logging.exception("Fallo interno durante la auditoría")
                self.send_json(500, {"error": "Fallo interno. Revisa el registro local del servidor."})
                return
            self.send_json(200, result)
        finally:
            SCAN_SLOT.release()

    def log_message(self, format, *args):
        logging.info("%s %s", self.command, args[1] if len(args) > 1 else "")


def main():
    parser = argparse.ArgumentParser(description="Demo OSINT local")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Demo disponible en http://127.0.0.1:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
