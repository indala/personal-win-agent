"""PAI CLI: Windows-first AI desktop assistant and MCP gateway."""

from __future__ import annotations

import argparse
import json
import multiprocessing
import sys

from personal_win_agent import __version__


def print_dashboard() -> None:
    print("\n" + "=" * 76)
    print(f"   PAI — Personal AI Desktop Agent Runtime (v{__version__})")
    print("=" * 76)
    print(" Quick Commands:")
    print("   pai                    -> Launch the desktop HUD")
    print("   pai mcp                -> Start the PAI MCP stdio gateway")
    print("   pai guide              -> Print MCP client JSON config")
    print("=" * 76 + "\n")


def print_guide() -> None:
    exe = sys.executable.replace("\\", "/")
    snippet = {
        "pai": {
            "command": "pai-mcp",
            "args": ["--profile", "gateway", "--read-only"],
        }
    }
    py_snippet = {
        "pai": {
            "command": exe,
            "args": ["-m", "personal_win_agent.server", "--profile", "gateway", "--read-only"],
        }
    }
    print("=" * 76)
    print("PAI MCP Configuration Guide")
    print("=" * 76)
    print(json.dumps({"mcpServers": {"pai": snippet["pai"]}}, indent=2))
    print("\nAlternative:")
    print(json.dumps({"mcpServers": {"pai": py_snippet["pai"]}}, indent=2))
    print('"personal_win_agent.server"')


def _cmd_mcp(args: argparse.Namespace) -> None:
    server_argv: list[str] = []
    if args.profile:
        server_argv.extend(["--profile", args.profile])
    if args.read_write:
        server_argv.append("--read-write")
    elif args.read_only:
        server_argv.append("--read-only")
    from personal_win_agent.server import main as server_main
    server_main(server_argv)


def _cmd_hud(args: argparse.Namespace) -> None:
    forwarded = [sys.argv[0]]
    if args.dev:
        forwarded.append("--dev")
    if args.install_playwright:
        forwarded.append("--install-playwright")
    sys.argv = forwarded
    from main import main as app_main
    app_main()


def main(argv: list[str] | None = None) -> None:
    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(
        prog="pai",
        description="PAI — Personal AI desktop agent runtime.",
    )
    parser.add_argument("--version", action="version", version=f"pai {__version__}")
    parser.add_argument("--mcp", action="store_true")
    parser.add_argument("--dev", action="store_true")
    parser.add_argument("--install-playwright", action="store_true")

    sub = parser.add_subparsers(dest="command")
    sub_status = sub.add_parser("status")
    sub_status.set_defaults(func=lambda _args: print_dashboard())

    sub_hud = sub.add_parser("hud")
    sub_hud.add_argument("--dev", action="store_true")
    sub_hud.add_argument("--install-playwright", action="store_true")
    sub_hud.set_defaults(func=_cmd_hud)

    sub_mcp = sub.add_parser("mcp")
    sub_mcp.add_argument("--profile", choices=["gateway", "core", "all"])
    mode = sub_mcp.add_mutually_exclusive_group()
    mode.add_argument("--read-only", action="store_true")
    mode.add_argument("--read-write", action="store_true")
    sub_mcp.set_defaults(func=_cmd_mcp)

    sub_guide = sub.add_parser("guide", aliases=["config"])
    sub_guide.set_defaults(func=lambda _args: print_guide())

    args = parser.parse_args(argv)
    if args.mcp:
        _cmd_mcp(
            argparse.Namespace(
                profile=None,
                read_only=True,
                read_write=False,
            )
        )
        return
    if hasattr(args, "func"):
        args.func(args)
    else:
        _cmd_hud(argparse.Namespace(dev=args.dev, install_playwright=args.install_playwright))
