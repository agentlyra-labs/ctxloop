"""Managed loopback transport for the existing offline dashboard."""

import json
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from ctxloop.contract import CONTRACT_VERSION, report_preview
from ctxloop.project import GraphError, Project
from ctxloop.memory_client import MemoryClient, MemoryRequestError, MemoryUnavailable


def _memory_action(project: Project, operation: str, value: str) -> str:
    config = project.config().get("memory")
    if not isinstance(config, dict) or config.get("enabled") is not True:
        raise ValueError("Project memory is disabled.")
    value = value.strip()
    if operation == "search" and 0 < len(value) <= 500:
        result = MemoryClient(project.root).request("search", query=value, limit=10)
    elif operation == "propose" and 0 < len(value) <= 128:
        result = MemoryClient(project.root).request(
            "propose", memoryId=value, context=config.get("context", "project"),
        )
    else:
        raise ValueError("Invalid memory or skill action.")
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    return rendered if len(rendered) <= 40_000 else "Result is too large to display."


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
    action_token = secrets.token_urlsafe(32)

    class DashboardHandler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_args):
            # The path contains a session secret.
            pass

        def _authorized(self):
            return self.headers.get("Host") == host and secrets.compare_digest(
                self.path.encode("utf-8"), session.encode("ascii"),
            )

        def do_GET(self):
            if not self._authorized():
                self.send_error(404)
                return
            self._render()

        def do_POST(self):
            if not live or not self._authorized():
                self.send_error(404)
                return
            if self.headers.get("Origin") not in ("null", f"http://{host}"):
                self.send_error(403)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 4096 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
                    raise ValueError
                data = parse_qs(self.rfile.read(size).decode("utf-8"), strict_parsing=True, max_num_fields=3)
                if set(data) != {"token", "operation", "value"} or any(len(items) != 1 for items in data.values()):
                    raise ValueError
            except (UnicodeError, ValueError):
                self.send_error(400)
                return
            if not secrets.compare_digest(data["token"][0].encode("utf-8"), action_token.encode("ascii")):
                self.send_error(403)
                return
            operation = data["operation"][0]
            if operation not in ("search", "propose"):
                self.send_error(400)
                return
            try:
                result = _memory_action(project, operation, data["value"][0])
            except (MemoryRequestError, ValueError) as exc:
                result = str(exc)
            except MemoryUnavailable:
                result = "Local Memory Engine unavailable."
            self._render((operation, result))

        def _render(self, action_result=None):
            nonce = secrets.token_urlsafe(24) if live else None
            try:
                if live:
                    from ctxloop.dashboard import build_html

                    html = build_html(
                        project, None, script_nonce=nonce, parent_origin=parent_origin,
                        action_token=action_token, action_result=action_result,
                    )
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
            sandbox = "sandbox allow-scripts allow-forms" if nonce else "sandbox"
            forms = f"http://{host}" if nonce else "'none'"
            self.send_header(
                "Content-Security-Policy",
                f"{sandbox}; default-src 'none'; {scripts}style-src 'unsafe-inline'; img-src data:; "
                f"base-uri 'none'; form-action {forms}; frame-ancestors {ancestor}",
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
            while sys.stdin.buffer.read(4096):
                pass
        finally:
            server.shutdown()
            worker.join()
