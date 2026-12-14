# Kiro Crew Control

Unified workstation control app, Kiro Crew dashboard addon, MCP server, and usage reference for `/run/media/maizied/MyPassport/Projects`.

## Contents

- `app.json` — Kiro Crew App manifest (UI page, Python backend, stdio MCP server, skill, and agent)
- `backend/` — HTTP backend (`server.py`), shared library (`workspace_lib.py`), and stdio MCP server (`mcp_launch.py`, `mcp_server.py`)
- `ui/` — React/Vite addon UI bundled to `ui/dist/index.mjs` using `@kirocrew/app-sdk`
- `skills/passport-projects/SKILL.md` & `agents/workspace-operator.json` — Skill and agent definitions
- `kirocrew_control.py` & `launch.sh` — Standalone GTK4/Libadwaita desktop app
- `Kiro-Crew-Usage-Guide.pdf` & `docs/usage-guide.html` — Printable A4 quick-reference guide
- `assets/icon.png` — Kiro Crew application icon

## Install as a Kiro Crew Addon

```bash
kirocrew app install /run/media/maizied/MyPassport/Projects/KiroCrew-Control
kirocrew app enable kirocrew-control
```

## Run Standalone Desktop App

```bash
python3 /run/media/maizied/MyPassport/Projects/KiroCrew-Control/kirocrew_control.py
```

## Build UI & Test

```bash
cd ui && npm install && npm run typecheck && npm run build
cd .. && python3 -m unittest -v test_kirocrew_control.py
```
