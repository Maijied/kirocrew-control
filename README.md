# Kiro Crew Control

A **Lorapok Labs** product by **Mohammad Maizied Hasan Majumder**.

Kiro Crew dashboard app and read-only MCP server for inspecting a chosen projects folder and local workstation status. The repository also includes a separate GTK4 desktop utility.

## Features

- **Kiro Crew Dashboard App (`ui/dist/index.mjs`)**: Lets you choose a projects folder, displays Linux system-service status where available, Kiro IDE version, available models, project catalog and README/branch details, and offers IDE launch and `kirocrew doctor` actions.
- **Python Backend (`backend/server.py`)**: Serves `/health` and authenticated `/api/*` routes through Kiro Crew's `/apps/kirocrew-control/api/*` reverse proxy.
- **Stdio MCP Server (`backend/mcp_launch.py`, `backend/mcp_server.py`)**: Exposes read-only tools (`list_passport_projects`, `get_project_summary`, `get_workstation_status`, `list_available_models`) to Kiro Crew agents.
- **Skill & Agent**: Includes `skills/passport-projects/SKILL.md` and `agents/workspace-operator.json`.
- **Separate GTK4 Desktop Utility (`kirocrew_control.py`) & Usage PDF (`Kiro-Crew-Usage-Guide.pdf`)**: Legacy standalone workstation controls. Kiro Crew installs these files but does not run the utility from the app page.

## Installation & Third-Party Execution Requirement

This app ships an executable Python backend (`backend/server.py`) and stdio MCP server (`backend/mcp_launch.py`). Trust this specific app when prompted in the dashboard **App Store**. Kiro Crew also offers the broader `agent.apps_allow_third_party` setting, which trusts every third-party executable app and is not needed for this app's trust prompt.

Install and enable from GitHub or a local clone:

```bash
kirocrew app install https://github.com/Maijied/kirocrew-control
kirocrew app enable kirocrew-control
```

Or from a release pack archive on [GitHub Releases](https://github.com/Maijied/kirocrew-control/releases):

```bash
tar -xzf kirocrew-control-v1.2.0-pack.tar.gz
kirocrew app install ./kirocrew-control-v1.2.0
kirocrew app enable kirocrew-control
```

Open **Kiro Control** after enabling the app, enter the absolute path to an existing projects folder, and select **Save folder**. The backend and MCP server read the same setting from the app's persistent `data/settings.json`. Until a folder is chosen, neither scans your home directory.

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
