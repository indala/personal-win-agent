"""Raphael CLI: Windows-first AI desktop assistant & MCP gateway."""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

# Ensure Windows console uses UTF-8 without crashing on cp1252
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
    except Exception:
        pass

_root = str(Path(__file__).resolve().parent.parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from raphael import __version__  # noqa: E402


def _rust_status() -> tuple[bool, str]:
    """Return (is_accelerated, label) for the native Rust extension."""
    try:
        from modules.native_core import is_rust_accelerated

        if is_rust_accelerated():
            return True, "Enabled (raphael_core)"
        return False, "Fallback (pure Python/NumPy)"
    except Exception as exc:
        return False, f"Unavailable ({exc})"


def print_dashboard() -> None:
    """Print an mcp-win-stdio-style status dashboard for Raphael."""
    _, rust_label = _rust_status()
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"

    print("\n" + "=" * 76)
    print(f"   Raphael — Windows Voice-First AI Desktop Assistant (v{__version__})")
    print("=" * 76)
    print(f" Python Runtime:         {py_ver} ({sys.executable})")
    print(f" Native Acceleration:    {rust_label}")
    print(" MCP Gateway Profiles:   gateway (default), core, all")
    print(" MCP Safety Modes:       --read-only (default), --read-write")
    print("-" * 76)
    print(" Quick Commands:")
    print("   raphael                    -> Launch the PyQt6 desktop HUD")
    print("   raphael mcp                -> Start the Raphael MCP stdio gateway")
    print("   raphael guide              -> Print copy-paste MCP client JSON configs")
    print("   raphael doctor             -> Run runtime, Rust, and registry health checks")
    print("   raphael status             -> Show this environment & capability summary")
    print("=" * 76 + "\n")


def print_guide() -> None:
    """Print copy-paste MCP client configuration snippets."""
    exe = sys.executable.replace("\\", "/")
    cli_snippet = {
        "raphael": {
            "command": "raphael",
            "args": ["mcp", "--profile", "gateway", "--read-only"],
        }
    }
    py_snippet = {
        "raphael": {
            "command": exe,
            "args": ["-m", "raphael.server", "--profile", "gateway", "--read-only"],
        }
    }

    print("\n" + "=" * 76)
    print(f"   Raphael MCP Configuration Guide (v{__version__})")
    print("=" * 76)
    print("\nCopy & paste under 'mcpServers' (Antigravity / Cursor / Claude Desktop):\n")
    print("```json")
    print(json.dumps(cli_snippet, indent=2))
    print("```")
    print("\nAlternative using direct Python executable (if 'raphael' is not on PATH):\n")
    print("```json")
    print(json.dumps(py_snippet, indent=2))
    print("```")
    print("\nPass '--read-write' instead of '--read-only' to allow mutating tools over MCP.")
    print("=" * 76 + "\n")


def run_doctor() -> int:
    """Run health checks across Python, Rust acceleration, key deps, and tool registry."""
    print("\n" + "=" * 76)
    print(f"   Raphael Doctor — Environment & Registry Health Check (v{__version__})")
    print("=" * 76)

    ok = True
    rust_ok, rust_label = _rust_status()
    print(f" [OK]   Python: {sys.version.split()[0]} ({sys.executable})")
    print(f" [{'OK' if rust_ok else 'WARN'}] Native Core: {rust_label}")

    for mod_name, label in [
        ("PyQt6", "PyQt6 (Desktop HUD)"),
        ("mcp", "MCP SDK"),
        ("openai", "OpenAI client"),
        ("numpy", "NumPy"),
    ]:
        try:
            importlib.import_module(mod_name)
            print(f" [OK]   {label}")
        except Exception as exc:
            ok = False
            print(f" [FAIL] {label}: {exc}")

    try:
        from orchestrator.tool_audit import audit_tool_registry

        warnings = audit_tool_registry()
        if warnings:
            ok = False
            print(f" [FAIL] Tool registry audit: {len(warnings)} warning(s)")
            for w in warnings[:10]:
                print(f"        - {w}")
        else:
            print(" [OK]   Tool registry audit: clean")
    except Exception as exc:
        ok = False
        print(f" [FAIL] Tool registry audit error: {exc}")

    print("=" * 76 + "\n")
    return 0 if ok else 1


def _cmd_mcp(args: argparse.Namespace) -> None:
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


def _cmd_hud(args: argparse.Namespace) -> None:
    forwarded = [sys.argv[0]]
    if getattr(args, "dev", False):
        forwarded.append("--dev")
    if getattr(args, "install_playwright", False):
        forwarded.append("--install-playwright")
    sys.argv = forwarded

    from main import main as app_main

    app_main()


def main(argv: list[str] | None = None) -> None:
    """CLI entry point for ``raphael`` and ``python -m raphael``."""
    import multiprocessing

    multiprocessing.freeze_support()
    parser = argparse.ArgumentParser(
        prog="raphael",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Raphael — Windows voice-first AI desktop assistant & MCP gateway.",
    )
    parser.add_argument("--version", action="version", version=f"raphael {__version__}")
    parser.add_argument("--mcp", action="store_true", help="Run as an MCP stdio server.")
    parser.add_argument("--dev", action="store_true", help="Run startup dependency checks.")
    parser.add_argument("--install-playwright", action="store_true", help="Install Playwright Chromium.")

    sub = parser.add_subparsers(dest="command", metavar="<command>")

    sub_status = sub.add_parser(
        "status",
        aliases=["dashboard"],
        help="Show Raphael runtime, Rust acceleration, and command summary.",
    )
    sub_status.set_defaults(func=lambda _a: print_dashboard())

    sub_hud = sub.add_parser("hud", aliases=["gui"], help="Launch the PyQt6 desktop HUD.")
    sub_hud.add_argument("--dev", action="store_true", help="Run startup dependency checks.")
    sub_hud.add_argument("--install-playwright", action="store_true", help="Install Playwright Chromium.")
    sub_hud.set_defaults(func=_cmd_hud)

    mcp_p = sub.add_parser("mcp", aliases=["server"], help="Start the Raphael MCP stdio server.")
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
    mcp_p.set_defaults(func=_cmd_mcp)

    sub_guide = sub.add_parser(
        "guide",
        aliases=["config"],
        help="Print MCP client JSON config for mws / Antigravity / Cursor / Claude.",
    )
    sub_guide.set_defaults(func=lambda _a: print_guide())

    sub_doctor = sub.add_parser(
        "doctor",
        help="Run health checks (Python, Rust raphael_core, dependencies, tool registry).",
    )
    sub_doctor.set_defaults(func=lambda _a: sys.exit(run_doctor()))

    args = parser.parse_args(argv)

    if args.mcp:
        _cmd_mcp(args)
        return

    if hasattr(args, "func"):
        try:
            args.func(args)
        except KeyboardInterrupt:
            print("\nOperation cancelled.", file=sys.stderr)
            sys.exit(0)
        return

    _cmd_hud(args)


if __name__ == "__main__":
    main()
