"""Smoke and unit tests for Kiro Crew Control (desktop app, backend, and MCP)."""

from __future__ import annotations

import json
import hashlib
import hmac
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Gio, GLib

    HAS_GTK = True
except (ImportError, ValueError):
    HAS_GTK = False

if HAS_GTK:
    import kirocrew_control as kc

from backend import mcp_server, server, workspace_lib


class TestHelpers(unittest.TestCase):
    @unittest.skipUnless(HAS_GTK, "GTK4/Libadwaita not available")
    def test_extract_token_url(self) -> None:
        sample = "http://localhost:5476?token=abc.def.ghi\nThis sign-in URL is for the Kiro Crew."
        self.assertEqual(kc.extract_token_url(sample), "http://localhost:5476?token=abc.def.ghi")
        self.assertIsNone(kc.extract_token_url("no url here"))

    @unittest.skipUnless(HAS_GTK, "GTK4/Libadwaita not available")
    def test_parse_models_output(self) -> None:
        sample = (
            "* auto               Auto  (default)\n"
            "  claude-sonnet-4.5  Claude Sonnet 4.5\n"
            "  qwen3-coder-next   Qwen3 Coder Next\n"
            "\n"
            "* configured default\n"
        )
        self.assertEqual(
            kc.parse_models_output(sample),
            ["auto", "claude-sonnet-4.5", "qwen3-coder-next"],
        )

    @unittest.skipUnless(HAS_GTK, "GTK4/Libadwaita not available")
    def test_list_project_dirs_includes_root_and_skips_hidden(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Alpha").mkdir()
            (root / ".hidden").mkdir()
            dirs = kc.list_project_dirs(root)
            self.assertEqual(dirs, [root, root / "Alpha"])

    @unittest.skipUnless(HAS_GTK, "GTK4/Libadwaita not available")
    def test_shlex_quote(self) -> None:
        self.assertEqual(kc.shlex_quote("a'b c"), "'a'\"'\"'b c'")


class TestBackendAndMcp(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.sample_project = self.root / "SampleApp"
        self.sample_project.mkdir()
        (self.sample_project / "README.md").write_text("# SampleApp\nDemo readme.", encoding="utf-8")
        (self.sample_project / "app.json").write_text("{}", encoding="utf-8")
        self.env_patch = mock.patch.dict(os.environ, {"KIROCREW_PROXY_SECRET": "test-secret"})
        self.env_patch.start()
        self.data_patch = mock.patch.object(workspace_lib, "APP_DATA_DIR", self.root / "app-data")
        self.data_patch.start()
        workspace_lib.set_projects_root(str(self.root))

    def tearDown(self) -> None:
        self.env_patch.stop()
        self.data_patch.stop()
        self.tmp.cleanup()

    def test_resolve_project_dir_blocks_escape(self) -> None:
        self.assertIsNone(workspace_lib.resolve_project_dir("../../etc"))
        self.assertEqual(workspace_lib.resolve_project_dir("SampleApp"), self.sample_project.resolve())

    def test_mcp_initialize_and_tools(self) -> None:
        init_res = mcp_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "kirocrew-control")

        list_res = mcp_server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = [t["name"] for t in list_res["result"]["tools"]]
        self.assertIn("list_passport_projects", names)
        self.assertIn("get_project_summary", names)

        call_res = mcp_server.handle_request({
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_project_summary", "arguments": {"project": "SampleApp"}},
        })
        self.assertFalse(call_res["result"]["isError"])
        body = json.loads(call_res["result"]["content"][0]["text"])
        self.assertEqual(body["name"], "SampleApp")
        self.assertIn("Demo readme.", body["readmePreview"])

    def test_http_backend_routes(self) -> None:
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(json.loads(resp.read())["status"], "ok")
            with urllib.request.urlopen(self._signed_request(port, "/api/projects"), timeout=5) as resp:
                data = json.loads(resp.read())
                self.assertTrue(any(p["name"] == "SampleApp" for p in data["projects"]))
            with urllib.request.urlopen(self._signed_request(port, "/api/project?name=SampleApp"), timeout=5) as resp:
                self.assertEqual(json.loads(resp.read())["name"], "SampleApp")
            with self.assertRaises(urllib.error.HTTPError) as denied:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/projects", timeout=5)
            self.assertEqual(denied.exception.code, 401)
            denied.exception.close()
        finally:
            httpd.shutdown()
            httpd.server_close()

    def _signed_request(self, port: int, target: str, data: bytes | None = None, timestamp: int | None = None) -> urllib.request.Request:
        method = "POST" if data is not None else "GET"
        stamp = str(timestamp if timestamp is not None else int(time.time()))
        body_hash = hashlib.sha256(data or b"").hexdigest()
        message = f"{stamp}:{method}:{target}:{body_hash}".encode()
        signature = hmac.new(b"test-secret", message, hashlib.sha256).hexdigest()
        return urllib.request.Request(
            f"http://127.0.0.1:{port}{target}", data=data,
            headers={"X-KiroCrew-Proxy": f"{stamp}:{signature}", "Content-Type": "application/json"},
            method=method,
        )

    def test_proxy_signature_rejects_invalid_and_expired(self) -> None:
        target = "/api/project?name=Sample%20App"
        stamp = int(time.time())
        body_hash = hashlib.sha256(b"").hexdigest()
        message = f"{stamp}:GET:{target}:{body_hash}".encode()
        signature = hmac.new(b"test-secret", message, hashlib.sha256).hexdigest()
        self.assertTrue(server.verify_proxy_request(f"{stamp}:{signature}", "GET", target, b""))
        self.assertFalse(server.verify_proxy_request(f"{stamp}:{signature}", "GET", "/api/project?name=Sample+App", b""))
        self.assertFalse(server.verify_proxy_request(f"{stamp - 61}:{signature}", "GET", target, b""))
        self.assertFalse(server.verify_proxy_request(None, "GET", target, b""))

    def test_setting_is_shared_and_no_home_fallback(self) -> None:
        with self.assertRaises(ValueError):
            workspace_lib.set_projects_root("relative/path")
        with self.assertRaises(ValueError):
            workspace_lib.set_projects_root(str(self.root / "missing"))
        self.assertEqual(workspace_lib.projects_root(), self.root.resolve())
        listed = mcp_server.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_passport_projects", "arguments": {}}})
        body = json.loads(listed["result"]["content"][0]["text"])
        self.assertEqual(body["root"], str(self.root.resolve()))
        self.assertTrue(any(p["name"] == "SampleApp" for p in body["projects"]))
        (workspace_lib.APP_DATA_DIR / workspace_lib.SETTINGS_FILE).unlink()
        self.assertIsNone(workspace_lib.projects_root())
        self.assertTrue(mcp_server._call_tool("list_passport_projects", {}).get("error"))
        self.assertEqual(workspace_lib.list_projects(), [])

    def test_signed_settings_post_and_body_limit(self) -> None:
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            payload = json.dumps({"projectsRoot": str(self.root)}).encode()
            with urllib.request.urlopen(self._signed_request(port, "/api/settings", payload), timeout=5) as resp:
                self.assertEqual(json.loads(resp.read())["projectsRoot"], str(self.root.resolve()))
            bad = json.dumps({"projectsRoot": str(self.root / "missing")}).encode()
            with self.assertRaises(urllib.error.HTTPError) as rejected:
                urllib.request.urlopen(self._signed_request(port, "/api/settings", bad), timeout=5)
            self.assertEqual(rejected.exception.code, 400)
            rejected.exception.close()
            self.assertEqual(workspace_lib.projects_root(), self.root.resolve())
            with self.assertRaises(urllib.error.HTTPError) as oversized:
                urllib.request.urlopen(self._signed_request(port, "/api/settings", b"x" * (server.MAX_BODY + 1)), timeout=5)
            self.assertEqual(oversized.exception.code, 413)
            oversized.exception.close()
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_health_responds_during_slow_status(self) -> None:
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        started = threading.Event()
        release = threading.Event()

        def slow_status() -> dict:
            started.set()
            release.wait(timeout=3)
            return {"configured": True}

        try:
            with mock.patch.object(workspace_lib, "get_workstation_status", side_effect=slow_status):
                pending = threading.Thread(target=lambda: urllib.request.urlopen(self._signed_request(port, "/api/status"), timeout=5).close(), daemon=True)
                pending.start()
                self.assertTrue(started.wait(timeout=2))
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as resp:
                    self.assertEqual(resp.status, 200)
                release.set()
                pending.join(timeout=2)
                self.assertFalse(pending.is_alive())
        finally:
            release.set()
            httpd.shutdown()
            httpd.server_close()


class TestWindowSmoke(unittest.TestCase):
    @unittest.skipUnless(
        HAS_GTK and bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")),
        "No display server or GTK available",
    )
    def test_app_window_builds_and_closes(self) -> None:
        app = kc.KiroCrewControlApp()
        app.set_flags(Gio.ApplicationFlags.NON_UNIQUE)
        seen: list[bool] = []

        def on_activate(_app: object) -> None:
            win = app.props.active_window
            self.assertIsNotNone(win)
            seen.append(True)
            GLib.idle_add(app.quit)

        app.connect_after("activate", on_activate)
        GLib.timeout_add_seconds(5, app.quit)
        code = app.run(None)
        self.assertEqual(code, 0)
        self.assertEqual(seen, [True])


if __name__ == "__main__":
    unittest.main()
