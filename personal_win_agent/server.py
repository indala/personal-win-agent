"""MCP server entry point for ``python -m personal_win_agent.server`` and ``pai-mcp``."""

from __future__ import annotations

import argparse
import logging
import os

from raphael_mcp_server import RaphaelToolsMCP, mcp

logger = logging.getLogger("personal_win_agent.server")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="personal_win_agent.server",
        description="PAI MCP Gateway Server (stdio).",
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--read-only", action="store_true")
    mode_group.add_argument("--read-write", action="store_true")
    parser.add_argument(
        "--profile",
        choices=["gateway", "core", "all"],
        default=None,
    )
    args = parser.parse_args(argv)

    if args.read_only:
        os.environ["RAPHAEL_MCP_PERMISSION_MODE"] = "read_only"
    elif args.read_write or "RAPHAEL_MCP_PERMISSION_MODE" not in os.environ:
        os.environ["RAPHAEL_MCP_PERMISSION_MODE"] = "read_write"
    if args.profile:
        os.environ["RAPHAEL_MCP_EXPORT_PROFILE"] = args.profile

    server = RaphaelToolsMCP(
        "PAI",
        export_profile=os.environ.get("RAPHAEL_MCP_EXPORT_PROFILE", "gateway"),
        permission_mode=os.environ.get("RAPHAEL_MCP_PERMISSION_MODE", "read_write"),
    )
    logger.info(
        "Starting PAI MCP Gateway Server (profile=%s, permission_mode=%s)...",
        server.export_profile,
        server.permission_mode,
    )
    server.run()


if __name__ == "__main__":
    main()


__all__ = ["RaphaelToolsMCP", "main", "mcp"]

