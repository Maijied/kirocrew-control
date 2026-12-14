"""HTTP backend for kirocrew-control — a Kiro Crew app."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

APP_ROOT = Path(__file__).resolve().parent.parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from backend import workspace_lib  # noqa: E402

PORT = int(os.environ.get("PORT", 9100))
APP_NAME = os.environ.get("KIROCREW_APP_NAME", "kirocrew-control")


class Handler(BaseHTTPRequestHandler):
    """Serve Kiro Crew Control API routes."""

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/health":
            self._json(200, {"status": "ok", "app": APP_NAME})
        elif path == "/api/apps/kirocrew-control/status":
            self._json(200, workspace_lib.get_workstation_status())
        elif path == "/api/apps/kirocrew-control/projects":
            root = workspace_lib.projects_root()
            self._json(200, {"root": str(root), "projects": workspace_lib.list_projects(root)})
        elif path == "/api/apps/kirocrew-control/project":
            qs = parse_qs(parsed.query)
            name = (qs.get("name") or [""])[0]
            summary = workspace_lib.get_project_summary(name)
            code = 404 if "error" in summary else 200
            self._json(code, summary)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        body = self._read_json()

        if parsed.path == "/api/apps/kirocrew-control/launch-ide":
            target = str(body.get("project") or workspace_lib.projects_root())
            res = workspace_lib.launch_kiro_ide(target)
            self._json(200 if res.get("ok") else 400, res)
        elif parsed.path == "/api/apps/kirocrew-control/doctor":
            kirocrew_bin = workspace_lib.resolve_bin("kirocrew")
            code, output = workspace_lib._run_text([kirocrew_bin, "doctor"], timeout=30)
            self._json(200, {"exitCode": code, "output": output})
        else:
            self._json(404, {"error": "not found"})

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 1024 * 64))
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}

    def _json(self, code: int, data: dict) -> None:
        payload = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args: object) -> None:
        pass


class Server(HTTPServer):
    """Fail cleanly on Windows when a port is already bound."""

    allow_reuse_address = not sys.platform.startswith("win")


if __name__ == "__main__":
    print(f"{APP_NAME} backend on port {PORT}")
    Server(("127.0.0.1", PORT), Handler).serve_forever()
