# Kiro Crew Control

Unified workstation control hub, Kiro Crew dashboard addon, stdio MCP server, GTK4 desktop utility, and printable usage reference for managing Kiro Crew, Kiro IDE, and local project repositories.

## Features

- **Kiro Crew Dashboard Addon (`ui/dist/index.mjs`)**: Displays live `kirocrew.service` status, Kiro IDE version, available models, searchable project catalog, README/branch inspector, Kiro IDE launcher, and `kirocrew doctor` runner.
- **Python Backend (`backend/server.py`)**: Serves `/health` and `/api/apps/kirocrew-control/*` routes for workstation telemetry and project inspection.
- **Stdio MCP Server (`backend/mcp_launch.py`, `backend/mcp_server.py`)**: Exposes read-only tools (`list_passport_projects`, `get_project_summary`, `get_workstation_status`, `list_available_models`) to Kiro Crew agents.
- **Skill & Agent**: Includes `skills/passport-projects/SKILL.md` and `agents/workspace-operator.json`.
- **Standalone GTK4 Desktop App (`kirocrew_control.py`) & Usage PDF (`Kiro-Crew-Usage-Guide.pdf`)**: Manage services, terminal chats, spec runs, and dashboard tokens outside the browser.

## Installation & Third-Party Execution Requirement

This app ships an executable Python backend (`backend/server.py`) and stdio MCP server (`backend/mcp_launch.py`). Kiro Crew blocks third-party executable apps (`app_execution_denied`) unless you trust the app when prompted in the dashboard **App Store** or explicitly allow third-party apps in your configuration:

```bash
kirocrew config set agent.apps_allow_third_party true
```

Install and enable from GitHub or a local clone:

```bash
kirocrew app install https://github.com/Maijied/kirocrew-control
kirocrew app enable kirocrew-control
```

Or from a release pack archive on [GitHub Releases](https://github.com/Maijied/kirocrew-control/releases):

```bash
tar -xzf kirocrew-control-v1.1.0-pack.tar.gz
kirocrew app install ./kirocrew-control-v1.1.0
kirocrew app enable kirocrew-control
```

Set `PROJECTS_ROOT` in the environment if your project library is located outside `/run/media/maizied/MyPassport/Projects` (falls back to your home directory if that path does not exist).

## Standalone Desktop App & Python Package

```bash
python3 kirocrew_control.py
# Or install as a Python package:
pip install .
kirocrew-control
```

## Development & Testing

```bash
cd ui && npm install && npm run typecheck && npm run build
cd .. && python3 -m unittest -v test_kirocrew_control.py
```

## Legal, Policies & Governance

- [License (Apache-2.0)](LICENSE) and [Notice](NOTICE)
- [Terms of Use](TERMS.md)
- [Privacy Policy](PRIVACY.md)
- [Security Policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
