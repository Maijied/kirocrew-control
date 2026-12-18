"""Authenticated HTTP backend for Kiro Crew Control."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend import workspace_lib  # noqa: E402

PORT = int(os.environ.get("PORT", 9100))
APP_NAME = os.environ.get("KIROCREW_APP_NAME", "kirocrew-control")
MAX_BODY = 64 * 1024


def verify_proxy_request(header: str | None, method: str, target: str, body: bytes) -> bool:
    """Check the gateway's timestamped HMAC over the raw request target."""
    secret = os.environ.get("KIROCREW_PROXY_SECRET", "")
    if not secret or not header:
        return False
    match = re.fullmatch(r"([0-9]+):([0-9a-f]{64})", header)
    if match is None:
        return False
    timestamp, signature = match.groups()
    if abs(time.time() - int(timestamp)) > 60:
        return False
    body_hash = hashlib.sha256(body).hexdigest()
    message = f"{timestamp}:{method}:{target}:{body_hash}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


class Handler(BaseHTTPRequestHandler):
    """Serve routes reached through Kiro Crew's app reverse proxy."""

    def do_GET(self) -> None:
        if not self._authorize(b""):
            return
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._json(200, {"status": "ok", "app": APP_NAME})
        elif parsed.path == "/api/settings":
            root = workspace_lib.projects_root()
            self._json(200, {"projectsRoot": str(root) if root else None, "configured": root is not None})
        elif parsed.path == "/api/status":
            self._json(200, workspace_lib.get_workstation_status())
        elif parsed.path == "/api/projects":
            root = workspace_lib.projects_root()
            self._json(200, {"root": str(root) if root else None, "configured": root is not None, "projects": workspace_lib.list_projects(root)})
        elif parsed.path == "/api/project":
            name = (parse_qs(parsed.query).get("name") or [""])[0]
            summary = workspace_lib.get_project_summary(name)
            self._json(404 if "error" in summary else 200, summary)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        body = self._body()
        if body is None or not self._authorize(body):
            return
        try:
            data = json.loads(body.decode("utf-8")) if body else {}
        except (ValueError, UnicodeDecodeError):
            self._json(400, {"error": "Invalid JSON body."})
            return
        if not isinstance(data, dict):
            self._json(400, {"error": "Expected a JSON object."})
            return
        path = urlparse(self.path).path
        if path == "/api/settings":
            try:
                root = workspace_lib.set_projects_root(data.get("projectsRoot"))
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            except OSError:
                self._json(500, {"error": "Could not save the project folder."})
                return
            self._json(200, {"projectsRoot": str(root), "configured": True})
        elif path == "/api/launch-ide":
            if workspace_lib.projects_root() is None:
                self._json(409, {"error": "Choose a project folder first."})
                return
            result = workspace_lib.launch_kiro_ide(str(data.get("project") or ""))
            self._json(200 if result.get("ok") else 400, result)
        elif path == "/api/doctor":
            executable = workspace_lib.resolve_bin("kirocrew")
            code, output = workspace_lib._run_text([executable, "doctor"], timeout=30)
            self._json(200, {"exitCode": code, "output": output})
        else:
            self._json(404, {"error": "not found"})

    def _body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            self._json(413, {"error": "Request body too large or invalid."})
            return None
        return self.rfile.read(length)

    def _authorize(self, body: bytes) -> bool:
        if urlparse(self.path).path == "/health":
            return True
        if verify_proxy_request(self.headers.get("X-KiroCrew-Proxy"), self.command, self.path, body):
            return True
        self._json(401, {"error": "Invalid or missing proxy signature."})
        return False

    def _json(self, code: int, data: dict) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args: object) -> None:
        pass


class Server(ThreadingHTTPServer):
    """Keep health checks responsive during slow workstation commands."""

    allow_reuse_address = not sys.platform.startswith("win")
    daemon_threads = True


if __name__ == "__main__":
    Server(("127.0.0.1", PORT), Handler).serve_forever()
