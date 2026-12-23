#!/usr/bin/env python3
"""
Rate-limit-safe PyPI publisher for personal-win-agent.

Features:
- Dynamic version detection from pyproject.toml / personal_win_agent.__version__.
- Skip-if-exists check against PyPI JSON API.
- Optional --build flag to run scripts/build_all.py before uploading.
- Optional --dry-run flag to validate artifacts without uploading.
- Exponential backoff and retry pacing on HTTP 429 rate limits.
"""

import argparse
import getpass
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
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
PACKAGE_NAME = "personal-win-agent"
PACKAGE_PREFIX = "personal_win_agent"


def detect_version() -> str:
    """Read the current version from pyproject.toml or personal_win_agent/__init__.py."""
    pyproj = ROOT_DIR / "pyproject.toml"
    if pyproj.exists():
        match = re.search(
            r'version\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+)"',
            pyproj.read_text(encoding="utf-8"),
        )
        if match:
            return match.group(1)

    init_file = ROOT_DIR / "personal_win_agent" / "__init__.py"
    if init_file.exists():
        match = re.search(
            r'__version__\s*=\s*"([0-9]+\.[0-9]+\.[0-9]+)"',
            init_file.read_text(encoding="utf-8"),
        )
        if match:
            return match.group(1)

    return "0.1.0"


def check_is_published(pkg_pypi_name: str, version: str) -> bool:
    """Check PyPI JSON API to see if version is already live."""
    url = f"https://pypi.org/pypi/{pkg_pypi_name}/{version}/json"
    req = urllib.request.Request(url, headers={"User-Agent": "pai-publisher"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        return False
    except Exception:
        return False


def _normalize_dist_name(name: str) -> str:
    return re.sub(r"[-_.]+", "_", name).lower()


def get_artifacts_for_package(pkg_prefix: str, version: str) -> list[Path]:
    """Find wheel (.whl) and source distribution (.tar.gz) files for the given version."""
    if not DIST_DIR.exists():
        return []

    target_norm = _normalize_dist_name(pkg_prefix)
    matched: list[Path] = []
    for file in DIST_DIR.iterdir():
        if not file.is_file():
            continue
        fname = file.name
        parsed_name: str | None = None
        parsed_ver: str | None = None

        if fname.endswith(".whl"):
            parts = fname[:-4].split("-")
            if len(parts) >= 5:
                parsed_name = parts[0]
                parsed_ver = parts[1]
        elif fname.endswith(".tar.gz"):
            stem = fname[:-7]
            if "-" in stem:
                parsed_name, parsed_ver = stem.rsplit("-", 1)

        if parsed_name and parsed_ver:
            if _normalize_dist_name(parsed_name) == target_norm and parsed_ver == version:
                matched.append(file)

    return sorted(matched, key=lambda f: f.suffix, reverse=True)


def get_twine_command() -> list[str]:
    """Find the best command to invoke twine."""
    check = subprocess.run(
        [sys.executable, "-m", "twine", "--version"],
        capture_output=True,
        text=True,
    )
    if check.returncode == 0:
        return [sys.executable, "-m", "twine"]

    if shutil.which("uv"):
        check_uv = subprocess.run(
            ["uv", "run", "twine", "--version"],
            capture_output=True,
            text=True,
        )
        if check_uv.returncode == 0:
            return ["uv", "run", "twine"]

    twine_bin = shutil.which("twine")
    if twine_bin:
        return [twine_bin]

    return [sys.executable, "-m", "twine"]


def upload_artifacts(
    files: list[Path],
    token: str,
    twine_cmd: list[str],
    max_retries: int = 4,
    retry_delay: int = 15,
    attestations: bool = False,
) -> bool:
    """Upload artifacts with exponential backoff on HTTP 429 rate limits."""
    env = os.environ.copy()
    env["TWINE_USERNAME"] = "__token__"
    env["TWINE_PASSWORD"] = token

    upload_inputs = [str(f) for f in files]
    if attestations:
        for f in files:
            att = Path(f"{f}.publish.attestation")
            if att.exists():
                upload_inputs.append(str(att))

    cmd = [*twine_cmd, "upload", "--non-interactive", "--skip-existing"]
    if attestations:
        cmd.append("--attestations")
    cmd.extend(upload_inputs)

    for attempt in range(1, max_retries + 1):
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if proc.returncode == 0:
            return True

        output = (proc.stdout or "") + (proc.stderr or "")
        if "429" in output or "Too Many Requests" in output or "rate limit" in output.lower():
            wait_time = retry_delay * attempt
            print(f"\n  Rate limit (429). Retrying in {wait_time}s (attempt {attempt}/{max_retries})...")
            time.sleep(wait_time)
            continue
        if "File already exists" in output:
            print("  Artifact already exists on PyPI. Continuing.")
            return True

        print(f"\n  Upload error:\n{output.strip()}")
        if attempt < max_retries:
            time.sleep(retry_delay)
        else:
            return False

    return False


def main() -> None:
    detected_ver = detect_version()
    parser = argparse.ArgumentParser(
        description="Rate-limit-safe PyPI publisher for personal-win-agent"
    )
    parser.add_argument(
        "--version",
        default=detected_ver,
        help=f"Package version to publish (default: {detected_ver})",
    )
    parser.add_argument("--dry-run", action="store_true", help="Check status without uploading")
    parser.add_argument(
        "--attestations",
        action="store_true",
        help="Upload PEP 740 provenance attestations alongside artifacts",
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Run scripts/build_all.py before uploading",
    )
    args = parser.parse_args()

    version = args.version

    if args.build:
        print("Building personal-win-agent first...")
        build_script = ROOT_DIR / "scripts" / "build_all.py"
        subprocess.run([sys.executable, str(build_script)], check=True)

    token = os.environ.get("TWINE_PASSWORD")
    if not token and not args.dry_run:
        print("\nPyPI Authentication Required:")
        token = getpass.getpass("Enter PyPI API Token (pypi-...): ").strip()
        if not token:
            print("Error: No token provided. Aborting.", file=sys.stderr)
            sys.exit(1)

    twine_cmd = get_twine_command()

    print("=" * 68)
    print(f"  PyPI Rate-Limit Safe Publisher: {PACKAGE_NAME} (v{version})")
    print("=" * 68)
    print(f" Artifacts directory: {DIST_DIR}")
    print(f" Twine runner:        {' '.join(twine_cmd)}")
    print("-" * 68)

    if check_is_published(PACKAGE_NAME, version):
        print(f"  [ALREADY PUBLISHED] {PACKAGE_NAME} v{version} is already live on PyPI.")
        return

    artifacts = get_artifacts_for_package(PACKAGE_PREFIX, version)
    if not artifacts:
        print(f"  [MISSING] No artifacts found for {PACKAGE_NAME} v{version} in dist/!")
        print("  Run 'python scripts/build_all.py' or pass '--build' to compile artifacts.")
        sys.exit(1)

    for a in artifacts:
        print(f"  • {a.name} ({a.stat().st_size / 1024:.1f} KB)")

    if args.dry_run:
        print("\n  [DRY RUN] Validated artifacts; no upload performed.")
        return

    print("\n  Uploading to PyPI...")
    assert token is not None
    if upload_artifacts(artifacts, token, twine_cmd, attestations=args.attestations):
        print(f"\n  Successfully published {PACKAGE_NAME} v{version}!")
    else:
        print(f"\n  Failed to publish {PACKAGE_NAME} v{version}.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
