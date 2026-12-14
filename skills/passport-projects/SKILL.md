---
description: Discover, inspect, and operate repositories in the Passport Projects library and Kiro Crew workstation.
always: false
---

# Passport Projects & Kiro Crew Control

Use the `kirocrew-control` MCP tools whenever the user asks about their project library in `/run/media/maizied/MyPassport/Projects` or their local Kiro Crew setup:

- `list_passport_projects` — list every project directory with git, README, `app.json`, and `TASK.md` indicators.
- `get_project_summary` — inspect git branch, top-level files, and README preview for a specific project.
- `get_workstation_status` — verify `kirocrew.service`, Kiro IDE version, telemetry/remote-control posture, and available models.
- `list_available_models` — see the models currently selectable via `kirocrew chat --model`.
