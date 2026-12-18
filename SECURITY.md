# Security Policy

## Security Model
Kiro Crew Control is designed for local workstation operation:
- **Loopback-only HTTP binding**: `backend/server.py` binds exclusively to `127.0.0.1`.
- **Workspace path confinement**: `backend/workspace_lib.py` validates every project lookup through `resolve_project_dir()` so paths cannot escape the configured projects folder.
- **Gateway proxy authentication**: Every backend route except `/health` verifies Kiro Crew's HMAC signature using `KIROCREW_PROXY_SECRET`.
- **Read-only MCP surface**: All four tools exposed by `backend/mcp_server.py` (`list_passport_projects`, `get_project_summary`, `get_workstation_status`, `list_available_models`) are strictly read-only and execute no arbitrary shell input.
- **Subprocess safety**: Every command is invoked via `subprocess` argument lists (`shell=False`) with explicit timeouts.

## Supported Versions
| Version | Supported |
|---------|-----------|
| 1.2.x   | Yes       |
| 1.1.x   | Yes       |
| 1.0.x   | Security fixes only |

## Reporting a Vulnerability
Please report security issues privately rather than opening a public issue:
- GitHub Security Advisories: https://github.com/Maijied/kirocrew-control/security/advisories/new
- Email: `mdshuvo40@gmail.com`

Include reproduction steps, affected version, and impact details. You will receive an acknowledgment within 72 hours.
