"""CLI entry point for ``raphael`` and ``python -m raphael``."""

from __future__ import annotations

import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)


def main() -> None:
    """Launch Raphael HUD or MCP server (`--mcp`)."""
    if "--mcp" in sys.argv:
        from raphael.server import main as server_main

        server_main()
        return

    from main import main as app_main

    app_main()


if __name__ == "__main__":
    main()
