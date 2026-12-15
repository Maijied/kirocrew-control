# Contributing to Kiro Crew Control

Contributions, bug reports, and feature requests are welcome.

## Local Setup

```bash
git clone https://github.com/Maijied/kirocrew-control.git
cd kirocrew-control
cd ui && npm install && npm run typecheck && npm run build
cd .. && python3 -m unittest -v test_kirocrew_control.py
```

## Guidelines
- Keep `ui/dist/index.mjs` rebuilt and committed whenever `ui/src/` changes.
- Keep all paths inside `app.json` relative (no `..` or absolute paths).
- Preserve path-boundary checks in `backend/workspace_lib.py`.
- Add unit tests in `test_kirocrew_control.py` for any new backend, MCP, or helper behavior.
- Ensure CI passes (`pytest`/`unittest`, `tsc --noEmit`, `vite build`, and manifest checks) before requesting review.
