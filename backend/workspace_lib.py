"""Shared workspace discovery and Kiro Crew workstation helpers."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

DEFAULT_PROJECTS_ROOT = Path("/run/media/maizied/MyPassport/Projects")


def projects_root() -> Path:
    """Resolve the configured project library root directory."""
    raw = os.environ.get("PROJECTS_ROOT", "").strip()
    if raw:
        candidate = Path(raw).expanduser()
        if candidate.is_dir():
            return candidate
    if DEFAULT_PROJECTS_ROOT.is_dir():
        return DEFAULT_PROJECTS_ROOT
    return Path.home()


def resolve_bin(name: str, fallback: str | None = None) -> str:
    """Resolve an executable from PATH or ~/.local/bin."""
    found = shutil.which(name)
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / name
    if local_bin.exists():
        return str(local_bin)
    return fallback or name


def _run_text(args: list[str], cwd: Path | None = None, timeout: int = 12) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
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
    if not base.is_dir():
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
    base = (root or projects_root()).resolve()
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
    kiro_bin = resolve_bin("kiro", "/usr/bin/kiro")

    svc_code, svc_out = _run_text(["systemctl", "is-active", "kirocrew.service"], timeout=5)
    service_active = svc_code == 0 and svc_out.strip() == "active"

    _, kc_ver = _run_text([kirocrew_bin, "--version"], timeout=5)
    _, kiro_ver_raw = _run_text([kiro_bin, "--version"], timeout=5)
    kiro_ver = kiro_ver_raw.splitlines()[0].strip() if kiro_ver_raw else "unknown"

    _, models_raw = _run_text([kirocrew_bin, "models"], timeout=10)
    models = parse_models_output(models_raw)

    _, tel_raw = _run_text([kirocrew_bin, "telemetry", "status"], timeout=8)
    _, rc_raw = _run_text([kirocrew_bin, "remote-control", "status"], timeout=8)

    root = projects_root()
    projects = list_projects(root)

    return {
        "projectsRoot": str(root),
        "projectCount": len(projects),
        "serviceState": svc_out.strip() or "unknown",
        "serviceActive": service_active,
        "kirocrewVersion": kc_ver.strip(),
        "kiroIdeVersion": kiro_ver,
        "telemetryEnabled": "Enabled:     yes" in tel_raw,
        "remoteControlEnabled": "Remote Control: off" not in rc_raw,
        "models": models,
    }


def launch_kiro_ide(name_or_path: str) -> dict[str, Any]:
    """Launch Kiro IDE for a project inside the configured projects root."""
    target = resolve_project_dir(name_or_path)
    if target is None:
        return {"ok": False, "error": f"Invalid project directory: {name_or_path}"}
    kiro_bin = resolve_bin("kiro", "/usr/bin/kiro")
    try:
        subprocess.Popen([kiro_bin, str(target)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {"ok": True, "launched": str(target)}
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
