"""MCP server entry point for ``python -m raphael.server`` and ``raphael-mcp``."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from raphael_mcp_server import RaphaelToolsMCP, mcp  # noqa: E402

logger = logging.getLogger("raphael.server")


def main(argv: list[str] | None = None) -> None:
    """Run the Raphael MCP gateway server over stdio."""
    parser = argparse.ArgumentParser(
        prog="raphael.server",
        description="Raphael MCP Gateway Server (stdio).",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--read-only",
        action="store_true",
        help="Disallow mutating/write tools over MCP.",
    )
    mode_group.add_argument(
        "--read-write",
        action="store_true",
        help="Allow mutating/write tools (e.g. write_file, edit_file) over MCP (default).",
    )
    parser.add_argument(
        "--profile",
        choices=["gateway", "core", "all"],
        default=None,
        help="MCP export profile (default: gateway).",
    )
    args = parser.parse_args(argv)

    if args.read_only:
        os.environ["RAPHAEL_MCP_PERMISSION_MODE"] = "read_only"
    elif args.read_write or "RAPHAEL_MCP_PERMISSION_MODE" not in os.environ:
        os.environ["RAPHAEL_MCP_PERMISSION_MODE"] = "read_write"

    if args.profile:
        os.environ["RAPHAEL_MCP_EXPORT_PROFILE"] = args.profile

    server = RaphaelToolsMCP(
        "Raphael",
        export_profile=os.environ.get("RAPHAEL_MCP_EXPORT_PROFILE", "gateway"),
        permission_mode=os.environ.get("RAPHAEL_MCP_PERMISSION_MODE", "read_write"),
    )
    logger.info(
        "Starting Raphael MCP Gateway Server (profile=%s, permission_mode=%s)...",
        server.export_profile,
        server.permission_mode,
    )
    server.run()


if __name__ == "__main__":
    main()

__all__ = ["RaphaelToolsMCP", "main", "mcp"]
