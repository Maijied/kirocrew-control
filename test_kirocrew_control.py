"""Smoke and unit tests for Kiro Crew Control (desktop app, backend, and MCP)."""

from __future__ import annotations

import json
import os
import threading
import unittest
import urllib.request
from http.server import HTTPServer

from gi.repository import Gio, GLib

import kirocrew_control as kc
from backend import mcp_server, server, workspace_lib


class TestHelpers(unittest.TestCase):
    def test_extract_token_url(self) -> None:
        sample = "http://localhost:5476?token=abc.def.ghi\nThis sign-in URL is for the Kiro Crew."
        self.assertEqual(kc.extract_token_url(sample), "http://localhost:5476?token=abc.def.ghi")
        self.assertIsNone(kc.extract_token_url("no url here"))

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

    def test_list_project_dirs_includes_root_and_skips_hidden(self) -> None:
        dirs = kc.list_project_dirs(kc.PROJECTS_ROOT)
        self.assertEqual(dirs[0], kc.PROJECTS_ROOT)
        self.assertTrue(all(not d.name.startswith(".") for d in dirs[1:]))

    def test_shlex_quote(self) -> None:
        self.assertEqual(kc.shlex_quote("a'b c"), "'a'\"'\"'b c'")


class TestBackendAndMcp(unittest.TestCase):
    def test_resolve_project_dir_blocks_escape(self) -> None:
        self.assertIsNone(workspace_lib.resolve_project_dir("../../etc"))
        self.assertIsNotNone(workspace_lib.resolve_project_dir("KiroCrew-Control"))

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
            "params": {"name": "get_project_summary", "arguments": {"project": "KiroCrew-Control"}},
        })
        self.assertFalse(call_res["result"]["isError"])
        body = json.loads(call_res["result"]["content"][0]["text"])
        self.assertEqual(body["name"], "KiroCrew-Control")

    def test_http_backend_routes(self) -> None:
        httpd = HTTPServer(("127.0.0.1", 0), server.Handler)
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(json.loads(resp.read())["status"], "ok")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/apps/kirocrew-control/projects", timeout=5) as resp:
                data = json.loads(resp.read())
                self.assertTrue(any(p["name"] == "KiroCrew-Control" for p in data["projects"]))
        finally:
            httpd.shutdown()
            httpd.server_close()


class TestWindowSmoke(unittest.TestCase):
    @unittest.skipUnless(
        bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")),
        "No display server available",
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
