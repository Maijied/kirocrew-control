"""Shared workspace discovery and Kiro Crew workstation helpers."""

from __future__ import annotations

import os
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

APP_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SETTINGS_FILE = "settings.json"


def projects_root() -> Path | None:
    """Read the one project folder shared by the backend and MCP process."""
    try:
        data = json.loads((APP_DATA_DIR / SETTINGS_FILE).read_text(encoding="utf-8"))
        raw = data.get("projectsRoot") if isinstance(data, dict) else None
        if not isinstance(raw, str) or not raw:
            return None
        root = Path(raw).resolve(strict=True)
        return root if root.is_dir() and os.access(root, os.R_OK | os.X_OK) else None
    except (OSError, ValueError, RuntimeError):
        return None


def set_projects_root(raw: str) -> Path:
    """Validate and atomically save a project folder in the app's persistent data."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Choose a project folder.")
    candidate = Path(raw.strip()).expanduser()
    if not candidate.is_absolute():
        raise ValueError("Enter an absolute folder path.")
    try:
        root = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Project folder does not exist or cannot be read.") from exc
    if not root.is_dir() or not os.access(root, os.R_OK | os.X_OK):
        raise ValueError("Project folder does not exist or cannot be read.")
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".settings-", suffix=".json", dir=APP_DATA_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump({"projectsRoot": str(root)}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, APP_DATA_DIR / SETTINGS_FILE)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return root


def resolve_bin(name: str, fallback: str | None = None) -> str:
    """Resolve an executable from PATH or ~/.local/bin."""
    found = shutil.which(name)
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / name
    if local_bin.exists():
        return str(local_bin)
    return fallback or name


def _run_text(args: list[str], cwd: Path | None = None, timeout: int = 12, env: dict[str, str] | None = None) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return proc.returncode, ((proc.stdout or "") + (proc.stderr or "")).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def parse_models_output(output: str) -> list[dict[str, Any]]:
    """Parse `kirocrew models` output into structured entries."""
    models: list[dict[str, Any]] = []
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("* configured"):
            continue
        is_default = line.startswith("*")
        if is_default:
            line = line[1:].strip()
        parts = line.split(None, 1)
        if not parts:
            continue
        name = parts[0]
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]+", name):
            continue
        models.append({
            "id": name,
            "default": is_default,
            "detail": parts[1].strip() if len(parts) > 1 else "",
        })
    return models


def list_projects(root: Path | None = None) -> list[dict[str, Any]]:
    """Return sorted metadata for visible directories inside the projects library."""
    base = root or projects_root()
    if base is None or not base.is_dir():
        return []
    items: list[dict[str, Any]] = []
    for entry in sorted(base.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        stat = entry.stat()
        items.append({
            "name": entry.name,
            "path": str(entry),
            "hasGit": (entry / ".git").exists(),
            "hasReadme": (entry / "README.md").is_file(),
            "hasAppManifest": (entry / "app.json").is_file(),
            "hasTaskSpec": (entry / "TASK.md").is_file(),
            "modifiedTs": int(stat.st_mtime),
        })
    return items


def resolve_project_dir(name_or_path: str, root: Path | None = None) -> Path | None:
    """Resolve a project directory safely inside the configured projects root."""
    configured = root or projects_root()
    if configured is None:
        return None
    base = configured.resolve()
    raw = (name_or_path or "").strip()
    if not raw:
        return None
    candidate = Path(raw)
    target = candidate.resolve() if candidate.is_absolute() else (base / raw).resolve()
    if target == base or base in target.parents:
        return target if target.is_dir() else None
    return None


def get_project_summary(name_or_path: str, root: Path | None = None) -> dict[str, Any]:
    """Return detailed summary, git branch, top files, and README excerpt for a project."""
    if root is None and projects_root() is None:
        return {"error": "Choose a project folder in Kiro Crew Control first."}
    target = resolve_project_dir(name_or_path, root=root)
    if target is None:
        return {"error": f"Project not found inside projects root: {name_or_path}"}

    readme_preview = ""
    readme_path = target / "README.md"
    if readme_path.is_file():
        readme_preview = readme_path.read_text(encoding="utf-8", errors="replace")[:2500]

    git_branch = ""
    if (target / ".git").exists():
        code, branch_out = _run_text(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=target, timeout=5)
        if code == 0:
            git_branch = branch_out.splitlines()[0].strip()

    top_entries = [
        p.name + ("/" if p.is_dir() else "")
        for p in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:30]
    ]

    return {
        "name": target.name,
        "path": str(target),
        "gitBranch": git_branch,
        "entries": top_entries,
        "readmePreview": readme_preview,
    }


def get_workstation_status() -> dict[str, Any]:
    """Collect live status for kirocrew, systemd service, Kiro IDE, and models."""
    kirocrew_bin = resolve_bin("kirocrew")
    kiro_bin = shutil.which("kiro")

    svc_code, svc_out = _run_text(["systemctl", "is-active", "kirocrew.service"], timeout=5) if sys.platform.startswith("linux") else (1, "not available on this OS")
    service_active = svc_code == 0 and svc_out.strip() == "active"

    _, kc_ver = _run_text([kirocrew_bin, "--version"], timeout=5)
    _, kiro_ver_raw = _run_text([kiro_bin, "--version"], timeout=5) if kiro_bin else (1, "")
    kiro_ver = kiro_ver_raw.splitlines()[0].strip() if kiro_ver_raw else "Not installed"

    command_env = os.environ.copy()
    origin = urlparse(command_env.get("KIROCREW_GATEWAY_ORIGIN", ""))
    try:
        origin_port = origin.port
    except ValueError:
        origin_port = None
    if origin.hostname in ("127.0.0.1", "localhost", "::1") and origin_port:
        command_env["KIROCREW_PORT"] = str(origin_port)
    _, models_raw = _run_text([kirocrew_bin, "models"], timeout=10, env=command_env)
    models = parse_models_output(models_raw)

    _, tel_raw = _run_text([kirocrew_bin, "telemetry", "status"], timeout=8, env=command_env)
    rc_code, rc_raw = _run_text([kirocrew_bin, "remote-control", "status"], timeout=8, env=command_env)

    root = projects_root()
    projects = list_projects(root)

    return {
        "projectsRoot": str(root) if root else None,
        "configured": root is not None,
        "projectCount": len(projects),
        "serviceState": svc_out.strip() if sys.platform.startswith("linux") else "Not applicable",
        "serviceActive": service_active,
        "kirocrewVersion": kc_ver.strip(),
        "kiroIdeVersion": kiro_ver,
        "telemetryEnabled": "Enabled:     yes" in tel_raw,
        "remoteControlEnabled": ("Remote Control: on" in rc_raw) if rc_code == 0 else None,
        "models": models,
    }


def launch_kiro_ide(name_or_path: str) -> dict[str, Any]:
    """Launch Kiro IDE for a project inside the configured projects root."""
    target = resolve_project_dir(name_or_path)
    if target is None:
        return {"ok": False, "error": f"Invalid project directory: {name_or_path}"}
    kiro_bin = shutil.which("kiro")
    if kiro_bin is None:
        return {"ok": False, "error": "Kiro IDE is not installed or is not on PATH."}
    try:
        subprocess.Popen([kiro_bin, str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True, "launched": str(target)}
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
