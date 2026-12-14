"""Read-only stdio MCP server exposing Passport Projects and workstation status."""

from __future__ import annotations

import json
import sys
from typing import Any, Callable

from . import workspace_lib

_PROTOCOL_VERSION = "2024-11-05"
_PARSE_ERROR = -32700
_METHOD_NOT_FOUND = -32601
_INVALID_PARAMS = -32602
_INTERNAL_ERROR = -32603

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_passport_projects",
        "description": "List project directories in the Passport Projects library with git, README, app.json, and TASK.md flags.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_project_summary",
        "description": "Inspect a project inside Passport Projects: git branch, top-level files, and README preview.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string", "description": "Folder name or absolute path inside Projects."},
            },
            "required": ["project"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_workstation_status",
        "description": "Report live kirocrew.service status, Kiro IDE version, telemetry/remote-control flags, and available models.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "list_available_models",
        "description": "List models available to `kirocrew chat --model`.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
        "list_passport_projects": lambda _a: {
            "root": str(workspace_lib.projects_root()),
            "projects": workspace_lib.list_projects(),
        },
        "get_project_summary": lambda a: workspace_lib.get_project_summary(str(a.get("project", ""))),
        "get_workstation_status": lambda _a: workspace_lib.get_workstation_status(),
        "list_available_models": lambda _a: {"models": workspace_lib.get_workstation_status().get("models", [])},
    }
    handler = handlers.get(name)
    if handler is None:
        raise KeyError(name)
    return handler(args)


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 request and return a response dict (None for notifications)."""
    req_id = req.get("id")
    method = req.get("method")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": _PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "kirocrew-control", "version": "1.0.0"},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        tool_name = params.get("name")
        tool_args = params.get("arguments") or {}
        if not isinstance(tool_name, str) or not isinstance(tool_args, dict):
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": _INVALID_PARAMS, "message": "Invalid tool parameters"}}
        try:
            payload = _call_tool(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
                    "isError": "error" in payload,
                },
            }
        except KeyError:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": _METHOD_NOT_FOUND, "message": f"Unknown tool: {tool_name}"}}
        except Exception as exc:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": _INTERNAL_ERROR, "message": str(exc)}}
    if req_id is None:
        return None
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": _METHOD_NOT_FOUND, "message": f"Unknown method: {method}"}}


def main() -> None:
    """Read newline-delimited JSON-RPC messages from stdin and write replies to stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": _PARSE_ERROR, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        reply = handle_request(req)
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
