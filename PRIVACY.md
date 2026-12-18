# Privacy Policy

Effective Date: December 15, 2026

**Kiro Crew Control** is a local-first Lorapok Labs product authored by Mohammad Maizied Hasan Majumder.

## 1. Data Collection & Telemetry
- Kiro Crew Control saves the projects folder path you choose in its local app data. The app does not send that setting or its own analytics to a server operated by Lorapok Labs or the author.
- The backend server binds strictly to loopback (`127.0.0.1`) and communicates only with your local Kiro Crew gateway and local workstation tools (`kirocrew`, `kiro`, `systemctl`, `git`).

## 2. Local Filesystem Access
- Project discovery (`list_passport_projects`, `get_project_summary`, `/apps/kirocrew-control/api/projects`) reads directory names, git branch names, and `README.md` previews within the folder chosen on the app page.
- Path resolution (`resolve_project_dir`) enforces boundary checks so requests cannot traverse outside the chosen folder.
- The app does not intentionally open `.env` or credential files. A project README can contain sensitive information; its preview and project metadata are returned to the local dashboard or MCP tool caller. Agent use of those tool results follows your Kiro Crew model and privacy settings.

## 3. Third-Party Services
When you launch Kiro Crew, `kiro-cli`, or Kiro IDE, those tools handle authentication and model API requests according to their own privacy policies and your local Kiro Crew settings (such as `kirocrew telemetry`).

## 4. Contact
Questions regarding privacy can be sent to `mdshuvo40@gmail.com` or opened at https://github.com/Maijied/kirocrew-control/issues.
