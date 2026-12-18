# Changelog

All notable changes to **Kiro Crew Control** are documented in this file.

## [1.2.0] - 2026-12-18
### Fixed
- Route the dashboard through Kiro Crew's app backend proxy and verify its signed requests.
- Share an explicitly chosen projects folder between the dashboard and MCP tools without scanning a default home folder.
- Keep health checks responsive during slow commands and clarify unavailable Kiro IDE, model, and service states.
- Correct the agent MCP reference and app trust and feature documentation.
- State Lorapok Labs product ownership and the author's full name consistently in store and package metadata.

## [1.1.0] - 2026-12-15
### Added
- Full Apache-2.0 license text with copyright notice, `NOTICE`, `TERMS.md`, `PRIVACY.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `CONTRIBUTING.md`.
- Standard Python packaging (`pyproject.toml`) with `kirocrew-control` console entrypoint.
- Consolidated GitHub Actions CI workflow (`.github/workflows/ci.yml`) covering Python tests, manifest validation, and UI typecheck/build.
- Manifest `links` in `app.json` pointing to repository, terms, privacy, security, and changelog documents.

## [1.0.1] - 2026-12-15
### Added
- Opaque 512x512 RGB icon (`assets/icon.png`), 16:9 light/dark hero banners, and `1200x750` UI screenshot.
- `developer-tools` category tags in `app.json` and third-party prerequisite notes in `README.md`.

## [1.0.0] - 2026-12-15
### Added
- Initial release with GTK4/Libadwaita desktop app, Kiro Crew dashboard React UI, Python HTTP backend, stdio MCP server, skill, agent, and printable A4 Usage Guide PDF.
