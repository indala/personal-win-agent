"""MCP server entry point for ``python -m raphael.server`` and ``raphael-mcp``."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from raphael_mcp_server import RaphaelToolsMCP, mcp  # noqa: E402

logger = logging.getLogger("raphael.server")


def main() -> None:
    """Run the Raphael MCP gateway server over stdio."""
    logger.info("Starting Raphael MCP Gateway Server...")
    mcp.run()


if __name__ == "__main__":
    main()

__all__ = ["RaphaelToolsMCP", "main", "mcp"]
