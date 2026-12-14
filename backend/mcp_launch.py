"""Start the kirocrew-control stdio MCP server: python3 backend/mcp_launch.py."""

from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path

PACKAGE = "_kirocrew_app_kirocrew_control_mcp"


def _register_app_package() -> str:
    here = Path(__file__).resolve().parent
    if sys.path and Path(sys.path[0] or ".").resolve() == here:
        sys.path.pop(0)
    if PACKAGE not in sys.modules:
        root = types.ModuleType(PACKAGE)
        root.__path__ = [str(here.parent)]  # type: ignore[attr-defined]
        root.__package__ = PACKAGE
        sys.modules[PACKAGE] = root
    return PACKAGE


def main() -> None:
    package = _register_app_package()
    importlib.import_module(f"{package}.backend.mcp_server").main()


if __name__ == "__main__":
    main()
