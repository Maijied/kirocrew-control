---
description: Discover and inspect repositories in the Kiro Crew Control configured projects folder.
always: false
---

# Projects Folder & Kiro Crew Control

Use the `kirocrew-control` MCP tools when the user asks about the projects folder chosen on the Kiro Crew Control page or their local Kiro Crew setup. If the folder is not configured, ask them to choose it on the page:

- `list_passport_projects` — list project directories in that folder with git, README, `app.json`, and `TASK.md` indicators.
- `get_project_summary` — inspect git branch, top-level files, and README preview for a specific project.
- `get_workstation_status` — check Linux system-service status where available, Kiro IDE version, telemetry/remote-control status, and available models.
- `list_available_models` — see the models currently selectable via `kirocrew chat --model`.
