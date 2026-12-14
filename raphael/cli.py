"""Simple CLI entry point for ``raphael`` and ``python -m raphael``."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from raphael import __version__  # noqa: E402


def _print_mcp_config() -> None:
    snippet = {
        "raphael": {
            "command": sys.executable.replace("\\", "/"),
            "args": ["-m", "raphael.server"],
        }
    }
    print(json.dumps(snippet, indent=2))


def main(argv: list[str] | None = None) -> None:
    """Launch Raphael HUD (`raphael`), MCP server (`raphael mcp`), or print config (`raphael config`)."""
    parser = argparse.ArgumentParser(
        prog="raphael",
        description="Raphael — Windows voice-first AI desktop assistant & MCP gateway.",
    )
    parser.add_argument("--version", action="version", version=f"raphael {__version__}")
    parser.add_argument("--mcp", action="store_true", help="Run as an MCP stdio server.")
    parser.add_argument("--dev", action="store_true", help="Run startup dependency checks.")
    parser.add_argument("--install-playwright", action="store_true", help="Install Playwright Chromium.")

    sub = parser.add_subparsers(dest="command")
    mcp_p = sub.add_parser("mcp", help="Start the Raphael MCP stdio server.")
    mcp_p.add_argument(
        "--profile",
        choices=["gateway", "core", "all"],
        default=None,
        help="MCP export profile (default: gateway).",
    )
    mcp_mode = mcp_p.add_mutually_exclusive_group()
    mcp_mode.add_argument(
        "--read-only",
        action="store_true",
        help="Disallow mutating/write tools over MCP (default).",
    )
    mcp_mode.add_argument(
        "--read-write",
        action="store_true",
        help="Allow mutating/write tools over MCP.",
    )
    sub.add_parser("config", help="Print MCP client JSON config for mws / Cursor / Claude.")

    args = parser.parse_args(argv)

    if args.command == "config":
        _print_mcp_config()
        return

    if args.mcp or args.command == "mcp":
        server_argv: list[str] = []
        profile = getattr(args, "profile", None)
        if profile:
            server_argv.extend(["--profile", profile])
        if getattr(args, "read_write", False):
            server_argv.append("--read-write")
        elif getattr(args, "read_only", False):
            server_argv.append("--read-only")
        from raphael.server import main as server_main

        server_main(server_argv)
        return

    from main import main as app_main

    app_main()


if __name__ == "__main__":
    main()
