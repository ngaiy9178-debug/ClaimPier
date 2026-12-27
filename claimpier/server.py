"""Loopback-only local workbench. No content logs, remote services, or file routes."""

from __future__ import annotations

import json
import threading
import webbrowser
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import urlsplit

from . import __version__
from .audit import Auditor
from .model import ModelError
from .schema import MAX_REQUEST, InputError

_ASSETS = {
    "/": ("index.html", "text/html"),
    "/styles.css": ("styles.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/i18n.js": ("i18n.js", "text/javascript"),
    "/icons.js": ("icons.js", "text/javascript"),
    "/report.js": ("report.js", "text/javascript"),
    "/batch.js": ("batch.js", "text/javascript"),
    "/utils.js": ("utils.js", "text/javascript"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
    "/samples.json": ("samples.json", "application/json"),
}


def create_server(auditor: Auditor, port: int = 8765) -> ThreadingHTTPServer:
    if not 0 <= port <= 65535:
        raise InputError("Port must be between 0 and 65535")
    gate = threading.BoundedSemaphore(1)

    class Handler(BaseHTTPRequestHandler):
        server_version = "ClaimPier"
        sys_version = ""
        timeout = 15

        def log_message(self, format, *args):
            # Paths and bodies can contain text that should never reach logs.
            pass

        def handle(self) -> None:
            # A tab can close while a local model is still computing its response.
            with suppress(ConnectionError, TimeoutError):
                super().handle()

        def _send(self, status: int, content_type: str, data: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; base-uri 'none'; "
                "frame-ancestors 'none'; form-action 'none'; connect-src 'self'",
            )
            self.end_headers()
            self.wfile.write(data)

        def _json(self, status: int, obj: dict) -> None:
            self._send(status, "application/json", json.dumps(obj, ensure_ascii=False).encode())

        def _allowed(self) -> bool:
            port = self.server.server_address[1]
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            host = self.headers.get("Host")
            origin = self.headers.get("Origin")
            if host not in hosts or (origin is not None and origin != f"http://{host}"):
                self._json(403, {"error": "Only local requests are accepted"})
                return False
            return True

        def do_GET(self) -> None:
            if not self._allowed():
                return
            path = urlsplit(self.path).path
            if path == "/api/health":
                scorer = auditor.scorer
                self._json(
                    200,
                    {
                        "version": __version__,
                        "model": scorer.name if scorer is not None else "rules",
                        "top_k": auditor.top_k,
                        "revision": scorer.revision if scorer is not None else None,
                    },
                )
            elif path in _ASSETS:
                name, mime = _ASSETS[path]
                data = files("claimpier.web").joinpath(name).read_bytes()
                self._send(200, mime, data)
            else:
                self._json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            if not self._allowed():
                return
            if self.path != "/api/audit":
                self._json(404, {"error": "Not found"})
                return
            if self.headers.get_content_type() != "application/json":
                self._json(415, {"error": "Expected application/json"})
                return
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                size = -1
            if size < 0 or "Transfer-Encoding" in self.headers:
                self._json(411, {"error": "Content-Length required"})
                return
            if size > MAX_REQUEST:
                self._json(413, {"error": "Request too large"})
                return
            try:
                payload = json.loads(self.rfile.read(size).decode("utf-8-sig"))
            except (ValueError, RecursionError):
                self._json(400, {"error": "Expected valid UTF-8 JSON"})
                return
            if not gate.acquire(blocking=False):
                self._json(429, {"error": "A check is already running. Please try again."})
                return
            try:
                report = auditor.audit(payload)
            except InputError as exc:
                self._json(422, {"error": str(exc)})
            except ModelError:
                self._json(500, {"error": "Model inference failed"})
            else:
                self._json(200, report)
            finally:
                gate.release()

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(auditor: Auditor, port: int, open_browser: bool) -> None:
    with create_server(auditor, port) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"ClaimPier {__version__} · {url} · Ctrl+C to stop", flush=True)
        if open_browser:
            webbrowser.open(url)
        with suppress(KeyboardInterrupt):
            server.serve_forever()
