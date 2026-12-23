#!/usr/bin/env python3
"""
Script to bump version across pyproject.toml, Cargo.toml, and personal_win_agent/__init__.py
with UTF-8 safety on Windows.
"""

import re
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
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")


def _replace_in_file(path: Path, pattern: str, replacement: str, count: int = 1) -> bool:
    if not path.exists():
        return False
    text = path.read_text(encoding="utf-8")
    new_text, num = re.subn(pattern, replacement, text, count=count)
    if num == 0:
        return False
    path.write_text(new_text, encoding="utf-8")
    return True


def bump_all(new_version: str) -> None:
    if not SEMVER_RE.match(new_version):
        print(f"Error: Invalid version '{new_version}'. Expected X.Y.Z format.", file=sys.stderr)
        sys.exit(1)

    print(f"Bumping version to {new_version} across personal-win-agent...")

    # 1. pyproject.toml ([project] version)
    pyproject = ROOT_DIR / "pyproject.toml"
    if _replace_in_file(
        pyproject,
        r'(^version\s*=\s*")([0-9]+\.[0-9]+\.[0-9]+)(")',
        rf"\g<1>{new_version}\g<3>",
    ):
        print(f"  • Updated {pyproject.relative_to(ROOT_DIR)}")
    else:
        text = pyproject.read_text(encoding="utf-8")
        new_text, num = re.subn(
            r'(\nversion\s*=\s*")[0-9]+\.[0-9]+\.[0-9]+(")',
            rf"\g<1>{new_version}\g<2>",
            text,
            count=1,
        )
        if num:
            pyproject.write_text(new_text, encoding="utf-8")
            print(f"  • Updated {pyproject.relative_to(ROOT_DIR)}")
        else:
            print(f"  ! Warning: version field not found in {pyproject.relative_to(ROOT_DIR)}")

    # 2. crates/raphael_core/Cargo.toml
    cargo_toml = ROOT_DIR / "crates" / "raphael_core" / "Cargo.toml"
    if cargo_toml.exists():
        text = cargo_toml.read_text(encoding="utf-8")
        new_text, num = re.subn(
            r'(\nversion\s*=\s*")[0-9]+\.[0-9]+\.[0-9]+(")',
            rf"\g<1>{new_version}\g<2>",
            text,
            count=1,
        )
        if num:
            cargo_toml.write_text(new_text, encoding="utf-8")
            print(f"  • Updated {cargo_toml.relative_to(ROOT_DIR)}")
        else:
            print(f"  ! Warning: version field not found in {cargo_toml.relative_to(ROOT_DIR)}")

    # 3. personal_win_agent/__init__.py
    init_py = ROOT_DIR / "personal_win_agent" / "__init__.py"
    if _replace_in_file(
        init_py,
        r'(__version__\s*=\s*")[0-9]+\.[0-9]+\.[0-9]+(")',
        rf"\g<1>{new_version}\g<2>",
        count=1,
    ):
        print(f"  • Updated {init_py.relative_to(ROOT_DIR)}")

    # 4. README.md (if a (vX.Y.Z) label is present)
    readme_path = ROOT_DIR / "README.md"
    if readme_path.exists():
        text = readme_path.read_text(encoding="utf-8")
        new_text, num = re.subn(r"\(v[0-9]+\.[0-9]+\.[0-9]+\)", f"(v{new_version})", text)
        if num:
            readme_path.write_text(new_text, encoding="utf-8")
            print(f"  • Updated README.md ({num} occurrence(s))")

    print(f"\nVersion bumped to {new_version} successfully!")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/bump_version.py <X.Y.Z>", file=sys.stderr)
        sys.exit(1)
    bump_all(sys.argv[1].strip())
