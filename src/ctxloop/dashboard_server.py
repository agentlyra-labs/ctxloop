"""Managed loopback transport for the existing offline dashboard."""

import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from ctxloop.contract import CONTRACT_VERSION, report_preview
from ctxloop.project import GraphError, Project


def _frame_ancestor(origin: str | None) -> str:
    if origin is None:
        return "'none'"
    url = urlsplit(origin)
    if (
        url.scheme != "http" or url.hostname != "127.0.0.1" or not url.port
        or origin != f"http://127.0.0.1:{url.port}"
    ):
        raise ValueError("Workbench origin must be an explicit IPv4 loopback origin.")
    return origin


def serve_dashboard(project: Project, parent_origin: str | None = None, *, live: bool = False) -> None:
    """Advertise one private session on stdout, then exit when stdin closes."""
    ancestor = _frame_ancestor(parent_origin)
    session = "/" + secrets.token_urlsafe(32) + "/"

    class DashboardHandler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            # The path contains a session secret.
            pass

        def do_GET(self):
            if self.headers.get("Host") != host or not secrets.compare_digest(
                self.path.encode("utf-8"), session.encode("ascii"),
            ):
                self.send_error(404)
                return
            nonce = secrets.token_urlsafe(24) if live else None
            try:
                if live:
                    from ctxloop.dashboard import build_html

                    html = build_html(project, None, script_nonce=nonce, parent_origin=parent_origin)
                else:
                    html = report_preview(project)
            except (OSError, ValueError, GraphError):
                html = None
            if html is None:
                self.send_error(404, "Offline report unavailable")
                return
            body = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            scripts = f"script-src 'nonce-{nonce}'; " if nonce else ""
            sandbox = "sandbox allow-scripts" if nonce else "sandbox"
            self.send_header(
                "Content-Security-Policy",
                f"{sandbox}; default-src 'none'; {scripts}style-src 'unsafe-inline'; img-src data:; "
                f"base-uri 'none'; form-action 'none'; frame-ancestors {ancestor}",
            )
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), DashboardHandler) as server:
        host = f"127.0.0.1:{server.server_port}"
        print(json.dumps({
            "contractVersion": CONTRACT_VERSION,
            "url": f"http://{host}{session}",
            "lifecycle": "stdin-eof",
        }), flush=True)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            sys.stdin.buffer.read(1)
        finally:
            server.shutdown()
            worker.join()
