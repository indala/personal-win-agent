"""MCP server entry point for ``python -m personal_win_agent.server`` and ``pai-mcp``."""

from __future__ import annotations

import argparse
import logging
import os

import config
from agent_mcp_server import AgentToolsMCP, mcp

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

    mode_is_set = any(
        name in os.environ
        for name in ("AGENT_MCP_PERMISSION_MODE", "RAPHAEL_MCP_PERMISSION_MODE")
    )
    if args.read_only:
        os.environ["AGENT_MCP_PERMISSION_MODE"] = "read_only"
    elif args.read_write or not mode_is_set:
        os.environ["AGENT_MCP_PERMISSION_MODE"] = "read_write"
    if args.profile:
        os.environ["AGENT_MCP_EXPORT_PROFILE"] = args.profile

    server = AgentToolsMCP(
        config.AGENT_NAME,
        export_profile=(
            os.environ.get("AGENT_MCP_EXPORT_PROFILE")
            or os.environ.get("RAPHAEL_MCP_EXPORT_PROFILE", "gateway")
        ),
        permission_mode=(
            os.environ.get("AGENT_MCP_PERMISSION_MODE")
            or os.environ.get("RAPHAEL_MCP_PERMISSION_MODE", "read_write")
        ),
    )
    logger.info(
        "Starting PAI MCP Gateway Server (profile=%s, permission_mode=%s)...",
        server.export_profile,
        server.permission_mode,
    )
    server.run()


if __name__ == "__main__":
    main()


__all__ = ["AgentToolsMCP", "main", "mcp"]

