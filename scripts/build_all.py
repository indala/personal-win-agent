#!/usr/bin/env python3
"""
Build script to compile wheel and source distribution for personal-win-agent
(Rust PyO3 extension raphael_core + Python packages via maturin backend).
"""

import shutil
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            getattr(sys.stdout, "reconfigure")(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            getattr(sys.stderr, "reconfigure")(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"


def clean() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)


def get_build_command() -> list[str]:
    """Select the best available build runner (python -m build, uv build, or maturin)."""
    # 1. python -m build (matches mcp-win-stdio)
    check = subprocess.run(
        [sys.executable, "-m", "build", "--version"],
        capture_output=True,
        text=True,
    )
    if check.returncode == 0:
        return [sys.executable, "-m", "build", str(ROOT_DIR), "--outdir", str(DIST_DIR)]

    # 2. uv build (fast, uses pyproject.toml maturin backend directly)
    if shutil.which("uv"):
        return ["uv", "build", "--out-dir", str(DIST_DIR), str(ROOT_DIR)]

    # 3. maturin fallback
    if shutil.which("maturin"):
        return ["maturin", "build", "--release", "--sdist", "--out", str(DIST_DIR)]

    print(
        "Error: No build tool found. Install 'build', 'uv', or 'maturin'.",
        file=sys.stderr,
    )
    sys.exit(1)


def build_all() -> None:
    clean()
    cmd = get_build_command()
    print(f"Building personal-win-agent ({ROOT_DIR})...")
    print(f"  Command: {' '.join(cmd)}\n")

    subprocess.run(cmd, cwd=str(ROOT_DIR), check=True)

    print("\nBuild completed successfully. Artifacts in dist/:")
    for item in sorted(DIST_DIR.iterdir()):
        if item.is_file():
            print(f"  • {item.name} ({item.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_all()
