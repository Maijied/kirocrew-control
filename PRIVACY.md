# Privacy Policy

Effective Date: December 15, 2026

**Kiro Crew Control** is a local-first workstation utility and Kiro Crew addon. Your privacy is respected by design.

## 1. Data Collection & Telemetry
- Kiro Crew Control **does not collect, store, sell, or transmit** personal data, analytics, prompts, project contents, or usage telemetry to any external server operated by the author or Lorapok Labs.
- The backend server binds strictly to loopback (`127.0.0.1`) and communicates only with your local Kiro Crew gateway and local workstation tools (`kirocrew`, `kiro`, `systemctl`, `git`).

## 2. Local Filesystem Access
- Project discovery (`list_passport_projects`, `get_project_summary`, `/api/apps/kirocrew-control/projects`) reads directory names, git branch names, and `README.md` previews strictly within your configured `PROJECTS_ROOT` directory.
- Path resolution (`resolve_project_dir`) enforces boundary checks so requests cannot traverse outside `PROJECTS_ROOT`.
- No secrets, `.env` files, or credentials are read or emitted by the MCP tools or backend endpoints.

## 3. Third-Party Services
When you launch Kiro Crew, `kiro-cli`, or Kiro IDE, those tools handle authentication and model API requests according to their own privacy policies and your local Kiro Crew settings (such as `kirocrew telemetry`).

## 4. Contact
Questions regarding privacy can be sent to `mdshuvo40@gmail.com` or opened at https://github.com/Maijied/kirocrew-control/issues.
